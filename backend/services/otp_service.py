"""
OTP service — sinh và verify mã OTP cho password reset.

- OTP: 6 chữ số ngẫu nhiên (`secrets.randbelow`).
- KHÔNG bao giờ store plain OTP — chỉ lưu sha256(otp).
- TTL mặc định 15 phút (`config.OTP_TTL_MINUTES`).
- 1 token = 1 lần dùng (sau verify thành công sẽ mark `UsedAt`).
- Khi request OTP mới cho 1 user, mọi token cũ chưa dùng sẽ bị invalidate.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from .. import config
from ..db.conn import get_conn, q_one, exec_sql


def _hash_otp(otp: str) -> str:
    """sha256 hex của OTP — dùng để compare constant-time."""
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


def generate_otp() -> str:
    """Sinh OTP 6 chữ số (000000–999999)."""
    return f"{secrets.randbelow(1_000_000):06d}"


def issue_token(user_id: int, ip_address: str | None = None) -> str:
    """
    Tạo OTP mới cho user. Invalidate token cũ chưa dùng (security best practice).
    Trả về OTP plain (chỉ dùng để gửi email — không lưu plain).
    """
    otp = generate_otp()
    otp_hash = _hash_otp(otp)
    expires = datetime.now(timezone.utc) + timedelta(minutes=config.OTP_TTL_MINUTES)
    expires_iso = expires.isoformat()

    with get_conn() as conn:
        # Mark mọi token cũ chưa dùng của user → expired (UsedAt=now)
        exec_sql(
            conn,
            "UPDATE PasswordResetTokens SET UsedAt=? WHERE UserID=? AND UsedAt IS NULL",
            (datetime.now(timezone.utc).isoformat(), user_id),
        )
        exec_sql(
            conn,
            "INSERT INTO PasswordResetTokens (UserID, OTPHash, ExpiresAt, IPAddress) VALUES (?, ?, ?, ?)",
            (user_id, otp_hash, expires_iso, ip_address),
        )
    return otp


def verify_otp(user_id: int, otp_plain: str) -> bool:
    """
    Verify OTP cho user. Trả True nếu hợp lệ + chưa dùng + chưa hết hạn.
    Constant-time compare để tránh timing attack.
    Sau khi verify thành công, mark UsedAt → token không thể dùng lại.
    """
    if not otp_plain or len(otp_plain) != 6 or not otp_plain.isdigit():
        return False

    with get_conn() as conn:
        # Lấy token mới nhất của user (chưa dùng, chưa expired)
        row = q_one(
            conn,
            """
            SELECT TokenID, OTPHash, ExpiresAt
            FROM PasswordResetTokens
            WHERE UserID=? AND UsedAt IS NULL
            ORDER BY CreatedAt DESC
            LIMIT 1
            """ if _use_sqlite() else
            """
            SELECT TOP 1 TokenID, OTPHash, ExpiresAt
            FROM PasswordResetTokens
            WHERE UserID=? AND UsedAt IS NULL
            ORDER BY CreatedAt DESC
            """,
            (user_id,),
        )
        if not row:
            return False

        # Kiểm tra hết hạn
        try:
            expires = datetime.fromisoformat(row["ExpiresAt"].replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
        except Exception:
            return False
        if datetime.now(timezone.utc) > expires:
            return False

        # Constant-time compare
        provided_hash = _hash_otp(otp_plain)
        if not hmac.compare_digest(provided_hash, row["OTPHash"]):
            return False

        # Mark used
        exec_sql(
            conn,
            "UPDATE PasswordResetTokens SET UsedAt=? WHERE TokenID=?",
            (datetime.now(timezone.utc).isoformat(), row["TokenID"]),
        )
        return True


def _use_sqlite() -> bool:
    from ..db.conn import USE_SQLITE
    return USE_SQLITE
