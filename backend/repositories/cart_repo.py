"""Cart repository (Giai đoạn 5) — server-side cart items per user."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql


def list_by_user(user_id: int) -> list[dict]:
    """Trả cart items kèm thông tin product (JOIN). Filter sản phẩm IsActive=1."""
    with get_conn() as conn:
        return q_all(conn,
            "SELECT c.UserID, c.ProductID, c.Quantity, c.AddedAt, c.UpdatedAt, "
            "p.Name, p.Category, p.Price, p.OriginalPrice, p.ImageURL, p.StockQty, p.IsActive "
            "FROM CartItems c "
            "INNER JOIN Products p ON c.ProductID = p.ProductID "
            "WHERE c.UserID=? AND p.IsActive=1 "
            "ORDER BY c.UpdatedAt DESC",
            (user_id,))


def find(user_id: int, product_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn,
            "SELECT * FROM CartItems WHERE UserID=? AND ProductID=?",
            (user_id, product_id))


def upsert(user_id: int, product_id: int, quantity: int) -> None:
    """Insert or update item. Quantity > 0."""
    if quantity <= 0:
        remove(user_id, product_id)
        return
    now = datetime.utcnow().isoformat()
    existing = find(user_id, product_id)
    with get_conn() as conn:
        if existing:
            exec_sql(conn,
                "UPDATE CartItems SET Quantity=?, UpdatedAt=? "
                "WHERE UserID=? AND ProductID=?",
                (quantity, now, user_id, product_id))
        else:
            exec_sql(conn,
                "INSERT INTO CartItems (UserID, ProductID, Quantity, AddedAt, UpdatedAt) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, product_id, quantity, now, now))


def remove(user_id: int, product_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "DELETE FROM CartItems WHERE UserID=? AND ProductID=?",
            (user_id, product_id))


def clear(user_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn, "DELETE FROM CartItems WHERE UserID=?", (user_id,))


def count_by_user(user_id: int) -> int:
    with get_conn() as conn:
        row = q_one(conn,
            "SELECT COALESCE(SUM(Quantity), 0) AS total FROM CartItems WHERE UserID=?",
            (user_id,))
        return row["total"] if row else 0
