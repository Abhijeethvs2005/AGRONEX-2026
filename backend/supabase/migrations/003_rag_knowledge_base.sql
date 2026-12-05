-- AGRONEX – Migration 003: Agricultural Knowledge Base & pgvector RAG Store

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS public.knowledge_chunks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_document text NOT NULL,
  source_title text NOT NULL,
  authority text NOT NULL,
  crop_topic text NOT NULL DEFAULT 'General',
  region text NOT NULL DEFAULT 'Karnataka',
  chunk_index integer NOT NULL CHECK (chunk_index >= 0),
  content text NOT NULL,
  embedding_json jsonb,
  embedding_vector vector(768),
  metadata_json jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_knowledge_chunk_doc_idx UNIQUE (source_document, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_crop ON public.knowledge_chunks (crop_topic);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_source ON public.knowledge_chunks (source_document);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_embedding_hnsw
  ON public.knowledge_chunks USING hnsw (embedding_vector vector_cosine_ops);

DROP TRIGGER IF EXISTS trg_knowledge_chunks_updated_at ON public.knowledge_chunks;
CREATE TRIGGER trg_knowledge_chunks_updated_at
  BEFORE UPDATE ON public.knowledge_chunks
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.knowledge_chunks ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS knowledge_chunks_read_policy ON public.knowledge_chunks;
CREATE POLICY knowledge_chunks_read_policy ON public.knowledge_chunks
  FOR SELECT TO authenticated
  USING (true);
