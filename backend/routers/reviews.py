"""Reviews endpoints — public list + auth create/update/delete."""
from fastapi import APIRouter, Depends, Request, Query

from ..auth.deps import get_current_user
from ..services import review_service
from ..schemas.models import ReviewIn, ApiResponse

router = APIRouter(tags=["reviews"])


# ----- Public: list reviews của 1 product -----
@router.get("/api/products/{product_id}/reviews", response_model=ApiResponse)
def list_reviews(product_id: int,
                 page: int = Query(1, ge=1),
                 size: int = Query(20, ge=1, le=100)):
    data = review_service.list_for_product(product_id, page=page, size=size)
    return ApiResponse(success=True, data=data)


# ----- Auth: tạo review -----
@router.post("/api/products/{product_id}/reviews", response_model=ApiResponse)
def create_review(product_id: int, payload: ReviewIn, request: Request,
                  current=Depends(get_current_user)):
    rid = review_service.create(
        user_id=current["user_id"], product_id=product_id,
        rating=payload.rating, comment=payload.comment, request=request,
    )
    return ApiResponse(success=True, data={"review_id": rid},
                       message="Đã đăng đánh giá")


# ----- Auth: sửa review (owner hoặc admin) -----
@router.put("/api/reviews/{review_id}", response_model=ApiResponse)
def update_review(review_id: int, payload: ReviewIn, request: Request,
                  current=Depends(get_current_user)):
    review_service.update(
        user_id=current["user_id"], role=current["role"],
        review_id=review_id, rating=payload.rating, comment=payload.comment,
        request=request,
    )
    return ApiResponse(success=True, message="Đã cập nhật đánh giá")


# ----- Auth: xoá review (owner hoặc admin) -----
@router.delete("/api/reviews/{review_id}", response_model=ApiResponse)
def delete_review(review_id: int, request: Request,
                  current=Depends(get_current_user)):
    review_service.delete(
        user_id=current["user_id"], role=current["role"],
        review_id=review_id, request=request,
    )
    return ApiResponse(success=True, message="Đã xoá đánh giá")
