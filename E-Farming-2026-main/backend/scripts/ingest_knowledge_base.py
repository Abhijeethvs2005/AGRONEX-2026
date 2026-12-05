"""CLI script to ingest verified Karnataka KB markdown documents into Supabase PostgreSQL."""

from app.core.config import get_settings
from app.database.session import get_engine
from app.rag.ingestion import ingest_knowledge_base
from sqlalchemy.orm import sessionmaker


def main() -> None:
    settings = get_settings()
    engine = get_engine(settings)
    if engine is None:
        raise RuntimeError("DATABASE_URL must be configured in backend/.env before ingesting knowledge base.")

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with SessionLocal() as db:
        stats = ingest_knowledge_base(db=db, settings=settings, with_embeddings=bool(settings.LLM_API_KEY))
        print(f"Ingestion complete: {stats}")


if __name__ == "__main__":
    main()
