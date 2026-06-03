"""Products repository."""
from __future__ import annotations

from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql, last_id
from ..db.dialect import paginate


_SORT_MAP = {
    "price_asc":  "Price ASC",
    "price_desc": "Price DESC",
    "name_asc":   "Name ASC",
    "newest":     "CreatedAt DESC",
}


def list_filtered(category: Optional[str], search: Optional[str],
                  sort: str = "newest", page: int = 1, size: int = 20) -> dict:
    where = ["IsActive=1"]
    params: list = []
    if category and category.lower() != "all":
        where.append("Category=?"); params.append(category)
    if search:
        where.append("Name LIKE ?"); params.append(f"%{search}%")

    where_clause = " WHERE " + " AND ".join(where)
    base_sql = "SELECT * FROM Products" + where_clause
    order_by = _SORT_MAP.get(sort, "CreatedAt DESC")
    sql = paginate(base_sql, page, size, order_by=order_by)

    with get_conn() as conn:
        rows = q_all(conn, sql, tuple(params))
        total_row = q_one(conn,
            "SELECT COUNT(*) AS c FROM Products" + where_clause, tuple(params))
        total = total_row["c"] if total_row else 0
    return {"items": rows, "total": total, "page": page, "size": size}


def get_by_id(product_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Products WHERE ProductID=?", (product_id,))


def create(name: str, category: str, price: float, original_price: Optional[float],
           stock_qty: int, description: Optional[str], image_url: Optional[str]) -> int:
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Products "
            "(Name, Category, Price, OriginalPrice, StockQty, Description, ImageURL, IsActive) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (name, category, price, original_price, stock_qty, description, image_url),
        )
        return last_id(conn, cur)


def update(product_id: int, name: str, category: str, price: float,
           original_price: Optional[float], stock_qty: int,
           description: Optional[str], image_url: Optional[str]) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Products SET Name=?, Category=?, Price=?, OriginalPrice=?, "
            "StockQty=?, Description=?, ImageURL=? WHERE ProductID=?",
            (name, category, price, original_price, stock_qty,
             description, image_url, product_id),
        )


def soft_delete(product_id: int) -> None:
    """Đánh dấu IsActive=0 thay vì DELETE thật (giữ history cho orders cũ)."""
    with get_conn() as conn:
        exec_sql(conn, "UPDATE Products SET IsActive=0 WHERE ProductID=?", (product_id,))


def decrement_stock(product_id: int, qty: int) -> None:
    """Trừ stock khi đặt hàng."""
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Products SET StockQty=StockQty-? WHERE ProductID=?",
            (qty, product_id))
