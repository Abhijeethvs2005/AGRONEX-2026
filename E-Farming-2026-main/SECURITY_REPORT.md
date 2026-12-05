# AGRONEX – Security Audit & Hardening Report

**Audit Date:** 2026-12-04  
**Scope:** Backend (`backend/app/`), Frontend (`frontend/src/`), Database Migrations (`backend/supabase/migrations/`), and Secrets/Logging Controls.

---

## 1. Security Control Matrix

| Control | Implementation Details | Verification Status |
|---|---|---|
| **Authentication Validation** | [`security.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/core/security.py) enforces `HTTPBearer` tokens via Supabase JWKS (`RS256`/`ES256`/`EdDSA`, cached with TTL & rotation fallback) or `HS256` with strict `sub`, `exp`, `aud`, and `iss` validation. Missing/expired/malformed tokens return `401`. | **Verified** (`test_auth_and_security.py`, `test_fullstack_integration.py`) |
| **Authorization & Farmer Data Isolation** | Server always derives ownership from `current_user.user_id` (never trusts client-supplied `user_id`). All farmer-owned resources (`farms`, `crops`, `crop_activities`, `soil_records`, `expenses`, `income`, `ai_conversations`, `ai_messages`, `notifications`, `crop_health_records`) are guarded via `UserOwnedRepository` / `require_owner` (`403` on cross-farmer access) plus PostgreSQL RLS policies (`auth.uid() = user_id`). | **Verified** across all modules (`403` isolation tests + RLS SQL check) |
| **SQL Injection Prevention** | All queries use SQLAlchemy ORM constructs (`select(...)`) or parameterized bind placeholders (`CAST(:qvec AS vector)`, `:vec`, `:k` in [`ingestion.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/rag/ingestion.py) and [`retriever.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/rag/retriever.py)). Zero string formatting/interpolation in SQL statements. | **Verified** (`test_qa_security.py` SQLi payloads return safe `200` with intact tables) |
| **Input Validation** | Strict Pydantic v2 schemas enforce bounded types, date checks, numeric bounds (`amount_inr > 0`, `ph_level` `0..14`, coordinates), string trimming, and finite literals (`422` on violations). | **Verified** (`test_qa_security.py`, module tests) |
| **File Upload Restrictions** | [`crop_doctor.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/api/v1/crop_doctor.py) bounds multipart reads (`5 MB + 1 byte`) before memory buffering, and [`crop_doctor_service.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/services/crop_doctor_service.py) verifies MIME allowlist (`image/jpeg`, `image/png`, `image/webp`), file size `<= 5 MB`, and Pillow `Image.open().verify()` magic-byte decoding before converting to `224x224 RGB`. | **Verified** (spoofed executable `.jpg` & `>5 MB` uploads rejected with `422`) |
| **CORS Restrictions** | [`main.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/main.py) configures explicit `CORS_ORIGINS` (`["http://localhost:5173", "http://127.0.0.1:5173"]` by default) without wildcard `*`. Untrusted origins do not receive `Access-Control-Allow-Origin`. | **Verified** (`test_qa_security.py`, live `curl` preflight) |
| **Secret Management** | `.env` files ignored in [`.gitignore`](file:///Users/abhijeethvs/AGRONEX/.gitignore). `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL`, `LLM_API_KEY`, and `MANDI_API_KEY` exist solely on the backend and are absent from `frontend/`. [`health_service.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/services/health_service.py) strips credentials/exceptions when reporting DB status. | **Verified** (`test_health.py`, `test_qa_security.py`) |
| **API Error Handling** | [`exceptions.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/core/exceptions.py) standardizes every error under `{"error": {"code", "message", "details", "request_id"}}` and suppresses raw SQL/traceback internals on `500` and `503`. | **Verified** (`test_health.py`, `test_qa_security.py`) |
| **Rate Limiting (Costly & Sensitive Endpoints)** | Added [`rate_limit.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/core/rate_limit.py) enforcing per-client sliding-window quotas returning `429 Too Many Requests` + `Retry-After`: `auth/register` (`10/min`), `auth/login` (`15/min`), `assistant/chat` (`30/min`), `crop-doctor/analyze` (`20/min`). | **Verified** (`test_qa_security.py`) |
| **Safe Logging** | Audited all `logger.*` statements across `backend/app/`: logs contain only HTTP method, path, status, duration, correlation `request_id`, and exception class names (`exc.__class__.__name__`). Tokens, passwords, emails, and API keys are never logged. `httpx`/`httpcore` loggers clamped to `WARNING`. | **Verified** (`test_qa_security.py` `caplog` assertion) |

---

## 2. Known Operational Caveats & Production Recommendations

1. **In-Memory Rate Limiter & TTL Caches**: [`rate_limit.py`](file:///Users/abhijeethvs/AGRONEX/backend/app/core/rate_limit.py), `weather_cache`, and `market_cache` store state per Uvicorn worker process. When deploying multiple horizontal backend replicas behind a load balancer, replace the in-memory store with Redis or API-gateway rate limiting (`X-Forwarded-For` aware) so limits apply globally.
2. **External Plant Disease Model Endpoint**: If enabling `DISEASE_MODEL_ENDPOINT` in production, configure a trusted internal/VPC HTTPS endpoint with authentication so user-uploaded leaf data stays protected.
3. **Production CORS Origins**: Update `CORS_ORIGINS` in `backend/.env` before deployment to match your exact production HTTPS domain(s) only.
