"""Coupon endpoints — validate (auth) + admin CRUD."""
from fastapi import APIRouter, Depends

from ..auth.deps import get_current_user, require_admin
from ..services import coupon_service
from ..repositories import coupons_repo
from ..schemas.models import CouponValidateIn, CouponCreateIn, ApiResponse

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


# ----- User: validate coupon trước khi checkout -----
@router.post("/validate", response_model=ApiResponse)
def validate_coupon(payload: CouponValidateIn, _=Depends(get_current_user)):
    """Trả discount info nếu hợp lệ, 400 nếu invalid/expired/exceeded/min_amount."""
    info = coupon_service.validate(code=payload.code, subtotal=payload.subtotal)
    return ApiResponse(success=True, data=info)


# ----- Admin: list / create / deactivate -----
@router.get("", response_model=ApiResponse)
def list_coupons(_=Depends(require_admin)):
    return ApiResponse(success=True, data=coupons_repo.list_active())


@router.post("", response_model=ApiResponse)
def create_coupon(payload: CouponCreateIn, _=Depends(require_admin)):
    coupons_repo.create(
        code=payload.code, discount_percent=payload.discount_percent,
        min_amount=payload.min_amount, expires_at=payload.expires_at,
        max_uses=payload.max_uses,
    )
    return ApiResponse(success=True, data={"code": payload.code.upper()},
                       message="Đã tạo coupon")


@router.delete("/{code}", response_model=ApiResponse)
def deactivate_coupon(code: str, _=Depends(require_admin)):
    coupons_repo.deactivate(code)
    return ApiResponse(success=True, message="Đã vô hiệu hoá coupon")
