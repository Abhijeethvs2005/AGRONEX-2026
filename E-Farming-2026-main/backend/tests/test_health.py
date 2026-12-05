from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.database.session import check_database_connection
from app.main import app

client = TestClient(app)


def test_root_and_v1_health_unconfigured_db() -> None:
    """When DATABASE_URL is unset, /health reports unconfigured rather than fabricating success."""
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        for path in ("/health", "/api/v1/health"):
            response = client.get(path)
            assert response.status_code == 200
            assert "X-Request-ID" in response.headers
            payload = response.json()
            assert payload["status"] == "degraded"
            assert payload["service"] == "AGRONEX API"
            assert payload["database"]["configured"] is False
            assert payload["database"]["connected"] is False
            assert payload["database"]["status"] == "unconfigured"
    finally:
        app.dependency_overrides.clear()


def test_health_unreachable_postgres_does_not_leak_password() -> None:
    """An unreachable Postgres DSN reports detailed reason in dev without ever leaking credentials."""
    secret_pw = "super-secret-db-password"
    dev_settings = Settings(
        APP_ENV="development",
        DATABASE_URL=f"postgresql+psycopg://postgres:{secret_pw}@127.0.0.1:59999/agronex",
        DB_CONNECT_TIMEOUT_SECONDS=1,
    )
    dev_probe = check_database_connection(dev_settings)
    assert dev_probe["configured"] is True
    assert dev_probe["connected"] is False
    assert dev_probe["status"] == "unreachable"
    assert "(OperationalError):" in dev_probe["detail"]
    assert secret_pw not in str(dev_probe)

    prod_settings = Settings(
        APP_ENV="production",
        DATABASE_URL=f"postgresql+psycopg://postgres:{secret_pw}@127.0.0.1:59999/agronex",
        DB_CONNECT_TIMEOUT_SECONDS=1,
    )
    prod_probe = check_database_connection(prod_settings)
    assert prod_probe["detail"] == "Connection failed (OperationalError)"
    assert secret_pw not in str(prod_probe)


def test_sqlalchemy_connectivity_probe_with_test_engine() -> None:
    """Verify SQLAlchemy SELECT 1 connectivity probe succeeds against a reachable engine."""
    settings = Settings(DATABASE_URL="sqlite+pysqlite:///:memory:")
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["database"]["configured"] is True
        assert payload["database"]["connected"] is True
        assert payload["database"]["status"] == "connected"
        assert payload["database"]["dialect"] == "sqlite"
    finally:
        app.dependency_overrides.clear()


def test_api_v1_info_endpoint() -> None:
    """Verify GET /api/v1 returns API metadata and documented endpoints."""
    response = client.get("/api/v1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "AGRONEX API"
    assert payload["api_prefix"] == "/api/v1"
    assert payload["docs_url"] == "/docs"
    assert "/api/v1/health" in payload["endpoints"]
    assert "/api/v1/auth/me" in payload["endpoints"]


def test_swagger_docs_and_openapi_schema() -> None:
    """Verify Swagger UI and OpenAPI JSON are served and include security definitions."""
    docs_response = client.get("/docs")
    assert docs_response.status_code == 200
    assert "Swagger UI" in docs_response.text

    openapi_response = client.get("/openapi.json")
    assert openapi_response.status_code == 200
    schema = openapi_response.json()
    assert schema["info"]["title"] == "AGRONEX API"
    assert "/health" in schema["paths"]
    assert "/api/v1" in schema["paths"]
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/auth/me" in schema["paths"]
    assert "HTTPBearer" in schema["components"]["securitySchemes"]


def test_cors_and_standardized_404_error() -> None:
    """Verify CORS headers and standardized centralized error envelope."""
    cors_resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors_resp.status_code == 200
    assert cors_resp.headers.get("access-control-allow-origin") == "http://localhost:5173"

    vercel_cors = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://agronex-app.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type,Authorization",
        },
    )
    assert vercel_cors.status_code == 200
    assert vercel_cors.headers.get("access-control-allow-origin") == "https://agronex-app.vercel.app"

    not_found = client.get("/api/v1/nonexistent-route")
    assert not_found.status_code == 404
    err_body = not_found.json()
    assert "error" in err_body
    assert err_body["error"]["code"] == "http_404"
    assert err_body["error"]["request_id"]
