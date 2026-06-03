"""Password reset tokens — repository."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from ..db.conn import get_conn, q_one, exec_sql
from ..db.dialect import latest_one_clause


def insert_token(user_id: int, otp_hash: str, expires_at_iso: str,
                 ip_address: Optional[str]) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "INSERT INTO PasswordResetTokens (UserID, OTPHash, ExpiresAt, IPAddress) "
            "VALUES (?, ?, ?, ?)",
            (user_id, otp_hash, expires_at_iso, ip_address),
        )


def find_active_for_user(user_id: int) -> Optional[dict]:
    """Lấy token mới nhất chưa dùng — KHÔNG check expired (caller tự verify)."""
    top_pre, top_suf = latest_one_clause()
    sql = (
        f"SELECT {top_pre}TokenID, OTPHash, ExpiresAt FROM PasswordResetTokens "
        f"WHERE UserID=? AND UsedAt IS NULL "
        f"ORDER BY CreatedAt DESC{top_suf}"
    )
    with get_conn() as conn:
        return q_one(conn, sql, (user_id,))


def mark_used(token_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn, "UPDATE PasswordResetTokens SET UsedAt=? WHERE TokenID=?",
                 (datetime.now(timezone.utc).isoformat(), token_id))


def invalidate_user_tokens(user_id: int) -> None:
    """Mark tất cả token chưa dùng của user là used (khi request OTP mới)."""
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE PasswordResetTokens SET UsedAt=? WHERE UserID=? AND UsedAt IS NULL",
            (datetime.now(timezone.utc).isoformat(), user_id),
        )
