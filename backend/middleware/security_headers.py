"""
Security headers middleware — add các header chuẩn để tránh các tấn công thường gặp.

Áp dụng:
    X-Content-Type-Options: nosniff
    X-Frame-Options: DENY
    Referrer-Policy: strict-origin-when-cross-origin
    Permissions-Policy: camera=(self), microphone=(), geolocation=()
    Strict-Transport-Security (HSTS): chỉ thêm khi POSEFIT_ENV=production
    Content-Security-Policy: cơ bản, allow CDN font-awesome + chart.js + cdn.jsdelivr

Lưu ý: CSP không strict 'unsafe-inline' vì frontend hiện dùng inline style/script.
Cải tiến tương lai (Giai đoạn 5): nonce/hash cho CSP strict.
"""
from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from starlette.requests import Request

from .. import config


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(self), microphone=(), geolocation=(), interest-cohort=()"
        )

        # HSTS chỉ áp dụng khi production (HTTPS bắt buộc)
        if config.IS_PRODUCTION:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        # CSP cơ bản — cho phép các CDN frontend đang dùng
        # Lưu ý: 'unsafe-inline' tạm chấp nhận vì frontend hiện có inline style/script.
        # Khi refactor sang strict CSP (Giai đoạn 5) → bỏ.
        csp = (
            "default-src 'self'; "
            "img-src 'self' data: blob: https:; "
            "media-src 'self' blob:; "
            "style-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "font-src 'self' https://cdnjs.cloudflare.com data:; "
            "connect-src 'self' http://localhost:8000 ws://localhost:8000 https:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        response.headers["Content-Security-Policy"] = csp

        return response
