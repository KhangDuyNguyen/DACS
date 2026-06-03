"""Users repository — SQL queries cho bảng Users."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from ..db.conn import get_conn, q_one, exec_sql, last_id
from ..db.dialect import latest_one_clause


# ============================================================================
# READ
# ============================================================================
def find_by_email(email: str) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Users WHERE Email=?", (email,))


def find_active_by_email(email: str) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Users WHERE Email=? AND IsActive=1", (email,))


def find_by_username(username: str) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Users WHERE Username=?", (username,))


def find_by_id(user_id: int) -> Optional[dict]:
    with get_conn() as conn:
        return q_one(conn, "SELECT * FROM Users WHERE UserID=?", (user_id,))


def get_profile(user_id: int) -> Optional[dict]:
    """Profile fields cho /api/auth/me — KHÔNG bao gồm PasswordHash.

    Giai đoạn 3: thêm CurrentWeight (cache để tránh subquery UserProgress).
    """
    with get_conn() as conn:
        return q_one(conn, """
            SELECT UserID, Username, Email, Role, FullName, AvatarURL,
                   Height, DateOfBirth, Gender, CurrentWeight, CreatedAt
            FROM Users WHERE UserID=?
        """, (user_id,))


def get_latest_weight(user_id: int) -> Optional[dict]:
    """
    Lấy {Weight, BodyFat, RecordDate} mới nhất từ UserProgress.
    Dùng cho /me hiển thị cân nặng hiện tại.
    """
    top_pre, top_suf = latest_one_clause()
    sql = (
        f"SELECT {top_pre}Weight, BodyFat, RecordDate FROM UserProgress "
        f"WHERE UserID=? AND Weight IS NOT NULL "
        f"ORDER BY RecordDate DESC{top_suf}"
    )
    with get_conn() as conn:
        return q_one(conn, sql, (user_id,))


# ============================================================================
# WRITE
# ============================================================================
def create(username: str, email: str, password_hash: str, full_name: Optional[str]) -> int:
    """Insert user mới. Return user_id."""
    with get_conn() as conn:
        cur = exec_sql(conn,
            "INSERT INTO Users (Username, Email, PasswordHash, Role, FullName) "
            "VALUES (?, ?, ?, 'User', ?)",
            (username, email, password_hash, full_name or username),
        )
        return last_id(conn, cur)


def update_password(user_id: int, password_hash: str) -> None:
    with get_conn() as conn:
        exec_sql(conn, "UPDATE Users SET PasswordHash=? WHERE UserID=?",
                 (password_hash, user_id))


def set_last_login(user_id: int) -> None:
    with get_conn() as conn:
        exec_sql(conn, "UPDATE Users SET LastLogin=? WHERE UserID=?",
                 (datetime.utcnow().isoformat(), user_id))


def update_profile_fields(user_id: int, fields: dict) -> None:
    """
    Update các field tuỳ chọn. Skip field None.
    fields ví dụ: {"FullName": "X", "Height": 175.0, "Gender": "Male"}
    """
    if not fields:
        return
    sets = []
    values: list = []
    for col, val in fields.items():
        sets.append(f"{col}=?")
        values.append(val)
    values.append(user_id)
    with get_conn() as conn:
        exec_sql(conn,
                 f"UPDATE Users SET {', '.join(sets)} WHERE UserID=?",
                 tuple(values))
