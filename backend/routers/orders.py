"""Orders endpoints — create order, get history. Thin wrapper qua order_service."""
from fastapi import APIRouter, Depends, HTTPException, Request

from ..auth.deps import get_current_user
from ..repositories import orders_repo
from ..services import order_service
from ..schemas.models import OrderIn, ApiResponse

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=ApiResponse)
def create_order(request: Request, payload: OrderIn,
                 current=Depends(get_current_user)):
    items = [{"product_id": it.product_id, "quantity": it.quantity}
             for it in payload.items]
    data = order_service.create_order(
        user_id=current["user_id"],
        items=items,
        shipping_address=payload.shipping_address,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        payment_method=payload.payment_method,
        notes=payload.notes,
        coupon_code=payload.coupon_code,    # Giai đoạn 3
        request=request,
    )
    return ApiResponse(success=True, data=data, message="Đặt hàng thành công")


@router.get("/{user_id}", response_model=ApiResponse)
def list_orders(user_id: int, current=Depends(get_current_user)):
    if current["user_id"] != user_id and current["role"] != "Admin":
        raise HTTPException(403, "Không thể xem đơn của user khác")

    orders = orders_repo.list_by_user(user_id)
    for o in orders:
        o["items"] = orders_repo.get_items(o["OrderID"])
    return ApiResponse(success=True, data=orders)
