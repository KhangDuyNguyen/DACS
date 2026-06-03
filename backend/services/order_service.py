"""
Order service — orchestrate orders_repo + products_repo + coupon_service.
Validate stock, calculate total, apply coupon, transactional create.
"""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Request, status

from ..repositories import orders_repo, products_repo
from ..services import audit_service, coupon_service
from ..logger import get_logger

log = get_logger(__name__)


def create_order(user_id: int, items: list[dict], shipping_address: str,
                 customer_name: str, customer_phone: str,
                 payment_method: str, notes: str | None,
                 coupon_code: Optional[str] = None,
                 request: Request | None = None) -> dict:
    """
    items: list[OrderItemIn-like] = [{"product_id", "quantity"}, ...]

    Validate:
      - Mỗi product tồn tại + IsActive=1
      - Stock đủ
      - Giá hiện tại trong DB (anti-tamper từ client)
      - Coupon valid (nếu có)

    Trả về: {order_id, subtotal, discount, total, coupon_code, items_count}
    """
    if not items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Giỏ hàng rỗng")

    subtotal = 0.0
    enriched_items: list[dict] = []

    for it in items:
        pid = it["product_id"] if isinstance(it, dict) else it.product_id
        qty = it["quantity"] if isinstance(it, dict) else it.quantity
        product = products_repo.get_by_id(pid)
        if not product or not product.get("IsActive"):
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                detail=f"Sản phẩm #{pid} không tồn tại hoặc đã ngừng bán",
            )
        if (product.get("StockQty") or 0) < qty:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                detail=f"Sản phẩm '{product['Name']}' không đủ tồn kho",
            )
        unit_price = float(product["Price"])
        subtotal += unit_price * qty
        enriched_items.append({
            "product_id": pid, "quantity": qty, "unit_price": unit_price,
        })

    # ----- Apply coupon (Giai đoạn 3) -----
    coupon_info = coupon_service.apply(coupon_code, subtotal)
    discount = coupon_info["discount_amount"]
    final_total = coupon_info["final_total"]
    applied_code = coupon_info["code"]

    order_id = orders_repo.create_with_items(
        user_id=user_id, total_amount=final_total,
        shipping_address=shipping_address,
        customer_name=customer_name, customer_phone=customer_phone,
        payment_method=payment_method, notes=notes,
        items=enriched_items,
        coupon_code=applied_code, discount_amount=discount,
    )

    # Tăng UsedCount sau khi insert thành công
    if applied_code:
        try:
            coupon_service.consume(applied_code)
        except Exception as e:
            log.warning("Coupon consume failed (non-fatal)",
                        extra={"code": applied_code, "err": repr(e)})

    if request:
        audit_service.log_action(
            "order_create", user_id=user_id, target_type="order",
            target_id=order_id, request=request,
            detail={"total": final_total, "items": len(enriched_items),
                    "coupon": applied_code, "discount": discount},
        )
    log.info("Order created",
             extra={"order_id": order_id, "user_id": user_id,
                    "subtotal": subtotal, "discount": discount, "total": final_total})

    return {
        "order_id": order_id,
        "subtotal": subtotal,
        "discount": discount,
        "total": final_total,
        "coupon_code": applied_code,
        "items_count": len(enriched_items),
    }
