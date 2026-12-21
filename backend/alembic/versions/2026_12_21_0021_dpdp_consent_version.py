"""Add dpdp_consent_version column to user table.

Revision ID: 0021_dpdp_consent_version
Revises: 0020_rx_pharmacy_routing
Create Date: 2026-12-21 09:12:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0021_dpdp_consent_version"
down_revision: Union[str, None] = "0020_rx_pharmacy_routing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("user") as batch_op:
        batch_op.add_column(sa.Column("dpdp_consent_version", sa.String(length=24), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("user") as batch_op:
        batch_op.drop_column("dpdp_consent_version")
