"""Reviews repository (Giai đoạn 3)."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql, last_id


def list_by_product(product_id: int, page: int = 1, size: int = 20) -> dict:
    from ..db.dialect import paginate
    base_sql = (
        "SELECT r.*, u.Username, u.FullName, u.AvatarURL "
        "FROM Reviews r LEFT JOIN Users u ON r.UserID = u.UserID "
        "WHERE r.ProductID=?"
    )
    sql = paginate(base_sql, page, size, order_by="r.CreatedAt DESC")
    with get_conn() as conn:
        rows = q_all(conn, sql, (product_id,))
        total = q_one(conn,
            "SELECT COUNT(*) AS c FROM Reviews WHERE ProductID=?",
            (product_id,))["c"]
        # Aggregate: avg rating, count by star
        agg = q_one(conn,
            "SELECT COALESCE(AVG(Rating*1.0),0) AS avg_rating, COUNT(*) AS total "
            "FROM Reviews WHERE ProductID=?",
            (product_id,))
    return {
        "items": rows,
        "total": total,
        "avg_rating": float(agg["avg_rating"]) if agg else 0.0,
        "page": page, "size": size,
    }


def find_by_user_product(user_id: int, product_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn,
            "SELECT * FROM Reviews WHERE UserID=? AND ProductID=?",
            (user_id, product_id))


def find_by_id(review_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Reviews WHERE ReviewID=?", (review_id,))


def create(user_id: int, product_id: int, rating: int, comment: Optional[str]) -> int:
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Reviews (UserID, ProductID, Rating, Comment) "
            "VALUES (?, ?, ?, ?)",
            (user_id, product_id, rating, comment))
        return last_id(conn, cur)


def update(review_id: int, rating: int, comment: Optional[str]) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Reviews SET Rating=?, Comment=?, UpdatedAt=? WHERE ReviewID=?",
            (rating, comment, datetime.utcnow().isoformat(), review_id))


def delete(review_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn, "DELETE FROM Reviews WHERE ReviewID=?", (review_id,))
