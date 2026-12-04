# AGRONEX – Development Checklist

## Phase 0: Environment & Initial Architecture
- [x] Inspect workspace and verify local runtime prerequisites (`python3`, `git`, `node`/`npm`, DB tools)
- [x] Establish repository layout (`frontend/`, `backend/`, `docs/`, `README.md`, `.gitignore`)
- [x] Create safe `.env.example` files for frontend and backend without credentials
- [x] Document initial system architecture (`docs/ARCHITECTURE.md`)
- [x] Create full-project development checklist (`docs/DEVELOPMENT_CHECKLIST.md`)
- [x] Align frontend starter to JavaScript + Vite + Tailwind + React Router + Axios + Lucide + Recharts + Framer Motion
- [ ] Resolve missing local Node.js / npm runtime (install Node LTS before Phase 1 frontend work)

## Phase 1: Core Infrastructure, Auth & Database Foundation
- [ ] Provision Supabase project (PostgreSQL, Auth, Storage, `pgvector` extension)
- [ ] Configure `backend/` SQLAlchemy + Alembic migrations for core schema
- [ ] Implement Supabase JWT verification dependency in `backend/app/core/`
- [ ] Set up `frontend/` Axios client with request/response auth interceptors
- [ ] Implement login / signup / session persistence flow with Supabase Auth
- [ ] Verify `/api/v1/health` end-to-end connectivity between frontend and backend

## Phase 2: Farmer Profile, Farm Plots & Karnataka Geo-Context
- [ ] Design and migrate `farmers`, `farms`, `crops`, and `karnataka_zones` tables
- [ ] Build CRUD endpoints for farmer profiles and farm plots (district, taluk, acreage, soil, irrigation)
- [ ] Build Farmer Dashboard UI with responsive Tailwind layout and Framer Motion transitions
- [ ] Add Karnataka district/taluk selector and crop season tracker

## Phase 3: External Agri Data Ingestion (Weather, Soil & Mandi Prices)
- [ ] Integrate weather forecast provider (temperature, rainfall, humidity, alerts by taluk/coordinates)
- [ ] Integrate Karnataka APMC / Agmarknet mandi price ingestion & caching
- [ ] Build Recharts visualizations for 7-day weather outlook and mandi price trends
- [ ] Document rate limits, refresh schedules, and schemas in `docs/DATA_SOURCES.md`

## Phase 4: Agricultural Knowledge Base & RAG Farming Assistant
- [ ] Curate initial Karnataka crop advisory corpus (paddy, ragi, maize, tur, cotton, sugarcane, coconut, coffee/areca)
- [ ] Build document chunking and embedding ingestion script into `pgvector`
- [ ] Implement RAG retrieval + LLM response service with source citations and safety guardrails
- [ ] Create `/api/v1/assistant/chat` endpoint and conversation history persistence
- [ ] Build AI Farming Assistant chat UI with suggested Karnataka crop prompts and source citations

## Phase 5: Optional Plant Disease Classification
- [ ] Configure image upload flow (Supabase Storage bucket + signed URLs or multipart endpoint)
- [ ] Integrate plant disease classification model service (inference + confidence threshold)
- [ ] Link predicted disease class to RAG treatment and preventive advisory lookup
- [ ] Build Crop Health Scanner page with image preview, confidence display, and action steps

## Phase 6: Testing, Localization & Production Hardening
- [ ] Expand `backend/tests/` unit and integration test coverage (API, auth, RAG mock, repositories)
- [ ] Add frontend component and API integration tests
- [ ] Add Kannada (`kn`) and English (`en`) UI localization support
- [ ] Audit Supabase RLS policies, CORS settings, rate limiting, and error handling
- [ ] Prepare deployment configurations and CI checks
