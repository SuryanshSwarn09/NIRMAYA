"""Admin user directory, verification, suspension, and pilot password-reset API."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, require_any_admin
from app.core.exceptions import ConflictException, EntityNotFoundException, PermissionDeniedException
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.clinic import Clinic
from app.models.doctor import DoctorProfile
from app.models.enums import FacilityType, UserRole
from app.models.lab import DiagnosticLabFacility
from app.models.pharmacy import PharmacyFacility
from app.models.user import User
from app.schemas.auth import (
    AdminResetPasswordRequest,
    AdminStatusUpdateRequest,
    AdminVerifyRequest,
    AppointDistrictAdminRequest,
)
from app.schemas.common import APIResponse
from app.schemas.user import UserResponse
from app.services.facility_service import (
    covers_jurisdiction,
    get_owned_clinic,
    get_user_clinic_id,
    normalize_jurisdiction_path,
)

router = APIRouter()


async def _clinic_member_user_ids(db: AsyncSession, clinic_ids: list[str]) -> set[str]:
    if not clinic_ids:
        return set()
    ids: set[str] = set()
    for model in (DoctorProfile, DiagnosticLabFacility, PharmacyFacility):
        rows = (await db.execute(select(model.user_id).where(model.clinic_id.in_(clinic_ids)))).scalars().all()
        ids.update(rows)
    admin_rows = (
        await db.execute(select(Clinic.admin_user_id).where(Clinic.id.in_(clinic_ids), Clinic.admin_user_id.isnot(None)))
    ).scalars().all()
    ids.update(r for r in admin_rows if r)
    return ids


async def _assert_can_manage_user(
    db: AsyncSession,
    actor: User,
    target: User,
    *,
    is_verify: bool = False,
    new_verified: bool = False,
) -> None:
    if actor.role == UserRole.ADMIN:
        return
    if target.id == actor.id:
        raise PermissionDeniedException("You cannot verify, suspend, or reset your own account here")
    if target.role in (UserRole.ADMIN, UserRole.DISTRICT_ADMIN):
        raise PermissionDeniedException("Only Super Admin can manage administrator accounts")

    if actor.role == UserRole.HOSPITAL_ADMIN:
        owned = await get_owned_clinic(db, actor)
        if not owned:
            raise PermissionDeniedException("No hospital assigned to this admin account")
        if target.role not in (UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY):
            raise PermissionDeniedException("Hospital Admins can only manage doctors, labs, and pharmacies in their hospital")
        target_clinic_id = await get_user_clinic_id(db, target)
        if target_clinic_id != owned.id:
            raise PermissionDeniedException("Target user does not belong to your hospital")
        if is_verify and new_verified and not owned.is_verified:
            raise PermissionDeniedException(
                "Your hospital must be verified by a District or Super Admin before verifying staff"
            )
        return

    if actor.role == UserRole.DISTRICT_ADMIN:
        if target.role == UserRole.PATIENT:
            raise PermissionDeniedException("District Admins cannot access or manage patient accounts")
        target_clinic_id = await get_user_clinic_id(db, target)
        if not target_clinic_id:
            raise PermissionDeniedException("Target user is not attached to any facility in your district")
        clinic = (await db.execute(select(Clinic).where(Clinic.id == target_clinic_id))).scalar_one_or_none()
        if not clinic or not covers_jurisdiction(actor.jurisdiction_path, clinic.jurisdiction_path):
            raise PermissionDeniedException("Target facility is outside your assigned district jurisdiction")
        return

    raise PermissionDeniedException("Insufficient administrative scope")


@router.get("/users", response_model=APIResponse[dict], status_code=status.HTTP_200_OK)
async def list_users(
    role: Optional[UserRole] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    actor: User = Depends(require_any_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    stmt = select(User).order_by(User.created_at.desc())
    count_stmt = select(func.count(User.id))

    if actor.role == UserRole.HOSPITAL_ADMIN:
        owned = await get_owned_clinic(db, actor)
        if not owned:
            return APIResponse(message="Users retrieved", data={"items": [], "total": 0})
        member_ids = await _clinic_member_user_ids(db, [owned.id])
        member_ids.discard(actor.id)
        if not member_ids:
            return APIResponse(message="Users retrieved", data={"items": [], "total": 0})
        stmt = stmt.where(User.id.in_(member_ids), User.role.in_([UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY]))
        count_stmt = count_stmt.where(
            User.id.in_(member_ids), User.role.in_([UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY])
        )
    elif actor.role == UserRole.DISTRICT_ADMIN:
        all_clinics = (await db.execute(select(Clinic))).scalars().all()
        scoped_ids = [c.id for c in all_clinics if covers_jurisdiction(actor.jurisdiction_path, c.jurisdiction_path)]
        member_ids = await _clinic_member_user_ids(db, scoped_ids)
        if not member_ids:
            return APIResponse(message="Users retrieved", data={"items": [], "total": 0})
        allowed_roles = [UserRole.DOCTOR, UserRole.LAB, UserRole.PHARMACY, UserRole.HOSPITAL_ADMIN]
        stmt = stmt.where(User.id.in_(member_ids), User.role.in_(allowed_roles))
        count_stmt = count_stmt.where(User.id.in_(member_ids), User.role.in_(allowed_roles))

    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    users = (await db.execute(stmt.offset(skip).limit(limit))).scalars().all()
    total = (await db.execute(count_stmt)).scalar_one()
    return APIResponse(
        message="Users retrieved",
        data={
            "items": [UserResponse.model_validate(u).model_dump(mode="json") for u in users],
            "total": total,
        },
    )


async def _load_user(db: AsyncSession, user_id: str) -> User:
    stmt = (
        select(User)
        .options(selectinload(User.doctor_profile), selectinload(User.pharmacy_facility))
        .where(User.id == user_id)
    )
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise EntityNotFoundException("User", user_id)
    return user


@router.patch("/users/{user_id}/verify", response_model=APIResponse[UserResponse])
async def verify_user(
    user_id: str,
    payload: AdminVerifyRequest,
    actor: User = Depends(require_any_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    user = await _load_user(db, user_id)
    await _assert_can_manage_user(db, actor, user, is_verify=True, new_verified=payload.is_verified)
    user.is_verified = payload.is_verified
    if user.pharmacy_facility:
        user.pharmacy_facility.is_verified = payload.is_verified
    owned = await get_owned_clinic(db, user)
    if owned and owned.facility_type == FacilityType.PRIVATE_OPD.value:
        owned.is_verified = payload.is_verified
    await db.commit()
    await db.refresh(user)
    return APIResponse(message="Verification status updated", data=UserResponse.model_validate(user))


@router.patch("/users/{user_id}/status", response_model=APIResponse[UserResponse])
async def update_user_status(
    user_id: str,
    payload: AdminStatusUpdateRequest,
    actor: User = Depends(require_any_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    user = await _load_user(db, user_id)
    await _assert_can_manage_user(db, actor, user)
    user.is_active = payload.is_active
    await db.commit()
    await db.refresh(user)
    return APIResponse(message="Account status updated", data=UserResponse.model_validate(user))


@router.post("/users/{user_id}/reset-password", response_model=APIResponse[dict])
async def reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    actor: User = Depends(require_any_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    user = await _load_user(db, user_id)
    await _assert_can_manage_user(db, actor, user)
    user.password_hash = get_password_hash(payload.new_password)
    await db.commit()
    return APIResponse(message="Password reset", data={"user_id": user.id, "reset": True})


@router.post("/district-admins", response_model=APIResponse[UserResponse], status_code=status.HTTP_201_CREATED)
async def appoint_district_admin(
    payload: AppointDistrictAdminRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    """Super Admin endpoint to create a District Admin bound to a normalized LGD district path."""
    clean_email = payload.email.strip().lower()
    if (await db.execute(select(User.id).where(User.email == clean_email))).scalar_one_or_none():
        raise ConflictException("An account with this email already exists", error_code="EMAIL_EXISTS")
    j_path = normalize_jurisdiction_path(payload.state_lgd_code, payload.district_name)
    user = User(
        email=clean_email,
        full_name=payload.full_name.strip(),
        role=UserRole.DISTRICT_ADMIN,
        password_hash=get_password_hash(payload.password),
        is_active=True,
        is_verified=True,
        jurisdiction_path=j_path,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return APIResponse(message="District Admin appointed", data=UserResponse.model_validate(user))
