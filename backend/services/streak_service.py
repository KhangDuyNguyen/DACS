"""
Streak service — đếm ngày tập liên tiếp từ WorkoutSessions.

Logic:
    - Lấy danh sách distinct dates có session (DESC).
    - Bắt đầu từ today (nếu có session hôm nay) HOẶC yesterday (nếu chưa tập hôm nay
      vẫn còn cơ hội — không reset streak).
    - Đếm ngày liên tiếp; dừng khi gặp gap > 1 ngày.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from ..db.conn import get_conn, q_all
from ..db.dialect import date_substr


def compute_streak(user_id: int, today: date | None = None) -> int:
    """
    Trả số ngày liên tiếp tập (≥0).
    `today` chỉ dùng để test; mặc định là hôm nay UTC.
    """
    if today is None:
        today = datetime.utcnow().date()

    d_expr = date_substr("StartTime")
    sql = (
        f"SELECT DISTINCT {d_expr} AS d FROM WorkoutSessions "
        f"WHERE UserID=? AND DeletedAt IS NULL "
        f"ORDER BY d DESC"
    )
    with get_conn() as conn:
        rows = q_all(conn, sql, (user_id,))

    if not rows:
        return 0

    # Parse dates
    session_dates = []
    for r in rows:
        try:
            session_dates.append(date.fromisoformat(r["d"][:10]))
        except (ValueError, TypeError):
            continue
    if not session_dates:
        return 0

    # Cho phép start từ today HOẶC yesterday (grace period)
    most_recent = session_dates[0]
    delta = (today - most_recent).days
    if delta > 1:
        return 0  # đã skip > 1 ngày → reset

    # Đếm ngày liên tiếp
    streak = 1
    expected = most_recent - timedelta(days=1)
    for d in session_dates[1:]:
        if d == expected:
            streak += 1
            expected = d - timedelta(days=1)
        elif d == expected + timedelta(days=1):
            # Cùng ngày streak gốc — bỏ qua duplicate (DISTINCT đã handle nhưng phòng hờ)
            continue
        else:
            break
    return streak
