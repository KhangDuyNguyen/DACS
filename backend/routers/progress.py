"""User progress — daily metrics + chart data."""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query

from ..db.conn import get_conn, q_one
from ..auth.deps import get_current_user
from ..repositories import progress_repo
from ..schemas.models import ProgressIn, ApiResponse

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("/{user_id}", response_model=ApiResponse)
def get_progress(user_id: int, days: int = Query(7, ge=1, le=365),
                 current=Depends(get_current_user)):
    if current["user_id"] != user_id and current["role"] != "Admin":
        raise HTTPException(403, "Không thể xem progress của user khác")

    rows = progress_repo.list_by_user_days(user_id, days=days)

    # Aggregate sessions trong khoảng — quick query không cần repo riêng
    cutoff = (datetime.utcnow() - timedelta(days=days)).date().isoformat()
    with get_conn() as conn:
        agg = q_one(conn,
            "SELECT COUNT(*) AS sessions, COALESCE(SUM(CaloriesBurned),0) AS calories, "
            "COALESCE(AVG(AvgFormScore),0) AS avg_score "
            "FROM WorkoutSessions WHERE UserID=? AND StartTime >= ?",
            (user_id, cutoff))
        latest = q_one(conn,
            "SELECT StreakDays FROM UserProgress WHERE UserID=? "
            "ORDER BY RecordDate DESC", (user_id,))

    return ApiResponse(success=True, data={
        "daily": rows,
        "summary": {
            "total_sessions": agg["sessions"] if agg else 0,
            "total_calories": float(agg["calories"]) if agg else 0,
            "avg_form_score": float(agg["avg_score"]) if agg else 0,
            "current_streak": latest["StreakDays"] if latest else 0,
        }
    })


@router.post("/{user_id}", response_model=ApiResponse)
def upsert_progress(user_id: int, payload: ProgressIn,
                    current=Depends(get_current_user)):
    if current["user_id"] != user_id:
        raise HTTPException(403, "Không thể ghi progress cho user khác")

    progress_repo.upsert_today(
        user_id, weight=payload.weight, body_fat=payload.body_fat,
        total_calories=payload.total_calories, workout_count=payload.workout_count,
    )
    return ApiResponse(success=True, message="Đã cập nhật")
