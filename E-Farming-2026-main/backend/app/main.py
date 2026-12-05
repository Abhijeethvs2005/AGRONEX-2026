import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.health import router as health_router
from app.api.v1.info import router as info_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import _error_payload, register_exception_handlers
from app.core.logging import configure_logging, get_logger, request_id_ctx_var
from app.database.session import reset_engine_cache

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage application startup and shutdown resources."""
    settings = get_settings()
    logger.info(
        "Starting %s v%s (env=%s, db_configured=%s, auth_configured=%s)",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.APP_ENV,
        bool(settings.DATABASE_URL),
        bool(settings.SUPABASE_URL or settings.SUPABASE_JWT_SECRET),
    )
    yield
    reset_engine_cache()
    logger.info("Shutting down %s", settings.APP_NAME)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AGRONEX Backend API — AI-powered Smart Farming Intelligence Platform "
            "for small and marginal farmers in Karnataka, India."
        ),
        debug=settings.DEBUG,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    register_exception_handlers(application)

    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_ctx_var.set(request_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.exception("Unhandled middleware exception: %s", exc.__class__.__name__)
            response = JSONResponse(
                status_code=500,
                content=_error_payload(
                    code="internal_server_error",
                    message="An unexpected internal error occurred",
                ),
            )
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            request_id_ctx_var.reset(token)

        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %s (%.2fms) [req=%s]",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response

    # Register CORSMiddleware AFTER request_context_middleware so CORS wraps outermost
    # and ensures even 4xx/5xx error responses carry Access-Control-Allow-Origin headers.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Root health check (GET /health) and versioned API routes (/api/v1, /api/v1/health, /api/v1/auth/me)
    application.include_router(health_router, tags=["health"])
    application.include_router(info_router, prefix=settings.API_V1_PREFIX, tags=["info"])
    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    return application


app = create_app()
