import re
from typing import Any, Dict, Generator, Optional
from urllib.parse import quote

from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import Settings, get_settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger

logger = get_logger(__name__)

_engine: Optional[Engine] = None
_session_factory: Optional[sessionmaker] = None
_configured_url: Optional[str] = None


def _build_engine(settings: Settings) -> Optional[Engine]:
    if not settings.DATABASE_URL:
        return None

    kwargs: Dict[str, Any] = {
        "pool_pre_ping": True,
    }

    if settings.DATABASE_URL.startswith("postgresql"):
        lowered = settings.DATABASE_URL.lower()
        is_supabase = "supabase.co" in lowered or "pooler.supabase.com" in lowered
        timeout_seconds = max(settings.DB_CONNECT_TIMEOUT_SECONDS, 6) if is_supabase else settings.DB_CONNECT_TIMEOUT_SECONDS
        connect_args: Dict[str, Any] = {"connect_timeout": timeout_seconds}
        if is_supabase and "sslmode=" not in lowered:
            connect_args["sslmode"] = "require"

        parsed_url = make_url(settings.DATABASE_URL)
        is_transaction_pooler = (
            parsed_url.port == 6543
            or "pgbouncer=true" in lowered
        )
        if is_transaction_pooler:
            # Supavisor / PgBouncer transaction mode cannot reuse named prepared statements across transactions
            connect_args["prepare_threshold"] = None

        kwargs["connect_args"] = connect_args

        if settings.DB_USE_NULL_POOL:
            kwargs["poolclass"] = NullPool
        else:
            # Cap session-mode pooler below Supabase's 15-client limit; allow higher concurrency on transaction mode (6543)
            kwargs["pool_size"] = 8 if is_transaction_pooler else 4
            kwargs["max_overflow"] = 8 if is_transaction_pooler else 4
            kwargs["pool_timeout"] = 8
            kwargs["pool_recycle"] = 240
    elif settings.DB_USE_NULL_POOL:
        kwargs["poolclass"] = NullPool
    elif not settings.DATABASE_URL.startswith("sqlite"):
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10
        kwargs["pool_timeout"] = 8
        kwargs["pool_recycle"] = 240

    try:
        return create_engine(settings.DATABASE_URL, **kwargs)
    except (ArgumentError, ValueError) as exc:
        logger.warning("Invalid DATABASE_URL configuration: %s", exc.__class__.__name__)
        raise ServiceUnavailableError(
            message="Invalid DATABASE_URL format in backend/.env. Verify your Supabase PostgreSQL connection string.",
            code="database_invalid_url",
        ) from exc


def get_engine(settings: Optional[Settings] = None) -> Optional[Engine]:
    """Return the configured SQLAlchemy Engine, or None if DATABASE_URL is unset."""
    global _engine, _session_factory, _configured_url
    active_settings = settings or get_settings()

    if not active_settings.DATABASE_URL:
        _engine = None
        _session_factory = None
        _configured_url = None
        return None

    if _engine is None or _configured_url != active_settings.DATABASE_URL:
        _engine = _build_engine(active_settings)
        _session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=_engine,
        )
        _configured_url = active_settings.DATABASE_URL

    return _engine


def reset_engine_cache() -> None:
    """Dispose cached engine/sessionmaker (useful in tests when settings change)."""
    global _engine, _session_factory, _configured_url
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
    _configured_url = None


def get_db(settings: Settings = Depends(get_settings)) -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy database session per request."""
    engine = get_engine(settings)
    if engine is None or _session_factory is None:
        raise ServiceUnavailableError(
            message="Database is not configured. Set DATABASE_URL in backend/.env.",
            code="database_not_configured",
        )

    db = _session_factory()
    try:
        yield db
    finally:
        db.close()


def _safe_db_metadata(database_url: str) -> Dict[str, Optional[str]]:
    """Extract dialect and host without ever exposing credentials."""
    try:
        parsed = make_url(database_url)
        return {
            "dialect": parsed.get_backend_name(),
            "host": parsed.host,
        }
    except Exception:
        return {"dialect": None, "host": None}


def _sanitize_db_error(exc: Exception, database_url: str) -> str:
    """Return a single-line SQLAlchemy/psycopg error reason with all credentials stripped."""
    orig = getattr(exc, "orig", None) or exc
    raw = str(orig).strip().splitlines()[0] if str(orig).strip() else exc.__class__.__name__
    try:
        parsed = make_url(database_url)
        if parsed.password:
            raw = raw.replace(parsed.password, "***")
            raw = raw.replace(quote(parsed.password, safe=""), "***")
    except Exception:
        pass
    # Scrub any URI credentials (scheme://user:pass@host)
    raw = re.sub(r"://([^:@/\s]+):([^@/\s]+)@", r"://\1:***@", raw)
    return raw[:240]


def check_database_connection(settings: Optional[Settings] = None) -> Dict[str, Any]:
    """Perform a live database connectivity probe without fabricating success."""
    active_settings = settings or get_settings()
    if not active_settings.DATABASE_URL:
        return {
            "configured": False,
            "connected": False,
            "status": "unconfigured",
            "dialect": None,
            "detail": "DATABASE_URL is not configured",
        }

    meta = _safe_db_metadata(active_settings.DATABASE_URL)
    try:
        engine = get_engine(active_settings)
    except ServiceUnavailableError as exc:
        return {
            "configured": True,
            "connected": False,
            "status": "invalid",
            "dialect": meta["dialect"],
            "detail": exc.message,
        }
    if engine is None:
        return {
            "configured": False,
            "connected": False,
            "status": "unconfigured",
            "dialect": meta["dialect"],
            "detail": "Database engine unavailable",
        }

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "configured": True,
            "connected": True,
            "status": "connected",
            "dialect": meta["dialect"],
            "detail": "Database connection verified",
        }
    except SQLAlchemyError as exc:
        logger.warning("Database connectivity check failed: %s", exc.__class__.__name__)
        detail = f"Connection failed ({exc.__class__.__name__})"
        if active_settings.APP_ENV != "production":
            safe_reason = _sanitize_db_error(exc, active_settings.DATABASE_URL)
            detail = f"{detail}: {safe_reason}"
        return {
            "configured": True,
            "connected": False,
            "status": "unreachable",
            "dialect": meta["dialect"],
            "detail": detail,
        }
