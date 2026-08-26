"""Add diagnostic QR expiry and report file metadata columns.

Revision ID: 20260826_0001
Revises:
Create Date: 2026-08-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260826_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    order_cols = {col["name"] for col in inspector.get_columns("diagnostic_orders")}
    report_cols = {col["name"] for col in inspector.get_columns("reports")}
    if "qr_expires_at" not in order_cols:
        op.add_column("diagnostic_orders", sa.Column("qr_expires_at", sa.DateTime(timezone=True), nullable=True))
    if "content_type" not in report_cols:
        op.add_column("reports", sa.Column("content_type", sa.String(length=120), nullable=True))
    if "file_size_bytes" not in report_cols:
        op.add_column("reports", sa.Column("file_size_bytes", sa.Integer(), nullable=True))
    if bind.dialect.name == "postgresql":
        op.execute(
            "UPDATE diagnostic_orders SET qr_expires_at = NOW() + INTERVAL '72 hours' WHERE qr_expires_at IS NULL"
        )
    else:
        op.execute("UPDATE diagnostic_orders SET qr_expires_at = DATETIME('now', '+72 hours') WHERE qr_expires_at IS NULL")


def downgrade() -> None:
    op.drop_column("reports", "file_size_bytes")
    op.drop_column("reports", "content_type")
    op.drop_column("diagnostic_orders", "qr_expires_at")
