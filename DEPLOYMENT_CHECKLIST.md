# AGRONEX – Final Production Deployment Checklist

Use this checklist when pushing AGRONEX to GitHub and deploying **React + Vite** (`frontend/` on Vercel or Render Static) + **FastAPI** (`backend/` on Render / Docker) + **Supabase**.

---

## 1. GitHub & Secret Hygiene
- [x] `frontend/` and `backend/` are cleanly separated with independent dependencies and entrypoints.
- [x] `.gitignore` excludes `.env`, `.env.*` (while keeping `!.env.example`), `.venv/`, `node_modules/`, `frontend/dist/`, `*.sqlite3`, `*.joblib`.
- [x] Zero `.env` files or hardcoded credentials (`AIza`, `sk-`, `service_role`, DB passwords) exist in tracked files.
- [ ] Initialize Git repository (`git init`), inspect `git status` and `git diff`, commit, and push to GitHub (`main` runs `.github/workflows/ci.yml`).

## 2. Supabase Production Setup
- [ ] Provision production Supabase project (note Project URL, Anon Key, Service Role Key, JWT Secret, and Session Pooler `DATABASE_URL` with `?sslmode=require`).
- [ ] Run SQL migrations `001` through `004` inside Supabase SQL Editor (`backend/supabase/migrations/`).
- [ ] Configure Supabase Auth **Site URL** and **Redirect URLs** to match your production HTTPS frontend domain.
- [ ] Ingest `backend/knowledge_base/*.md` into `public.knowledge_chunks` using production `DATABASE_URL` and `LLM_API_KEY`.

## 3. Backend Deployment (Render / Docker)
- [ ] Deploy `backend/` using [`backend/Dockerfile`](backend/Dockerfile) or [`render.yaml`](render.yaml) (`--workers 1` if using single-instance in-memory rate limits/TTL caches, or back with Redis for multi-worker scaling).
- [ ] Set production environment variables on host (never in Git):
  - `APP_ENV=production`
  - `CORS_ORIGINS=["https://<your-frontend-domain>"]` *(exact HTTPS origin, no wildcard `*`)*
  - `DATABASE_URL`
  - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `SUPABASE_JWT_AUDIENCE=authenticated`
  - `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-2.5-flash`, `LLM_API_KEY`, `EMBEDDING_MODEL=text-embedding-004`
  - `MANDI_API_KEY` *(optional for live Agmarknet)*, `DISEASE_MODEL_ENDPOINT` *(optional)*
- [ ] Verify HTTPS health check `GET https://<your-api-domain>/api/v1/health` returns `"status": "ok"` and `"database.connected": true`.

## 4. Frontend Deployment (Vercel / Render Static)
- [ ] Deploy `frontend/` root using [`frontend/vercel.json`](frontend/vercel.json) or [`render.yaml`](render.yaml).
- [ ] Set **only** `VITE_API_BASE_URL=https://<your-api-domain>/api/v1` (zero backend keys in frontend env).
- [ ] Verify HTTPS static asset delivery and SPA fallback routing (`/dashboard`, `/farms`, `/crop-doctor`, `/finance`).

## 5. Post-Deployment Live Verification (Not Yet Executed — Run After Hosting Live URLs)
- [ ] **Health Check**: `curl -i https://<your-api-domain>/api/v1/health` confirms `200 OK`, HTTPS TLS, DB connected, and `auth_configured: true`.
- [ ] **CORS Verification**: Browser requests from `https://<your-frontend-domain>` succeed with `Access-Control-Allow-Origin` matching only your domain.
- [ ] **Registration & Login**: Create a test farmer via `/register`, sign in via `/login`, complete `/onboarding`.
- [ ] **Database Persistence**: Reload browser & verify `/farms`, `/crop-planner`, `/soil`, `/finance/expenses`, `/finance/income` persist in Supabase PostgreSQL.
- [ ] **Protected API & Isolation**: Confirm unauthenticated calls return `401` and a second farmer account gets `403` when accessing another farmer's parcel/expense IDs.
- [ ] **Major Modules Check**: Verify `/weather`, `/market`, `/assistant`, `/crop-doctor`, and `/notifications` end-to-end against production URLs.
