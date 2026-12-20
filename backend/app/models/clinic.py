"""Clinic grouping and DPDP persistent record-access audit models."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Clinic(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Optional facility grouping to isolate independent pilot clinics and hospitals."""

    __tablename__ = "clinics"

    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    facility_type: Mapped[str] = mapped_column(
        String(24), default="private_opd", server_default="private_opd", nullable=False
    )
    state_lgd_code: Mapped[Optional[str]] = mapped_column(String(4), nullable=True)
    district_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    jurisdiction_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    admin_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("user.id", ondelete="SET NULL"), nullable=True, index=True
    )
    join_code: Mapped[Optional[str]] = mapped_column(String(16), unique=True, nullable=True, index=True)
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )


class AccessAuditLog(Base, UUIDPrimaryKeyMixin):
    """Persistent DB audit log powering DPDP 'Who viewed my record'."""

    __tablename__ = "access_audit_logs"

    patient_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("patient_profile.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_user_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("user.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(30), nullable=False)
    action: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    resource: Mapped[str] = mapped_column(String(120), nullable=False)
    ip_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
