"""Minimal DPDP Act 2023 audit logging, data export, anonymization, and clinic grouping helpers."""

from datetime import datetime, timezone
import hashlib
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.clinic import AccessAuditLog, Clinic
from app.models.condition import ClinicalCondition
from app.models.diagnostic import DiagnosticOrder, DiagnosticReport
from app.models.medication_request import MedicationRequest
from app.models.observation import ClinicalObservation
from app.models.opd_session import OpdCheckInSession
from app.models.patient import PatientProfile
from app.models.soap_note import SoapNote
from app.models.user import User


def hash_ip(raw_ip: Optional[str]) -> Optional[str]:
    if not raw_ip:
        return None
    return hashlib.sha256(f"{settings.SECRET_KEY}:{raw_ip}".encode("utf-8")).hexdigest()


async def record_access_audit(
    db: AsyncSession,
    *,
    patient_id: Optional[str],
    actor: Optional[User],
    action: str,
    resource: str,
    ip_address: Optional[str] = None,
) -> None:
    """Persist an access audit event without disrupting the caller on empty actors."""
    db.add(
        AccessAuditLog(
            patient_id=patient_id,
            actor_user_id=actor.id if actor else None,
            actor_name=actor.full_name if actor else "System",
            actor_role=actor.role.value if actor else "system",
            action=action,
            resource=resource,
            ip_hash=hash_ip(ip_address),
        )
    )
    await db.flush()


async def find_or_create_clinic(
    db: AsyncSession,
    name: str,
    city: Optional[str] = None,
    state: Optional[str] = None,
) -> Clinic:
    clean_name = name.strip()
    existing = (
        await db.execute(select(Clinic).where(func.lower(Clinic.name) == clean_name.lower()))
    ).scalars().first()
    if existing:
        return existing
    clinic = Clinic(
        name=clean_name,
        city=city.strip() if city else None,
        state=state.strip() if state else None,
    )
    db.add(clinic)
    await db.flush()
    return clinic


def _iso(val: Any) -> Any:
    if hasattr(val, "isoformat"):
        return val.isoformat()
    if hasattr(val, "value"):
        return val.value
    return val


def _dump_rows(rows: list[Any], fields: list[str]) -> list[dict[str, Any]]:
    return [{f: _iso(getattr(r, f, None)) for f in fields} for r in rows]


async def export_patient_bundle(db: AsyncSession, user: User, pat: Optional[PatientProfile]) -> dict[str, Any]:
    """Export only the authenticated patient's own clinical and access-audit records."""
    payload: dict[str, Any] = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "phone_number": user.phone_number,
            "role": user.role.value,
            "dpdp_consent_at": _iso(user.dpdp_consent_at),
            "created_at": _iso(user.created_at),
        },
        "patient_profile": None,
        "conditions": [],
        "observations": [],
        "soap_notes": [],
        "prescriptions": [],
        "diagnostic_orders": [],
        "diagnostic_reports": [],
        "opd_sessions": [],
        "access_logs": [],
    }
    if not pat:
        return payload

    payload["patient_profile"] = {
        "id": pat.id,
        "abha_number": pat.abha_number,
        "abha_address": pat.abha_address,
        "date_of_birth": _iso(pat.date_of_birth),
        "gender": _iso(pat.gender),
        "blood_group": _iso(pat.blood_group),
        "address_line": pat.address_line,
        "city": pat.city,
        "state": pat.state,
        "pincode": pat.pincode,
    }
    pid = pat.id
    payload["conditions"] = _dump_rows(
        (await db.execute(select(ClinicalCondition).where(ClinicalCondition.patient_id == pid))).scalars().all(),
        ["id", "code_value", "code_display", "clinical_status", "verification_status", "recorded_date", "note"],
    )
    payload["observations"] = _dump_rows(
        (await db.execute(select(ClinicalObservation).where(ClinicalObservation.patient_id == pid))).scalars().all(),
        ["id", "code_value", "code_display", "value_quantity", "value_unit", "value_string", "effective_date_time"],
    )
    payload["soap_notes"] = _dump_rows(
        (await db.execute(select(SoapNote).where(SoapNote.patient_id == pid))).scalars().all(),
        ["id", "title", "chief_complaint", "subjective", "objective", "assessment", "plan", "is_signed", "created_at"],
    )
    payload["prescriptions"] = _dump_rows(
        (await db.execute(select(MedicationRequest).where(MedicationRequest.patient_id == pid))).scalars().all(),
        ["id", "status", "dosage_text", "is_signed", "created_at"],
    )
    payload["diagnostic_orders"] = _dump_rows(
        (await db.execute(select(DiagnosticOrder).where(DiagnosticOrder.patient_id == pid))).scalars().all(),
        ["id", "code_value", "code_display", "status", "priority", "created_at"],
    )
    payload["diagnostic_reports"] = _dump_rows(
        (await db.execute(select(DiagnosticReport).where(DiagnosticReport.patient_id == pid))).scalars().all(),
        ["id", "code_display", "status", "conclusion", "is_abnormal", "created_at"],
    )
    payload["opd_sessions"] = _dump_rows(
        (await db.execute(select(OpdCheckInSession).where(OpdCheckInSession.patient_id == pid))).scalars().all(),
        ["id", "doctor_id", "room_label", "status", "confirmed_by_patient_at", "ended_at", "created_at"],
    )
    payload["access_logs"] = _dump_rows(
        (
            await db.execute(
                select(AccessAuditLog)
                .where(AccessAuditLog.patient_id == pid)
                .order_by(AccessAuditLog.created_at.desc())
            )
        ).scalars().all(),
        ["id", "actor_name", "actor_role", "action", "resource", "created_at"],
    )
    return payload


async def anonymize_patient_account(db: AsyncSession, user: User, pat: Optional[PatientProfile]) -> None:
    """Anonymize user & patient PII per DPDP right-to-erasure while retaining immutable audit links."""
    user.email = f"deleted-{user.id}@deleted.local"
    user.full_name = "Deleted User"
    user.phone_number = None
    user.password_hash = None
    user.is_active = False
    user.is_verified = False
    if pat:
        pat.abha_number = None
        pat.abha_address = None
        pat.address_line = None
        pat.city = None
        pat.state = None
        pat.pincode = None
        pat.emergency_contact_name = None
        pat.emergency_contact_phone = None
    await record_access_audit(
        db,
        patient_id=pat.id if pat else None,
        actor=user,
        action="account_deleted",
        resource="user",
    )
    await db.commit()
