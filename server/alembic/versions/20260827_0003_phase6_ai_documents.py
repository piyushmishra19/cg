"""Add AI document and chunk tables for RAG storage.

Revision ID: 20260827_0003
Revises: 20260826_0002
Create Date: 2026-08-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260827_0003"
down_revision: Union[str, None] = "20260826_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "ai_documents" not in tables:
        op.create_table(
            "ai_documents",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("source_type", sa.String(80), nullable=False),
            sa.Column("source_id", sa.String(80), nullable=True),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("extra_metadata", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint("source_type", "source_id", name="uq_ai_documents_source"),
        )
    if "ai_chunks" not in tables:
        op.create_table(
            "ai_chunks",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("document_id", sa.Uuid(as_uuid=True), sa.ForeignKey("ai_documents.id"), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("embedding", sa.JSON(), nullable=True),
            sa.Column("extra_metadata", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table("ai_chunks")
    op.drop_table("ai_documents")
