"""
Rate limit setup — slowapi.

Bypass khi `config.RATE_LIMIT_ENABLED = False` (test mode default).
Production storage: in-memory (default) hoặc redis (set `POSEFIT_REDIS_URL`).

Sử dụng trong router:
    from ..middleware.rate_limit import limiter

    @router.post("/login")
    @limiter.limit("5/minute")
    def login(request: Request, payload: LoginIn):
        ...
"""
from __future__ import annotations

import os
from fastapi import Request

from .. import config


# ---------------------------------------------------------------------------
# No-op limiter — fallback khi slowapi không cài hoặc test mode disabled
# ---------------------------------------------------------------------------
class _NoopLimiter:
    """Decorator trả về function gốc — không enforce limit."""
    def limit(self, *_args, **_kwargs):
        def deco(fn):
            return fn
        return deco

    def shared_limit(self, *_args, **_kwargs):
        return self.limit()

    def reset(self):
        pass


def _client_key(request: Request) -> str:
    """Key = client IP (X-Forwarded-For nếu qua proxy)."""
    fwd = request.headers.get("x-forwarded-for") or request.headers.get("x-real-ip")
    if fwd:
        return fwd.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "anonymous"


def _user_key(request: Request) -> str:
    """Key theo user (hash token), fallback IP nếu chưa login."""
    auth = request.headers.get("authorization", "")
    if auth.startswith("Bearer "):
        import hashlib
        return hashlib.sha256(auth.encode()).hexdigest()[:16]
    return _client_key(request)


# ---------------------------------------------------------------------------
# Init: try slowapi, fallback noop
# ---------------------------------------------------------------------------
SLOWAPI_AVAILABLE = False
RateLimitExceeded: type = Exception  # type: ignore[assignment]

try:
    if config.RATE_LIMIT_ENABLED:
        from slowapi import Limiter
        from slowapi.errors import RateLimitExceeded as _RLE  # type: ignore
        _storage = os.getenv("POSEFIT_REDIS_URL", "memory://")
        limiter = Limiter(key_func=_client_key, storage_uri=_storage)
        user_limiter = Limiter(key_func=_user_key, storage_uri=_storage)
        RateLimitExceeded = _RLE
        SLOWAPI_AVAILABLE = True
    else:
        limiter = _NoopLimiter()
        user_limiter = _NoopLimiter()
except ImportError:
    # slowapi chưa cài
    limiter = _NoopLimiter()
    user_limiter = _NoopLimiter()
