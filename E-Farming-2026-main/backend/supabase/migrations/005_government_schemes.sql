-- AGRONEX – Migration 005: Government Agricultural Schemes & Eligibility Checks

CREATE TABLE IF NOT EXISTS public.government_schemes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  slug text NOT NULL UNIQUE,
  scheme_name text NOT NULL,
  scheme_code text,
  scheme_type text NOT NULL CHECK (scheme_type IN ('central', 'state')),
  category text NOT NULL,
  crop_categories jsonb NOT NULL DEFAULT '[]'::jsonb,
  farming_categories jsonb NOT NULL DEFAULT '[]'::jsonb,
  landholding_categories jsonb NOT NULL DEFAULT '[]'::jsonb,
  short_description text NOT NULL,
  description text NOT NULL,
  objectives jsonb NOT NULL DEFAULT '[]'::jsonb,
  benefits text NOT NULL,
  benefit_highlights jsonb NOT NULL DEFAULT '[]'::jsonb,
  eligibility_criteria text NOT NULL,
  eligibility_rules jsonb NOT NULL DEFAULT '{}'::jsonb,
  required_documents jsonb NOT NULL DEFAULT '[]'::jsonb,
  application_process jsonb NOT NULL DEFAULT '[]'::jsonb,
  application_deadline text,
  official_url text NOT NULL,
  faqs jsonb NOT NULL DEFAULT '[]'::jsonb,
  status text NOT NULL DEFAULT 'requires_confirmation'
    CHECK (status IN ('active', 'upcoming', 'closed', 'requires_confirmation')),
  status_note text,
  last_verified_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_government_schemes_type_status
  ON public.government_schemes (scheme_type, status);
CREATE INDEX IF NOT EXISTS idx_government_schemes_category
  ON public.government_schemes (category);

DROP TRIGGER IF EXISTS trg_government_schemes_updated_at ON public.government_schemes;
CREATE TRIGGER trg_government_schemes_updated_at
  BEFORE UPDATE ON public.government_schemes
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.government_schemes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS government_schemes_read_policy ON public.government_schemes;
CREATE POLICY government_schemes_read_policy ON public.government_schemes
  FOR SELECT TO authenticated
  USING (true);

CREATE TABLE IF NOT EXISTS public.scheme_eligibility_checks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  scheme_id uuid NOT NULL REFERENCES public.government_schemes(id) ON DELETE CASCADE,
  eligibility_status text NOT NULL CHECK (
    eligibility_status IN (
      'likely_eligible',
      'additional_info_required',
      'likely_not_eligible',
      'verification_required'
    )
  ),
  farmer_inputs jsonb NOT NULL DEFAULT '{}'::jsonb,
  eligibility_explanation text NOT NULL,
  matched_criteria jsonb NOT NULL DEFAULT '[]'::jsonb,
  missing_requirements jsonb NOT NULL DEFAULT '[]'::jsonb,
  ai_guidance_used boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_user_id
  ON public.scheme_eligibility_checks (user_id);
CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_scheme_id
  ON public.scheme_eligibility_checks (scheme_id);
CREATE INDEX IF NOT EXISTS idx_scheme_eligibility_user_created
  ON public.scheme_eligibility_checks (user_id, created_at);

ALTER TABLE public.scheme_eligibility_checks ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS scheme_eligibility_checks_owner_policy ON public.scheme_eligibility_checks;
CREATE POLICY scheme_eligibility_checks_owner_policy ON public.scheme_eligibility_checks
  FOR ALL TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);
