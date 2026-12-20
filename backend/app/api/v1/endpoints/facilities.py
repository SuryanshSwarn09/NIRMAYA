"""Facility lookup, solo OPD upgrade, join-code rotation, and district verification endpoints."""

from typing import Any, Dict, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_active_user,
    require_district_or_super_admin,
)
from app.core.exceptions import EntityNotFoundException, PermissionDeniedException
from app.db.session import get_db
from app.models.clinic import Clinic
from app.models.doctor import DoctorProfile
from app.models.enums import UserRole
from app.models.lab import DiagnosticLabFacility
from app.models.pharmacy import PharmacyFacility
from app.models.user import User
from app.schemas.auth import AdminVerifyRequest, UpgradeClinicRequest
from app.schemas.common import APIResponse
from app.services.facility_service import (
    clinic_staff_counts,
    covers_jurisdiction,
    generate_join_code,
    get_clinic_by_join_code,
    get_owned_clinic,
    get_user_clinic_id,
    list_regions,
    serialize_clinic,
    upgrade_private_opd_to_hospital,
)

router = APIRouter()


@router.get("/regions", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def get_regions() -> APIResponse[Dict[str, Any]]:
    """Public list of all 36 official LGD States/UTs and seeded districts."""
    return APIResponse(message="Regions retrieved", data=list_regions())


@router.get("/lookup", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def lookup_facility_by_code(
    join_code: str = Query(..., min_length=4, max_length=16),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Non-PHI facility preview for signup join-code verification."""
    clinic = await get_clinic_by_join_code(db, join_code)
    if not clinic:
        raise EntityNotFoundException("Facility", join_code)
    return APIResponse(
        message="Facility found",
        data={
            "id": clinic.id,
            "name": clinic.name,
            "facility_type": clinic.facility_type,
            "city": clinic.city,
            "district_name": clinic.district_name,
            "state": clinic.state,
            "is_verified": clinic.is_verified,
        },
    )


@router.get("/my", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def get_my_facility(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Return the caller's attached/owned facility metadata and non-PHI staff counts."""
    if current_user.role not in (
        UserRole.DOCTOR,
        UserRole.LAB,
        UserRole.PHARMACY,
        UserRole.HOSPITAL_ADMIN,
        UserRole.ADMIN,
    ):
        raise PermissionDeniedException("Facility workspace is available only to clinical and admin staff")

    clinic_id = await get_user_clinic_id(db, current_user)
    if not clinic_id:
        return APIResponse(message="No facility linked", data={"facility": None, "is_owner": False})

    clinic = (await db.execute(select(Clinic).where(Clinic.id == clinic_id))).scalar_one_or_none()
    if not clinic:
        return APIResponse(message="No facility linked", data={"facility": None, "is_owner": False})

    is_owner = clinic.admin_user_id == current_user.id or current_user.role == UserRole.ADMIN
    counts = await clinic_staff_counts(db, clinic.id)
    return APIResponse(
        message="Facility retrieved",
        data={
            "facility": serialize_clinic(clinic, counts=counts, include_code=is_owner),
            "is_owner": is_owner,
        },
    )


@router.post("/my/rotate-code", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def rotate_my_join_code(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Rotate the facility join code (owning hospital_admin or solo OPD doctor)."""
    clinic = await get_owned_clinic(db, current_user)
    if not clinic:
        raise PermissionDeniedException("Only the owning facility admin can rotate the join code")
    clinic.join_code = await generate_join_code(db)
    await db.commit()
    await db.refresh(clinic)
    return APIResponse(message="Join code rotated", data={"join_code": clinic.join_code})


@router.post("/my/upgrade", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def upgrade_my_private_opd(
    payload: UpgradeClinicRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Upgrade a Solo Private OPD to a Hospital/Nursing Home with a dedicated hospital_admin."""
    clinic, new_admin = await upgrade_private_opd_to_hospital(
        db,
        actor=current_user,
        facility_type=payload.facility_type,
        clinic_name=payload.clinic_name,
        admin_full_name=payload.admin_full_name,
        admin_email=payload.admin_email,
        admin_password=payload.admin_password,
    )
    return APIResponse(
        message="Facility upgraded with dedicated Hospital Admin",
        data={
            "facility": serialize_clinic(clinic, include_code=False),
            "hospital_admin": {
                "id": new_admin.id,
                "email": new_admin.email,
                "full_name": new_admin.full_name,
                "role": new_admin.role.value,
            },
        },
    )


@router.get("", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def list_facilities(
    current_user: User = Depends(require_district_or_super_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """List facilities (District Admin: own district only; Super Admin: all). Zero PHI."""
    clinics = (await db.execute(select(Clinic).order_by(Clinic.created_at.desc()))).scalars().all()
    if current_user.role == UserRole.DISTRICT_ADMIN:
        clinics = [c for c in clinics if covers_jurisdiction(current_user.jurisdiction_path, c.jurisdiction_path)]

    items: List[Dict[str, Any]] = []
    for c in clinics:
        counts = await clinic_staff_counts(db, c.id)
        items.append(serialize_clinic(c, counts=counts, include_code=False))
    return APIResponse(message="Facilities retrieved", data={"items": items, "total": len(items)})


@router.patch("/{clinic_id}/verify", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def verify_facility(
    clinic_id: str,
    payload: AdminVerifyRequest,
    current_user: User = Depends(require_district_or_super_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Verify or revoke a hospital, nursing home, or solo private OPD within jurisdiction."""
    clinic = (await db.execute(select(Clinic).where(Clinic.id == clinic_id))).scalar_one_or_none()
    if not clinic:
        raise EntityNotFoundException("Facility", clinic_id)
    if current_user.role == UserRole.DISTRICT_ADMIN and not covers_jurisdiction(
        current_user.jurisdiction_path, clinic.jurisdiction_path
    ):
        raise PermissionDeniedException("Facility is outside your assigned district jurisdiction")

    clinic.is_verified = payload.is_verified
    if clinic.admin_user_id:
        owner = (await db.execute(select(User).where(User.id == clinic.admin_user_id))).scalar_one_or_none()
        if owner:
            owner.is_verified = payload.is_verified
    await db.commit()
    await db.refresh(clinic)
    counts = await clinic_staff_counts(db, clinic.id)
    return APIResponse(
        message="Facility verification updated",
        data=serialize_clinic(clinic, counts=counts, include_code=False),
    )
