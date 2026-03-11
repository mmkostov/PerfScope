"""Initial schema

Revision ID: 20260310_0001
Revises: 
Create Date: 2026-03-10 11:10:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20260310_0001"
down_revision = None
branch_labels = None
depends_on = None


check_status_enum = postgresql.ENUM("pending", "running", "done", "failed", name="check_status", create_type=False)


def upgrade() -> None:
    check_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "checks",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("submitted_url", sa.Text(), nullable=False),
        sa.Column("normalized_url", sa.Text(), nullable=False),
        sa.Column("status", check_status_enum, nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )

    op.create_index("ix_checks_status_created_at", "checks", ["status", "created_at"])
    op.create_index("ix_checks_created_at", "checks", ["created_at"])
    op.create_index("ix_checks_normalized_url", "checks", ["normalized_url"])

    op.create_table(
        "check_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(length=36), sa.ForeignKey("checks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("final_url", sa.Text(), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("content_length", sa.Integer(), nullable=True),
        sa.Column("redirect_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tls_version", sa.String(length=32), nullable=True),
        sa.Column("server_header", sa.String(length=256), nullable=True),
        sa.Column("raw_headers", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("check_id", name="uq_check_results_check_id"),
    )

    op.create_index("ix_check_results_checked_at", "check_results", ["checked_at"])
    op.create_index("ix_check_results_status_code", "check_results", ["status_code"])


def downgrade() -> None:
    op.drop_index("ix_check_results_status_code", table_name="check_results")
    op.drop_index("ix_check_results_checked_at", table_name="check_results")
    op.drop_table("check_results")

    op.drop_index("ix_checks_normalized_url", table_name="checks")
    op.drop_index("ix_checks_created_at", table_name="checks")
    op.drop_index("ix_checks_status_created_at", table_name="checks")
    op.drop_table("checks")

    check_status_enum.drop(op.get_bind(), checkfirst=True)
