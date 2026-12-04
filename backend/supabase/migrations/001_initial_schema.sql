-- AGRONEX – Initial Normalized Supabase PostgreSQL Schema
-- Reproducible migration for all 12 core tables, constraints, indexes, triggers, and RLS policies.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ---------------------------------------------------------------------------
-- Shared trigger function for updated_at timestamps
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

-- ---------------------------------------------------------------------------
-- 1. user_profiles (1:1 with Supabase Auth auth.users)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.user_profiles (
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name text NOT NULL,
  phone text UNIQUE,
  preferred_language text NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'kn')),
  state text NOT NULL DEFAULT 'Karnataka',
  district text,
  taluk text,
  village text,
  agro_climatic_zone text,
  onboarding_completed boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_user_profiles_district_taluk
  ON public.user_profiles (district, taluk);

-- ---------------------------------------------------------------------------
-- 2. farms
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.farms (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  name text NOT NULL,
  survey_number text,
  district text NOT NULL,
  taluk text NOT NULL,
  village text,
  agro_climatic_zone text,
  area_acres numeric(8, 2) NOT NULL CHECK (area_acres > 0),
  soil_type text,
  irrigation_type text NOT NULL DEFAULT 'rainfed'
    CHECK (irrigation_type IN ('rainfed', 'canal', 'borewell', 'drip', 'sprinkler', 'mixed')),
  latitude numeric(9, 6),
  longitude numeric(9, 6),
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_farms_user_id ON public.farms (user_id);
CREATE INDEX IF NOT EXISTS idx_farms_district_taluk ON public.farms (district, taluk);

-- ---------------------------------------------------------------------------
-- 3. crops
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.crops (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid NOT NULL REFERENCES public.farms(id) ON DELETE CASCADE,
  crop_name text NOT NULL,
  variety text,
  season text NOT NULL CHECK (season IN ('Kharif', 'Rabi', 'Summer', 'Perennial')),
  sowing_date date NOT NULL,
  expected_harvest_date date,
  actual_harvest_date date,
  planted_area_acres numeric(8, 2) NOT NULL CHECK (planted_area_acres > 0),
  growth_stage text NOT NULL DEFAULT 'sowing',
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('planned', 'active', 'harvested', 'failed')),
  expected_yield_quintals numeric(10, 2),
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_crops_user_id ON public.crops (user_id);
CREATE INDEX IF NOT EXISTS idx_crops_farm_id ON public.crops (farm_id);
CREATE INDEX IF NOT EXISTS idx_crops_user_status ON public.crops (user_id, status);

-- ---------------------------------------------------------------------------
-- 4. crop_activities
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.crop_activities (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  crop_id uuid NOT NULL REFERENCES public.crops(id) ON DELETE CASCADE,
  activity_type text NOT NULL CHECK (
    activity_type IN ('sowing', 'irrigation', 'fertilizer', 'weeding', 'pest_control', 'harvest', 'inspection', 'other')
  ),
  title text NOT NULL,
  description text,
  scheduled_date date NOT NULL,
  completed_at timestamptz,
  status text NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'in_progress', 'completed', 'skipped')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_crop_activities_user_id ON public.crop_activities (user_id);
CREATE INDEX IF NOT EXISTS idx_crop_activities_crop_id ON public.crop_activities (crop_id);
CREATE INDEX IF NOT EXISTS idx_crop_activities_crop_schedule ON public.crop_activities (crop_id, scheduled_date);

-- ---------------------------------------------------------------------------
-- 5. soil_records
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.soil_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid NOT NULL REFERENCES public.farms(id) ON DELETE CASCADE,
  sample_date date NOT NULL,
  ph_level numeric(4, 2) CHECK (ph_level IS NULL OR (ph_level >= 0 AND ph_level <= 14)),
  ec_ds_m numeric(6, 2) CHECK (ec_ds_m IS NULL OR ec_ds_m >= 0),
  organic_carbon_pct numeric(5, 2) CHECK (organic_carbon_pct IS NULL OR (organic_carbon_pct >= 0 AND organic_carbon_pct <= 100)),
  nitrogen_kg_ha numeric(8, 2) CHECK (nitrogen_kg_ha IS NULL OR nitrogen_kg_ha >= 0),
  phosphorus_kg_ha numeric(8, 2) CHECK (phosphorus_kg_ha IS NULL OR phosphorus_kg_ha >= 0),
  potassium_kg_ha numeric(8, 2) CHECK (potassium_kg_ha IS NULL OR potassium_kg_ha >= 0),
  moisture_pct numeric(5, 2) CHECK (moisture_pct IS NULL OR (moisture_pct >= 0 AND moisture_pct <= 100)),
  lab_source text,
  recommendations text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_soil_records_user_id ON public.soil_records (user_id);
CREATE INDEX IF NOT EXISTS idx_soil_records_farm_id ON public.soil_records (farm_id);
CREATE INDEX IF NOT EXISTS idx_soil_records_farm_date ON public.soil_records (farm_id, sample_date);

-- ---------------------------------------------------------------------------
-- 6. expenses
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.expenses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  crop_id uuid REFERENCES public.crops(id) ON DELETE SET NULL,
  category text NOT NULL CHECK (
    category IN ('seeds', 'fertilizer', 'pesticide', 'labor', 'machinery', 'irrigation', 'transport', 'other')
  ),
  description text NOT NULL,
  amount_inr numeric(12, 2) NOT NULL CHECK (amount_inr > 0),
  expense_date date NOT NULL,
  payment_mode text CHECK (payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'credit')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_id ON public.expenses (user_id);
CREATE INDEX IF NOT EXISTS idx_expenses_farm_id ON public.expenses (farm_id);
CREATE INDEX IF NOT EXISTS idx_expenses_crop_id ON public.expenses (crop_id);
CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON public.expenses (user_id, expense_date);

-- ---------------------------------------------------------------------------
-- 7. income
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.income (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  crop_id uuid REFERENCES public.crops(id) ON DELETE SET NULL,
  source_type text NOT NULL CHECK (source_type IN ('crop_sale', 'subsidy', 'fpo_dividend', 'byproduct', 'other')),
  description text NOT NULL,
  quantity_quintals numeric(10, 2) CHECK (quantity_quintals IS NULL OR quantity_quintals >= 0),
  price_per_quintal_inr numeric(10, 2) CHECK (price_per_quintal_inr IS NULL OR price_per_quintal_inr >= 0),
  amount_inr numeric(12, 2) NOT NULL CHECK (amount_inr > 0),
  buyer_or_mandi text,
  income_date date NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_income_user_id ON public.income (user_id);
CREATE INDEX IF NOT EXISTS idx_income_farm_id ON public.income (farm_id);
CREATE INDEX IF NOT EXISTS idx_income_crop_id ON public.income (crop_id);
CREATE INDEX IF NOT EXISTS idx_income_user_date ON public.income (user_id, income_date);

-- ---------------------------------------------------------------------------
-- 8. ai_conversations
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.ai_conversations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  title text NOT NULL DEFAULT 'New Farming Inquiry',
  language text NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'kn')),
  is_archived boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ai_conversations_user_id ON public.ai_conversations (user_id);
CREATE INDEX IF NOT EXISTS idx_ai_conversations_farm_id ON public.ai_conversations (farm_id);
CREATE INDEX IF NOT EXISTS idx_ai_conversations_user_updated ON public.ai_conversations (user_id, updated_at);

-- ---------------------------------------------------------------------------
-- 9. ai_messages
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.ai_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  conversation_id uuid NOT NULL REFERENCES public.ai_conversations(id) ON DELETE CASCADE,
  sender_role text NOT NULL CHECK (sender_role IN ('user', 'assistant', 'system')),
  content text NOT NULL,
  citations jsonb,
  model_name text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ai_messages_user_id ON public.ai_messages (user_id);
CREATE INDEX IF NOT EXISTS idx_ai_messages_conversation_id ON public.ai_messages (conversation_id);
CREATE INDEX IF NOT EXISTS idx_ai_messages_conv_created ON public.ai_messages (conversation_id, created_at);

-- ---------------------------------------------------------------------------
-- 10. notifications
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  category text NOT NULL CHECK (category IN ('weather', 'pest', 'market', 'activity', 'scheme', 'system')),
  severity text NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'warning', 'alert')),
  title text NOT NULL,
  message text NOT NULL,
  is_read boolean NOT NULL DEFAULT false,
  read_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON public.notifications (user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_farm_id ON public.notifications (farm_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user_read_created ON public.notifications (user_id, is_read, created_at);

-- ---------------------------------------------------------------------------
-- 11. market_price_records (shared Karnataka APMC reference data)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.market_price_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  state text NOT NULL DEFAULT 'Karnataka',
  district text NOT NULL,
  mandi_name text NOT NULL,
  commodity text NOT NULL,
  variety text NOT NULL DEFAULT 'FAQ',
  unit text NOT NULL DEFAULT 'Quintal',
  min_price_inr numeric(10, 2) NOT NULL CHECK (min_price_inr >= 0),
  max_price_inr numeric(10, 2) NOT NULL CHECK (max_price_inr >= min_price_inr),
  modal_price_inr numeric(10, 2) NOT NULL CHECK (modal_price_inr >= 0),
  arrival_tonnes numeric(10, 2),
  price_date date NOT NULL,
  source text NOT NULL DEFAULT 'Agmarknet',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_market_price_record UNIQUE (state, district, mandi_name, commodity, variety, price_date)
);

CREATE INDEX IF NOT EXISTS idx_market_commodity_date ON public.market_price_records (commodity, price_date);
CREATE INDEX IF NOT EXISTS idx_market_district_mandi_date ON public.market_price_records (district, mandi_name, price_date);

-- ---------------------------------------------------------------------------
-- 12. crop_health_records
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.crop_health_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  crop_id uuid REFERENCES public.crops(id) ON DELETE SET NULL,
  crop_name text NOT NULL,
  image_storage_path text NOT NULL,
  predicted_condition text,
  confidence_score numeric(5, 4) CHECK (confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)),
  severity text CHECK (severity IS NULL OR severity IN ('healthy', 'low', 'moderate', 'severe')),
  advisory_summary text,
  model_version text,
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'analyzed', 'failed')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_crop_health_user_id ON public.crop_health_records (user_id);
CREATE INDEX IF NOT EXISTS idx_crop_health_farm_id ON public.crop_health_records (farm_id);
CREATE INDEX IF NOT EXISTS idx_crop_health_crop_id ON public.crop_health_records (crop_id);
CREATE INDEX IF NOT EXISTS idx_crop_health_user_created ON public.crop_health_records (user_id, created_at);

-- ---------------------------------------------------------------------------
-- Attach updated_at triggers across all tables
-- ---------------------------------------------------------------------------
DO $$
DECLARE
  tbl text;
BEGIN
  FOREACH tbl IN ARRAY ARRAY[
    'user_profiles',
    'farms',
    'crops',
    'crop_activities',
    'soil_records',
    'expenses',
    'income',
    'ai_conversations',
    'ai_messages',
    'notifications',
    'market_price_records',
    'crop_health_records'
  ]
  LOOP
    EXECUTE format('DROP TRIGGER IF EXISTS trg_%I_updated_at ON public.%I;', tbl, tbl);
    EXECUTE format(
      'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON public.%I FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();',
      tbl, tbl
    );
  END LOOP;
END $$;

-- ---------------------------------------------------------------------------
-- Row-Level Security (RLS) Policies
-- ---------------------------------------------------------------------------
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS user_profiles_owner_policy ON public.user_profiles;
CREATE POLICY user_profiles_owner_policy ON public.user_profiles
  FOR ALL
  TO authenticated
  USING ((SELECT auth.uid()) = id)
  WITH CHECK ((SELECT auth.uid()) = id);

ALTER TABLE public.farms ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS farms_owner_policy ON public.farms;
CREATE POLICY farms_owner_policy ON public.farms
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.crops ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS crops_owner_policy ON public.crops;
CREATE POLICY crops_owner_policy ON public.crops
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.crop_activities ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS crop_activities_owner_policy ON public.crop_activities;
CREATE POLICY crop_activities_owner_policy ON public.crop_activities
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.soil_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS soil_records_owner_policy ON public.soil_records;
CREATE POLICY soil_records_owner_policy ON public.soil_records
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.expenses ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS expenses_owner_policy ON public.expenses;
CREATE POLICY expenses_owner_policy ON public.expenses
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.income ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS income_owner_policy ON public.income;
CREATE POLICY income_owner_policy ON public.income
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.ai_conversations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_conversations_owner_policy ON public.ai_conversations;
CREATE POLICY ai_conversations_owner_policy ON public.ai_conversations
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.ai_messages ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_messages_owner_policy ON public.ai_messages;
CREATE POLICY ai_messages_owner_policy ON public.ai_messages
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS notifications_owner_policy ON public.notifications;
CREATE POLICY notifications_owner_policy ON public.notifications
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.crop_health_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS crop_health_records_owner_policy ON public.crop_health_records;
CREATE POLICY crop_health_records_owner_policy ON public.crop_health_records
  FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);

ALTER TABLE public.market_price_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS market_price_records_read_policy ON public.market_price_records;
CREATE POLICY market_price_records_read_policy ON public.market_price_records
  FOR SELECT
  TO authenticated
  USING (true);
