"""Add tiered facility ownership, join codes, and district jurisdiction columns.

Revision ID: 0018_facility_and_district_admins
Revises: 0017_feedback_reports
Create Date: 2026-12-20 21:35:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0018_facility_and_district_admins"
down_revision: Union[str, None] = "0017_feedback_reports"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user", sa.Column("jurisdiction_path", sa.String(length=255), nullable=True))
    op.create_index("ix_user_jurisdiction_path", "user", ["jurisdiction_path"])

    with op.batch_alter_table("clinics") as batch_op:
        batch_op.add_column(
            sa.Column("facility_type", sa.String(length=24), nullable=False, server_default="private_opd"),
        )
        batch_op.add_column(sa.Column("state_lgd_code", sa.String(length=4), nullable=True))
        batch_op.add_column(sa.Column("district_name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("jurisdiction_path", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("admin_user_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("join_code", sa.String(length=16), nullable=True))
        batch_op.add_column(
            sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        )
        batch_op.create_index("ix_clinics_district_name", ["district_name"])
        batch_op.create_index("ix_clinics_jurisdiction_path", ["jurisdiction_path"])
        batch_op.create_index("ix_clinics_admin_user_id", ["admin_user_id"])
        batch_op.create_index("ix_clinics_join_code", ["join_code"], unique=True)
        batch_op.create_foreign_key(
            "fk_clinics_admin_user_id", "user", ["admin_user_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    with op.batch_alter_table("clinics") as batch_op:
        batch_op.drop_constraint("fk_clinics_admin_user_id", type_="foreignkey")
        batch_op.drop_index("ix_clinics_join_code")
        batch_op.drop_index("ix_clinics_admin_user_id")
        batch_op.drop_index("ix_clinics_jurisdiction_path")
        batch_op.drop_index("ix_clinics_district_name")
        batch_op.drop_column("is_verified")
        batch_op.drop_column("join_code")
        batch_op.drop_column("admin_user_id")
        batch_op.drop_column("jurisdiction_path")
        batch_op.drop_column("district_name")
        batch_op.drop_column("state_lgd_code")
        batch_op.drop_column("facility_type")

    op.drop_index("ix_user_jurisdiction_path", table_name="user")
    op.drop_column("user", "jurisdiction_path")
