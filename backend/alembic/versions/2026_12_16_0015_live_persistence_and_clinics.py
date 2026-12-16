"""Add clinics, persistent access_audit_logs, user.dpdp_consent_at, and nullable clinic_id FKs.

Revision ID: 0015_live_persistence_and_clinics
Revises: 0014_opd_qr_handshake
Create Date: 2026-12-16 23:30:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0015_live_persistence_and_clinics"
down_revision: Union[str, None] = "0014_opd_qr_handshake"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CLINIC_TABLES = ("doctor_profile", "diagnostic_lab_facility", "pharmacy_facility")


def upgrade() -> None:
    op.create_table(
        "clinics",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clinics_name", "clinics", ["name"])

    op.create_table(
        "access_audit_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=True),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("actor_name", sa.String(length=255), nullable=False),
        sa.Column("actor_role", sa.String(length=30), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource", sa.String(length=120), nullable=False),
        sa.Column("ip_hash", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_access_audit_logs_patient_id", "access_audit_logs", ["patient_id"])
    op.create_index("ix_access_audit_logs_actor_user_id", "access_audit_logs", ["actor_user_id"])
    op.create_index("ix_access_audit_logs_action", "access_audit_logs", ["action"])
    op.create_index("ix_access_audit_logs_created_at", "access_audit_logs", ["created_at"])

    op.add_column("user", sa.Column("dpdp_consent_at", sa.DateTime(timezone=True), nullable=True))

    for tbl in _CLINIC_TABLES:
        with op.batch_alter_table(tbl) as batch_op:
            batch_op.add_column(sa.Column("clinic_id", sa.String(length=36), nullable=True))
            batch_op.create_index(f"ix_{tbl}_clinic_id", ["clinic_id"])
            batch_op.create_foreign_key(f"fk_{tbl}_clinic_id", "clinics", ["clinic_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    for tbl in _CLINIC_TABLES:
        with op.batch_alter_table(tbl) as batch_op:
            batch_op.drop_constraint(f"fk_{tbl}_clinic_id", type_="foreignkey")
            batch_op.drop_index(f"ix_{tbl}_clinic_id")
            batch_op.drop_column("clinic_id")
    op.drop_column("user", "dpdp_consent_at")
    op.drop_table("access_audit_logs")
    op.drop_table("clinics")
