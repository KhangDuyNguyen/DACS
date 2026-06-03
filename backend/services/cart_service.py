"""
Cart sync service (Giai đoạn 5).

Sync rule: "newer wins, no conflict UI".
Khi user login từ thiết bị khác, frontend gửi localStorage cart → server merge:
    - Item có cả 2 → quantity = max(server, client)
    - Item chỉ ở 1 phía → giữ
    - Trả về full server cart sau merge.
"""
from __future__ import annotations

from fastapi import HTTPException, status

from ..repositories import cart_repo, products_repo
from ..logger import get_logger

log = get_logger(__name__)


def get_cart(user_id: int) -> list[dict]:
    return cart_repo.list_by_user(user_id)


def set_item(user_id: int, product_id: int, quantity: int) -> None:
    """Validate product tồn tại + active + đủ stock."""
    if quantity < 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            detail="Số lượng phải >= 0")
    product = products_repo.get_by_id(product_id)
    if not product or not product.get("IsActive"):
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            detail="Sản phẩm không tồn tại")
    if quantity > (product.get("StockQty") or 0):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Sản phẩm '{product['Name']}' chỉ còn {product['StockQty']} sản phẩm",
        )
    cart_repo.upsert(user_id, product_id, quantity)


def remove_item(user_id: int, product_id: int) -> None:
    cart_repo.remove(user_id, product_id)


def clear_cart(user_id: int) -> None:
    cart_repo.clear(user_id)


def sync_with_local(user_id: int, local_items: list[dict]) -> dict:
    """
    Merge local items với server cart.
    local_items: [{"product_id": int, "quantity": int}, ...]

    Rule: max(server, client) cho cùng product_id.
    Trả về full server cart sau merge.
    """
    if not isinstance(local_items, list):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            detail="local_items phải là list")

    server_items = {it["ProductID"]: it for it in cart_repo.list_by_user(user_id)}
    merged_count = 0
    skipped_count = 0

    for it in local_items:
        try:
            pid = int(it.get("product_id"))
            qty = int(it.get("quantity", 1))
        except (TypeError, ValueError):
            skipped_count += 1
            continue

        if pid <= 0 or qty <= 0:
            skipped_count += 1
            continue

        product = products_repo.get_by_id(pid)
        if not product or not product.get("IsActive"):
            skipped_count += 1
            continue

        # Cap theo stock
        max_qty = product.get("StockQty") or 0
        if max_qty <= 0:
            skipped_count += 1
            continue

        existing = server_items.get(pid)
        new_qty = max(qty, existing["Quantity"]) if existing else qty
        new_qty = min(new_qty, max_qty)

        if new_qty != (existing["Quantity"] if existing else 0):
            cart_repo.upsert(user_id, pid, new_qty)
            merged_count += 1

    log.info("Cart sync",
             extra={"user_id": user_id, "merged": merged_count,
                    "skipped": skipped_count})

    return {
        "items": cart_repo.list_by_user(user_id),
        "merged": merged_count,
        "skipped": skipped_count,
    }
