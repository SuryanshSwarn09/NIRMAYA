"""Create feedback_reports table for pilot tester bug reports and suggestions.

Revision ID: 0017_feedback_reports
Revises: 0016_notifications_files_resets
Create Date: 2026-12-17 11:55:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0017_feedback_reports"
down_revision: Union[str, None] = "0016_notifications_files_resets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "feedback_reports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="bug"),
        sa.Column("message", sa.String(length=2000), nullable=False),
        sa.Column("page_path", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feedback_reports_user_id", "feedback_reports", ["user_id"])
    op.create_index("ix_feedback_reports_created_at", "feedback_reports", ["created_at"])


def downgrade() -> None:
    op.drop_table("feedback_reports")
