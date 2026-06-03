"""Giai đoạn 5 — CartItems table cho server-side sync

Revision ID: 003_phase5_cart
Revises: 002_phase3_tables
Create Date: 2026-02-15 00:00:00
"""
from __future__ import annotations
from typing import Sequence, Union

from alembic import op


revision: str = "003_phase5_cart"
down_revision: Union[str, None] = "002_phase3_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE CartItems (
            UserID    INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
            ProductID INT NOT NULL FOREIGN KEY REFERENCES Products(ProductID) ON DELETE CASCADE,
            Quantity  INT NOT NULL CHECK(Quantity > 0),
            AddedAt   DATETIME2 DEFAULT SYSUTCDATETIME(),
            UpdatedAt DATETIME2 DEFAULT SYSUTCDATETIME(),
            PRIMARY KEY(UserID, ProductID)
        )
    """)
    op.execute("CREATE INDEX IX_Cart_User ON CartItems(UserID, UpdatedAt DESC)")


def downgrade() -> None:
    op.execute("DROP INDEX IX_Cart_User ON CartItems")
    op.execute("DROP TABLE CartItems")
