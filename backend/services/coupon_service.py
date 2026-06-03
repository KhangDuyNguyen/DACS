"""
Coupon service — validate + apply discount.

Validation rules:
    - Coupon tồn tại + IsActive
    - Chưa hết hạn (ExpiresAt > now hoặc NULL)
    - Chưa exceed MaxUses (UsedCount < MaxUses hoặc MaxUses NULL)
    - Subtotal >= MinAmount
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status

from ..repositories import coupons_repo
from ..logger import get_logger

log = get_logger(__name__)


def validate(code: str, subtotal: float) -> dict:
    """
    Trả về {"code", "discount_percent", "discount_amount", "final_total"}.
    Raise HTTPException 400 nếu invalid.
    """
    coupon = coupons_repo.find_by_code(code)
    if not coupon:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Mã giảm giá không tồn tại")
    if not coupon.get("IsActive"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Mã giảm giá đã bị vô hiệu hoá")

    # Hết hạn
    expires = coupon.get("ExpiresAt")
    if expires:
        try:
            exp_dt = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > exp_dt:
                raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                    detail="Mã giảm giá đã hết hạn")
        except ValueError:
            pass  # expires_at format lạ — bỏ qua check

    # Hết lượt dùng
    max_uses = coupon.get("MaxUses")
    used = coupon.get("UsedCount") or 0
    if max_uses is not None and used >= max_uses:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            detail="Mã giảm giá đã hết lượt sử dụng")

    # Min amount
    min_amount = float(coupon.get("MinAmount") or 0)
    if subtotal < min_amount:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Đơn tối thiểu {int(min_amount):,}đ để dùng mã này",
        )

    # OK — tính discount
    pct = int(coupon["DiscountPercent"])
    discount = round(subtotal * pct / 100, 0)
    final_total = max(0, subtotal - discount)

    return {
        "code": coupon["Code"],
        "discount_percent": pct,
        "discount_amount": float(discount),
        "final_total": float(final_total),
        "min_amount": min_amount,
    }


def apply(code: Optional[str], subtotal: float) -> dict:
    """
    Apply coupon nếu có code (idempotent — gọi từ order_service).
    Trả {"discount_amount", "final_total", "code"}. Code=None nếu không apply.
    """
    if not code:
        return {"discount_amount": 0.0, "final_total": float(subtotal), "code": None}
    info = validate(code, subtotal)
    return {
        "discount_amount": info["discount_amount"],
        "final_total": info["final_total"],
        "code": info["code"],
    }


def consume(code: str) -> None:
    """Tăng UsedCount sau khi order create thành công."""
    coupons_repo.increment_used(code)
    log.info("Coupon consumed", extra={"code": code})
