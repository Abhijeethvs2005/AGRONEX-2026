import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.data_engineering.normalizers import normalize_crop_name
from app.models.knowledge import KnowledgeChunk
from app.rag.embeddings import generate_embedding

DEFAULT_KB_DIR = Path(__file__).resolve().parents[2] / "knowledge_base"


@dataclass
class ParsedChunk:
    """Clean knowledge base chunk ready for storage or lexical retrieval."""

    source_document: str
    source_title: str
    authority: str
    crop_topic: str
    region: str
    chunk_index: int
    content: str
    topic: str = "General Agronomy"
    publication_date: Optional[str] = None
    source_url: Optional[str] = None


def clean_text(raw: str) -> str:
    """Normalize line breaks and whitespace while preserving section headers."""
    text_no_bom = raw.lstrip("\ufeff").replace("\r\n", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text_no_bom.split("\n")]
    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return collapsed.strip()


def chunk_document_text(text_body: str, max_chars: int = 750, overlap: int = 120) -> List[str]:
    """Split cleaned text into overlapping paragraph/sentence-aware chunks."""
    paragraphs = [p.strip() for p in text_body.split("\n\n") if p.strip()]
    chunks: List[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
                tail = current[-overlap:] if overlap > 0 and len(current) > overlap else ""
                current = f"{tail}\n\n{para}".strip() if tail else para
            else:
                # Single long paragraph fallback split
                for i in range(0, len(para), max(1, max_chars - overlap)):
                    chunks.append(para[i : i + max_chars].strip())
                current = ""

    if current:
        chunks.append(current)
    return chunks


def parse_knowledge_document(path: Path) -> List[ParsedChunk]:
    """Extract metadata headers and split a verified markdown document into chunks."""
    cleaned = clean_text(path.read_text(encoding="utf-8"))
    lines = cleaned.split("\n")

    title = path.stem
    authority = "ICAR / Karnataka Agricultural Universities"
    crop_topic = "General"
    region = "Karnataka"
    topic = "General Agronomy"
    publication_date: Optional[str] = None
    source_url: Optional[str] = None
    body_start = 0

    for idx, line in enumerate(lines[:12]):
        if line.startswith("# "):
            title = line[2:].strip()
            body_start = idx + 1
        elif line.lower().startswith("source:"):
            authority = line.split(":", 1)[1].strip()
            body_start = idx + 1
        elif line.lower().startswith("crops:"):
            raw_crops = line.split(":", 1)[1].strip()
            normalized = [
                normalize_crop_name(part) or part.strip()
                for part in raw_crops.split(",")
                if part.strip()
            ]
            crop_topic = ", ".join(normalized) if normalized else "General"
            body_start = idx + 1
        elif line.lower().startswith("region:"):
            region = line.split(":", 1)[1].strip()
            body_start = idx + 1
        elif line.lower().startswith("topic:"):
            topic = line.split(":", 1)[1].strip()
            body_start = idx + 1
        elif line.lower().startswith("publication date:"):
            publication_date = line.split(":", 1)[1].strip()
            body_start = idx + 1
        elif line.lower().startswith("source url:"):
            source_url = line.split(":", 1)[1].strip()
            body_start = idx + 1

    body = "\n".join(lines[body_start:]).strip() or cleaned
    raw_chunks = chunk_document_text(body)

    return [
        ParsedChunk(
            source_document=path.name,
            source_title=title,
            authority=authority,
            crop_topic=crop_topic,
            region=region,
            chunk_index=i,
            content=chunk_text,
            topic=topic,
            publication_date=publication_date,
            source_url=source_url,
        )
        for i, chunk_text in enumerate(raw_chunks)
    ]


def load_local_kb_chunks(kb_dir: Optional[Path] = None) -> List[ParsedChunk]:
    """Load and chunk all verified markdown files in backend/knowledge_base/."""
    target_dir = kb_dir or DEFAULT_KB_DIR
    if not target_dir.exists():
        return []
    all_chunks: List[ParsedChunk] = []
    for path in sorted(target_dir.glob("*.md")):
        all_chunks.extend(parse_knowledge_document(path))
    return all_chunks


def ingest_knowledge_base(
    db: Session,
    settings: Settings,
    kb_dir: Optional[Path] = None,
    with_embeddings: bool = True,
) -> Dict[str, int]:
    """Ingest verified KB chunks into knowledge_chunks (and pgvector column on Postgres)."""
    parsed_chunks = load_local_kb_chunks(kb_dir=kb_dir)
    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    upserted = 0
    embedded = 0

    for item in parsed_chunks:
        vector = (
            generate_embedding(f"{item.source_title}\n{item.content}", settings)
            if with_embeddings
            else None
        )
        if vector is not None:
            embedded += 1

        existing = db.scalar(
            select(KnowledgeChunk).where(
                KnowledgeChunk.source_document == item.source_document,
                KnowledgeChunk.chunk_index == item.chunk_index,
            )
        )
        meta_payload = {
            "source_document": item.source_document,
            "region": item.region,
            "topic": item.topic,
            "publication_date": item.publication_date,
            "source_url": item.source_url,
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        }
        if existing is None:
            row = KnowledgeChunk(
                source_document=item.source_document,
                source_title=item.source_title,
                authority=item.authority,
                crop_topic=item.crop_topic,
                region=item.region,
                chunk_index=item.chunk_index,
                content=item.content,
                embedding_json=vector,
                metadata_json=meta_payload,
            )
            db.add(row)
            db.flush()
            row_id = row.id
        else:
            existing.source_title = item.source_title
            existing.authority = item.authority
            existing.crop_topic = item.crop_topic
            existing.region = item.region
            existing.content = item.content
            existing.metadata_json = meta_payload
            if vector is not None:
                existing.embedding_json = vector
            row_id = existing.id

        if is_postgres and vector is not None:
            vec_literal = "[" + ",".join(f"{v:.8f}" for v in vector) + "]"
            db.execute(
                text(
                    "UPDATE public.knowledge_chunks SET embedding_vector = CAST(:vec AS vector) WHERE id = :id"
                ),
                {"vec": vec_literal, "id": row_id},
            )

        upserted += 1

    db.commit()
    return {"chunks_ingested": upserted, "embeddings_generated": embedded}
