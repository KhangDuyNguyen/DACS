"""Coupons repository (Giai đoạn 3)."""
from __future__ import annotations

from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql


def find_by_code(code: str) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Coupons WHERE Code=?", (code.strip().upper(),))


def list_active() -> list[dict]:
    with get_conn() as conn:
        return q_all(conn,
            "SELECT * FROM Coupons WHERE IsActive=1 ORDER BY CreatedAt DESC")


def create(code: str, discount_percent: int, min_amount: float,
           expires_at: Optional[str], max_uses: Optional[int]) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "INSERT INTO Coupons "
            "(Code, DiscountPercent, MinAmount, ExpiresAt, MaxUses, UsedCount, IsActive) "
            "VALUES (?, ?, ?, ?, ?, 0, 1)",
            (code.strip().upper(), discount_percent, min_amount, expires_at, max_uses))


def increment_used(code: str) -> None:
    """Tăng UsedCount. Caller phải verify capacity trước."""
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Coupons SET UsedCount = UsedCount + 1 WHERE Code=?",
            (code.strip().upper(),))


def deactivate(code: str) -> None:
    with get_conn() as conn:
        exec_sql(conn, "UPDATE Coupons SET IsActive=0 WHERE Code=?", (code,))
