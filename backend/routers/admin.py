"""Admin endpoints — products CRUD, orders mgmt, stats. Gọi services + repos."""
from fastapi import APIRouter, Depends, HTTPException, Request

from ..auth.deps import require_admin
from ..repositories import products_repo, orders_repo
from ..services import stats_service, audit_service
from ..schemas.models import ProductIn, OrderStatusIn, ApiResponse

router = APIRouter(prefix="/api/admin", tags=["admin"])


# ============================================================================
# PRODUCTS CRUD
# ============================================================================
@router.post("/products", response_model=ApiResponse)
def create_product(request: Request, payload: ProductIn, current=Depends(require_admin)):
    pid = products_repo.create(
        name=payload.name, category=payload.category, price=payload.price,
        original_price=payload.original_price, stock_qty=payload.stock_qty,
        description=payload.description, image_url=payload.image_url,
    )
    audit_service.log_action(
        "admin_create_product", user_id=current["user_id"],
        target_type="product", target_id=pid, request=request,
        detail={"name": payload.name, "price": payload.price},
    )
    return ApiResponse(success=True, data={"product_id": pid}, message="Đã tạo sản phẩm")


@router.put("/products/{product_id}", response_model=ApiResponse)
def update_product(request: Request, product_id: int, payload: ProductIn,
                   current=Depends(require_admin)):
    if not products_repo.get_by_id(product_id):
        raise HTTPException(404, "Không tìm thấy sản phẩm")

    products_repo.update(
        product_id=product_id, name=payload.name, category=payload.category,
        price=payload.price, original_price=payload.original_price,
        stock_qty=payload.stock_qty, description=payload.description,
        image_url=payload.image_url,
    )
    audit_service.log_action(
        "admin_update_product", user_id=current["user_id"],
        target_type="product", target_id=product_id, request=request,
        detail={"name": payload.name, "price": payload.price},
    )
    return ApiResponse(success=True, message="Đã cập nhật")


@router.delete("/products/{product_id}", response_model=ApiResponse)
def delete_product(request: Request, product_id: int, current=Depends(require_admin)):
    products_repo.soft_delete(product_id)
    audit_service.log_action(
        "admin_delete_product", user_id=current["user_id"],
        target_type="product", target_id=product_id, request=request,
    )
    return ApiResponse(success=True, message="Đã xóa")


# ============================================================================
# ORDERS
# ============================================================================
@router.get("/orders", response_model=ApiResponse)
def list_all_orders(_=Depends(require_admin), status: str | None = None):
    rows = orders_repo.list_all(status=status)
    return ApiResponse(success=True, data=rows)


@router.put("/orders/{order_id}", response_model=ApiResponse)
def update_order_status(request: Request, order_id: int, payload: OrderStatusIn,
                        current=Depends(require_admin)):
    valid = {"Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"}
    if payload.status not in valid:
        raise HTTPException(400, f"Trạng thái không hợp lệ. Cho phép: {valid}")
    if not orders_repo.get_by_id(order_id):
        raise HTTPException(404, "Không tìm thấy đơn hàng")

    orders_repo.update_status(order_id, payload.status)
    audit_service.log_action(
        "admin_update_order_status", user_id=current["user_id"],
        target_type="order", target_id=order_id, request=request,
        detail={"new_status": payload.status},
    )
    return ApiResponse(success=True, message="Đã cập nhật trạng thái")


# ============================================================================
# STATS
# ============================================================================
@router.get("/stats", response_model=ApiResponse)
def get_stats(_=Depends(require_admin), days: int = 7):
    return ApiResponse(success=True, data=stats_service.get_admin_dashboard(days))
