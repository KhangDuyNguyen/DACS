"""
FastAPI dependencies cho auth.

Token sources (theo priority):
  1. Authorization: Bearer <token>  (SPA / API client)
  2. Cookie: posefit_token            (httpOnly, set bởi /login response — bảo vệ XSS)

Bỏ hoàn toàn `x-token` header fallback (đã deprecate Giai đoạn 1 — security).
"""
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .jwt_handler import decode_token

bearer = HTTPBearer(auto_error=False)

COOKIE_NAME = "posefit_token"


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict:
    """Trả về dict {user_id, username, role} từ JWT (header hoặc cookie)."""
    token: str | None = None

    if creds:
        token = creds.credentials
    else:
        # Cookie fallback (httpOnly từ login response)
        token = request.cookies.get(COOKIE_NAME)

    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return {
        "user_id": int(payload["sub"]),
        "username": payload["username"],
        "role": payload["role"],
    }


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "Admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user
