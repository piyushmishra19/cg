"""Add prior-authorization reviewer and evidence diagnostic links.

Revision ID: 20260826_0002
Revises: 20260826_0001
Create Date: 2026-08-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260826_0002"
down_revision: Union[str, None] = "20260826_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    auth_cols = {col["name"] for col in inspector.get_columns("authorizations")}
    evidence_cols = {col["name"] for col in inspector.get_columns("authorization_evidence")}
    if "reviewed_by_user_id" not in auth_cols:
        op.add_column(
            "authorizations",
            sa.Column("reviewed_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_authorizations_reviewed_by_user_id",
            "authorizations",
            "users",
            ["reviewed_by_user_id"],
            ["id"],
        )
    if "diagnostic_order_id" not in evidence_cols:
        op.add_column(
            "authorization_evidence",
            sa.Column("diagnostic_order_id", sa.Uuid(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_auth_evidence_diagnostic_order_id",
            "authorization_evidence",
            "diagnostic_orders",
            ["diagnostic_order_id"],
            ["id"],
        )
    if "diagnostic_test_id" not in evidence_cols:
        op.add_column(
            "authorization_evidence",
            sa.Column("diagnostic_test_id", sa.Uuid(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_auth_evidence_diagnostic_test_id",
            "authorization_evidence",
            "diagnostic_tests",
            ["diagnostic_test_id"],
            ["id"],
        )
    if "report_id" not in evidence_cols:
        op.add_column(
            "authorization_evidence",
            sa.Column("report_id", sa.Uuid(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            "fk_auth_evidence_report_id",
            "authorization_evidence",
            "reports",
            ["report_id"],
            ["id"],
        )


def downgrade() -> None:
    op.drop_constraint("fk_auth_evidence_report_id", "authorization_evidence", type_="foreignkey")
    op.drop_constraint("fk_auth_evidence_diagnostic_test_id", "authorization_evidence", type_="foreignkey")
    op.drop_constraint("fk_auth_evidence_diagnostic_order_id", "authorization_evidence", type_="foreignkey")
    op.drop_constraint("fk_authorizations_reviewed_by_user_id", "authorizations", type_="foreignkey")
    op.drop_column("authorization_evidence", "report_id")
    op.drop_column("authorization_evidence", "diagnostic_test_id")
    op.drop_column("authorization_evidence", "diagnostic_order_id")
    op.drop_column("authorizations", "reviewed_by_user_id")
