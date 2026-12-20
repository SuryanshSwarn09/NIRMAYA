"""Private per-doctor custom Repeat Rx template CRUD endpoints."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user
from app.core.exceptions import EntityNotFoundException, PermissionDeniedException
from app.db.session import get_db
from app.models.doctor import DoctorProfile
from app.models.enums import UserRole
from app.models.rx_template import DoctorRxTemplate
from app.models.user import User
from app.schemas.common import APIResponse

router = APIRouter()


class RxTemplatePayload(BaseModel):
    label: str = Field(min_length=1, max_length=100)
    medication_name: str = Field(min_length=1, max_length=255)
    generic_name: Optional[str] = Field(default=None, max_length=255)
    brand_name: Optional[str] = Field(default=None, max_length=255)
    strength: Optional[str] = Field(default=None, max_length=80)
    form: str = Field(default="tablet", max_length=50)
    route: str = Field(default="oral", max_length=40)
    dose_quantity: float = Field(default=1.0, gt=0, le=10000)
    dose_unit: str = Field(default="mg", max_length=30)
    frequency: int = Field(default=1, ge=1, le=6)
    meal_timing: str = Field(default="after_meals", max_length=30)
    duration_days: int = Field(default=5, ge=1, le=365)
    dispense_quantity: int = Field(default=10, ge=1, le=500)
    dispense_unit: str = Field(default="tablets", max_length=40)
    indication: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = Field(default=None, max_length=1000)


class RxTemplateUpdate(BaseModel):
    label: Optional[str] = Field(default=None, min_length=1, max_length=100)
    medication_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    generic_name: Optional[str] = Field(default=None, max_length=255)
    brand_name: Optional[str] = Field(default=None, max_length=255)
    strength: Optional[str] = Field(default=None, max_length=80)
    form: Optional[str] = Field(default=None, max_length=50)
    route: Optional[str] = Field(default=None, max_length=40)
    dose_quantity: Optional[float] = Field(default=None, gt=0, le=10000)
    dose_unit: Optional[str] = Field(default=None, max_length=30)
    frequency: Optional[int] = Field(default=None, ge=1, le=6)
    meal_timing: Optional[str] = Field(default=None, max_length=30)
    duration_days: Optional[int] = Field(default=None, ge=1, le=365)
    dispense_quantity: Optional[int] = Field(default=None, ge=1, le=500)
    dispense_unit: Optional[str] = Field(default=None, max_length=40)
    indication: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = Field(default=None, max_length=1000)


class RxTemplateResponse(RxTemplatePayload):
    id: str
    doctor_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


async def _resolve_doctor(db: AsyncSession, current_user: User) -> DoctorProfile:
    if current_user.role != UserRole.DOCTOR:
        raise PermissionDeniedException("Only doctors can manage personal Repeat Rx templates")
    doc = (
        await db.execute(select(DoctorProfile).where(DoctorProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if not doc:
        raise PermissionDeniedException("Doctor profile not found")
    return doc


@router.get("", response_model=APIResponse[List[RxTemplateResponse]], status_code=status.HTTP_200_OK)
async def list_my_rx_templates(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[List[RxTemplateResponse]]:
    doc = await _resolve_doctor(db, current_user)
    rows = (
        await db.execute(
            select(DoctorRxTemplate)
            .where(DoctorRxTemplate.doctor_id == doc.id)
            .order_by(DoctorRxTemplate.label.asc())
        )
    ).scalars().all()
    return APIResponse(
        message="Rx templates retrieved",
        data=[RxTemplateResponse.model_validate(r) for r in rows],
    )


@router.post("", response_model=APIResponse[RxTemplateResponse], status_code=status.HTTP_201_CREATED)
async def create_rx_template(
    payload: RxTemplatePayload,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[RxTemplateResponse]:
    doc = await _resolve_doctor(db, current_user)
    data = payload.model_dump()
    data["label"] = data["label"].strip()
    data["medication_name"] = data["medication_name"].strip()
    row = DoctorRxTemplate(doctor_id=doc.id, **data)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return APIResponse(message="Rx template saved", data=RxTemplateResponse.model_validate(row))


@router.patch("/{template_id}", response_model=APIResponse[RxTemplateResponse], status_code=status.HTTP_200_OK)
async def update_rx_template(
    template_id: str,
    payload: RxTemplateUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[RxTemplateResponse]:
    doc = await _resolve_doctor(db, current_user)
    row = (
        await db.execute(
            select(DoctorRxTemplate).where(
                DoctorRxTemplate.id == template_id,
                DoctorRxTemplate.doctor_id == doc.id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise EntityNotFoundException("RxTemplate", template_id)
    for field, val in payload.model_dump(exclude_unset=True).items():
        if isinstance(val, str):
            val = val.strip()
        setattr(row, field, val)
    await db.commit()
    await db.refresh(row)
    return APIResponse(message="Rx template updated", data=RxTemplateResponse.model_validate(row))


@router.delete("/{template_id}", response_model=APIResponse[dict], status_code=status.HTTP_200_OK)
async def delete_rx_template(
    template_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    doc = await _resolve_doctor(db, current_user)
    row = (
        await db.execute(
            select(DoctorRxTemplate).where(
                DoctorRxTemplate.id == template_id,
                DoctorRxTemplate.doctor_id == doc.id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise EntityNotFoundException("RxTemplate", template_id)
    await db.delete(row)
    await db.commit()
    return APIResponse(message="Rx template deleted", data={"id": template_id, "deleted": True})
