# AGRONEX – System Architecture

## 1. Overview

**AGRONEX** is an AI-powered Smart Farming Intelligence Platform designed for small and marginal farmers, initially focused on **Karnataka, India**. The platform pairs an approachable, mobile-responsive web application with a modular FastAPI backend, Supabase PostgreSQL + Auth, and a Retrieval-Augmented Generation (RAG) agricultural advisory engine.

Both `frontend/` and `backend/` live in a single repository while remaining **independently runnable** and deployable.

```mermaid
flowchart LR
    U["Farmer / Agronomist Browser"] --> FE["Frontend (React + Vite + JS)"]
    FE -->|"REST / JSON (Axios + Bearer JWT)"| BE["Backend API (FastAPI + Python)"]
    FE -->|"Auth Session"| SBA["Supabase Auth"]
    BE -->|"JWT Verification"| SBA
    BE -->|"SQLAlchemy / psycopg"| DB["Supabase PostgreSQL + pgvector"]
    BE -->|"RAG & Advisory Prompts"| AI["LLM + Embedding Provider"]
    BE -->|"Optional Image Inference"| CV["Plant Disease Classifier"]
    BE -->|"Forecasts / APMC Prices / Geo"| EXT["External Agri Data APIs"]
```

---

## 2. Layer Responsibilities

### 2.1 Frontend (`frontend/`)

- **Stack**: React.js, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide React, Recharts, Framer Motion.
- **Responsibilities**:
  - Render farmer-facing workflows: onboarding, farm/plot overview, weather & mandi price trends (`Recharts`), AI farming assistant chat, and optional crop disease image upload.
  - Handle client-side routing (`React Router`) and global UI/auth state (`context/`).
  - Communicate exclusively with the FastAPI backend via typed/structured Axios service modules (`services/`) and custom hooks (`hooks/`), attaching Supabase Auth JWT tokens when authenticated.
  - Provide smooth, accessible, low-bandwidth-friendly interactions (`Tailwind CSS`, `Lucide React`, `Framer Motion`), prepared for future Kannada (`kn`) and English (`en`) localization.
- **Non-Responsibilities**:
  - Must **never** hold LLM API keys, database credentials, or Supabase `service_role` keys.
  - Must **not** contain direct business logic, RAG prompt construction, or unguarded direct database mutations.

### 2.2 Backend (`backend/`)

- **Stack**: Python, FastAPI, Pydantic, SQLAlchemy, Supabase Auth JWT verification, REST APIs (`/api/v1`).
- **Layered Structure (`backend/app/`)**:
  - `api/v1/`: HTTP route handlers, request/response validation via Pydantic schemas, dependency injection.
  - `core/`: Application settings (`pydantic-settings`), security/JWT verification, logging, and CORS configuration.
  - `schemas/`: Pydantic request and response contracts.
  - `services/`: Business orchestration, AI/RAG assistant pipeline, external data aggregation, and optional disease classification orchestration.
  - `repositories/`: Data access abstractions encapsulating SQLAlchemy queries.
  - `models/`: SQLAlchemy ORM models mapped to PostgreSQL tables.
  - `database/`: Engine, connection pooling, session lifecycle (`get_db`), and declarative base.
- **Responsibilities**:
  - Expose versioned REST endpoints (`/api/v1/*`) documented via OpenAPI (`/docs`).
  - Verify Supabase Auth JWTs on protected endpoints and enforce user/farm ownership rules.
  - Orchestrate RAG retrieval against the Karnataka agricultural knowledge base before invoking the LLM.
  - Normalize, validate, and cache external weather, soil, and mandi market payloads.

### 2.3 Database (`Supabase PostgreSQL` + `Supabase Auth`)

- **Primary Data Store (`Supabase PostgreSQL`)**:
  - Relational domain tables: user profiles, farms/plots (Karnataka district, taluk, agro-climatic zone, soil type, irrigation source), crop seasons, advisory chat sessions/messages, weather/mandi snapshots, and disease scan records.
  - Vector storage (`pgvector` extension): chunked embeddings of verified agricultural advisories (ICAR, Karnataka University of Agricultural Sciences, Raitha Samparka Kendra bulletins, pest & nutrient guides) for RAG retrieval.
- **Identity & Access (`Supabase Auth`)**:
  - Manages farmer authentication (email/phone/OTP/OAuth as configured).
  - Row-Level Security (RLS) policies protect user-owned tables, complemented by backend authorization checks.

### 2.4 AI & External Integrations

- **LLM-Powered Farming Assistant & RAG**:
  - Retrieves top-$k$ verified regional agronomy passages from `pgvector` filtered by crop, season (Kharif/Rabi/Summer), and Karnataka agro-climatic zone, then generates grounded, actionable responses via the configured LLM provider.
- **Agricultural Knowledge Base**:
  - Curated corpus of crop calendars, soil health recommendations, integrated pest management (IPM), and Karnataka government scheme summaries stored with source attribution metadata.
- **Optional Plant Disease Classification Model**:
  - Accepts crop leaf images uploaded by farmers, runs inference (local model endpoint or hosted vision/classification service), and enriches detected disease labels with RAG-backed treatment guidance.
- **External Data Sources** (tracked in `docs/DATA_SOURCES.md`):
  - **Weather & Agromet**: District/taluk-level forecasts, rainfall, humidity, and temperature alerts.
  - **Market / Mandi Prices**: APMC / Agmarknet commodity prices across Karnataka mandis.
  - **Soil & Geospatial**: Soil Health Card parameters and regional agro-climatic zone boundaries.

---

## 3. Security & Configuration Rules

1. **No Secrets in Code**: All API keys, DB connection strings, and Supabase keys reside strictly in `.env` (git-ignored) with sanitized templates in `.env.example`.
2. **Independent Execution**: `frontend/` runs on Vite (`5173`) and `backend/` runs on Uvicorn (`8000`) with configurable `CORS_ORIGINS` and `VITE_API_BASE_URL`.
3. **Contract-First Development**: API payloads, database tables, and external feeds are documented in `docs/API_CONTRACT.md`, `docs/DATABASE_SCHEMA.md`, and `docs/DATA_SOURCES.md` before feature implementation.
