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

    op.add_column(
        "clinics",
        sa.Column("facility_type", sa.String(length=24), nullable=False, server_default="private_opd"),
    )
    op.add_column("clinics", sa.Column("state_lgd_code", sa.String(length=4), nullable=True))
    op.add_column("clinics", sa.Column("district_name", sa.String(length=100), nullable=True))
    op.add_column("clinics", sa.Column("jurisdiction_path", sa.String(length=255), nullable=True))
    op.add_column("clinics", sa.Column("admin_user_id", sa.String(length=36), nullable=True))
    op.add_column("clinics", sa.Column("join_code", sa.String(length=16), nullable=True))
    op.add_column(
        "clinics",
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index("ix_clinics_district_name", "clinics", ["district_name"])
    op.create_index("ix_clinics_jurisdiction_path", "clinics", ["jurisdiction_path"])
    op.create_index("ix_clinics_admin_user_id", "clinics", ["admin_user_id"])
    op.create_index("ix_clinics_join_code", "clinics", ["join_code"], unique=True)
    op.create_foreign_key(
        "fk_clinics_admin_user_id", "clinics", "user", ["admin_user_id"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint("fk_clinics_admin_user_id", "clinics", type_="foreignkey")
    op.drop_index("ix_clinics_join_code", table_name="clinics")
    op.drop_index("ix_clinics_admin_user_id", table_name="clinics")
    op.drop_index("ix_clinics_jurisdiction_path", table_name="clinics")
    op.drop_index("ix_clinics_district_name", table_name="clinics")
    op.drop_column("clinics", "is_verified")
    op.drop_column("clinics", "join_code")
    op.drop_column("clinics", "admin_user_id")
    op.drop_column("clinics", "jurisdiction_path")
    op.drop_column("clinics", "district_name")
    op.drop_column("clinics", "state_lgd_code")
    op.drop_column("clinics", "facility_type")

    op.drop_index("ix_user_jurisdiction_path", table_name="user")
    op.drop_column("user", "jurisdiction_path")
