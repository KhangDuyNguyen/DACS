"""Workout Plans endpoints — public list + auth enroll/advance."""
from fastapi import APIRouter, Depends, Request

from ..auth.deps import get_current_user
from ..services import plan_service
from ..schemas.models import ApiResponse

router = APIRouter(prefix="/api/plans", tags=["plans"])


# ----- Public -----
@router.get("", response_model=ApiResponse)
def list_plans():
    return ApiResponse(success=True, data=plan_service.list_plans())


@router.get("/me", response_model=ApiResponse)
def get_my_plan(current=Depends(get_current_user)):
    """Plan đang theo của user. None nếu chưa enroll."""
    plan = plan_service.get_my_plan(current["user_id"])
    return ApiResponse(success=True, data=plan)


@router.get("/{plan_id}", response_model=ApiResponse)
def get_plan_detail(plan_id: int):
    return ApiResponse(success=True, data=plan_service.get_plan_detail(plan_id))


# ----- Auth -----
@router.post("/{plan_id}/enroll", response_model=ApiResponse)
def enroll(plan_id: int, request: Request, current=Depends(get_current_user)):
    data = plan_service.enroll_user(
        user_id=current["user_id"], plan_id=plan_id, request=request,
    )
    return ApiResponse(success=True, data=data, message="Đã tham gia plan")


@router.post("/me/advance", response_model=ApiResponse)
def advance_day(request: Request, current=Depends(get_current_user)):
    data = plan_service.advance_day(user_id=current["user_id"], request=request)
    msg = "🎉 Hoàn thành plan!" if data.get("completed") else "Đã ghi nhận ngày tập"
    return ApiResponse(success=True, data=data, message=msg)
