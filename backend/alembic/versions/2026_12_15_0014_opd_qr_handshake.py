"""Create DB-backed OPD QR desk tokens, patient nonces, and mutual check-in session tables.

Revision ID: 0014_opd_qr_handshake
Revises: 0013_manual_auth_and_pharmacy
Create Date: 2026-12-16 14:40:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0014_opd_qr_handshake"
down_revision: Union[str, None] = "0013_manual_auth_and_pharmacy"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "opd_desk_qr_tokens",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("room_label", sa.String(length=100), nullable=False, server_default="OPD Room 1"),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("short_code", sa.String(length=6), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["doctor_id"], ["doctor_profile.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
        sa.UniqueConstraint("short_code"),
    )
    op.create_index("ix_opd_desk_qr_tokens_doctor_id", "opd_desk_qr_tokens", ["doctor_id"])
    op.create_index("ix_opd_desk_qr_tokens_is_active", "opd_desk_qr_tokens", ["is_active"])

    op.create_table(
        "patient_qr_nonces",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=False),
        sa.Column("nonce_hash", sa.String(length=64), nullable=False),
        sa.Column("short_code", sa.String(length=6), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nonce_hash"),
        sa.UniqueConstraint("short_code"),
    )
    op.create_index("ix_patient_qr_nonces_patient_id", "patient_qr_nonces", ["patient_id"])
    op.create_index("ix_patient_qr_nonces_expires_at", "patient_qr_nonces", ["expires_at"])

    op.create_table(
        "opd_check_in_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=False),
        sa.Column("doctor_id", sa.String(length=36), nullable=False),
        sa.Column("queue_token_no", sa.Integer(), nullable=True),
        sa.Column("room_label", sa.String(length=100), nullable=False, server_default="OPD Room 1"),
        sa.Column("initiated_by", sa.String(length=30), nullable=False),
        sa.Column("requested_by_role", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="checked_in"),
        sa.Column("confirmed_by_patient_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_by_doctor_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("audit_hash", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["doctor_id"], ["doctor_profile.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ended_by_user_id"], ["user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_opd_check_in_sessions_patient_id", "opd_check_in_sessions", ["patient_id"])
    op.create_index("ix_opd_check_in_sessions_doctor_id", "opd_check_in_sessions", ["doctor_id"])
    op.create_index("ix_opd_check_in_sessions_status", "opd_check_in_sessions", ["status"])
    op.create_index("ix_opd_check_in_sessions_expires_at", "opd_check_in_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_table("opd_check_in_sessions")
    op.drop_table("patient_qr_nonces")
    op.drop_table("opd_desk_qr_tokens")
