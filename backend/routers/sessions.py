"""Workout sessions — POST tạo, GET lịch sử."""
from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth.deps import get_current_user
from ..repositories import sessions_repo
from ..services import session_service
from ..schemas.models import SessionIn, ApiResponse

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=ApiResponse)
def create_session(payload: SessionIn, current=Depends(get_current_user)):
    # Giai đoạn 3: pass rep_logs nếu có (frontend gửi từ pose-session)
    rep_logs = None
    if payload.rep_logs:
        rep_logs = [rl.model_dump() for rl in payload.rep_logs]

    data = session_service.create_session(
        user_id=current["user_id"],
        exercise_id=payload.exercise_id,
        total_reps=payload.total_reps,
        avg_form_score=payload.avg_form_score,
        calories_burned=payload.calories_burned,
        duration_minutes=payload.duration_minutes,
        notes=payload.notes,
        rep_logs=rep_logs,
    )
    return ApiResponse(success=True, data=data, message="Đã lưu buổi tập")


@router.get("/{user_id}", response_model=ApiResponse)
def list_sessions(user_id: int,
                  page: int = Query(1, ge=1),
                  size: int = Query(10, ge=1, le=100),
                  current=Depends(get_current_user)):
    if current["user_id"] != user_id and current["role"] != "Admin":
        raise HTTPException(403, "Không thể xem lịch sử của user khác")

    items = sessions_repo.list_by_user(user_id, page=page, size=size)
    total = sessions_repo.count_total_by_user(user_id)
    return ApiResponse(success=True, data={
        "items": items, "total": total, "page": page, "size": size,
    })
