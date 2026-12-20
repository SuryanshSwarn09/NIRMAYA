"""Tiered facility (Solo OPD / Hospital / Nursing Home) and district jurisdiction helpers."""

import re
import secrets
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, ConflictException, PermissionDeniedException
from app.core.security import get_password_hash
from app.models.clinic import Clinic
from app.models.doctor import DoctorProfile
from app.models.enums import AdminLevelEnum, FacilityType, UserRole
from app.models.lab import DiagnosticLabFacility
from app.models.pharmacy import PharmacyFacility
from app.models.user import User
from app.services.administrative_hierarchy_service import hierarchy_service

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def get_state_by_lgd(state_lgd_code: str) -> Optional[Dict[str, Any]]:
    code = state_lgd_code.strip().zfill(2)
    unit = hierarchy_service.get_unit_by_lgd_code(code)
    if not unit or unit.unit_level != AdminLevelEnum.STATE:
        return None
    return {"lgd_code": code, "name": unit.name, "path": unit.path}


def list_regions() -> Dict[str, Any]:
    states = sorted(
        hierarchy_service.list_units(level=AdminLevelEnum.STATE, limit=100),
        key=lambda u: u.name,
    )
    districts = hierarchy_service.list_units(level=AdminLevelEnum.DISTRICT, limit=500)
    by_state: Dict[str, List[Dict[str, str]]] = {}
    for d in districts:
        parts = d.path.split(".")
        if len(parts) >= 3:
            by_state.setdefault(parts[1], []).append(
                {"name": d.name.replace(" District", ""), "lgd_code": d.lgd_code or "", "path": d.path}
            )
    return {
        "states": [
            {
                "lgd_code": s.lgd_code or "",
                "name": s.name,
                "districts": sorted(by_state.get(s.lgd_code or "", []), key=lambda x: x["name"]),
            }
            for s in states
        ]
    }


def normalize_jurisdiction_path(state_lgd_code: str, district_name: str) -> str:
    state_info = get_state_by_lgd(state_lgd_code)
    if not state_info:
        raise AppException("Invalid State/UT LGD code", status_code=422, error_code="INVALID_STATE")
    clean_dist = re.sub(r"\s+district$", "", district_name.strip(), flags=re.IGNORECASE)
    if not clean_dist:
        raise AppException("District name is required", status_code=422, error_code="INVALID_DISTRICT")
    prefix = f"{state_info['path']}."
    for d in hierarchy_service.list_units(level=AdminLevelEnum.DISTRICT, limit=500):
        if d.path.startswith(prefix):
            seeded = re.sub(r"\s+district$", "", d.name.strip(), flags=re.IGNORECASE)
            if seeded.lower() == clean_dist.lower():
                return d.path
    slug = _slugify(clean_dist)
    if not slug:
        raise AppException("Invalid district name", status_code=422, error_code="INVALID_DISTRICT")
    return f"{state_info['path']}.{slug}"


def covers_jurisdiction(actor_path: Optional[str], target_path: Optional[str]) -> bool:
    if not actor_path or not target_path:
        return False
    return target_path == actor_path or target_path.startswith(f"{actor_path}.")


async def generate_join_code(db: AsyncSession) -> str:
    for _ in range(10):
        part1 = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(4))
        part2 = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(2))
        code = f"NIR-{part1}-{part2}"
        exists = (await db.execute(select(Clinic.id).where(Clinic.join_code == code))).scalar_one_or_none()
        if not exists:
            return code
    raise AppException("Could not generate unique join code", status_code=500)


async def get_clinic_by_join_code(db: AsyncSession, join_code: str) -> Optional[Clinic]:
    code = join_code.strip().upper()
    if not code:
        return None
    return (await db.execute(select(Clinic).where(Clinic.join_code == code))).scalar_one_or_none()


async def get_owned_clinic(db: AsyncSession, user: User) -> Optional[Clinic]:
    return (
        await db.execute(select(Clinic).where(Clinic.admin_user_id == user.id))
    ).scalars().first()


async def get_user_clinic_id(db: AsyncSession, user: User) -> Optional[str]:
    owned = await get_owned_clinic(db, user)
    if owned:
        return owned.id
    if user.role == UserRole.DOCTOR:
        return (
            await db.execute(select(DoctorProfile.clinic_id).where(DoctorProfile.user_id == user.id))
        ).scalar_one_or_none()
    if user.role == UserRole.LAB:
        return (
            await db.execute(select(DiagnosticLabFacility.clinic_id).where(DiagnosticLabFacility.user_id == user.id))
        ).scalar_one_or_none()
    if user.role == UserRole.PHARMACY:
        return (
            await db.execute(select(PharmacyFacility.clinic_id).where(PharmacyFacility.user_id == user.id))
        ).scalar_one_or_none()
    return None


async def clinic_staff_counts(db: AsyncSession, clinic_id: str) -> Dict[str, int]:
    docs = (
        await db.execute(select(func.count(DoctorProfile.id)).where(DoctorProfile.clinic_id == clinic_id))
    ).scalar_one()
    labs = (
        await db.execute(select(func.count(DiagnosticLabFacility.id)).where(DiagnosticLabFacility.clinic_id == clinic_id))
    ).scalar_one()
    pharms = (
        await db.execute(select(func.count(PharmacyFacility.id)).where(PharmacyFacility.clinic_id == clinic_id))
    ).scalar_one()
    return {"doctors": docs, "labs": labs, "pharmacies": pharms}


async def enforce_single_doctor_opd(db: AsyncSession, clinic: Clinic) -> None:
    if clinic.facility_type != FacilityType.PRIVATE_OPD.value:
        return
    doc_count = (
        await db.execute(select(func.count(DoctorProfile.id)).where(DoctorProfile.clinic_id == clinic.id))
    ).scalar_one()
    if doc_count >= 1:
        raise ConflictException(
            "A Solo Private OPD allows only 1 doctor. Ask the OPD owner to upgrade to a Hospital or Nursing Home and assign a dedicated Hospital Admin first.",
            error_code="PRIVATE_OPD_LIMIT_REACHED",
        )


async def create_clinic_for_owner(
    db: AsyncSession,
    *,
    name: str,
    facility_type: FacilityType,
    owner_user_id: str,
    state_lgd_code: Optional[str] = None,
    district_name: Optional[str] = None,
    city: Optional[str] = None,
    state_name: Optional[str] = None,
) -> Clinic:
    resolved_state = state_name.strip() if state_name else None
    j_path: Optional[str] = None
    lgd_clean: Optional[str] = None
    dist_clean: Optional[str] = district_name.strip() if district_name else None
    if state_lgd_code and dist_clean:
        state_info = get_state_by_lgd(state_lgd_code)
        if not state_info:
            raise AppException("Invalid State/UT LGD code", status_code=422, error_code="INVALID_STATE")
        lgd_clean = state_info["lgd_code"]
        resolved_state = resolved_state or state_info["name"]
        j_path = normalize_jurisdiction_path(lgd_clean, dist_clean)

    clinic = Clinic(
        name=name.strip(),
        facility_type=facility_type.value,
        state_lgd_code=lgd_clean,
        district_name=dist_clean,
        jurisdiction_path=j_path,
        city=city.strip() if city else dist_clean,
        state=resolved_state,
        admin_user_id=owner_user_id,
        join_code=await generate_join_code(db),
        is_verified=False,
    )
    db.add(clinic)
    await db.flush()
    return clinic


async def upgrade_private_opd_to_hospital(
    db: AsyncSession,
    *,
    actor: User,
    facility_type: str,
    clinic_name: str,
    admin_full_name: str,
    admin_email: str,
    admin_password: str,
) -> tuple[Clinic, User]:
    clinic = await get_owned_clinic(db, actor)
    if not clinic or clinic.facility_type != FacilityType.PRIVATE_OPD.value:
        raise PermissionDeniedException("Only the owning doctor of a Solo Private OPD can upgrade this facility")
    if facility_type not in (FacilityType.HOSPITAL.value, FacilityType.NURSING_HOME.value):
        raise AppException("Target facility_type must be 'hospital' or 'nursing_home'", status_code=422)

    clean_email = admin_email.strip().lower()
    if (await db.execute(select(User.id).where(User.email == clean_email))).scalar_one_or_none():
        raise ConflictException("An account with this Hospital Admin email already exists", error_code="EMAIL_EXISTS")

    new_admin = User(
        email=clean_email,
        full_name=admin_full_name.strip(),
        role=UserRole.HOSPITAL_ADMIN,
        password_hash=get_password_hash(admin_password),
        is_active=True,
        is_verified=clinic.is_verified,
    )
    db.add(new_admin)
    await db.flush()

    clinic.name = clinic_name.strip() or clinic.name
    clinic.facility_type = facility_type
    clinic.admin_user_id = new_admin.id
    await db.commit()
    await db.refresh(clinic)
    await db.refresh(new_admin)
    return clinic, new_admin


def serialize_clinic(clinic: Clinic, *, counts: Optional[Dict[str, int]] = None, include_code: bool = False) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "id": clinic.id,
        "name": clinic.name,
        "facility_type": clinic.facility_type,
        "city": clinic.city,
        "district_name": clinic.district_name,
        "state": clinic.state,
        "state_lgd_code": clinic.state_lgd_code,
        "jurisdiction_path": clinic.jurisdiction_path,
        "admin_user_id": clinic.admin_user_id,
        "is_verified": clinic.is_verified,
    }
    if include_code:
        data["join_code"] = clinic.join_code
    if counts is not None:
        data["counts"] = counts
    return data
