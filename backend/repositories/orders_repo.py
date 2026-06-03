"""Orders repository — hỗ trợ transaction (insert order + items + decrement stock)."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..db.conn import get_conn, q_one, q_all, exec_sql, last_id


def list_by_user(user_id: int) -> list[dict]:
    """Soft-delete aware: chỉ trả order chưa bị xoá."""
    with get_conn() as conn:
        return q_all(conn,
            "SELECT * FROM Orders WHERE UserID=? AND DeletedAt IS NULL "
            "ORDER BY CreatedAt DESC",
            (user_id,))


def list_all(status: Optional[str] = None) -> list[dict]:
    """Soft-delete aware. Admin có thể filter theo status."""
    with get_conn() as conn:
        if status:
            return q_all(conn,
                "SELECT o.*, u.Username, u.Email FROM Orders o "
                "LEFT JOIN Users u ON o.UserID=u.UserID "
                "WHERE o.Status=? AND o.DeletedAt IS NULL "
                "ORDER BY o.CreatedAt DESC",
                (status,))
        return q_all(conn,
            "SELECT o.*, u.Username, u.Email FROM Orders o "
            "LEFT JOIN Users u ON o.UserID=u.UserID "
            "WHERE o.DeletedAt IS NULL "
            "ORDER BY o.CreatedAt DESC")


def get_by_id(order_id: int, include_deleted: bool = False) -> Optional[dict]:
    where = "" if include_deleted else " AND DeletedAt IS NULL"
    with get_conn() as conn:
        return q_one(conn,
            f"SELECT * FROM Orders WHERE OrderID=?{where}", (order_id,))


def create_with_items(user_id: int, total_amount: float,
                      shipping_address: str, customer_name: str,
                      customer_phone: str, payment_method: str,
                      notes: Optional[str], items: list[dict],
                      coupon_code: Optional[str] = None,
                      discount_amount: float = 0) -> int:
    """
    Tạo order + items trong cùng 1 connection.
    items: [{"product_id": int, "quantity": int, "unit_price": float}, ...]

    Giai đoạn 3: thêm coupon_code + discount_amount cho audit trail.
    """
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Orders "
            "(UserID, TotalAmount, Status, PaymentMethod, ShippingAddress, "
            " CustomerName, CustomerPhone, Notes, CouponCode, DiscountAmount) "
            "VALUES (?, ?, 'Pending', ?, ?, ?, ?, ?, ?, ?)",
            (user_id, total_amount, payment_method, shipping_address,
             customer_name, customer_phone, notes,
             coupon_code, discount_amount),
        )
        order_id = last_id(conn, cur)

        for it in items:
            exec_sql(conn,
                "INSERT INTO OrderItems (OrderID, ProductID, Quantity, UnitPrice) "
                "VALUES (?, ?, ?, ?)",
                (order_id, it["product_id"], it["quantity"], it["unit_price"]),
            )
            exec_sql(conn,
                "UPDATE Products SET StockQty=StockQty-? WHERE ProductID=?",
                (it["quantity"], it["product_id"]),
            )

    return order_id


def soft_delete(order_id: int) -> None:
    """Giai đoạn 3 — đánh dấu DeletedAt thay vì DELETE."""
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Orders SET DeletedAt=?, UpdatedAt=? WHERE OrderID=?",
            (datetime.utcnow().isoformat(), datetime.utcnow().isoformat(), order_id))


def update_status(order_id: int, new_status: str) -> None:
    with get_conn() as conn:
        exec_sql(conn,
            "UPDATE Orders SET Status=?, UpdatedAt=? WHERE OrderID=?",
            (new_status, datetime.utcnow().isoformat(), order_id))


def get_items(order_id: int) -> list[dict]:
    with get_conn() as conn:
        return q_all(conn,
            "SELECT oi.*, p.Name AS ProductName, p.ImageURL "
            "FROM OrderItems oi "
            "LEFT JOIN Products p ON oi.ProductID=p.ProductID "
            "WHERE oi.OrderID=?",
            (order_id,))
