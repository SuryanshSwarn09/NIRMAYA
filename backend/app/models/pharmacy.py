"""Pharmacy facility and drug licensing profile model for NIRMAYA."""

from typing import TYPE_CHECKING, Optional
from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class PharmacyFacility(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Registered pharmacy / dispensary credentials linked 1-to-1 to a PHARMACY user."""

    __tablename__ = "pharmacy_facility"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    pharmacy_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    pharmacist_name: Mapped[str] = mapped_column(String(150), nullable=False)
    drug_license_number: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    hfr_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True, nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    address_line: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), index=True, nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    clinic_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("clinics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    user: Mapped["User"] = relationship("User", back_populates="pharmacy_facility")

    def __repr__(self) -> str:
        return f"<PharmacyFacility id={self.id} name={self.pharmacy_name} license={self.drug_license_number}>"
