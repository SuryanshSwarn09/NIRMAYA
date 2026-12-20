"""FastAPI security dependencies for bearer token validation and user resolution."""

from typing import Optional, Sequence
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.config import settings
from app.core.exceptions import (
    AppException,
    AuthenticationException,
    EntityNotFoundException,
    PermissionDeniedException,
)
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.doctor import DoctorProfile
from app.models.enums import UserRole
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.auth import TokenPayload

oauth2_scheme = HTTPBearer(auto_error=False)


def require_abdm_live() -> None:
    """Block RAM-backed ABDM sandbox M2/M3 routes unless ABDM_LIVE_ENABLED=true."""
    if not settings.ABDM_LIVE_ENABLED:
        raise AppException(
            message="ABDM live gateway integration is disabled during pilot",
            status_code=503,
            error_code="ABDM_DISABLED",
        )


async def get_token_payload(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
) -> TokenPayload:
    """Extract and validate JWT from Bearer header or HttpOnly nirmaya_token cookie."""
    raw_token: Optional[str] = None
    if credentials and credentials.scheme.lower() == "bearer":
        raw_token = credentials.credentials
    else:
        raw_token = request.cookies.get("nirmaya_token")

    if not raw_token:
        raise AuthenticationException(
            message="Authorization token is missing or malformed",
            error_code="AUTHENTICATION_REQUIRED",
        )

    claims = decode_access_token(raw_token)

    sub = claims.get("sub")
    if not sub:
        raise AuthenticationException(
            message="Authentication token missing required subject claim",
            error_code="INVALID_TOKEN",
        )

    return TokenPayload(
        sub=str(sub),
        email=claims.get("email"),
        role=claims.get("role"),
        aud=claims.get("aud"),
        exp=claims.get("exp"),
        iat=claims.get("iat"),
        app_metadata=claims.get("app_metadata"),
        user_metadata=claims.get("user_metadata"),
    )


async def get_current_user(
    payload: TokenPayload = Depends(get_token_payload),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve active database User entity from validated JWT subject and email claims."""
    conditions = [User.supabase_uid == payload.sub, User.id == payload.sub]
    if payload.email:
        conditions.append(User.email == str(payload.email))

    stmt = (
        select(User)
        .options(
            selectinload(User.patient_profile),
            selectinload(User.doctor_profile),
            selectinload(User.lab_facility),
            selectinload(User.pharmacy_facility),
        )
        .where(or_(*conditions))
    )
    user = (await db.execute(stmt)).scalar_one_or_none()

    if not user:
        raise AuthenticationException(
            message="Authenticated user record does not exist in local platform registry",
            error_code="USER_NOT_FOUND",
        )

    if not user.is_active:
        raise PermissionDeniedException(
            message="User account has been deactivated or suspended",
        )

    return user


async def get_current_active_user(
    user: User = Depends(get_current_user),
) -> User:
    """Verify that the resolved user account is active."""
    if not user.is_active:
        raise PermissionDeniedException(
            message="User account is inactive",
        )
    return user


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Optionally resolve authenticated user, returning None for unauthenticated requests."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None

    try:
        claims = decode_access_token(credentials.credentials)
        sub = claims.get("sub")
        if not sub:
            return None

        email = claims.get("email")
        conditions = [User.supabase_uid == sub, User.id == sub]
        if email:
            conditions.append(User.email == str(email))

        stmt = (
            select(User)
            .options(
                selectinload(User.patient_profile),
                selectinload(User.doctor_profile),
                selectinload(User.lab_facility),
            )
            .where(or_(*conditions))
        )
        user = (await db.execute(stmt)).scalar_one_or_none()
        if user and user.is_active:
            return user
        return None
    except Exception:
        return None


class RoleChecker:
    """Security dependency enforcing role-based access control with admin superuser override."""

    def __init__(self, allowed_roles: Sequence[UserRole]) -> None:
        self.allowed_roles = list(allowed_roles)

    async def __call__(
        self,
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        """Validate that the authenticated actor possesses an authorized role."""
        if current_user.role == UserRole.ADMIN or current_user.role in self.allowed_roles:
            return current_user

        allowed_names = ", ".join([r.value for r in self.allowed_roles])
        raise PermissionDeniedException(
            message=(
                f"Role '{current_user.role.value}' is not authorized to access this health resource. "
                f"Required role(s): {allowed_names}"
            )
        )


def require_role(*allowed_roles: UserRole) -> RoleChecker:
    """Create a RoleChecker dependency for the specified permitted clinical roles."""
    return RoleChecker(allowed_roles)


# Pre-configured role guards for standard clinical permission boundaries
require_patient = require_role(UserRole.PATIENT)
require_doctor = require_role(UserRole.DOCTOR)
require_lab = require_role(UserRole.LAB)
require_pharmacy = require_role(UserRole.PHARMACY)
require_admin = require_role(UserRole.ADMIN)
require_any_admin = require_role(UserRole.HOSPITAL_ADMIN, UserRole.DISTRICT_ADMIN)
require_district_or_super_admin = require_role(UserRole.DISTRICT_ADMIN)
require_clinical_staff = require_role(UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY)


async def verify_patient_access(
    patient_id: str,
    current_user: User,
    db: AsyncSession,
) -> PatientProfile:
    """Verify that current actor has read authorization for the requested patient profile."""
    stmt = (
        select(PatientProfile)
        .options(selectinload(PatientProfile.user))
        .where(PatientProfile.id == patient_id)
    )
    patient = (await db.execute(stmt)).scalar_one_or_none()
    if not patient:
        raise EntityNotFoundException(entity_name="PatientProfile", entity_id=patient_id)

    # Admin and Labs keep clinical scoping; Patients view only their own record;
    # Doctors MUST have an active mutually confirmed OPD QR consultation session.
    if current_user.role in (UserRole.ADMIN, UserRole.LAB):
        from app.services.dpdp_service import record_access_audit
        await record_access_audit(
            db, patient_id=patient.id, actor=current_user, action="read_patient", resource="patient_profile"
        )
        await db.commit()
        return patient

    if current_user.role == UserRole.DOCTOR:
        from sqlalchemy import inspect as sa_inspect
        from app.models.doctor import DoctorProfile
        from app.services.dpdp_service import record_access_audit
        from app.services.opd_handshake_service import has_active_consultation
        if "doctor_profile" in sa_inspect(current_user).unloaded:
            doc = (
                await db.execute(select(DoctorProfile).where(DoctorProfile.user_id == current_user.id))
            ).scalar_one_or_none()
        else:
            doc = current_user.doctor_profile
        if doc and await has_active_consultation(db, doc.id, patient.id):
            await record_access_audit(
                db, patient_id=patient.id, actor=current_user, action="read_patient", resource="patient_profile"
            )
            await db.commit()
            return patient
        raise PermissionDeniedException(
            message="Active QR-confirmed OPD consultation required to view this patient's records",
        )

    if current_user.role == UserRole.PATIENT and patient.user_id == current_user.id:
        return patient

    raise PermissionDeniedException(
        message="You do not possess authorization to access this patient's clinical health records",
    )


async def verify_patient_modification_access(
    patient_id: str,
    current_user: User,
    db: AsyncSession,
) -> PatientProfile:
    """Verify that current actor has write/delete authorization for the requested patient profile."""
    stmt = (
        select(PatientProfile)
        .options(selectinload(PatientProfile.user))
        .where(PatientProfile.id == patient_id)
    )
    patient = (await db.execute(stmt)).scalar_one_or_none()
    if not patient:
        raise EntityNotFoundException(entity_name="PatientProfile", entity_id=patient_id)

    # Only Administrator or the profile owner can modify or remove demographic data
    if current_user.role == UserRole.ADMIN or patient.user_id == current_user.id:
        return patient

    raise PermissionDeniedException(
        message="Only the patient account owner or an administrator can modify or remove this profile",
    )


async def verify_doctor_modification_access(
    doctor_id: str,
    current_user: User,
    db: AsyncSession,
) -> DoctorProfile:
    """Verify that current actor has write/delete authorization for the requested doctor profile."""
    stmt = (
        select(DoctorProfile)
        .options(selectinload(DoctorProfile.user))
        .where(DoctorProfile.id == doctor_id)
    )
    doctor = (await db.execute(stmt)).scalar_one_or_none()
    if not doctor:
        raise EntityNotFoundException(entity_name="DoctorProfile", entity_id=doctor_id)

    # Only Administrator or the doctor profile owner can modify or remove credentials
    if current_user.role == UserRole.ADMIN or doctor.user_id == current_user.id:
        return doctor

    raise PermissionDeniedException(
        message="Only the doctor account owner or an administrator can modify or remove this profile",
    )




