"""
Review service — orchestrate reviews_repo + audit.
Validate ownership trước update/delete.
"""
from __future__ import annotations

from typing import Optional

from fastapi import HTTPException, Request, status

from ..repositories import reviews_repo, products_repo
from ..services import audit_service
from ..logger import get_logger

log = get_logger(__name__)


def list_for_product(product_id: int, page: int = 1, size: int = 20) -> dict:
    """Public — không yêu cầu auth."""
    if not products_repo.get_by_id(product_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Sản phẩm không tồn tại")
    return reviews_repo.list_by_product(product_id, page=page, size=size)


def create(user_id: int, product_id: int, rating: int,
           comment: Optional[str], request: Request) -> int:
    if not products_repo.get_by_id(product_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Sản phẩm không tồn tại")
    if reviews_repo.find_by_user_product(user_id, product_id):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Bạn đã đánh giá sản phẩm này rồi. Sửa review thay vì tạo mới.",
        )
    rid = reviews_repo.create(user_id, product_id, rating, comment)
    audit_service.log_action(
        "review_create", user_id=user_id, target_type="review", target_id=rid,
        request=request, detail={"product_id": product_id, "rating": rating},
    )
    log.info("Review created", extra={"review_id": rid, "user_id": user_id})
    return rid


def update(user_id: int, role: str, review_id: int, rating: int,
           comment: Optional[str], request: Request) -> None:
    review = reviews_repo.find_by_id(review_id)
    if not review:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Review không tồn tại")
    if review["UserID"] != user_id and role != "Admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            detail="Không thể sửa review của người khác")
    reviews_repo.update(review_id, rating, comment)
    audit_service.log_action(
        "review_update", user_id=user_id, target_type="review", target_id=review_id,
        request=request, detail={"rating": rating},
    )


def delete(user_id: int, role: str, review_id: int, request: Request) -> None:
    review = reviews_repo.find_by_id(review_id)
    if not review:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Review không tồn tại")
    if review["UserID"] != user_id and role != "Admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            detail="Không thể xoá review của người khác")
    reviews_repo.delete(review_id)
    audit_service.log_action(
        "review_delete", user_id=user_id, target_type="review", target_id=review_id,
        request=request,
    )
