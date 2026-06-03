"""
Cart endpoints (Giai đoạn 5).

Server-side cart per user:
    GET    /api/cart                — list items
    POST   /api/cart/sync           — merge với localStorage (newer wins)
    PUT    /api/cart/{product_id}   — set quantity
    DELETE /api/cart/{product_id}   — remove
    DELETE /api/cart                — clear hết

Guest user (chưa login) vẫn dùng localStorage thuần — không gọi router này.
"""
from fastapi import APIRouter, Depends

from ..auth.deps import get_current_user
from ..services import cart_service
from ..schemas.models import CartSyncIn, CartItemUpdateIn, ApiResponse

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=ApiResponse)
def get_my_cart(current=Depends(get_current_user)):
    items = cart_service.get_cart(current["user_id"])
    return ApiResponse(success=True, data={"items": items, "total": len(items)})


@router.post("/sync", response_model=ApiResponse)
def sync_cart(payload: CartSyncIn, current=Depends(get_current_user)):
    """Merge localStorage cart với server cart. Trả về full server cart sau merge."""
    local = [{"product_id": it.product_id, "quantity": it.quantity}
             for it in payload.items]
    result = cart_service.sync_with_local(current["user_id"], local)
    return ApiResponse(success=True, data=result, message="Đã đồng bộ giỏ hàng")


@router.put("/{product_id}", response_model=ApiResponse)
def set_quantity(product_id: int, payload: CartItemUpdateIn,
                 current=Depends(get_current_user)):
    """quantity=0 → remove."""
    if payload.quantity == 0:
        cart_service.remove_item(current["user_id"], product_id)
        return ApiResponse(success=True, message="Đã xoá khỏi giỏ")
    cart_service.set_item(current["user_id"], product_id, payload.quantity)
    return ApiResponse(success=True, data={"product_id": product_id,
                                            "quantity": payload.quantity})


@router.delete("/{product_id}", response_model=ApiResponse)
def remove_item(product_id: int, current=Depends(get_current_user)):
    cart_service.remove_item(current["user_id"], product_id)
    return ApiResponse(success=True, message="Đã xoá khỏi giỏ")


@router.delete("", response_model=ApiResponse)
def clear_cart(current=Depends(get_current_user)):
    cart_service.clear_cart(current["user_id"])
    return ApiResponse(success=True, message="Đã xoá toàn bộ giỏ")
