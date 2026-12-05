from dataclasses import dataclass
from typing import Dict, List, Literal, Tuple

LanguageCode = Literal[
    "en",
    "hi",
    "kn",
    "te",
    "ta",
    "ml",
    "mr",
    "gu",
    "bn",
    "pa",
    "or",
    "as",
]


@dataclass(frozen=True)
class LanguageSpec:
    """Metadata for a supported AGRONEX language and speech configuration."""

    code: str
    english_name: str
    native_name: str
    bcp47_tag: str
    script_name: str
    tts_supported: bool = True
    stt_supported: bool = True


SUPPORTED_LANGUAGES: Tuple[LanguageSpec, ...] = (
    LanguageSpec("en", "English", "English", "en-IN", "Latin"),
    LanguageSpec("hi", "Hindi", "हिन्दी", "hi-IN", "Devanagari"),
    LanguageSpec("kn", "Kannada", "ಕನ್ನಡ", "kn-IN", "Kannada"),
    LanguageSpec("te", "Telugu", "తెలుగు", "te-IN", "Telugu"),
    LanguageSpec("ta", "Tamil", "தமிழ்", "ta-IN", "Tamil"),
    LanguageSpec("ml", "Malayalam", "മലയാളം", "ml-IN", "Malayalam"),
    LanguageSpec("mr", "Marathi", "मराठी", "mr-IN", "Devanagari"),
    LanguageSpec("gu", "Gujarati", "ગુજરાતી", "gu-IN", "Gujarati"),
    LanguageSpec("bn", "Bengali", "বাংলা", "bn-IN", "Bengali"),
    LanguageSpec("pa", "Punjabi", "ਪੰਜਾਬੀ", "pa-IN", "Gurmukhi"),
    LanguageSpec("or", "Odia", "ଓଡ଼ିଆ", "or-IN", "Odia"),
    LanguageSpec("as", "Assamese", "অসমীয়া", "as-IN", "Bengali-Assamese"),
)

SUPPORTED_LANGUAGE_CODES: Tuple[str, ...] = tuple(spec.code for spec in SUPPORTED_LANGUAGES)
_LANGUAGE_MAP: Dict[str, LanguageSpec] = {spec.code: spec for spec in SUPPORTED_LANGUAGES}


def is_supported_language(code: str) -> bool:
    """Return True if the given language code is one of the 12 supported languages."""
    return code.strip().lower() in _LANGUAGE_MAP


def normalize_language_code(code: str | None, default: str = "en") -> str:
    """Normalize a language code to a supported code or fallback to default."""
    if not code:
        return default
    cleaned = code.strip().lower().split("-")[0]
    return cleaned if cleaned in _LANGUAGE_MAP else default


def get_language_spec(code: str | None) -> LanguageSpec:
    """Return LanguageSpec for a supported code, defaulting to English."""
    norm = normalize_language_code(code)
    return _LANGUAGE_MAP[norm]


def list_language_dicts() -> List[Dict[str, object]]:
    """Serialize all 12 supported languages for API responses."""
    return [
        {
            "code": s.code,
            "english_name": s.english_name,
            "native_name": s.native_name,
            "bcp47_tag": s.bcp47_tag,
            "script_name": s.script_name,
            "tts_supported": s.tts_supported,
            "stt_supported": s.stt_supported,
        }
        for s in SUPPORTED_LANGUAGES
    ]
