"""Per-doctor private reusable Repeat Rx template model."""

from typing import Optional
from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DoctorRxTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Single-drug prescription preset owned exclusively by one doctor."""

    __tablename__ = "doctor_rx_templates"

    doctor_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("doctor_profile.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    medication_name: Mapped[str] = mapped_column(String(255), nullable=False)
    generic_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    brand_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    strength: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    form: Mapped[str] = mapped_column(String(50), default="tablet", server_default="tablet", nullable=False)
    route: Mapped[str] = mapped_column(String(40), default="oral", server_default="oral", nullable=False)
    dose_quantity: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    dose_unit: Mapped[str] = mapped_column(String(30), default="mg", nullable=False)
    frequency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    meal_timing: Mapped[str] = mapped_column(String(30), default="after_meals", nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    dispense_quantity: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    dispense_unit: Mapped[str] = mapped_column(String(40), default="tablets", nullable=False)
    indication: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
