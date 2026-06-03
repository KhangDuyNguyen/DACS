"""Wishlist service — thin wrapper validate + audit."""
from __future__ import annotations

from fastapi import HTTPException, Request, status

from ..repositories import wishlists_repo, products_repo
from ..services import audit_service
from ..logger import get_logger

log = get_logger(__name__)


def list_my_wishlist(user_id: int) -> list[dict]:
    return wishlists_repo.list_by_user(user_id)


def add(user_id: int, product_id: int, request: Request) -> bool:
    """Trả True nếu đã thêm mới, False nếu đã có sẵn."""
    if not products_repo.get_by_id(product_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Sản phẩm không tồn tại")
    added = wishlists_repo.add(user_id, product_id)
    if added:
        audit_service.log_action(
            "wishlist_add", user_id=user_id, target_type="product",
            target_id=product_id, request=request,
        )
    return added


def remove(user_id: int, product_id: int, request: Request) -> None:
    wishlists_repo.remove(user_id, product_id)
    audit_service.log_action(
        "wishlist_remove", user_id=user_id, target_type="product",
        target_id=product_id, request=request,
    )
