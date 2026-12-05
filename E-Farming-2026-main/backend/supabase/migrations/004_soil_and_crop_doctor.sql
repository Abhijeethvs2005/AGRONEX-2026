-- AGRONEX – Migration 004: Soil Health Card Micronutrients & AI Crop Doctor Fields

ALTER TABLE public.soil_records
  ADD COLUMN IF NOT EXISTS soil_health_card_number text,
  ADD COLUMN IF NOT EXISTS micronutrients jsonb;

ALTER TABLE public.crop_health_records
  ADD COLUMN IF NOT EXISTS original_filename text,
  ADD COLUMN IF NOT EXISTS image_sha256 text,
  ADD COLUMN IF NOT EXISTS supported_crop boolean NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS limitations_note text,
  ADD COLUMN IF NOT EXISTS predictions_json jsonb;

ALTER TABLE public.crop_health_records
  DROP CONSTRAINT IF EXISTS crop_health_records_status_check;

ALTER TABLE public.crop_health_records
  DROP CONSTRAINT IF EXISTS ck_crop_health_status;

ALTER TABLE public.crop_health_records
  ADD CONSTRAINT ck_crop_health_status
  CHECK (status IN ('pending', 'analyzed', 'model_not_trained', 'unsupported_crop', 'failed'));
