import pytest

from app.core.config import get_settings
from app.core.security import jwks_cache
from app.database.session import reset_engine_cache


@pytest.fixture(autouse=True)
def reset_app_caches(monkeypatch):
    """Ensure clean settings, JWKS, and SQLAlchemy engine state for every test."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_JWT_SECRET", raising=False)
    get_settings.cache_clear()
    jwks_cache.clear()
    reset_engine_cache()
    yield
    get_settings.cache_clear()
    jwks_cache.clear()
    reset_engine_cache()
