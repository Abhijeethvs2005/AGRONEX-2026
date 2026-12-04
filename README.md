# AGRONEX

**AGRONEX** is an AI-powered Smart Farming Intelligence Platform designed for small and marginal farmers in **Karnataka, India**.

It features strict separation between a **React + Vite (JavaScript)** frontend (`frontend/`) and a **Python + FastAPI** backend (`backend/`), integrated with **Supabase PostgreSQL + Supabase Auth**, **Retrieval-Augmented Generation (RAG)** over ICAR/UAS agricultural publications, **Open-Meteo** weather intelligence, **Agmarknet (`data.gov.in`)** mandi intelligence, **Soil Health Card** analytics, an optional **AI Crop Doctor** image pipeline, **Farm Finance**, and **Notifications**.

---

## Repository Structure

```text
AGRONEX/
├── frontend/                     # React + Vite SPA (independently deployable on Vercel / Render)
│   ├── src/
│   │   ├── components/           # Layout, route guards, reusable badges
│   │   ├── config/               # Sidebar navigation & Karnataka options
│   │   ├── context/              # AppContext & AuthContext (Supabase JWT session)
│   │   ├── hooks/                # useApiHealth, useDashboardData
│   │   ├── layouts/              # PublicLayout & AppLayout
│   │   ├── pages/                # 16 implemented pages + 3 marked future placeholders
│   │   ├── services/             # Centralized Axios apiClient & endpoint services
│   │   └── utils/                # INR & formatting utilities
│   ├── vercel.json               # Vercel SPA rewrite & security headers
│   ├── vite.config.js            # Vite + Recharts/Lucide/React chunk splitting
│   ├── package.json
│   └── .env.example
├── backend/                      # FastAPI service (independently deployable via Docker / Render)
│   ├── app/
│   │   ├── api/v1/               # Versioned FastAPI routers (/api/v1/*)
│   │   ├── core/                 # Config, JWT/JWKS auth, rate limiter, exceptions, logging
│   │   ├── data_engineering/     # Commodity/crop normalizers, unit converters, dedup pipeline
│   │   ├── database/             # SQLAlchemy engine/session & Supabase client
│   │   ├── models/               # 12 normalized tables + KnowledgeChunk
│   │   ├── rag/                  # Markdown ingestion, embeddings, pgvector/lexical retriever, LLM
│   │   ├── repositories/         # Farmer-owned repository guards
│   │   ├── schemas/              # Pydantic v2 validation schemas
│   │   ├── services/             # Domain business logic
│   │   └── main.py               # App factory, CORS, correlation logging
│   ├── knowledge_base/           # Curated ICAR/CPCRI/UAS/SHC/LRI Markdown advisories
│   ├── ml/                       # Leakage-free Crop Doctor training & inference pipeline
│   ├── supabase/migrations/      # Ordered SQL migrations (001 through 004) with RLS
│   ├── tests/                    # Pytest integration, ownership, security, & data tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── docs/                         # Architecture, API contract, DB schema, RAG & Data Sources
├── .github/workflows/ci.yml      # GitHub Actions CI (backend pytest + frontend vite build)
├── render.yaml                   # Render Blueprint (agronex-api + agronex-web)
├── DEPLOYMENT_GUIDE.md
├── DEPLOYMENT_CHECKLIST.md
├── SECURITY_REPORT.md
├── TEST_REPORT.md
└── .gitignore
```

---

## Installation & Local Setup

### Prerequisites
- Python `>= 3.9` (`backend/.venv` verified with Python `3.9.6`)
- Node.js `>= 18` & `npm`
- Supabase project (PostgreSQL + Auth)

### 1. Database & Supabase Configuration
1. Create a Supabase project and enable **Email/Password** under **Authentication → Providers**.
2. Open the **Supabase SQL Editor** and execute the 4 migrations in order:
   - `backend/supabase/migrations/001_initial_schema.sql` (12 core tables, foreign keys, `CHECK` constraints, indexes, RLS policies)
   - `backend/supabase/migrations/002_onboarding_fields.sql`
   - `backend/supabase/migrations/003_rag_knowledge_base.sql` (`pgvector` extension + `knowledge_chunks` HNSW index)
   - `backend/supabase/migrations/004_soil_and_crop_doctor.sql`

### 2. Backend Setup (`backend/`)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Populate `backend/.env` with your credentials (never commit `.env`):
- `DATABASE_URL` — Supabase PostgreSQL connection string (`postgresql+psycopg://...?sslmode=require`)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` (backend-only; JWKS is automatically derived from `SUPABASE_URL/auth/v1/.well-known/jwks.json`)
- `CORS_ORIGINS` — e.g. `["http://localhost:5173","http://127.0.0.1:5173"]`
- `LLM_API_KEY` — Gemini API key for RAG assistant & embeddings (`text-embedding-004` / `gemini-2.5-flash`)
- `MANDI_API_KEY` — `data.gov.in` API key for live Agmarknet prices (optional; Open-Meteo requires no key)
- `DISEASE_MODEL_ENDPOINT` — optional HTTPS inference endpoint for AI Crop Doctor

Ingest the verified agricultural knowledge base (`backend/knowledge_base/*.md`):
```bash
cd backend
.venv/bin/python -c "
from app.core.config import get_settings
from app.database.session import get_engine
from app.rag.ingestion import ingest_knowledge_base
from sqlalchemy.orm import Session
settings = get_settings()
with Session(get_engine(settings)) as db:
    print(ingest_knowledge_base(db, settings, with_embeddings=bool(settings.LLM_API_KEY)))
"
```

Start the FastAPI backend:
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

### 3. Frontend Setup (`frontend/`)
```bash
cd frontend
npm install
cp .env.example .env
```
Configure `frontend/.env` (only the public API URL is needed; no backend secrets belong in `frontend/`):
```dotenv
VITE_API_BASE_URL=http://localhost:8000/api/v1
```
Run local dev server or build production static files:
```bash
npm run dev       # http://localhost:5173
npm run build     # Outputs production bundle to frontend/dist/
```

---

## Core API Endpoints (`/api/v1`)

Full request/response schemas and error envelopes are documented in [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).

| Domain | Endpoints | Auth |
|---|---|---|
| **Health & Info** | `GET /health`, `GET /api/v1`, `GET /api/v1/health` | Public |
| **Auth** | `POST /api/v1/auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | Public / Bearer JWT |
| **Profile & Onboarding** | `GET/PUT /api/v1/profile`, `POST /api/v1/profile/onboarding` | Bearer JWT |
| **Farms & Crops** | `GET/POST /api/v1/farms`, `GET/PUT/DELETE /farms/{id}`, `GET /crops/catalog`, `/crops*`, `/crops/activities*` | Bearer JWT (`403` isolated) |
| **AI Assistant & RAG** | `POST /api/v1/assistant/chat`, `GET/DELETE /assistant/conversations*`, `GET /assistant/knowledge` | Bearer JWT (Public KB search) |
| **Weather** | `GET /api/v1/weather/current`, `GET /api/v1/weather/forecast` | Bearer JWT |
| **Market Intelligence** | `GET /api/v1/market/prices`, `GET /market/history`, `POST /market/compare` | Bearer JWT |
| **Soil & Crop Doctor** | `GET /api/v1/soil/reference`, `/soil*`, `GET /crop-doctor/model-info`, `POST /crop-doctor/analyze`, `/crop-doctor/records*` | Public ref / Bearer JWT |
| **Finance & Notifications** | `/api/v1/finance/expenses*`, `/finance/income*`, `GET /finance/analytics`, `GET /notifications`, `PATCH /{id}/read`, `POST /mark-all-read` | Bearer JWT (`403` isolated) |

---

## Testing Commands

```bash
# Run full backend unit, integration, security & ownership test suite
cd backend && .venv/bin/pytest -v

# Verify frontend production build
cd frontend && npm run build
```

---

## Documentation Index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md)
- [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md)
- [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md)
- [`docs/RAG_ARCHITECTURE.md`](docs/RAG_ARCHITECTURE.md)
- [`docs/CROP_DOCTOR_MODEL.md`](docs/CROP_DOCTOR_MODEL.md)
- [`TEST_REPORT.md`](TEST_REPORT.md)
- [`SECURITY_REPORT.md`](SECURITY_REPORT.md)
- [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md)
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md)
