import json
from functools import lru_cache
from pathlib import Path
from typing import Any, List, Optional

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = BACKEND_ROOT_DIR / ".env"
DEFAULT_ENV_LOCAL_FILE = BACKEND_ROOT_DIR / ".env.local"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "AGRONEX API"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    CORS_ORIGIN_REGEX: Optional[str] = r"^https://[a-zA-Z0-9-]+\.vercel\.app$"
    ADMIN_EMAILS: List[str] = []

    # Database (unset by default so unconfigured environments do not fabricate DB connectivity)
    DATABASE_URL: Optional[str] = None
    DB_USE_NULL_POOL: bool = False
    DB_CONNECT_TIMEOUT_SECONDS: int = 6

    # Supabase Auth & Project (Service role key must remain backend-only)
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    SUPABASE_JWT_SECRET: Optional[str] = None
    SUPABASE_JWT_AUDIENCE: str = "authenticated"
    SUPABASE_JWKS_CACHE_TTL_SECONDS: int = 300

    # AI / External Integrations
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-3.5-flash-lite"
    LLM_API_KEY: Optional[str] = None
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    VOICE_PROVIDER: str = "gemini"
    VOICE_STT_MODEL: str = "gemini-3.5-flash-lite"
    VOICE_TTS_MODEL: str = "gemini-3.8-flash-lite-tts"
    VOICE_TTS_VOICE: str = "Kore"
    BHASHINI_USER_ID: Optional[str] = None
    BHASHINI_API_KEY: Optional[str] = None
    GOOGLE_CLOUD_SPEECH_API_KEY: Optional[str] = None
    DISEASE_MODEL_ENDPOINT: Optional[str] = None
    WEATHER_CACHE_TTL_SECONDS: int = 900
    MANDI_API_KEY: Optional[str] = None
    DATA_GOV_AGMARKNET_RESOURCE_ID: str = "9ef84268-d588-465a-a308-a864a43d0070"
    MARKET_CACHE_TTL_SECONDS: int = 1800

    @field_validator(
        "DATABASE_URL",
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
        "SUPABASE_SERVICE_ROLE_KEY",
        "SUPABASE_JWT_SECRET",
        "MANDI_API_KEY",
        "LLM_API_KEY",
        "BHASHINI_USER_ID",
        "BHASHINI_API_KEY",
        "GOOGLE_CLOUD_SPEECH_API_KEY",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, value: Any, info: ValidationInfo) -> Any:
        """Normalize blank strings, surrounding quotes, and accidental KEY= prefixes."""
        if isinstance(value, str):
            cleaned = value.strip().strip('"').strip("'").strip()
            if info.field_name and cleaned.startswith(f"{info.field_name}="):
                cleaned = cleaned[len(info.field_name) + 1 :].strip()
            return cleaned if cleaned else None
        return value

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def normalize_database_url(cls, value: Optional[str]) -> Optional[str]:
        """Normalize raw postgres:// / postgresql:// URIs to psycopg v3 dialect."""
        if not value:
            return value
        cleaned = value.strip()
        if cleaned.startswith("postgres://"):
            return "postgresql+psycopg://" + cleaned[len("postgres://"):]
        if cleaned.startswith("postgresql://"):
            return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
        return cleaned

    @field_validator("CORS_ORIGINS", "ADMIN_EMAILS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> List[str]:
        """Accept either a JSON array or a comma-separated list of origins."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @property
    def supabase_jwks_url(self) -> Optional[str]:
        """Return the Supabase Auth JWKS URL when SUPABASE_URL is configured."""
        if not self.SUPABASE_URL:
            return None
        return f"{self.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"

    @property
    def supabase_issuer(self) -> Optional[str]:
        """Return expected JWT issuer when SUPABASE_URL is configured."""
        if not self.SUPABASE_URL:
            return None
        return f"{self.SUPABASE_URL.rstrip('/')}/auth/v1"

    model_config = SettingsConfigDict(
        env_file=(DEFAULT_ENV_FILE, DEFAULT_ENV_LOCAL_FILE),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
