"""Create doctor_rx_templates table for private per-doctor Repeat Rx presets.

Revision ID: 0019_doctor_rx_templates
Revises: 0018_facility_and_district_admins
Create Date: 2026-12-20 23:38:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0019_doctor_rx_templates"
down_revision: Union[str, None] = "0018_facility_and_district_admins"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "doctor_rx_templates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("medication_name", sa.String(length=255), nullable=False),
        sa.Column("generic_name", sa.String(length=255), nullable=True),
        sa.Column("brand_name", sa.String(length=255), nullable=True),
        sa.Column("strength", sa.String(length=80), nullable=True),
        sa.Column("form", sa.String(length=50), nullable=False, server_default="tablet"),
        sa.Column("route", sa.String(length=40), nullable=False, server_default="oral"),
        sa.Column("dose_quantity", sa.Float(), nullable=False, server_default="1"),
        sa.Column("dose_unit", sa.String(length=30), nullable=False, server_default="mg"),
        sa.Column("frequency", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("meal_timing", sa.String(length=30), nullable=False, server_default="after_meals"),
        sa.Column("duration_days", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("dispense_quantity", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("dispense_unit", sa.String(length=40), nullable=False, server_default="tablets"),
        sa.Column("indication", sa.String(length=255), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["doctor_id"], ["doctor_profile.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_doctor_rx_templates_doctor_id", "doctor_rx_templates", ["doctor_id"])


def downgrade() -> None:
    op.drop_index("ix_doctor_rx_templates_doctor_id", table_name="doctor_rx_templates")
    op.drop_table("doctor_rx_templates")
