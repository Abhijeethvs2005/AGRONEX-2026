from typing import List

from pydantic import BaseModel, Field, field_validator

from app.core.languages import LanguageCode


class SupportedLanguageItem(BaseModel):
    """Supported language metadata for UI selectors and speech providers."""

    code: LanguageCode
    english_name: str
    native_name: str
    bcp47_tag: str
    script_name: str
    tts_supported: bool
    stt_supported: bool


class SupportedLanguagesResponse(BaseModel):
    """Response returned by GET /api/v1/voice/languages."""

    default_language: LanguageCode = "en"
    voice_provider: str
    languages: List[SupportedLanguageItem]


class VoiceSTTResponse(BaseModel):
    """Response returned by POST /api/v1/voice/stt."""

    transcript: str
    language: LanguageCode
    provider: str
    model: str


class VoiceTTSRequest(BaseModel):
    """Request payload for POST /api/v1/voice/tts."""

    text: str = Field(..., min_length=1, max_length=4000)
    language: LanguageCode = "en"

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Text to synthesize cannot be empty")
        return cleaned


class AdvisoryTranslateRequest(BaseModel):
    """Request payload for POST /api/v1/voice/translate."""

    texts: List[str] = Field(..., min_length=1, max_length=30)
    language: LanguageCode = "en"


class AdvisoryTranslateResponse(BaseModel):
    """Response returned by POST /api/v1/voice/translate."""

    language: LanguageCode
    translations: List[str]
