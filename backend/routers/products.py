"""Products endpoints — list, detail. Public (không auth)."""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from ..repositories import products_repo
from ..schemas.models import ApiResponse

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=ApiResponse)
def list_products(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort: str = Query("newest"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    data = products_repo.list_filtered(
        category=category, search=search, sort=sort, page=page, size=size,
    )
    return ApiResponse(success=True, data=data)


@router.get("/{product_id}", response_model=ApiResponse)
def get_product(product_id: int):
    row = products_repo.get_by_id(product_id)
    if not row:
        raise HTTPException(404, "Không tìm thấy sản phẩm")
    return ApiResponse(success=True, data=row)
