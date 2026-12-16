"""Add user password_hash column and pharmacy_facility table.

Revision ID: 0013_manual_auth_and_pharmacy
Revises: 0012_governance_proxy_tables
Create Date: 2026-12-15 17:05:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0013_manual_auth_and_pharmacy"
down_revision: Union[str, None] = "0012_governance_proxy_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user", sa.Column("password_hash", sa.String(length=255), nullable=True))

    op.create_table(
        "pharmacy_facility",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("pharmacy_name", sa.String(length=255), nullable=False),
        sa.Column("pharmacist_name", sa.String(length=150), nullable=False),
        sa.Column("drug_license_number", sa.String(length=100), nullable=False),
        sa.Column("hfr_id", sa.String(length=100), nullable=True),
        sa.Column("contact_phone", sa.String(length=20), nullable=True),
        sa.Column("address_line", sa.Text(), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("pincode", sa.String(length=10), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
        sa.UniqueConstraint("drug_license_number"),
        sa.UniqueConstraint("hfr_id"),
    )
    op.create_index("ix_pharmacy_facility_user_id", "pharmacy_facility", ["user_id"], unique=True)
    op.create_index("ix_pharmacy_facility_pharmacy_name", "pharmacy_facility", ["pharmacy_name"])
    op.create_index("ix_pharmacy_facility_drug_license_number", "pharmacy_facility", ["drug_license_number"], unique=True)
    op.create_index("ix_pharmacy_facility_hfr_id", "pharmacy_facility", ["hfr_id"], unique=True)
    op.create_index("ix_pharmacy_facility_city", "pharmacy_facility", ["city"])


def downgrade() -> None:
    op.drop_table("pharmacy_facility")
    op.drop_column("user", "password_hash")
