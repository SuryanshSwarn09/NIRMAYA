"""Test-only ephemeral database factories using real bcrypt hashing and ORM profiles."""

from datetime import datetime, timedelta, timezone
import hashlib
import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, get_password_hash
from app.models.doctor import DoctorProfile
from app.models.enums import Gender, LabAccreditation, MedicalSpecialty, UserRole
from app.models.lab import DiagnosticLabFacility
from app.models.opd_session import OpdCheckInSession
from app.models.patient import PatientProfile
from app.models.pharmacy import PharmacyFacility
from app.models.user import User

DEFAULT_TEST_PASSWORD = "PilotTest!Password1"


def _uid(prefix: str = "") -> str:
    short = uuid.uuid4().hex[:10]
    return f"{prefix}{short}" if prefix else short


def auth_headers(user: User, role: Optional[str] = None) -> dict[str, str]:
    token = create_access_token(
        {"sub": user.id, "email": user.email, "role": role or user.role.value}
    )
    return {"Authorization": f"Bearer {token}"}


async def create_user_with_profile(
    db: AsyncSession,
    role: UserRole,
    *,
    email: Optional[str] = None,
    full_name: Optional[str] = None,
    password: str = DEFAULT_TEST_PASSWORD,
    is_active: bool = True,
    is_verified: bool = True,
    registration_number: Optional[str] = None,
    license_number: Optional[str] = None,
    drug_license_number: Optional[str] = None,
) -> tuple[User, Optional[object]]:
    """Persist a real User + role profile in the given AsyncSession and return (user, profile)."""
    tag = _uid()
    user = User(
        email=(email or f"{role.value}.{tag}@example.com").lower(),
        full_name=full_name or f"Test {role.value.title()} {tag}",
        role=role,
        password_hash=get_password_hash(password),
        is_active=is_active,
        is_verified=is_verified,
    )
    db.add(user)
    await db.flush()

    profile: Optional[object] = None
    if role == UserRole.PATIENT:
        profile = PatientProfile(user_id=user.id, gender=Gender.OTHER)
        db.add(profile)
    elif role == UserRole.DOCTOR:
        profile = DoctorProfile(
            user_id=user.id,
            registration_number=registration_number or f"SMC-{tag.upper()}",
            medical_council="State Medical Council",
            specialty=MedicalSpecialty.GENERAL_MEDICINE,
            qualifications="MBBS",
        )
        db.add(profile)
    elif role == UserRole.LAB:
        profile = DiagnosticLabFacility(
            user_id=user.id,
            facility_name=f"Lab {tag}",
            license_number=license_number or f"LAB-{tag.upper()}",
            accreditation=LabAccreditation.NABL,
            contact_person=user.full_name,
            contact_phone="9000000000",
            contact_email=user.email,
            address_line="Test Road",
            city="Delhi",
            state="Delhi",
            pincode="110001",
            is_nabl_certified=True,
        )
        db.add(profile)
    elif role == UserRole.PHARMACY:
        profile = PharmacyFacility(
            user_id=user.id,
            pharmacy_name=f"Pharmacy {tag}",
            pharmacist_name=user.full_name,
            drug_license_number=drug_license_number or f"DL-{tag.upper()}",
            is_verified=is_verified,
        )
        db.add(profile)

    await db.commit()
    await db.refresh(user)
    if profile is not None:
        await db.refresh(profile)
    return user, profile


async def create_active_consultation(
    db: AsyncSession,
    doctor_id: str,
    patient_id: str,
    *,
    hours: int = 24,
) -> OpdCheckInSession:
    """Create a mutually confirmed in_consultation session for consent-gated tests."""
    now = datetime.now(timezone.utc)
    session = OpdCheckInSession(
        patient_id=patient_id,
        doctor_id=doctor_id,
        queue_token_no=1,
        room_label="OPD Room 1",
        initiated_by="patient_scan",
        requested_by_role="doctor",
        status="in_consultation",
        confirmed_by_patient_at=now,
        confirmed_by_doctor_at=now,
        expires_at=now + timedelta(hours=hours),
        audit_hash=hashlib.sha256(f"{doctor_id}|{patient_id}|{now.isoformat()}".encode()).hexdigest(),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session
