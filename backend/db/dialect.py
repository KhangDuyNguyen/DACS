"""
SQL dialect adapter (Giai đoạn 2).

Gom toàn bộ SQL khác biệt giữa SQLite (test) và SQL Server (production)
vào 1 chỗ duy nhất. Repositories và routers chỉ import từ đây.

Ví dụ:
    from backend.db.dialect import paginate, latest_one_clause, date_substr

    sql = paginate(
        "SELECT * FROM Products WHERE IsActive=1",
        page=1, size=20, order_by="CreatedAt DESC",
    )
"""
from __future__ import annotations

from .conn import USE_SQLITE


def is_sqlite() -> bool:
    """Trả True nếu đang chạy SQLite (test mode hoặc thiếu pyodbc)."""
    return USE_SQLITE


# ---------------------------------------------------------------------------
# LIMIT / TOP
# ---------------------------------------------------------------------------
def top_clause(n: int) -> tuple[str, str]:
    """
    Trả (prefix, suffix) cho query lấy top N row, đặt trước SELECT (TOP) hoặc cuối (LIMIT).

    SQLite:    "SELECT * FROM X ORDER BY ?" + " LIMIT N"
    SQL Server:"SELECT TOP N * FROM X ORDER BY ?"
    """
    if USE_SQLITE:
        return ("", f" LIMIT {n}")
    return (f"TOP {n} ", "")


def latest_one_clause() -> tuple[str, str]:
    """Shortcut top_clause(1) — phổ biến cho 'lấy bản ghi mới nhất'."""
    return top_clause(1)


# ---------------------------------------------------------------------------
# Date extraction (DATE từ DATETIME)
# ---------------------------------------------------------------------------
def date_substr(col: str) -> str:
    """
    Lấy YYYY-MM-DD từ datetime column — hoạt động trên cả SQLite & SQL Server.
    Dùng trong GROUP BY cho aggregation theo ngày.
    """
    return f"substr({col}, 1, 10)" if USE_SQLITE else f"CONVERT(VARCHAR(10), {col}, 23)"


# ---------------------------------------------------------------------------
# Pagination — phân trang
# ---------------------------------------------------------------------------
def paginate(base_sql: str, page: int, size: int, order_by: str = "1") -> str:
    """
    Wrap base_sql với pagination tương thích SQLite & SQL Server (2012+).

    Args:
        base_sql:  SELECT statement KHÔNG có ORDER BY (sẽ tự thêm)
        page:      1-indexed
        size:      page size
        order_by:  cột để sort (vd "CreatedAt DESC")

    Returns:
        SQL hoàn chỉnh có ORDER BY + LIMIT/OFFSET
    """
    page = max(1, int(page or 1))
    size = max(1, int(size or 10))
    offset = (page - 1) * size
    if USE_SQLITE:
        return f"{base_sql} ORDER BY {order_by} LIMIT {size} OFFSET {offset}"
    return f"{base_sql} ORDER BY {order_by} OFFSET {offset} ROWS FETCH NEXT {size} ROWS ONLY"


# ---------------------------------------------------------------------------
# UTC now — tương thích cả 2
# ---------------------------------------------------------------------------
def utc_now_iso() -> str:
    """ISO timestamp UTC. SQLite/SQL Server đều accept TEXT."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
