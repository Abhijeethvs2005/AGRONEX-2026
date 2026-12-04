import math
import threading
import time
from collections import deque
from typing import Callable, Deque, Dict

from fastapi import Request, status

from app.core.exceptions import AppError


class RateLimitExceededError(AppError):
    """Raised when a client exceeds allowed request frequency for a sensitive endpoint."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            message=f"Rate limit exceeded. Retry after {retry_after_seconds} seconds.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="rate_limit_exceeded",
            headers={"Retry-After": str(retry_after_seconds)},
        )


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by bucket and client identifier."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: Dict[str, Deque[float]] = {}

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, math.ceil(bucket[0] + window_seconds - now))
                raise RateLimitExceededError(retry_after_seconds=retry_after)
            bucket.append(now)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def rate_limit(bucket: str, max_requests: int, window_seconds: int) -> Callable[[Request], None]:
    """Return a FastAPI dependency enforcing per-client sliding-window limits."""

    def _dependency(request: Request) -> None:
        key = f"{bucket}:{_client_key(request)}"
        rate_limiter.check(key=key, max_requests=max_requests, window_seconds=window_seconds)

    return _dependency
