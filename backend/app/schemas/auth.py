"""Pydantic v2 schemas for authentication, token validation, and session claims."""

from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, EmailStr, Field
from app.models.enums import UserRole
from app.schemas.user import UserResponse


class TokenPayload(BaseModel):
    """Decoded and validated JSON Web Token claims structure."""

    sub: str = Field(description="Subject identifier (Supabase UID or platform user ID)")
    email: Optional[EmailStr] = Field(default=None, description="User account email address")
    role: Optional[str] = Field(default=None, description="Authorization role claim")
    aud: Optional[str] = Field(default=None, description="Intended audience identifier")
    exp: Optional[int] = Field(default=None, description="Expiration timestamp (UNIX epoch)")
    iat: Optional[int] = Field(default=None, description="Issued at timestamp (UNIX epoch)")
    app_metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Supabase application level claims and permissions",
    )
    user_metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Supabase user profile attributes",
    )


class TokenResponse(BaseModel):
    """Bearer access token issuance payload."""

    access_token: str = Field(description="Signed JWT access token")
    token_type: str = Field(default="bearer", description="HTTP authorization scheme")
    expires_in: int = Field(description="Lifetime of token in seconds")
    user: Optional[UserResponse] = Field(default=None, description="Linked user identity summary")


class TokenVerifyRequest(BaseModel):
    """Payload for verifying an existing JWT token."""

    token: str = Field(description="Bearer token string to inspect")


class TokenVerifyResponse(BaseModel):
    """Result of token signature and expiration verification."""

    valid: bool = Field(description="Flag indicating if token is currently valid and active")
    claims: Optional[Dict[str, Any]] = Field(default=None, description="Decoded JWT claims dictionary")
    subject: Optional[str] = Field(default=None, description="Subject identifier extracted from token")


class AuthContext(BaseModel):
    """Lightweight security context representing the authenticated actor."""

    user_id: str = Field(description="Internal user primary UUID")
    email: str = Field(description="User primary email address")
    role: UserRole = Field(description="Active platform role")
    is_active: bool = Field(default=True, description="Account active status")
    is_verified: bool = Field(default=False, description="Account verification status")


class RegisterRequest(BaseModel):
    """Manual email + password registration payload for Patient, Doctor, Lab, or Pharmacy."""

    role: UserRole = Field(description="patient | doctor | lab | pharmacy")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    phone_number: Optional[str] = Field(default=None, pattern=r"^\+?[0-9\s\-()]{7,20}$")
    remember_me: bool = False
    dpdp_consent_accepted: bool = False
    dpdp_consent_version: Optional[str] = Field(default="v1.0-2026-12", max_length=24)
    clinic_name: Optional[str] = Field(default=None, max_length=255)
    practice_mode: Optional[Literal["private_opd", "join_hospital"]] = None
    join_code: Optional[str] = Field(default=None, max_length=16)
    facility_type: Optional[Literal["hospital", "nursing_home"]] = None
    state_lgd_code: Optional[str] = Field(default=None, max_length=4)
    district_name: Optional[str] = Field(default=None, max_length=100)

    # Optional patient fields
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    abha_address: Optional[str] = Field(default=None, max_length=100)

    # Doctor fields
    registration_number: Optional[str] = Field(default=None, max_length=50)
    medical_council: Optional[str] = Field(default=None, max_length=100)
    specialty: Optional[str] = Field(default=None, max_length=64)
    qualifications: Optional[str] = Field(default=None, max_length=255)
    hospital_affiliation: Optional[str] = Field(default=None, max_length=255)
    hpr_id: Optional[str] = Field(default=None, max_length=100)

    # Lab fields
    facility_name: Optional[str] = Field(default=None, max_length=255)
    license_number: Optional[str] = Field(default=None, max_length=100)
    accreditation: Optional[str] = Field(default=None, max_length=50)
    hfr_id: Optional[str] = Field(default=None, max_length=100)

    # Pharmacy fields
    pharmacy_name: Optional[str] = Field(default=None, max_length=255)
    drug_license_number: Optional[str] = Field(default=None, max_length=100)
    address_line: Optional[str] = Field(default=None, max_length=500)
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    pincode: Optional[str] = Field(default=None, max_length=10)


class LoginRequest(BaseModel):
    """Email + password sign-in payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False
    dpdp_consent_accepted: bool = False
    clinic_name: Optional[str] = Field(default=None, max_length=255)


class ChangePasswordRequest(BaseModel):
    """Authenticated password update payload."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AdminStatusUpdateRequest(BaseModel):
    """Admin payload to suspend or reactivate a user."""

    is_active: bool


class AdminVerifyRequest(BaseModel):
    """Admin payload to verify or unverify a user account/license."""

    is_verified: bool


class AdminResetPasswordRequest(BaseModel):
    """Admin pilot password-reset payload."""

    new_password: str = Field(min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    """Password confirmation required for DPDP account erasure/anonymization."""

    password: str = Field(min_length=1, max_length=128)


class AppointDistrictAdminRequest(BaseModel):
    """Super Admin payload to create a District Admin scoped to an LGD district."""

    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    state_lgd_code: str = Field(min_length=1, max_length=4)
    district_name: str = Field(min_length=2, max_length=100)


class UpgradeClinicRequest(BaseModel):
    """Solo Private OPD owner payload to upgrade to Hospital/Nursing Home with dedicated admin."""

    facility_type: Literal["hospital", "nursing_home"]
    clinic_name: str = Field(min_length=2, max_length=255)
    admin_full_name: str = Field(min_length=2, max_length=255)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=128)
