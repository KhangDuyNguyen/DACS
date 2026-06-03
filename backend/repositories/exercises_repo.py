"""Exercises repository."""
from __future__ import annotations

from typing import Optional

from ..db.conn import get_conn, q_one, q_all
from ..db.dialect import paginate


# Whitelist sort columns để chống SQL injection qua param `sort`
_SORT_MAP = {
    "name_asc":   "Name ASC",
    "diff_asc":   "DifficultyLevel ASC, Name ASC",
    "diff_desc":  "DifficultyLevel DESC, Name ASC",
}


def list_filtered(category: Optional[str], search: Optional[str],
                  sort: str = "name_asc", page: int = 1, size: int = 50) -> dict:
    """
    Trả {items, total, page, size}.
    """
    where = ["1=1"]
    params: list = []
    if category and category.lower() != "all":
        where.append("Category=?"); params.append(category)
    if search:
        where.append("Name LIKE ?"); params.append(f"%{search}%")

    where_clause = " WHERE " + " AND ".join(where)
    base_sql = "SELECT * FROM Exercises" + where_clause
    order_by = _SORT_MAP.get(sort, "Name ASC")
    sql = paginate(base_sql, page, size, order_by=order_by)

    with get_conn() as conn:
        rows = q_all(conn, sql, tuple(params))
        total_row = q_one(conn, "SELECT COUNT(*) AS c FROM Exercises" + where_clause, tuple(params))
        total = total_row["c"] if total_row else 0
    return {"items": rows, "total": total, "page": page, "size": size}


def get_by_id(exercise_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Exercises WHERE ExerciseID=?", (exercise_id,))
