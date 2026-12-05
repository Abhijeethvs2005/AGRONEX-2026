-- AGRONEX – Migration 006: Expand supported farmer & assistant languages to 12 Indian languages

ALTER TABLE public.user_profiles
  DROP CONSTRAINT IF EXISTS user_profiles_preferred_language_check,
  DROP CONSTRAINT IF EXISTS ck_user_profiles_preferred_language;

ALTER TABLE public.user_profiles
  ADD CONSTRAINT ck_user_profiles_preferred_language
  CHECK (preferred_language IN ('en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'bn', 'pa', 'or', 'as'));

ALTER TABLE public.ai_conversations
  DROP CONSTRAINT IF EXISTS ai_conversations_language_check,
  DROP CONSTRAINT IF EXISTS ck_ai_conversations_language;

ALTER TABLE public.ai_conversations
  ADD CONSTRAINT ck_ai_conversations_language
  CHECK (language IN ('en', 'hi', 'kn', 'te', 'ta', 'ml', 'mr', 'gu', 'bn', 'pa', 'or', 'as'));
