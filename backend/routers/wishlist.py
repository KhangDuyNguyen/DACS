"""Wishlist endpoints — auth required."""
from fastapi import APIRouter, Depends, Request

from ..auth.deps import get_current_user
from ..services import wishlist_service
from ..schemas.models import ApiResponse

router = APIRouter(prefix="/api/wishlist", tags=["wishlist"])


@router.get("", response_model=ApiResponse)
def list_my_wishlist(current=Depends(get_current_user)):
    items = wishlist_service.list_my_wishlist(current["user_id"])
    return ApiResponse(success=True, data={"items": items, "total": len(items)})


@router.post("/{product_id}", response_model=ApiResponse)
def add_to_wishlist(product_id: int, request: Request,
                    current=Depends(get_current_user)):
    added = wishlist_service.add(current["user_id"], product_id, request=request)
    msg = "Đã thêm vào wishlist" if added else "Sản phẩm đã có trong wishlist"
    return ApiResponse(success=True, data={"added": added}, message=msg)


@router.delete("/{product_id}", response_model=ApiResponse)
def remove_from_wishlist(product_id: int, request: Request,
                         current=Depends(get_current_user)):
    wishlist_service.remove(current["user_id"], product_id, request=request)
    return ApiResponse(success=True, message="Đã xoá khỏi wishlist")
