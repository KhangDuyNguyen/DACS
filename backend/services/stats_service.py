"""Stats service — facade cho admin dashboard."""
from __future__ import annotations

from ..repositories import stats_repo


def get_admin_dashboard(days: int = 7) -> dict:
    """Trả tổng users/orders/revenue/products + breakdown daily + recent orders."""
    return stats_repo.get_admin_dashboard(days)
