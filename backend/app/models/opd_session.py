"""DB-backed OPD Desk QR, single-use Patient QR nonce, and mutual consultation session models."""

from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class OpdDeskQrToken(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Revocable shift/printable OPD room QR token owned by a registered doctor."""

    __tablename__ = "opd_desk_qr_tokens"

    doctor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("doctor_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    room_label: Mapped[str] = mapped_column(String(100), default="OPD Room 1", nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    short_code: Mapped[str] = mapped_column(String(6), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    rotated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class PatientQrNonce(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Short-lived (2-min) single-use HMAC-signed patient QR nonce preventing replay/screenshots."""

    __tablename__ = "patient_qr_nonces"

    patient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("patient_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nonce_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    short_code: Mapped[str] = mapped_column(String(6), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    consumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class OpdCheckInSession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Mutual OPD check-in & consultation consent session linking one patient and one doctor."""

    __tablename__ = "opd_check_in_sessions"

    patient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("patient_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("doctor_profile.id", ondelete="CASCADE"), nullable=False, index=True
    )
    queue_token_no: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    room_label: Mapped[str] = mapped_column(String(100), default="OPD Room 1", nullable=False)
    initiated_by: Mapped[str] = mapped_column(String(30), nullable=False)  # patient_scan|doctor_scan|short_code
    requested_by_role: Mapped[str] = mapped_column(String(20), nullable=False)  # doctor|patient
    status: Mapped[str] = mapped_column(
        String(30), default="checked_in", nullable=False, index=True
    )  # checked_in|awaiting_confirmation|in_consultation|denied|completed|expired
    confirmed_by_patient_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_by_doctor_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    audit_hash: Mapped[str] = mapped_column(String(64), nullable=False)
