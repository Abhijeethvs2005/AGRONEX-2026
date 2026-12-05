import threading
import time
from typing import Any, Dict, Optional

import httpx
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWK
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ServiceUnavailableError,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Supabase Auth JWT access token (`Authorization: Bearer <token>`)",
)

ASYMMETRIC_ALGORITHMS = {"RS256", "RS384", "RS512", "ES256", "ES384", "ES512", "EdDSA"}
SYMMETRIC_ALGORITHMS = {"HS256"}


class AuthenticatedUser(BaseModel):
    """Verified identity extracted from a Supabase Auth JWT."""

    user_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: str = "authenticated"
    aal: Optional[str] = None
    claims: Dict[str, Any] = {}


class JWKSCache:
    """Thread-safe in-memory TTL cache for Supabase JWKS public keys."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._keys: Dict[str, Any] = {}
        self._expires_at: float = 0.0

    def get_signing_key(self, jwks_url: str, kid: Optional[str], ttl_seconds: int) -> Any:
        now = time.monotonic()
        if now >= self._expires_at or not self._keys:
            with self._lock:
                if time.monotonic() >= self._expires_at or not self._keys:
                    self._refresh(jwks_url, ttl_seconds)

        if kid and kid in self._keys:
            return self._keys[kid]

        # Key rotation fallback: force refresh once if kid not in cache
        with self._lock:
            if not (kid and kid in self._keys):
                self._refresh(jwks_url, ttl_seconds)
        if kid and kid in self._keys:
            return self._keys[kid]
        if not kid and len(self._keys) == 1:
            return next(iter(self._keys.values()))

        raise AuthenticationError("Token signing key not found in Supabase JWKS")

    def _refresh(self, jwks_url: str, ttl_seconds: int) -> None:
        try:
            response = httpx.get(jwks_url, timeout=5.0)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            logger.warning("Failed to fetch Supabase JWKS: %s", exc.__class__.__name__)
            if self._keys:
                # Preserve existing cached keys briefly on transient JWKS fetch failure
                self._expires_at = time.monotonic() + min(30, ttl_seconds)
                return
            raise ServiceUnavailableError(
                message="Unable to fetch Supabase JWKS for token verification",
                code="auth_jwks_unavailable",
            ) from exc

        parsed: Dict[str, Any] = {}
        for jwk_dict in payload.get("keys", []):
            key_id = jwk_dict.get("kid")
            if key_id:
                parsed[key_id] = PyJWK.from_dict(jwk_dict).key

        if not parsed:
            raise ServiceUnavailableError(
                message="Supabase JWKS endpoint returned no usable signing keys",
                code="auth_jwks_empty",
            )

        self._keys = parsed
        self._expires_at = time.monotonic() + ttl_seconds

    def clear(self) -> None:
        with self._lock:
            self._keys.clear()
            self._expires_at = 0.0


jwks_cache = JWKSCache()


def verify_supabase_token(token: str, settings: Settings) -> AuthenticatedUser:
    """Validate a Supabase access token via JWKS (asymmetric) or JWT secret (HS256)."""
    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError as exc:
        raise AuthenticationError("Malformed authentication token") from exc

    alg = header.get("alg")
    kid = header.get("kid")

    if alg in ASYMMETRIC_ALGORITHMS:
        jwks_url = settings.supabase_jwks_url
        if not jwks_url:
            raise ServiceUnavailableError(
                message="Supabase Auth verification is not configured (missing SUPABASE_URL)",
                code="auth_not_configured",
            )
        signing_key = jwks_cache.get_signing_key(
            jwks_url=jwks_url,
            kid=kid,
            ttl_seconds=settings.SUPABASE_JWKS_CACHE_TTL_SECONDS,
        )
        algorithms = [alg]
    elif alg in SYMMETRIC_ALGORITHMS:
        if not settings.SUPABASE_JWT_SECRET:
            raise ServiceUnavailableError(
                message="Supabase HS256 JWT verification is not configured (missing SUPABASE_JWT_SECRET)",
                code="auth_not_configured",
            )
        signing_key = settings.SUPABASE_JWT_SECRET
        algorithms = ["HS256"]
    else:
        raise AuthenticationError("Unsupported JWT signing algorithm")

    decode_options: Dict[str, Any] = {
        "require": ["sub", "exp"],
        "verify_aud": bool(settings.SUPABASE_JWT_AUDIENCE),
        "verify_iss": bool(settings.supabase_issuer),
    }

    try:
        claims = jwt.decode(
            token,
            key=signing_key,
            algorithms=algorithms,
            audience=settings.SUPABASE_JWT_AUDIENCE,
            issuer=settings.supabase_issuer,
            options=decode_options,
        )
    except InvalidTokenError as exc:
        raise AuthenticationError("Invalid or expired authentication token") from exc

    subject = claims.get("sub")
    if not subject or not isinstance(subject, str):
        raise AuthenticationError("Token subject (sub) is missing")

    return AuthenticatedUser(
        user_id=subject,
        email=claims.get("email"),
        phone=claims.get("phone"),
        role=claims.get("role", "authenticated"),
        aal=claims.get("aal"),
        claims=claims,
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """FastAPI dependency enforcing verified Supabase JWT authentication."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Missing or invalid Bearer token")

    return verify_supabase_token(credentials.credentials, settings)


def require_owner(resource_owner_id: str, current_user: AuthenticatedUser) -> None:
    """Enforce that the authenticated user owns the target farmer-specific record."""
    if str(resource_owner_id) != current_user.user_id:
        raise AuthorizationError()
