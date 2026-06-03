"""Admin stats — aggregation queries."""
from __future__ import annotations

from datetime import datetime, timedelta

from ..db.conn import get_conn, q_one, q_all
from ..db.dialect import top_clause, date_substr


def get_admin_dashboard(days: int = 7) -> dict:
    """
    Aggregate stats cho /api/admin/stats.
    Chứa: tổng users/orders/revenue/products + revenue daily + recent orders.
    """
    cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
    top_pre, top_suf = top_clause(5)
    d_orders = date_substr("o.CreatedAt")
    d_orders_2 = date_substr("CreatedAt")

    with get_conn() as conn:
        total_users = q_one(conn, "SELECT COUNT(*) AS c FROM Users")["c"]
        new_users   = q_one(conn,
            "SELECT COUNT(*) AS c FROM Users WHERE CreatedAt >= ?", (cutoff,))["c"]
        total_orders = q_one(conn, "SELECT COUNT(*) AS c FROM Orders")["c"]
        new_orders   = q_one(conn,
            "SELECT COUNT(*) AS c FROM Orders WHERE CreatedAt >= ?", (cutoff,))["c"]
        revenue = q_one(conn,
            "SELECT COALESCE(SUM(TotalAmount),0) AS r FROM Orders "
            "WHERE Status != 'Cancelled' AND CreatedAt >= ?",
            (cutoff,))["r"]
        total_products = q_one(conn,
            "SELECT COUNT(*) AS c FROM Products WHERE IsActive=1")["c"]

        revenue_daily = q_all(conn,
            f"SELECT {d_orders_2} AS d, COALESCE(SUM(TotalAmount),0) AS revenue, "
            f"COUNT(*) AS orders "
            f"FROM Orders WHERE Status != 'Cancelled' AND CreatedAt >= ? "
            f"GROUP BY {d_orders_2} ORDER BY d ASC",
            (cutoff,))

        recent_orders = q_all(conn,
            f"SELECT {top_pre}o.OrderID, o.TotalAmount, o.Status, o.CreatedAt, u.Username "
            f"FROM Orders o LEFT JOIN Users u ON o.UserID=u.UserID "
            f"ORDER BY o.CreatedAt DESC{top_suf}")

    return {
        "total_users": total_users,
        "new_users": new_users,
        "total_orders": total_orders,
        "new_orders": new_orders,
        "total_revenue": float(revenue or 0),
        "total_products": total_products,
        "revenue_daily": revenue_daily,
        "recent_orders": recent_orders,
    }
