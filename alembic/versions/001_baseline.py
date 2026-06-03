"""baseline schema (Giai đoạn 1+2)

Revision ID: 001_baseline
Revises:
Create Date: 2026-01-15 00:00:00

Baseline migration — KHÔNG chạy upgrade trên DB đã có (vì schema đã tồn tại từ
`database/schema.sql`). Migration này chỉ dùng để mark version điểm xuất phát.

Apply lần đầu trên prod:
    1. Chạy `database/schema.sql` qua sqlcmd (đã include schema 001 + 002 + 003).
    2. Sau đó chạy `alembic stamp head` để mark đã upgrade tới migration mới nhất.
    3. Migrations sau (003+) sẽ áp incrementally bằng `alembic upgrade head`.
"""
from __future__ import annotations
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No-op — schema đã được tạo từ database/schema.sql."""
    pass


def downgrade() -> None:
    """KHÔNG cho phép downgrade baseline (sẽ drop hết DB)."""
    raise NotImplementedError(
        "Baseline migration không hỗ trợ downgrade. "
        "Drop database và rebuild từ schema.sql nếu cần."
    )
