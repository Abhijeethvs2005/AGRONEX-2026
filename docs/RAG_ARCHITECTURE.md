# AGRONEX – RAG Architecture Documentation

## 1. Overview

The **AGRONEX AI Farming Assistant** combines **strictly isolated per-farmer context ("Farm Memory")** with **Retrieval-Augmented Generation (RAG)** over verified ICAR and Karnataka agricultural university knowledge sources (`backend/knowledge_base/`).

```mermaid
flowchart TB
    Q["Farmer Question (English or Kannada)"] --> AUTH["Supabase JWT Verification (sub -> user_id)"]
    AUTH --> FM["Farm Memory Service (User-Scoped SQLAlchemy Queries)"]
    AUTH --> CONV["Conversation Ownership Check (403 on cross-user access)"]
    Q --> RET["RAG Retriever (pgvector HNSW cosine or lexical fallback)"]
    KB["Verified Knowledge Base (backend/knowledge_base/*.md)"] --> ING["Chunking + Embedding Pipeline (scripts/ingest_knowledge_base.py)"]
    ING --> VEC["Supabase PostgreSQL (knowledge_chunks + vector(768))"]
    VEC --> RET
    FM --> PROMPT["Context-Aware Safety Prompt Builder"]
    RET --> PROMPT
    CONV --> PROMPT
    PROMPT --> LLM["Backend-Only LLM Provider (LLM_API_KEY)"]
    LLM --> GUARD["Deterministic Safety & Uncertainty Guardrails"]
    GUARD --> DB["Persist ai_conversations + ai_messages + citations"]
    GUARD --> RES["Structured JSON Response (answer, sources, recommendations, warnings, uncertainty)"]
```

---

## 2. Knowledge Base & Ingestion Pipeline

1. **Verified Documents (`backend/knowledge_base/`)**:
   - `01_arecanut_cpcri.md` — ICAR-CPCRI Regional Station Vittal, Karnataka (Arecanut varieties, nursery/bearing stages, drainage, Koleroga/YLD precautions)
   - `02_plantation_crops_icar.md` — ICAR-CPCRI, ICAR-DCR Puttur, ICAR-IISR (Coconut, Cashew, Black pepper)
   - `03_paddy_banana_uas.md` — UAS Bengaluru, UAS Raichur, ICAR-NRCB (Paddy Kharif/Rabi, Banana)
   - `04_soil_weather_finance_kvk.md` — ICAR Soil Health Card, weather precautions, APMC/profitability principles
2. **Text Extraction & Chunking (`backend/app/rag/ingestion.py`)**:
   - `clean_text()` normalizes line endings and whitespace.
   - `parse_knowledge_document()` extracts metadata headers (`source_title`, `authority`, `crop_topic`, `region`) and splits content into overlapping paragraph-aware chunks (`max_chars=750`, `overlap=120`).
3. **Embeddings & Storage (`backend/app/rag/embeddings.py`, `backend/supabase/migrations/003_rag_knowledge_base.sql`)**:
   - Embeddings are generated server-side via `EMBEDDING_MODEL` (`text-embedding-004`) using the backend-only `LLM_API_KEY`.
   - Stored in `public.knowledge_chunks` with both `embedding_vector vector(768)` (indexed via `HNSW vector_cosine_ops`) on Supabase PostgreSQL and `embedding_json` for portability.
   - Run ingestion via `python -m scripts.ingest_knowledge_base` inside `backend/`.

---

## 3. Retrieval & Authorized Farm Memory

- **Semantic + Lexical Retrieval (`backend/app/rag/retriever.py`)**:
  - On PostgreSQL with `embedding_vector` populated and `LLM_API_KEY` set, retrieves top-$k$ chunks using pgvector cosine distance (`<=>`).
  - When embeddings/pgvector are unavailable (e.g., local SQLite tests or pre-ingestion), falls back transparently to lexical TF overlap boosted by the farmer's registered `crop_hints`.
- **Authorized Farm Memory (`backend/app/services/farm_memory_service.py`)**:
  - Queries ONLY rows matching `user_id == authenticated_user.user_id`:
    - `user_profiles` (district, taluk, village, experience, category, language)
    - `farms` (verifying `farm_id` ownership if filtered)
    - `crops` & `crop_activities` (active crops, varieties, stages, scheduled tasks)
    - `soil_records` (or explicitly `"unavailable"` if missing)
    - `expenses` & `income` totals
    - `weather_feed` & `market_prices` (explicitly marked `"unavailable"` when live external feeds/records are absent—never fabricated)

---

## 4. AI Safety, Guardrails & Bilingual Support

- **Backend-Only Credentials**: `LLM_API_KEY` is never exposed to `frontend/` or returned in logs/responses.
- **No Fabricated Facts**: System prompt and post-generation guardrails prohibit inventing market prices, weather forecasts, or unsupported chemical pesticide/fertilizer dosages.
- **Deterministic Post-Processing (`backend/app/services/assistant_service.py`)**:
  - Automatically appends `uncertainty` disclosures whenever `no_registered_farms`, `no_soil_records`, `weather_unavailable`, or `market_prices_unavailable` flags are present.
  - Enforces KVK / Raitha Samparka Kendra (RSK) expert consultation warnings (`consult_expert_recommended = true`) whenever disease, rot, wilt, pest, or dosage topics arise.
  - Distinguishes general educational information from farm-specific notes (`educational_vs_specific_note`).
- **Languages**: Supports English (`en`) and Kannada (`kn`) prompts, responses, and Web Speech API voice capture (`en-IN` / `kn-IN`) in the frontend.
