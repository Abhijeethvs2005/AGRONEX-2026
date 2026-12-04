-- AGRONEX – Migration 002: Farmer Onboarding & Farm Area Unit Fields

ALTER TABLE public.user_profiles
  ADD COLUMN IF NOT EXISTS email text,
  ADD COLUMN IF NOT EXISTS farming_experience_years integer,
  ADD COLUMN IF NOT EXISTS farmer_category text;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_user_profiles_experience_non_negative'
  ) THEN
    ALTER TABLE public.user_profiles
      ADD CONSTRAINT ck_user_profiles_experience_non_negative
      CHECK (farming_experience_years IS NULL OR farming_experience_years >= 0);
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_user_profiles_category'
  ) THEN
    ALTER TABLE public.user_profiles
      ADD CONSTRAINT ck_user_profiles_category
      CHECK (farmer_category IS NULL OR farmer_category IN ('marginal', 'small', 'semi_medium', 'medium', 'large'));
  END IF;
END $$;

ALTER TABLE public.farms
  ADD COLUMN IF NOT EXISTS location text,
  ADD COLUMN IF NOT EXISTS land_area numeric(10, 2),
  ADD COLUMN IF NOT EXISTS area_unit text NOT NULL DEFAULT 'acres';

UPDATE public.farms
SET land_area = area_acres
WHERE land_area IS NULL;

ALTER TABLE public.farms
  ALTER COLUMN land_area SET NOT NULL,
  ALTER COLUMN area_acres TYPE numeric(10, 4);

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_farms_land_area_positive'
  ) THEN
    ALTER TABLE public.farms
      ADD CONSTRAINT ck_farms_land_area_positive CHECK (land_area > 0);
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'ck_farms_area_unit'
  ) THEN
    ALTER TABLE public.farms
      ADD CONSTRAINT ck_farms_area_unit CHECK (area_unit IN ('acres', 'hectares', 'guntas'));
  END IF;
END $$;
