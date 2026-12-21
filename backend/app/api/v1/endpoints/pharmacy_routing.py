"""Closed-loop prescription routing to a chosen pharmacy and fulfillment status tracking."""

from typing import Any, Dict, List, Literal
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_active_user
from app.core.exceptions import EntityNotFoundException, PermissionDeniedException
from app.db.session import get_db
from app.models.doctor import DoctorProfile
from app.models.enums import UserRole
from app.models.medication_request import MedicationRequest
from app.models.patient import PatientProfile
from app.models.pharmacy import PharmacyFacility
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.email_service import create_notification, send_email

router = APIRouter()


class RouteRxRequest(BaseModel):
    pharmacy_id: str


class FulfillmentUpdateRequest(BaseModel):
    fulfillment_status: Literal["pending", "partial", "dispensed"]


async def notify_fulfillment_update(
    db: AsyncSession,
    rx: MedicationRequest,
    new_status: str,
) -> None:
    """Send privacy-safe notifications to patient and prescribing doctor when Rx status changes."""
    if new_status not in ("partial", "dispensed"):
        return
    label = "Dispensed" if new_status == "dispensed" else "Partially Dispensed"
    pat = (
        await db.execute(
            select(PatientProfile).options(selectinload(PatientProfile.user)).where(PatientProfile.id == rx.patient_id)
        )
    ).scalar_one_or_none()
    if pat and pat.user:
        await create_notification(
            db,
            user_id=pat.user.id,
            title=f"Prescription {label}",
            body=f"Your prescription status is now '{new_status}'. Sign in to NIRMAYA to check details.",
            category="dispense",
        )
    if rx.doctor_id:
        doc = (
            await db.execute(
                select(DoctorProfile).options(selectinload(DoctorProfile.user)).where(DoctorProfile.id == rx.doctor_id)
            )
        ).scalar_one_or_none()
        if doc and doc.user:
            await create_notification(
                db,
                user_id=doc.user.id,
                title=f"Rx {label} by Pharmacy",
                body=f"Prescription #{rx.id[:8]} was marked '{new_status}' by the pharmacy.",
                category="dispense",
            )


@router.get("/pharmacy/directory", response_model=APIResponse[List[Dict[str, Any]]], status_code=status.HTTP_200_OK)
async def list_pharmacy_directory(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[List[Dict[str, Any]]]:
    """Non-PHI list of registered pharmacies (same-clinic pharmacies sorted first)."""
    if current_user.role not in (UserRole.DOCTOR, UserRole.PATIENT, UserRole.ADMIN, UserRole.PHARMACY):
        raise PermissionDeniedException("Not authorized to browse pharmacy directory")

    caller_clinic_id = None
    if current_user.role == UserRole.DOCTOR:
        doc = (await db.execute(select(DoctorProfile).where(DoctorProfile.user_id == current_user.id))).scalar_one_or_none()
        caller_clinic_id = doc.clinic_id if doc else None

    rows = (await db.execute(select(PharmacyFacility).order_by(PharmacyFacility.pharmacy_name.asc()))).scalars().all()
    rows.sort(key=lambda p: (0 if caller_clinic_id and p.clinic_id == caller_clinic_id else 1, 0 if p.is_verified else 1))
    return APIResponse(
        message="Pharmacies retrieved",
        data=[
            {
                "id": p.id,
                "pharmacy_name": p.pharmacy_name,
                "city": p.city,
                "state": p.state,
                "is_verified": p.is_verified,
                "clinic_id": p.clinic_id,
            }
            for p in rows
        ],
    )


@router.post("/prescriptions/{prescription_id}/route", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def route_prescription_to_pharmacy(
    prescription_id: str,
    payload: RouteRxRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Route a prescription directly to a selected pharmacy's incoming queue."""
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise PermissionDeniedException("Only doctors or administrators can route prescriptions")

    rx = (await db.execute(select(MedicationRequest).where(MedicationRequest.id == prescription_id))).scalar_one_or_none()
    if not rx:
        raise EntityNotFoundException("MedicationRequest", prescription_id)

    if current_user.role == UserRole.DOCTOR:
        doc = (await db.execute(select(DoctorProfile).where(DoctorProfile.user_id == current_user.id))).scalar_one_or_none()
        if not doc or (rx.doctor_id and rx.doctor_id != doc.id):
            raise PermissionDeniedException("You can only route prescriptions you authored")

    pharm = (
        await db.execute(
            select(PharmacyFacility).options(selectinload(PharmacyFacility.user)).where(PharmacyFacility.id == payload.pharmacy_id)
        )
    ).scalar_one_or_none()
    if not pharm:
        raise EntityNotFoundException("PharmacyFacility", payload.pharmacy_id)

    rx.target_pharmacy_id = pharm.id
    rx.fulfillment_status = "pending"
    if pharm.user:
        await create_notification(
            db,
            user_id=pharm.user.id,
            title="New Routed Prescription",
            body=f"Prescription #{rx.id[:8]} was routed to {pharm.pharmacy_name}. Open your queue to fulfill.",
            category="prescription",
        )
        await send_email(
            pharm.user.email,
            "NIRMAYA: New Prescription in Pharmacy Queue",
            "A new prescription has been routed to your pharmacy desk on NIRMAYA. Sign in to view and fulfill.",
        )
    await db.commit()
    return APIResponse(
        message="Prescription routed to pharmacy",
        data={"id": rx.id, "target_pharmacy_id": pharm.id, "pharmacy_name": pharm.pharmacy_name, "fulfillment_status": rx.fulfillment_status},
    )


@router.get("/pharmacy/queue", response_model=APIResponse[List[Dict[str, Any]]], status_code=status.HTTP_200_OK)
async def get_pharmacy_incoming_queue(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[List[Dict[str, Any]]]:
    """Incoming prescriptions routed specifically to the caller's pharmacy (or all routed for Super Admin)."""
    if current_user.role not in (UserRole.PHARMACY, UserRole.ADMIN):
        raise PermissionDeniedException("Pharmacy queue is restricted to pharmacy staff")

    stmt = (
        select(MedicationRequest)
        .options(
            selectinload(MedicationRequest.medication),
            selectinload(MedicationRequest.patient).selectinload(PatientProfile.user),
            selectinload(MedicationRequest.doctor).selectinload(DoctorProfile.user),
        )
        .where(MedicationRequest.target_pharmacy_id.isnot(None))
        .order_by(MedicationRequest.updated_at.desc())
    )
    if current_user.role == UserRole.PHARMACY:
        pharm = (await db.execute(select(PharmacyFacility).where(PharmacyFacility.user_id == current_user.id))).scalar_one_or_none()
        if not pharm:
            return APIResponse(message="No pharmacy profile linked", data=[])
        stmt = stmt.where(MedicationRequest.target_pharmacy_id == pharm.id)

    rows = (await db.execute(stmt)).scalars().all()
    items = [
        {
            "id": rx.id,
            "patient_id": rx.patient_id,
            "patient_name": rx.patient.user.full_name if rx.patient and rx.patient.user else "Patient",
            "doctor_name": rx.doctor.user.full_name if rx.doctor and rx.doctor.user else "Clinician",
            "medication_id": rx.medication_id,
            "medication_name": rx.medication.name if rx.medication else rx.medication_id,
            "dosage_text": rx.dosage_text,
            "dispense_quantity": rx.dispense_quantity,
            "dispense_unit": rx.dispense_unit,
            "status": rx.status.value if hasattr(rx.status, "value") else str(rx.status),
            "fulfillment_status": rx.fulfillment_status,
            "target_pharmacy_id": rx.target_pharmacy_id,
            "authored_on": rx.authored_on.isoformat() if rx.authored_on else None,
        }
        for rx in rows
    ]
    return APIResponse(message="Pharmacy queue retrieved", data=items)


@router.patch("/prescriptions/{prescription_id}/fulfillment", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_200_OK)
async def update_rx_fulfillment_status(
    prescription_id: str,
    payload: FulfillmentUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[Dict[str, Any]]:
    """Update fulfillment_status (pending -> partial -> dispensed) with ownership isolation."""
    if current_user.role not in (UserRole.PHARMACY, UserRole.ADMIN):
        raise PermissionDeniedException("Only the assigned pharmacy or admin can update fulfillment status")

    rx = (await db.execute(select(MedicationRequest).where(MedicationRequest.id == prescription_id))).scalar_one_or_none()
    if not rx:
        raise EntityNotFoundException("MedicationRequest", prescription_id)

    if current_user.role == UserRole.PHARMACY:
        pharm = (await db.execute(select(PharmacyFacility).where(PharmacyFacility.user_id == current_user.id))).scalar_one_or_none()
        if not pharm or rx.target_pharmacy_id != pharm.id:
            raise PermissionDeniedException("This prescription is not routed to your pharmacy")

    rx.fulfillment_status = payload.fulfillment_status
    await notify_fulfillment_update(db, rx, payload.fulfillment_status)
    await db.commit()
    return APIResponse(
        message="Fulfillment status updated",
        data={"id": rx.id, "fulfillment_status": rx.fulfillment_status},
    )
