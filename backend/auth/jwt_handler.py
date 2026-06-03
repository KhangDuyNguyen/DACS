"""JWT encode/decode + HMAC stream token (cho gym pose WebSocket)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError

from .. import config


# ============================================================================
# JWT — auth chính (dùng trong header Authorization)
# ============================================================================
def create_token(user_id: int, username: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRE_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except JWTError:
        return None


# ============================================================================
# HMAC stream token — dùng cho gym pose WebSocket /api/pose/ws?token=...
# WebSocket handshake không gửi được Bearer header → cần token query param.
# Tự build HMAC-SHA256 thay vì JWT đầy đủ để nhẹ + TTL ngắn (5-10 phút).
# ============================================================================
def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def create_stream_token(user_id: int, ttl_seconds: int | None = None) -> str:
    """
    Format: base64url(payload).base64url(signature)
    payload = "uid|exp" (vd. "42|1699999999")
    signature = HMAC-SHA256(JWT_SECRET, payload).
    """
    ttl = ttl_seconds or config.STREAM_TOKEN_TTL_SECONDS
    exp = int(time.time()) + ttl
    payload = f"{user_id}|{exp}".encode("utf-8")
    sig = hmac.new(
        config.JWT_SECRET.encode("utf-8"), payload, hashlib.sha256
    ).digest()
    return f"{_b64url(payload)}.{_b64url(sig)}"


def verify_stream_token(token: str) -> int | None:
    """
    Verify HMAC + exp. Trả user_id nếu hợp lệ, None nếu invalid/expired.
    Constant-time compare để tránh timing attack.
    """
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        payload = _b64url_decode(payload_b64)
        sig_provided = _b64url_decode(sig_b64)
    except Exception:
        return None

    expected_sig = hmac.new(
        config.JWT_SECRET.encode("utf-8"), payload, hashlib.sha256
    ).digest()
    if not hmac.compare_digest(sig_provided, expected_sig):
        return None

    try:
        text = payload.decode("utf-8")
        uid_str, exp_str = text.split("|", 1)
        uid = int(uid_str)
        exp = int(exp_str)
    except Exception:
        return None

    if int(time.time()) > exp:
        return None
    return uid
