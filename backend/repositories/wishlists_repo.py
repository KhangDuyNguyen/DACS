"""Wishlists repository (Giai đoạn 3)."""
from __future__ import annotations

from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql


def list_by_user(user_id: int) -> list[dict]:
    """Trả wishlist items kèm thông tin product (JOIN)."""
    with get_conn() as conn:
        return q_all(conn,
            "SELECT w.UserID, w.ProductID, w.AddedAt, "
            "p.Name, p.Category, p.Price, p.OriginalPrice, p.ImageURL, p.StockQty, p.IsActive "
            "FROM Wishlists w "
            "INNER JOIN Products p ON w.ProductID = p.ProductID "
            "WHERE w.UserID=? AND p.IsActive=1 "
            "ORDER BY w.AddedAt DESC",
            (user_id,))


def find(user_id: int, product_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn,
            "SELECT * FROM Wishlists WHERE UserID=? AND ProductID=?",
            (user_id, product_id))


def add(user_id: int, product_id: int) -> bool:
    """Idempotent — đã có thì no-op (return False), thêm mới (return True)."""
    if find(user_id, product_id):
        return False
    with get_conn() as conn:
        exec_sql(conn,
            "INSERT INTO Wishlists (UserID, ProductID) VALUES (?, ?)",
            (user_id, product_id))
    return True


def remove(user_id: int, product_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "DELETE FROM Wishlists WHERE UserID=? AND ProductID=?",
            (user_id, product_id))


def count_by_user(user_id: int) -> int:
    with get_conn() as conn:
        row = q_one(conn,
            "SELECT COUNT(*) AS c FROM Wishlists WHERE UserID=?", (user_id,))
        return row["c"] if row else 0
