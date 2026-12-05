import math
import re
from dataclasses import dataclass
from typing import Any, List, Optional, Sequence

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.data_engineering.normalizers import normalize_crop_name
from app.models.knowledge import KnowledgeChunk
from app.rag.embeddings import generate_embedding
from app.rag.ingestion import load_local_kb_chunks

logger = get_logger(__name__)

STOPWORDS = {
    "the", "and", "for", "with", "what", "when", "how", "can", "are", "is",
    "in", "on", "to", "of", "my", "our", "should", "do", "does", "a", "an",
    "this", "that", "from", "about", "tell", "me", "please",
}


@dataclass
class RetrievedChunk:
    """Retrieved agricultural knowledge passage with provenance and similarity score."""

    source_document: str
    source_title: str
    authority: str
    crop_topic: str
    content: str
    score: float
    retrieval_mode: str
    region: str = "Karnataka"
    topic: str = "General Agronomy"
    publication_date: Optional[str] = None
    source_url: Optional[str] = None


def _extract_meta(item: Any) -> dict:
    meta = getattr(item, "metadata_json", None)
    if isinstance(meta, dict):
        return {
            "region": getattr(item, "region", None) or meta.get("region") or "Karnataka",
            "topic": meta.get("topic") or "General Agronomy",
            "publication_date": meta.get("publication_date"),
            "source_url": meta.get("source_url"),
        }
    return {
        "region": getattr(item, "region", None) or "Karnataka",
        "topic": getattr(item, "topic", None) or "General Agronomy",
        "publication_date": getattr(item, "publication_date", None),
        "source_url": getattr(item, "source_url", None),
    }


def _matches_kb_filters(
    item: Any,
    meta: dict,
    crop: Optional[str],
    region: Optional[str],
    topic: Optional[str],
    source: Optional[str],
    publication_date: Optional[str],
) -> bool:
    if crop and crop.strip():
        canon = (normalize_crop_name(crop) or crop).strip().lower()
        crop_field = str(getattr(item, "crop_topic", "") or "").lower()
        if canon not in crop_field and crop.strip().lower() not in crop_field:
            return False
    if region and region.strip():
        if region.strip().lower() not in str(meta.get("region") or "").lower():
            return False
    if topic and topic.strip():
        if topic.strip().lower() not in str(meta.get("topic") or "").lower():
            return False
    if source and source.strip():
        src_val = f"{getattr(item, 'authority', '')} {getattr(item, 'source_document', '')}".lower()
        if source.strip().lower() not in src_val:
            return False
    if publication_date and publication_date.strip():
        pub = str(meta.get("publication_date") or "")
        if not pub or not pub.startswith(publication_date.strip()):
            return False
    return True


def _tokenize(raw: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", raw.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def _lexical_score(
    query_tokens: Sequence[str],
    doc_text: str,
    crop_topic: str,
    crop_hints: Optional[Sequence[str]] = None,
) -> float:
    if not query_tokens:
        return 0.0
    doc_tokens = _tokenize(f"{crop_topic} {doc_text}")
    if not doc_tokens:
        return 0.0

    doc_set = set(doc_tokens)
    overlap = sum(1 for tok in set(query_tokens) if tok in doc_set)
    base_score = overlap / math.sqrt(len(set(query_tokens)) * max(1, len(doc_set)) / 4.0)

    hint_boost = 0.0
    if crop_hints:
        topic_lower = crop_topic.lower()
        for hint in crop_hints:
            if hint and hint.lower() in topic_lower:
                hint_boost += 0.25

    return round(min(0.99, base_score + hint_boost), 4)


def retrieve_relevant_chunks(
    query: str,
    db: Session,
    settings: Settings,
    crop_hints: Optional[Sequence[str]] = None,
    crop: Optional[str] = None,
    region: Optional[str] = None,
    topic: Optional[str] = None,
    source: Optional[str] = None,
    publication_date: Optional[str] = None,
    top_k: int = 4,
) -> List[RetrievedChunk]:
    """Retrieve top-k verified agricultural knowledge chunks via pgvector or metadata-filtered lexical search."""
    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    has_explicit_filters = any([crop, region, topic, source, publication_date])

    # 1. Semantic pgvector search when running on PostgreSQL with embeddings and no strict metadata filter
    if is_postgres and settings.LLM_API_KEY and not has_explicit_filters:
        query_vector = generate_embedding(query, settings)
        if query_vector is not None:
            try:
                rows = db.execute(
                    text(
                        """
                        SELECT source_document, source_title, authority, crop_topic, region, content, metadata_json,
                               1 - (embedding_vector <=> CAST(:qvec AS vector)) AS score
                        FROM public.knowledge_chunks
                        WHERE embedding_vector IS NOT NULL
                        ORDER BY embedding_vector <=> CAST(:qvec AS vector)
                        LIMIT :k
                        """
                    ),
                    {"qvec": "[" + ",".join(f"{v:.8f}" for v in query_vector) + "]", "k": top_k},
                ).mappings().all()

                if rows:
                    out: List[RetrievedChunk] = []
                    for row in rows:
                        meta = row["metadata_json"] if isinstance(row["metadata_json"], dict) else {}
                        out.append(
                            RetrievedChunk(
                                source_document=row["source_document"],
                                source_title=row["source_title"],
                                authority=row["authority"],
                                crop_topic=row["crop_topic"],
                                content=row["content"],
                                score=round(max(0.0, float(row["score"])), 4),
                                retrieval_mode="pgvector_semantic",
                                region=row["region"] or meta.get("region") or "Karnataka",
                                topic=meta.get("topic") or "General Agronomy",
                                publication_date=meta.get("publication_date"),
                                source_url=meta.get("source_url"),
                            )
                        )
                    return out
            except SQLAlchemyError as exc:
                logger.warning("RAG pgvector query failed (%s); falling back to lexical search", exc.__class__.__name__)
                db.rollback()

    # 2. Database-stored chunks or local verified KB fallback with metadata filtering + lexical similarity
    try:
        db_chunks = list(db.scalars(select(KnowledgeChunk)).all())
    except SQLAlchemyError as exc:
        logger.warning("RAG database chunk lookup failed (%s); falling back to local KB", exc.__class__.__name__)
        db.rollback()
        db_chunks = []
    candidates = db_chunks if db_chunks else load_local_kb_chunks()

    q_tokens = _tokenize(query)
    if crop_hints:
        q_tokens = list(dict.fromkeys([*q_tokens, *[h.lower() for h in crop_hints if h]]))

    scored: List[RetrievedChunk] = []
    for item in candidates:
        meta = _extract_meta(item)
        if not _matches_kb_filters(
            item=item,
            meta=meta,
            crop=crop,
            region=region,
            topic=topic,
            source=source,
            publication_date=publication_date,
        ):
            continue

        score = _lexical_score(
            query_tokens=q_tokens,
            doc_text=f"{item.source_title} {meta['topic']} {meta['region']} {item.content}",
            crop_topic=item.crop_topic,
            crop_hints=crop_hints,
        )
        if has_explicit_filters and not q_tokens:
            score = 1.0
        scored.append(
            RetrievedChunk(
                source_document=item.source_document,
                source_title=item.source_title,
                authority=item.authority,
                crop_topic=item.crop_topic,
                content=item.content,
                score=score,
                retrieval_mode="knowledge_base_lexical",
                region=meta["region"],
                topic=meta["topic"],
                publication_date=meta["publication_date"],
                source_url=meta["source_url"],
            )
        )

    scored.sort(key=lambda c: c.score, reverse=True)
    relevant = [c for c in scored if c.score > 0][:top_k]
    return relevant if relevant else scored[: min(top_k if has_explicit_filters else 2, len(scored))]
