"""Authentication and session management REST API endpoints."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.dependencies import (
    get_current_user,
    require_admin,
    require_clinical_staff,
    require_doctor,
    require_lab,
    require_patient,
    require_pharmacy,
)
from app.core.exceptions import (
    AppException,
    AuthenticationException,
    ConflictException,
    PermissionDeniedException,
)
from app.core.security import (
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)
from app.db.session import get_db
from app.models.doctor import DoctorProfile
from app.models.enums import FacilityType, Gender, LabAccreditation, MedicalSpecialty, UserRole
from app.models.lab import DiagnosticLabFacility
from app.models.patient import PatientProfile
from app.models.pharmacy import PharmacyFacility
from app.models.user import User
from app.services.facility_service import (
    create_clinic_for_owner,
    enforce_single_doctor_opd,
    get_clinic_by_join_code,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    TokenVerifyRequest,
    TokenVerifyResponse,
)
from app.schemas.common import APIResponse
from app.schemas.user import UserResponse

router = APIRouter()

AUTH_COOKIE_NAME = "nirmaya_token"
ROLE_COOKIE_NAME = "nirmaya_role"
CURRENT_DPDP_POLICY_VERSION = "v1.0-2026-12"


def _issue_session(response: Response, user: User, remember_me: bool = False) -> TokenResponse:
    """Create signed HS256 JWT and attach HttpOnly auth cookie (7d default / 30d remember-me)."""
    ttl_days = 30 if remember_me else 7
    expires_delta = timedelta(days=ttl_days)
    max_age = int(expires_delta.total_seconds())
    token = create_access_token(
        {
            "sub": user.id,
            "email": user.email,
            "role": user.role.value,
        },
        expires_delta=expires_delta,
    )
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=ROLE_COOKIE_NAME,
        value=user.role.value,
        httponly=False,
        secure=settings.is_production,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=max_age,
        user=UserResponse.model_validate(user),
    )


def _parse_optional_date(raw: Optional[str]) -> Optional[date]:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


@router.post(
    "/register",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Patient, Doctor, Lab, or Pharmacy account with password",
)
async def register_user(
    payload: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[TokenResponse]:
    if payload.role in (UserRole.ADMIN, UserRole.DISTRICT_ADMIN):
        raise PermissionDeniedException("Administrator accounts cannot be self-registered")
    if not payload.dpdp_consent_accepted:
        raise AppException("DPDP privacy consent must be accepted to create an account", status_code=422, error_code="CONSENT_REQUIRED")

    email = payload.email.strip().lower()
    if (await db.execute(select(User.id).where(User.email == email))).scalar_one_or_none():
        raise ConflictException("An account with this email already exists", error_code="EMAIL_EXISTS")

    if payload.role == UserRole.HOSPITAL_ADMIN:
        if not (payload.facility_name or payload.clinic_name or "").strip():
            raise AppException("Hospital or Nursing Home name is required", status_code=422)
        if not payload.state_lgd_code or not payload.district_name:
            raise AppException("State/UT and District are required to register a hospital", status_code=422)

    joined_clinic = None
    if payload.role == UserRole.DOCTOR and payload.practice_mode == "join_hospital" and not (payload.join_code or "").strip():
        raise AppException("Hospital join code is required when joining a hospital", status_code=422, error_code="JOIN_CODE_REQUIRED")
    if payload.role in (UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY) and payload.join_code:
        joined_clinic = await get_clinic_by_join_code(db, payload.join_code)
        if not joined_clinic:
            raise AppException("Invalid hospital join code", status_code=404, error_code="INVALID_JOIN_CODE")
        if payload.role == UserRole.DOCTOR:
            await enforce_single_doctor_opd(db, joined_clinic)

    if payload.role == UserRole.DOCTOR:
        if not payload.registration_number:
            raise AppException("Medical council registration number is required for doctors", status_code=422)
        if (await db.execute(
            select(DoctorProfile.id).where(DoctorProfile.registration_number == payload.registration_number.strip())
        )).scalar_one_or_none():
            raise ConflictException("Registration number is already registered", error_code="LICENSE_EXISTS")
    elif payload.role == UserRole.LAB:
        if not payload.license_number:
            raise AppException("Facility license number is required for laboratories", status_code=422)
        if (await db.execute(
            select(DiagnosticLabFacility.id).where(DiagnosticLabFacility.license_number == payload.license_number.strip())
        )).scalar_one_or_none():
            raise ConflictException("Facility license number is already registered", error_code="LICENSE_EXISTS")
    elif payload.role == UserRole.PHARMACY:
        if not payload.drug_license_number:
            raise AppException("Drug license number is required for pharmacies", status_code=422)
        if (await db.execute(
            select(PharmacyFacility.id).where(PharmacyFacility.drug_license_number == payload.drug_license_number.strip())
        )).scalar_one_or_none():
            raise ConflictException("Drug license number is already registered", error_code="LICENSE_EXISTS")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        phone_number=payload.phone_number.strip() if payload.phone_number else None,
        role=payload.role,
        password_hash=get_password_hash(payload.password),
        is_active=True,
        is_verified=False,
        dpdp_consent_at=datetime.now(timezone.utc),
        dpdp_consent_version=(payload.dpdp_consent_version or CURRENT_DPDP_POLICY_VERSION).strip(),
    )
    db.add(user)
    await db.flush()

    clinic_id: Optional[str] = None
    hospital_label: Optional[str] = payload.hospital_affiliation or payload.clinic_name
    if payload.role == UserRole.HOSPITAL_ADMIN:
        ftype = FacilityType.NURSING_HOME if payload.facility_type == "nursing_home" else FacilityType.HOSPITAL
        clinic = await create_clinic_for_owner(
            db,
            name=(payload.facility_name or payload.clinic_name or payload.full_name).strip(),
            facility_type=ftype,
            owner_user_id=user.id,
            state_lgd_code=payload.state_lgd_code,
            district_name=payload.district_name,
            city=payload.city,
            state_name=payload.state,
        )
        clinic_id = clinic.id
    elif joined_clinic is not None:
        clinic_id = joined_clinic.id
        hospital_label = hospital_label or joined_clinic.name
    elif payload.role == UserRole.DOCTOR:
        opd_name = (payload.clinic_name or payload.hospital_affiliation or f"Dr. {payload.full_name.strip()} OPD").strip()
        clinic = await create_clinic_for_owner(
            db,
            name=opd_name,
            facility_type=FacilityType.PRIVATE_OPD,
            owner_user_id=user.id,
            state_lgd_code=payload.state_lgd_code,
            district_name=payload.district_name,
            city=payload.city,
            state_name=payload.state,
        )
        clinic_id = clinic.id
        hospital_label = hospital_label or clinic.name
    elif payload.clinic_name and payload.clinic_name.strip() and payload.role != UserRole.PATIENT:
        from app.services.dpdp_service import find_or_create_clinic
        clinic = await find_or_create_clinic(db, payload.clinic_name, payload.city, payload.state)
        clinic_id = clinic.id

    if payload.role == UserRole.PATIENT:
        try:
            gender = Gender(payload.gender.lower()) if payload.gender else Gender.UNKNOWN
        except ValueError:
            gender = Gender.UNKNOWN
        db.add(PatientProfile(
            user_id=user.id,
            date_of_birth=_parse_optional_date(payload.date_of_birth),
            gender=gender,
            abha_address=payload.abha_address.strip() if payload.abha_address else None,
            address_line=payload.address_line or None,
            city=payload.city or None,
            state=payload.state or None,
            pincode=payload.pincode or None,
        ))
    elif payload.role == UserRole.DOCTOR:
        try:
            specialty = MedicalSpecialty(payload.specialty) if payload.specialty else MedicalSpecialty.GENERAL_MEDICINE
        except ValueError:
            specialty = MedicalSpecialty.GENERAL_MEDICINE
        db.add(DoctorProfile(
            user_id=user.id,
            registration_number=payload.registration_number.strip(),
            medical_council=(payload.medical_council or "State Medical Council").strip(),
            specialty=specialty,
            qualifications=(payload.qualifications or "MBBS").strip(),
            hospital_affiliation=hospital_label,
            hpr_id=payload.hpr_id.strip() if payload.hpr_id else None,
            clinic_id=clinic_id,
        ))
    elif payload.role == UserRole.LAB:
        try:
            accred = LabAccreditation(payload.accreditation) if payload.accreditation else LabAccreditation.OTHER
        except ValueError:
            accred = LabAccreditation.OTHER
        db.add(DiagnosticLabFacility(
            user_id=user.id,
            facility_name=(payload.facility_name or payload.full_name).strip(),
            license_number=payload.license_number.strip(),
            accreditation=accred,
            contact_person=payload.full_name.strip(),
            contact_phone=payload.phone_number or "",
            contact_email=email,
            address_line=payload.address_line or "",
            city=payload.city or "",
            state=payload.state or "",
            pincode=payload.pincode or "",
            hfr_id=payload.hfr_id.strip() if payload.hfr_id else None,
            is_nabl_certified=(accred == LabAccreditation.NABL),
            clinic_id=clinic_id,
        ))
    elif payload.role == UserRole.PHARMACY:
        db.add(PharmacyFacility(
            user_id=user.id,
            pharmacy_name=(payload.pharmacy_name or payload.full_name).strip(),
            pharmacist_name=payload.full_name.strip(),
            drug_license_number=payload.drug_license_number.strip(),
            hfr_id=payload.hfr_id.strip() if payload.hfr_id else None,
            contact_phone=payload.phone_number,
            address_line=payload.address_line or None,
            city=payload.city or None,
            state=payload.state or None,
            pincode=payload.pincode or None,
            is_verified=False,
            clinic_id=clinic_id,
        ))

    await db.commit()
    await db.refresh(user)
    token_data = _issue_session(response, user, remember_me=payload.remember_me)
    return APIResponse(
        message="Account registered successfully",
        data=token_data,
    )


@router.post(
    "/login",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="Sign in with email and password",
)
async def login_user(
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[TokenResponse]:
    email = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthenticationException("Invalid email or password", error_code="INVALID_CREDENTIALS")
    if not user.is_active:
        raise PermissionDeniedException("Account has been suspended or deactivated")

    token_data = _issue_session(response, user, remember_me=payload.remember_me)
    return APIResponse(message="Signed in successfully", data=token_data)


@router.post(
    "/logout",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Clear authentication cookies",
)
async def logout_user(response: Response) -> APIResponse[dict]:
    response.delete_cookie(AUTH_COOKIE_NAME, path="/")
    response.delete_cookie(ROLE_COOKIE_NAME, path="/")
    return APIResponse(message="Signed out successfully", data={"logged_out": True})


@router.post(
    "/change-password",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Change password for authenticated user",
)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise AuthenticationException("Current password is incorrect", error_code="INVALID_CREDENTIALS")
    current_user.password_hash = get_password_hash(payload.new_password)
    await db.commit()
    return APIResponse(message="Password updated successfully", data={"updated": True})


class TestTokenRequest(BaseModel):
    """Payload for generating test JWTs in non-production environments."""

    email: EmailStr = Field(default="arun.patel@example.com", description="User email for token claims")
    sub: str = Field(default="sb-auth-patient-001", description="Subject claim / Supabase UID")
    role: str = Field(default="patient", description="Assigned platform role")
    expires_minutes: Optional[int] = Field(default=60, description="Token validity duration in minutes")


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve authenticated user profile and roles",
    description="Inspects bearer token and returns current user identity, role, and verification status.",
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> APIResponse[UserResponse]:
    """Return authenticated caller identity."""
    return APIResponse(
        message="Authenticated user identity retrieved successfully",
        data=UserResponse.model_validate(current_user),
    )


@router.post(
    "/verify",
    response_model=APIResponse[TokenVerifyResponse],
    status_code=status.HTTP_200_OK,
    summary="Verify JWT token signature and claims",
    description="Validates a JWT access token and extracts decoded payload claims.",
)
async def verify_token(
    request: TokenVerifyRequest,
) -> APIResponse[TokenVerifyResponse]:
    """Validate bearer token string without requiring database lookup."""
    try:
        claims = decode_access_token(request.token)
        return APIResponse(
            message="Authentication token is valid and active",
            data=TokenVerifyResponse(
                valid=True,
                claims=claims,
                subject=claims.get("sub"),
            ),
        )
    except AuthenticationException as exc:
        return APIResponse(
            message=exc.message,
            data=TokenVerifyResponse(
                valid=False,
                claims=None,
                subject=None,
            ),
        )


@router.post(
    "/test-token",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="Generate signed test JWT (Dev/Test only)",
    description="Mints a valid signed HMAC-SHA256 JWT access token for integration testing.",
)
async def generate_test_token(
    req: TestTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[TokenResponse]:
    """Generate test JWT token for automated tests and sandbox verification."""
    if settings.is_production or settings.ENVIRONMENT not in {"development", "test"}:
        raise PermissionDeniedException(
            message="Test token issuance is disabled outside development/test environments",
        )

    expires_delta = timedelta(minutes=req.expires_minutes or 60)
    token_data = {
        "sub": req.sub,
        "email": req.email,
        "role": req.role,
        "app_metadata": {"role": req.role, "provider": "supabase-simulation"},
    }
    access_token = create_access_token(token_data, expires_delta=expires_delta)

    # Attempt to resolve matching user if exists in DB
    user_stmt = select(User).where(User.email == req.email)
    user = (await db.execute(user_stmt)).scalar_one_or_none()

    return APIResponse(
        message="Test authentication token issued successfully",
        data=TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=int(expires_delta.total_seconds()),
            user=UserResponse.model_validate(user) if user else None,
        ),
    )


# ----------------------------------------------------------------------------
# RBAC Role Test Endpoints
# ----------------------------------------------------------------------------


@router.get(
    "/roles/patient-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access patient-guarded resource",
)
async def patient_only_endpoint(
    current_user: User = Depends(require_patient),
) -> APIResponse[dict]:
    """Protected endpoint only accessible to Patient and Admin personas."""
    return APIResponse(
        message="Patient authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )


@router.get(
    "/roles/doctor-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access doctor-guarded resource",
)
async def doctor_only_endpoint(
    current_user: User = Depends(require_doctor),
) -> APIResponse[dict]:
    """Protected endpoint only accessible to Doctor and Admin personas."""
    return APIResponse(
        message="Doctor clinical authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )


@router.get(
    "/roles/lab-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access diagnostic lab-guarded resource",
)
async def lab_only_endpoint(
    current_user: User = Depends(require_lab),
) -> APIResponse[dict]:
    """Protected endpoint only accessible to Diagnostic Lab and Admin personas."""
    return APIResponse(
        message="Diagnostic laboratory authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )


@router.get(
    "/roles/pharmacy-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access pharmacy-guarded resource",
)
async def pharmacy_only_endpoint(
    current_user: User = Depends(require_pharmacy),
) -> APIResponse[dict]:
    """Protected endpoint only accessible to Pharmacy and Admin personas."""
    return APIResponse(
        message="Pharmacy authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )


@router.get(
    "/roles/admin-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access administrative-guarded resource",
)
async def admin_only_endpoint(
    current_user: User = Depends(require_admin),
) -> APIResponse[dict]:
    """Protected endpoint exclusively accessible to Administrator personas."""
    return APIResponse(
        message="Root administrative authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )


@router.get(
    "/roles/clinical-staff-only",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Access clinical-staff-guarded resource",
)
async def clinical_staff_only_endpoint(
    current_user: User = Depends(require_clinical_staff),
) -> APIResponse[dict]:
    """Protected endpoint accessible to Doctors, Labs, and Admins."""
    return APIResponse(
        message="Clinical staff authorization verified",
        data={"user_id": current_user.id, "role": current_user.role.value},
    )

