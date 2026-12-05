# AGRONEX – Database Schema Documentation

AGRONEX uses **Supabase PostgreSQL** accessed via **SQLAlchemy 2.x** (`backend/app/models/`) and managed via reproducible SQL ([001_initial_schema.sql](file:///Users/abhijeethvs/AGRONEX/backend/supabase/migrations/001_initial_schema.sql)) and Alembic ([0001_initial_schema.py](file:///Users/abhijeethvs/AGRONEX/backend/alembic/versions/0001_initial_schema.py)).

---

## 1. Architecture, Ownership & Security Principles

- **Single Identity Source (Supabase Auth)**: `public.user_profiles.id` references `auth.users(id)` (`ON DELETE CASCADE`). No duplicate password hashes or separate auth tables exist.
- **UUID Identifiers**: All 12 tables use `uuid` primary keys (`gen_random_uuid()` for domain records; `auth.users.id` for `user_profiles`).
- **Farmer Ownership Enforcement**:
  - Every farmer-private table (`farms`, `crops`, `crop_activities`, `soil_records`, `expenses`, `income`, `ai_conversations`, `ai_messages`, `notifications`, `crop_health_records`) carries `user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE`.
  - **Database-level RLS**: Every table enables PostgreSQL Row-Level Security (`ENABLE ROW LEVEL SECURITY`) with `(SELECT auth.uid()) = user_id` policies for fast, indexed tenant isolation.
  - **Backend-level enforcement**: FastAPI derives `current_user.user_id` strictly from the verified Supabase JWT `sub` claim and scopes queries via `UserOwnedRepository`.
- **Shared Market Reference Data**: `market_price_records` stores regional Karnataka APMC mandi prices; RLS grants `SELECT` to `authenticated` users while mutations are restricted to backend `service_role`.
- **Data Types & Timestamps**: All timestamps use `timestamptz` with `now()` defaults and an automated `set_updated_at()` trigger; currency values use `numeric(12, 2)` / `numeric(10, 2)`; strings use `text` with explicit `CHECK` constraints.

---

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    AUTH_USERS ||--|| USER_PROFILES : "1:1 (id = auth.users.id)"
    USER_PROFILES ||--o{ FARMS : "owns (user_id)"
    USER_PROFILES ||--o{ CROPS : "owns (user_id)"
    FARMS ||--o{ CROPS : "hosts (farm_id)"
    USER_PROFILES ||--o{ CROP_ACTIVITIES : "owns (user_id)"
    CROPS ||--o{ CROP_ACTIVITIES : "schedules (crop_id)"
    USER_PROFILES ||--o{ SOIL_RECORDS : "owns (user_id)"
    FARMS ||--o{ SOIL_RECORDS : "samples (farm_id)"
    USER_PROFILES ||--o{ EXPENSES : "owns (user_id)"
    FARMS ||--o{ EXPENSES : "optional (farm_id)"
    CROPS ||--o{ EXPENSES : "optional (crop_id)"
    USER_PROFILES ||--o{ INCOME : "owns (user_id)"
    FARMS ||--o{ INCOME : "optional (farm_id)"
    CROPS ||--o{ INCOME : "optional (crop_id)"
    USER_PROFILES ||--o{ AI_CONVERSATIONS : "owns (user_id)"
    FARMS ||--o{ AI_CONVERSATIONS : "optional context (farm_id)"
    USER_PROFILES ||--o{ AI_MESSAGES : "owns (user_id)"
    AI_CONVERSATIONS ||--o{ AI_MESSAGES : "contains (conversation_id)"
    USER_PROFILES ||--o{ NOTIFICATIONS : "receives (user_id)"
    FARMS ||--o{ NOTIFICATIONS : "optional (farm_id)"
    USER_PROFILES ||--o{ CROP_HEALTH_RECORDS : "owns (user_id)"
    FARMS ||--o{ CROP_HEALTH_RECORDS : "optional (farm_id)"
    CROPS ||--o{ CROP_HEALTH_RECORDS : "optional (crop_id)"
    MARKET_PRICE_RECORDS {
        uuid id PK
        text district
        text mandi_name
        text commodity
        date price_date
    }
```

---

## 3. Normalized Table Specifications

### 3.1 `user_profiles`
- **PK**: `id uuid` (FK -> `auth.users(id) ON DELETE CASCADE`)
- **Columns**: `full_name text NOT NULL`, `email text`, `phone text UNIQUE`, `preferred_language text DEFAULT 'en'`, `state text DEFAULT 'Karnataka'`, `district text`, `taluk text`, `village text`, `agro_climatic_zone text`, `farming_experience_years integer`, `farmer_category text`, `onboarding_completed boolean DEFAULT false`, `created_at timestamptz`, `updated_at timestamptz`
- **Constraints**: `preferred_language IN ('en', 'kn')`, `farming_experience_years >= 0`, `farmer_category IN ('marginal', 'small', 'semi_medium', 'medium', 'large')`
- **Indexes**: `idx_user_profiles_district_taluk (district, taluk)`

### 3.2 `farms`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FK**: `user_id uuid NOT NULL -> user_profiles(id) ON DELETE CASCADE`
- **Columns**: `name text NOT NULL`, `survey_number text`, `location text`, `district text NOT NULL`, `taluk text NOT NULL`, `village text`, `agro_climatic_zone text`, `land_area numeric(10,2) NOT NULL`, `area_unit text NOT NULL DEFAULT 'acres'`, `area_acres numeric(10,4) NOT NULL`, `soil_type text`, `irrigation_type text NOT NULL DEFAULT 'rainfed'`, `latitude numeric(9,6)`, `longitude numeric(9,6)`, `is_active boolean NOT NULL DEFAULT true`, `created_at`, `updated_at`
- **Constraints**: `land_area > 0`, `area_acres > 0`, `area_unit IN ('acres', 'hectares', 'guntas')`, `irrigation_type IN ('rainfed', 'canal', 'borewell', 'drip', 'sprinkler', 'mixed')`
- **Indexes**: `idx_farms_user_id (user_id)`, `idx_farms_district_taluk (district, taluk)`

### 3.3 `crops`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE CASCADE`
- **Columns**: `crop_name text NOT NULL`, `variety text`, `season text NOT NULL`, `sowing_date date NOT NULL`, `expected_harvest_date date`, `actual_harvest_date date`, `planted_area_acres numeric(8,2) NOT NULL`, `growth_stage text NOT NULL DEFAULT 'sowing'`, `status text NOT NULL DEFAULT 'active'`, `expected_yield_quintals numeric(10,2)`, `notes text`, `created_at`, `updated_at`
- **Constraints**: `planted_area_acres > 0`, `season IN ('Kharif', 'Rabi', 'Summer', 'Perennial')`, `status IN ('planned', 'active', 'harvested', 'failed')`
- **Indexes**: `idx_crops_user_id`, `idx_crops_farm_id`, `idx_crops_user_status (user_id, status)`

### 3.4 `crop_activities`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `crop_id -> crops(id) ON DELETE CASCADE`
- **Columns**: `activity_type text NOT NULL`, `title text NOT NULL`, `description text`, `scheduled_date date NOT NULL`, `completed_at timestamptz`, `status text NOT NULL DEFAULT 'scheduled'`, `created_at`, `updated_at`
- **Constraints**: `activity_type IN ('sowing', 'irrigation', 'fertilizer', 'weeding', 'pest_control', 'harvest', 'inspection', 'other')`, `status IN ('scheduled', 'in_progress', 'completed', 'skipped')`
- **Indexes**: `idx_crop_activities_user_id`, `idx_crop_activities_crop_id`, `idx_crop_activities_crop_schedule (crop_id, scheduled_date)`

### 3.5 `soil_records`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE CASCADE`
- **Columns**: `sample_date date NOT NULL`, `ph_level numeric(4,2)`, `ec_ds_m numeric(6,2)`, `organic_carbon_pct numeric(5,2)`, `nitrogen_kg_ha numeric(8,2)`, `phosphorus_kg_ha numeric(8,2)`, `potassium_kg_ha numeric(8,2)`, `moisture_pct numeric(5,2)`, `lab_source text`, `recommendations text`, `created_at`, `updated_at`
- **Constraints**: `ph_level BETWEEN 0 AND 14`, `organic_carbon_pct BETWEEN 0 AND 100`, `moisture_pct BETWEEN 0 AND 100`, non-negative `ec_ds_m`, `nitrogen_kg_ha`, `phosphorus_kg_ha`, `potassium_kg_ha`
- **Indexes**: `idx_soil_records_user_id`, `idx_soil_records_farm_id`, `idx_soil_records_farm_date (farm_id, sample_date)`

### 3.6 `expenses`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE SET NULL`, `crop_id -> crops(id) ON DELETE SET NULL`
- **Columns**: `category text NOT NULL`, `description text NOT NULL`, `amount_inr numeric(12,2) NOT NULL`, `expense_date date NOT NULL`, `payment_mode text`, `created_at`, `updated_at`
- **Constraints**: `amount_inr > 0`, `category IN ('seeds', 'fertilizer', 'pesticide', 'labor', 'machinery', 'irrigation', 'transport', 'other')`, `payment_mode IN ('cash', 'upi', 'bank_transfer', 'credit')`
- **Indexes**: `idx_expenses_user_id`, `idx_expenses_farm_id`, `idx_expenses_crop_id`, `idx_expenses_user_date (user_id, expense_date)`

### 3.7 `income`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE SET NULL`, `crop_id -> crops(id) ON DELETE SET NULL`
- **Columns**: `source_type text NOT NULL`, `description text NOT NULL`, `quantity_quintals numeric(10,2)`, `price_per_quintal_inr numeric(10,2)`, `amount_inr numeric(12,2) NOT NULL`, `buyer_or_mandi text`, `income_date date NOT NULL`, `created_at`, `updated_at`
- **Constraints**: `amount_inr > 0`, `quantity_quintals >= 0`, `price_per_quintal_inr >= 0`, `source_type IN ('crop_sale', 'subsidy', 'fpo_dividend', 'byproduct', 'other')`
- **Indexes**: `idx_income_user_id`, `idx_income_farm_id`, `idx_income_crop_id`, `idx_income_user_date (user_id, income_date)`

### 3.8 `ai_conversations`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE SET NULL`
- **Columns**: `title text NOT NULL DEFAULT 'New Farming Inquiry'`, `language text NOT NULL DEFAULT 'en'`, `is_archived boolean NOT NULL DEFAULT false`, `created_at`, `updated_at`
- **Constraints**: `language IN ('en', 'kn')`
- **Indexes**: `idx_ai_conversations_user_id`, `idx_ai_conversations_farm_id`, `idx_ai_conversations_user_updated (user_id, updated_at)`

### 3.9 `ai_messages`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `conversation_id -> ai_conversations(id) ON DELETE CASCADE`
- **Columns**: `sender_role text NOT NULL`, `content text NOT NULL`, `citations jsonb`, `model_name text`, `created_at`, `updated_at`
- **Constraints**: `sender_role IN ('user', 'assistant', 'system')`
- **Indexes**: `idx_ai_messages_user_id`, `idx_ai_messages_conversation_id`, `idx_ai_messages_conv_created (conversation_id, created_at)`

### 3.10 `notifications`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE SET NULL`
- **Columns**: `category text NOT NULL`, `severity text NOT NULL DEFAULT 'info'`, `title text NOT NULL`, `message text NOT NULL`, `is_read boolean NOT NULL DEFAULT false`, `read_at timestamptz`, `created_at`, `updated_at`
- **Constraints**: `category IN ('weather', 'pest', 'market', 'activity', 'scheme', 'system')`, `severity IN ('info', 'warning', 'alert')`
- **Indexes**: `idx_notifications_user_id`, `idx_notifications_farm_id`, `idx_notifications_user_read_created (user_id, is_read, created_at)`

### 3.11 `market_price_records`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **Ownership**: Shared Karnataka APMC reference table (read-only for authenticated clients via RLS; populated by backend ingestion jobs)
- **Columns**: `state text NOT NULL DEFAULT 'Karnataka'`, `district text NOT NULL`, `mandi_name text NOT NULL`, `commodity text NOT NULL`, `variety text NOT NULL DEFAULT 'FAQ'`, `unit text NOT NULL DEFAULT 'Quintal'`, `min_price_inr numeric(10,2) NOT NULL`, `max_price_inr numeric(10,2) NOT NULL`, `modal_price_inr numeric(10,2) NOT NULL`, `arrival_tonnes numeric(10,2)`, `price_date date NOT NULL`, `source text NOT NULL DEFAULT 'Agmarknet'`, `created_at`, `updated_at`
- **Constraints**: `min_price_inr >= 0`, `max_price_inr >= min_price_inr`, `modal_price_inr >= 0`, `UNIQUE (state, district, mandi_name, commodity, variety, price_date)`
- **Indexes**: `idx_market_commodity_date (commodity, price_date)`, `idx_market_district_mandi_date (district, mandi_name, price_date)`

### 3.12 `crop_health_records`
- **PK**: `id uuid DEFAULT gen_random_uuid()`
- **FKs**: `user_id -> user_profiles(id) ON DELETE CASCADE`, `farm_id -> farms(id) ON DELETE SET NULL`, `crop_id -> crops(id) ON DELETE SET NULL`
- **Columns**: `crop_name text NOT NULL`, `image_storage_path text NOT NULL`, `predicted_condition text`, `confidence_score numeric(5,4)`, `severity text`, `advisory_summary text`, `model_version text`, `status text NOT NULL DEFAULT 'pending'`, `created_at`, `updated_at`
- **Constraints**: `confidence_score BETWEEN 0 AND 1`, `severity IN ('healthy', 'low', 'moderate', 'severe')`, `status IN ('pending', 'analyzed', 'failed')`
- **Indexes**: `idx_crop_health_user_id`, `idx_crop_health_farm_id`, `idx_crop_health_crop_id`, `idx_crop_health_user_created (user_id, created_at)`

---

## 4. Reproducible Migration Commands

- **Supabase SQL Editor / CLI**: Run [001_initial_schema.sql](file:///Users/abhijeethvs/AGRONEX/backend/supabase/migrations/001_initial_schema.sql).
- **Alembic**: With `DATABASE_URL` configured in `backend/.env`, run:
  ```bash
  cd backend
  .venv/bin/alembic upgrade head
  ```
