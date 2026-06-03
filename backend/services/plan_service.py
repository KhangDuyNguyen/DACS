"""Workout plans service (Giai đoạn 4)."""
from __future__ import annotations

from fastapi import HTTPException, Request, status

from ..repositories import plans_repo
from ..services import audit_service
from ..logger import get_logger

log = get_logger(__name__)


def list_plans() -> list[dict]:
    return plans_repo.list_active_plans()


def get_plan_detail(plan_id: int) -> dict:
    plan = plans_repo.get_plan_with_exercises(plan_id)
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan không tồn tại")
    return plan


def get_my_plan(user_id: int) -> dict | None:
    """Trả plan đang theo (Completed=0). None nếu chưa enroll."""
    return plans_repo.get_user_active_plan(user_id)


def enroll_user(user_id: int, plan_id: int, request: Request) -> dict:
    """
    Enroll user vào plan. Constraint:
    - Plan phải tồn tại + IsActive
    - User chưa enroll plan này (cùng plan_id) — kể cả completed
    - User chưa có plan active khác đang chạy
    """
    plan = plans_repo.get_plan_with_exercises(plan_id)
    if not plan or not plan.get("IsActive"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Plan không tồn tại hoặc đã ngừng")

    existing = plans_repo.find_user_plan(user_id, plan_id)
    if existing:
        if existing.get("Completed"):
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail="Bạn đã hoàn thành plan này. Chọn plan khác để thử thách tiếp.",
            )
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Bạn đã đang theo plan này",
        )

    # Có plan active khác đang chạy?
    active = plans_repo.get_user_active_plan(user_id)
    if active:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Bạn đang theo plan '{active['Name']}'. Hoàn thành hoặc bỏ trước khi chọn plan mới.",
        )

    plans_repo.enroll(user_id, plan_id)
    audit_service.log_action(
        "plan_enroll", user_id=user_id, target_type="plan", target_id=plan_id,
        request=request,
    )
    log.info("User enrolled plan",
             extra={"user_id": user_id, "plan_id": plan_id})
    return {"plan_id": plan_id, "current_day": 1}


def advance_day(user_id: int, request: Request) -> dict:
    """
    Tăng current_day +1. Nếu reach duration_weeks * 7 → mark Completed=1.
    """
    active = plans_repo.get_user_active_plan(user_id)
    if not active:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Bạn chưa enroll plan nào",
        )

    plan_id = active["PlanID"]
    new_day = active["CurrentDay"] + 1
    total_days = active["DurationWeeks"] * 7

    if new_day > total_days:
        plans_repo.mark_completed(user_id, plan_id)
        audit_service.log_action(
            "plan_complete", user_id=user_id, target_type="plan",
            target_id=plan_id, request=request,
        )
        log.info("Plan completed",
                 extra={"user_id": user_id, "plan_id": plan_id})
        return {"plan_id": plan_id, "current_day": total_days,
                "completed": True, "total_days": total_days}

    plans_repo.update_current_day(user_id, plan_id, new_day)
    return {"plan_id": plan_id, "current_day": new_day,
            "completed": False, "total_days": total_days}
