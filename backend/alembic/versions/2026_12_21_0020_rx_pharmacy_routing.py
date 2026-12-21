"""Add target_pharmacy_id and fulfillment_status to medication_request.

Revision ID: 0020_rx_pharmacy_routing
Revises: 0019_doctor_rx_templates
Create Date: 2026-12-21 08:40:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0020_rx_pharmacy_routing"
down_revision: Union[str, None] = "0019_doctor_rx_templates"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("medication_request") as batch_op:
        batch_op.add_column(sa.Column("target_pharmacy_id", sa.String(length=36), nullable=True))
        batch_op.add_column(
            sa.Column("fulfillment_status", sa.String(length=24), nullable=False, server_default="pending")
        )
        batch_op.create_index("ix_medication_request_target_pharmacy_id", ["target_pharmacy_id"])
        batch_op.create_index("ix_medication_request_fulfillment_status", ["fulfillment_status"])
        batch_op.create_foreign_key(
            "fk_medication_request_target_pharmacy_id",
            "pharmacy_facility",
            ["target_pharmacy_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("medication_request") as batch_op:
        batch_op.drop_constraint("fk_medication_request_target_pharmacy_id", type_="foreignkey")
        batch_op.drop_index("ix_medication_request_fulfillment_status")
        batch_op.drop_index("ix_medication_request_target_pharmacy_id")
        batch_op.drop_column("fulfillment_status")
        batch_op.drop_column("target_pharmacy_id")
