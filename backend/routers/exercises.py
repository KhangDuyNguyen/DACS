"""Exercises endpoints."""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from ..repositories import exercises_repo
from ..schemas.models import ApiResponse

router = APIRouter(prefix="/api/exercises", tags=["exercises"])


@router.get("", response_model=ApiResponse)
def list_exercises(
    category: Optional[str] = Query(None),
    difficulty: Optional[int] = Query(None, ge=1, le=5),
    search: Optional[str] = Query(None),
    sort: str = Query("name_asc"),
):
    # Note: difficulty filter chưa có trong repo helper — vẫn handle inline
    # qua list_filtered + filter sau cho gọn (dataset nhỏ).
    data = exercises_repo.list_filtered(
        category=category, search=search, sort=sort, page=1, size=200,
    )
    items = data["items"]
    if difficulty:
        items = [r for r in items if r.get("DifficultyLevel") == difficulty]
    return ApiResponse(success=True, data=items, message=f"{len(items)} bài tập")


@router.get("/{exercise_id}", response_model=ApiResponse)
def get_exercise(exercise_id: int):
    row = exercises_repo.get_by_id(exercise_id)
    if not row:
        raise HTTPException(404, "Không tìm thấy bài tập")
    return ApiResponse(success=True, data=row)
