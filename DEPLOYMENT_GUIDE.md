# AGRONEX – Deployment & Operations Guide

Step-by-step instructions to provision Supabase PostgreSQL + Auth, configure backend and frontend environments, ingest the verified agricultural knowledge base, and run AGRONEX cleanly.

---

## 1. Prerequisites

- **Python** `>= 3.9` (verified on Python `3.9.6` in `backend/.venv`)
- **Node.js** `>= 18` & `npm` (verified Vite `6.4.6` / React `18.3.1`)
- **Supabase Project** (PostgreSQL database + Supabase Auth)
- **Optional External Keys**:
  - Gemini (`LLM_API_KEY`) for AI Assistant RAG answers
  - `data.gov.in` API Key (`MANDI_API_KEY`) for live Agmarknet APMC prices

---

## 2. Database & Supabase Setup

1. Create a project in Supabase and enable **Email/Password Auth** under Authentication providers.
2. In the **Supabase SQL Editor**, execute the 4 ordered migration files in [`backend/supabase/migrations/`](file:///Users/abhijeethvs/AGRONEX/backend/supabase/migrations/):
   1. `001_initial_schema.sql` — creates the 12 core tables, foreign keys, `CHECK` constraints, indexes, and RLS policies (`auth.uid() = user_id`).
   2. `002_onboarding_fields.sql` — adds onboarding profile & parcel fields.
   3. `003_rag_knowledge_base.sql` — enables `pgvector`, creates `public.knowledge_chunks`, and creates the HNSW vector index.
   4. `004_soil_and_crop_doctor.sql` — adds Soil Health Card micronutrient & AI Crop Doctor record fields.
3. Copy your Supabase **Session Pooler / Direct PostgreSQL URI** (`postgresql+psycopg://...`), **Project URL**, **Anon Key**, **Service Role Key** (backend-only), and **JWT Secret**.

---

## 3. Backend Setup & Startup (`backend/`)

1. Create and activate the virtual environment and install dependencies from [`requirements.txt`](file:///Users/abhijeethvs/AGRONEX/backend/requirements.txt):
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Create `backend/.env` from [`backend/.env.example`](file:///Users/abhijeethvs/AGRONEX/backend/.env.example):
   ```dotenv
   APP_ENV=production
   CORS_ORIGINS=["https://your-frontend-domain.com"]

   DATABASE_URL=postgresql+psycopg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
   SUPABASE_URL=https://<project-ref>.supabase.co
   SUPABASE_ANON_KEY=<your-anon-key>
   SUPABASE_SERVICE_ROLE_KEY=<your-service-role-key>
   SUPABASE_JWT_SECRET=<your-jwt-secret>
   SUPABASE_JWT_AUDIENCE=authenticated

   LLM_PROVIDER=gemini
   LLM_MODEL=gemini-2.5-flash
   LLM_API_KEY=<your-gemini-api-key>
   EMBEDDING_MODEL=text-embedding-004

   MANDI_API_KEY=<your-data-gov-in-api-key>
   DATA_GOV_AGMARKNET_RESOURCE_ID=9ef84268-d588-465a-a308-a864a43d0070
   MARKET_CACHE_TTL_SECONDS=1800
   ```
3. **Ingest the RAG Agricultural Knowledge Base** (`backend/knowledge_base/*.md`) into `public.knowledge_chunks`:
   ```bash
   cd backend
   .venv/bin/python -c "
   from app.core.config import get_settings
   from app.database.session import get_engine
   from app.rag.ingestion import ingest_knowledge_base
   from sqlalchemy.orm import Session
   settings = get_settings()
   engine = get_engine(settings)
   with Session(engine) as db:
       print(ingest_knowledge_base(db, settings, with_embeddings=bool(settings.LLM_API_KEY)))
   "
   ```
4. **Run Backend Automated Verification**:
   ```bash
   cd backend
   .venv/bin/pytest -v
   ```
5. **Start the API Server** (use `--workers 1` if relying on in-memory rate limits/TTL caches, or back with Redis when scaling horizontally):
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Verify health & Swagger UI at `/api/v1/health` and `/docs`.

---

## 4. Frontend Setup & Production Build (`frontend/`)

1. Install dependencies and create `frontend/.env` from [`frontend/.env.example`](file:///Users/abhijeethvs/AGRONEX/frontend/.env.example):
   ```bash
   cd frontend
   npm install
   ```
   ```dotenv
   VITE_API_BASE_URL=https://api.your-domain.com/api/v1
   VITE_SUPABASE_URL=https://<project-ref>.supabase.co
   VITE_SUPABASE_ANON_KEY=<your-anon-key>
   ```
2. **Build Static Production Assets** (`frontend/dist/`):
   ```bash
   cd frontend
   npm run build
   ```
3. Serve `frontend/dist/` via Nginx, Cloudflare Pages, Vercel, or Netlify with SPA fallback routing (`try_files $uri /index.html;`) and confirm `CORS_ORIGINS` in `backend/.env` matches the hosted frontend origin exactly.

---

## 5. Optional Crop Doctor ML Training

By default, AI Crop Doctor transparently reports `model_trained: false` until you supply a local PlantVillage/PlantDoc directory or remote `DISEASE_MODEL_ENDPOINT`. See [`docs/CROP_DOCTOR_MODEL.md`](file:///Users/abhijeethvs/AGRONEX/docs/CROP_DOCTOR_MODEL.md) and [`backend/ml/crop_doctor_pipeline.py`](file:///Users/abhijeethvs/AGRONEX/backend/ml/crop_doctor_pipeline.py) for leakage-free split training and artifact verification steps.
