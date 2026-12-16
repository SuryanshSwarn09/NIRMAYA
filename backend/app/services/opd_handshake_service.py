"""DB-backed mutual QR code OPD check-in and consultation consent service."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Optional
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.exceptions import (
    AppException,
    ConflictException,
    EntityNotFoundException,
    PermissionDeniedException,
)
from app.models.doctor import DoctorProfile
from app.models.opd_session import OpdCheckInSession, OpdDeskQrToken, PatientQrNonce
from app.models.patient import PatientProfile
from app.models.user import User

PATIENT_QR_TTL_SECONDS = 120
CONSULTATION_TTL_HOURS = 24


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _hmac_hex(raw: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()


def _short_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _audit_hash(parts: list[str]) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def _extract_raw_token(payload: str, expected_prefix: str) -> str:
    text = payload.strip()
    if text.startswith(f"{expected_prefix}:"):
        return text.split(":", 1)[1].strip()
    return text


async def _get_patient_profile(db: AsyncSession, user_id: str) -> PatientProfile:
    pat = (await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))).scalar_one_or_none()
    if not pat:
        raise PermissionDeniedException("Patient profile not found for this account")
    return pat


async def _get_doctor_profile(db: AsyncSession, user_id: str) -> DoctorProfile:
    doc = (await db.execute(select(DoctorProfile).where(DoctorProfile.user_id == user_id))).scalar_one_or_none()
    if not doc:
        raise PermissionDeniedException("Doctor profile not found for this account")
    return doc


async def has_active_consultation(db: AsyncSession, doctor_id: str, patient_id: str) -> bool:
    """True iff an active, non-expired, mutually confirmed consultation exists."""
    now = _now()
    rows = (
        await db.execute(
            select(OpdCheckInSession.expires_at).where(
                OpdCheckInSession.doctor_id == doctor_id,
                OpdCheckInSession.patient_id == patient_id,
                OpdCheckInSession.status == "in_consultation",
            )
        )
    ).scalars().all()
    return any((_as_utc(exp) is not None and _as_utc(exp) > now) for exp in rows)


async def _serialize_session(db: AsyncSession, s: OpdCheckInSession) -> dict:
    pat = (
        await db.execute(
            select(PatientProfile).options(selectinload(PatientProfile.user)).where(PatientProfile.id == s.patient_id)
        )
    ).scalar_one_or_none()
    doc = (
        await db.execute(
            select(DoctorProfile).options(selectinload(DoctorProfile.user)).where(DoctorProfile.id == s.doctor_id)
        )
    ).scalar_one_or_none()
    return {
        "id": s.id,
        "patient_id": s.patient_id,
        "patient_name": pat.user.full_name if pat and pat.user else "Patient",
        "patient_abha": pat.abha_number if pat else None,
        "doctor_id": s.doctor_id,
        "doctor_name": doc.user.full_name if doc and doc.user else "Doctor",
        "doctor_specialty": doc.specialty.value if doc and doc.specialty else None,
        "doctor_verified": bool(doc.user.is_verified) if doc and doc.user else False,
        "queue_token_no": s.queue_token_no,
        "room_label": s.room_label,
        "initiated_by": s.initiated_by,
        "requested_by_role": s.requested_by_role,
        "status": s.status,
        "confirmed_by_patient_at": s.confirmed_by_patient_at.isoformat() if s.confirmed_by_patient_at else None,
        "confirmed_by_doctor_at": s.confirmed_by_doctor_at.isoformat() if s.confirmed_by_doctor_at else None,
        "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        "ended_at": s.ended_at.isoformat() if s.ended_at else None,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


async def mint_patient_qr(db: AsyncSession, user: User) -> dict:
    pat = await _get_patient_profile(db, user.id)
    raw = secrets.token_urlsafe(24)
    code = _short_code()
    expires = _now() + timedelta(seconds=PATIENT_QR_TTL_SECONDS)
    db.add(
        PatientQrNonce(
            patient_id=pat.id,
            nonce_hash=_hmac_hex(raw),
            short_code=code,
            expires_at=expires,
        )
    )
    await db.commit()
    return {
        "qr_payload": f"NIRMAYA-PAT:{raw}",
        "short_code": code,
        "expires_at": expires.isoformat(),
        "ttl_seconds": PATIENT_QR_TTL_SECONDS,
    }


async def rotate_desk_qr(db: AsyncSession, user: User, room_label: str = "OPD Room 1") -> dict:
    doc = await _get_doctor_profile(db, user.id)
    now = _now()
    await db.execute(
        update(OpdDeskQrToken)
        .where(OpdDeskQrToken.doctor_id == doc.id, OpdDeskQrToken.is_active.is_(True))
        .values(is_active=False, revoked_at=now)
    )
    raw = secrets.token_urlsafe(24)
    code = _short_code()
    row = OpdDeskQrToken(
        doctor_id=doc.id,
        room_label=room_label.strip() or "OPD Room 1",
        token_hash=_hmac_hex(raw),
        short_code=code,
        is_active=True,
        rotated_at=now,
    )
    db.add(row)
    await db.commit()
    return {
        "id": row.id,
        "doctor_id": doc.id,
        "doctor_name": user.full_name,
        "room_label": row.room_label,
        "qr_payload": f"NIRMAYA-DOC:{raw}",
        "short_code": code,
        "is_active": True,
        "rotated_at": now.isoformat(),
    }


async def get_current_desk_qr(db: AsyncSession, user: User) -> Optional[dict]:
    doc = await _get_doctor_profile(db, user.id)
    row = (
        await db.execute(
            select(OpdDeskQrToken)
            .where(OpdDeskQrToken.doctor_id == doc.id, OpdDeskQrToken.is_active.is_(True))
            .order_by(OpdDeskQrToken.rotated_at.desc())
        )
    ).scalars().first()
    if not row:
        return None
    # Raw token is never persisted in DB; return metadata & active short_code.
    return {
        "id": row.id,
        "doctor_id": doc.id,
        "doctor_name": user.full_name,
        "room_label": row.room_label,
        "short_code": row.short_code,
        "is_active": row.is_active,
        "rotated_at": row.rotated_at.isoformat(),
    }


async def revoke_desk_qr(db: AsyncSession, user: User) -> dict:
    doc = await _get_doctor_profile(db, user.id)
    now = _now()
    res = await db.execute(
        update(OpdDeskQrToken)
        .where(OpdDeskQrToken.doctor_id == doc.id, OpdDeskQrToken.is_active.is_(True))
        .values(is_active=False, revoked_at=now)
    )
    await db.commit()
    return {"revoked": (res.rowcount or 0) > 0}


async def _next_queue_token(db: AsyncSession, doctor_id: str) -> int:
    start_of_day = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    mx = (
        await db.execute(
            select(func.max(OpdCheckInSession.queue_token_no)).where(
                OpdCheckInSession.doctor_id == doctor_id,
                OpdCheckInSession.created_at >= start_of_day,
            )
        )
    ).scalar_one_or_none()
    return int(mx or 0) + 1


async def scan_doctor_qr(db: AsyncSession, user: User, qr_payload: Optional[str], short_code: Optional[str]) -> dict:
    pat = await _get_patient_profile(db, user.id)
    if qr_payload:
        token_hash = _hmac_hex(_extract_raw_token(qr_payload, "NIRMAYA-DOC"))
        desk = (
            await db.execute(
                select(OpdDeskQrToken).where(OpdDeskQrToken.token_hash == token_hash, OpdDeskQrToken.is_active.is_(True))
            )
        ).scalar_one_or_none()
        initiated_by = "patient_scan"
    elif short_code:
        desk = (
            await db.execute(
                select(OpdDeskQrToken).where(OpdDeskQrToken.short_code == short_code.strip(), OpdDeskQrToken.is_active.is_(True))
            )
        ).scalar_one_or_none()
        initiated_by = "short_code"
    else:
        raise AppException("Provide qr_payload or 6-digit short_code", status_code=422)

    if not desk:
        raise PermissionDeniedException("Doctor OPD QR code is invalid or revoked")

    token_no = await _next_queue_token(db, desk.doctor_id)
    now = _now()
    session = OpdCheckInSession(
        patient_id=pat.id,
        doctor_id=desk.doctor_id,
        queue_token_no=token_no,
        room_label=desk.room_label,
        initiated_by=initiated_by,
        requested_by_role="patient",
        status="checked_in",
        confirmed_by_patient_at=now,
        audit_hash=_audit_hash([pat.id, desk.doctor_id, initiated_by, now.isoformat()]),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def scan_patient_qr(
    db: AsyncSession,
    user: User,
    qr_payload: Optional[str],
    short_code: Optional[str],
    room_label: str = "OPD Room 1",
) -> dict:
    doc = await _get_doctor_profile(db, user.id)
    if qr_payload:
        nonce_hash = _hmac_hex(_extract_raw_token(qr_payload, "NIRMAYA-PAT"))
        stmt = select(PatientQrNonce).where(PatientQrNonce.nonce_hash == nonce_hash)
        initiated_by = "doctor_scan"
    elif short_code:
        stmt = select(PatientQrNonce).where(PatientQrNonce.short_code == short_code.strip())
        initiated_by = "short_code"
    else:
        raise AppException("Provide qr_payload or 6-digit short_code", status_code=422)

    nonce = (await db.execute(stmt)).scalar_one_or_none()
    if not nonce:
        raise AppException("Patient QR code is invalid", status_code=400)
    if nonce.consumed_at is not None:
        raise ConflictException("Patient QR code has already been used", error_code="QR_REPLAY")
    now = _now()
    if _as_utc(nonce.expires_at) <= now:
        raise AppException("Patient QR code has expired", status_code=410, error_code="QR_EXPIRED")

    # Atomic single-use burn
    burn = await db.execute(
        update(PatientQrNonce)
        .where(PatientQrNonce.id == nonce.id, PatientQrNonce.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    if (burn.rowcount or 0) != 1:
        await db.rollback()
        raise ConflictException("Patient QR code has already been used", error_code="QR_REPLAY")

    token_no = await _next_queue_token(db, doc.id)
    session = OpdCheckInSession(
        patient_id=nonce.patient_id,
        doctor_id=doc.id,
        queue_token_no=token_no,
        room_label=room_label.strip() or "OPD Room 1",
        initiated_by=initiated_by,
        requested_by_role="doctor",
        status="awaiting_confirmation",
        confirmed_by_doctor_at=now,
        audit_hash=_audit_hash([nonce.patient_id, doc.id, initiated_by, now.isoformat()]),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def _load_authorized_session(db: AsyncSession, session_id: str, user: User) -> tuple[OpdCheckInSession, str]:
    session = (await db.execute(select(OpdCheckInSession).where(OpdCheckInSession.id == session_id))).scalar_one_or_none()
    if not session:
        raise EntityNotFoundException("OpdCheckInSession", session_id)
    if user.role.value == "doctor":
        doc = await _get_doctor_profile(db, user.id)
        if session.doctor_id != doc.id:
            raise PermissionDeniedException("Not authorized for this OPD session")
        return session, "doctor"
    if user.role.value == "patient":
        pat = await _get_patient_profile(db, user.id)
        if session.patient_id != pat.id:
            raise PermissionDeniedException("Not authorized for this OPD session")
        return session, "patient"
    raise PermissionDeniedException("Only the participating doctor or patient can act on this OPD session")


async def call_waiting_patient(db: AsyncSession, session_id: str, user: User, room_label: Optional[str] = None) -> dict:
    session, actor = await _load_authorized_session(db, session_id, user)
    if actor != "doctor":
        raise PermissionDeniedException("Only the doctor can call a waiting patient")
    if session.status != "checked_in":
        raise ConflictException(f"Cannot call session in status '{session.status}'")
    now = _now()
    session.status = "awaiting_confirmation"
    session.requested_by_role = "doctor"
    session.confirmed_by_doctor_at = now
    if room_label:
        session.room_label = room_label.strip()
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def confirm_session(db: AsyncSession, session_id: str, user: User) -> dict:
    session, actor = await _load_authorized_session(db, session_id, user)
    if session.status != "awaiting_confirmation":
        raise ConflictException(f"Cannot confirm session in status '{session.status}'")
    if session.requested_by_role == actor:
        raise PermissionDeniedException("The receiving party must confirm the OPD handshake")
    now = _now()
    if actor == "patient":
        session.confirmed_by_patient_at = now
    else:
        session.confirmed_by_doctor_at = now
    session.status = "in_consultation"
    session.expires_at = now + timedelta(hours=CONSULTATION_TTL_HOURS)
    from app.services.dpdp_service import record_access_audit
    await record_access_audit(
        db, patient_id=session.patient_id, actor=user, action="opd_handshake_confirmed", resource="opd_session"
    )
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def deny_session(db: AsyncSession, session_id: str, user: User) -> dict:
    session, _ = await _load_authorized_session(db, session_id, user)
    if session.status not in ("checked_in", "awaiting_confirmation"):
        raise ConflictException(f"Cannot deny session in status '{session.status}'")
    session.status = "denied"
    session.ended_at = _now()
    session.ended_by_user_id = user.id
    from app.services.dpdp_service import record_access_audit
    await record_access_audit(
        db, patient_id=session.patient_id, actor=user, action="opd_handshake_denied", resource="opd_session"
    )
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def end_session(db: AsyncSession, session_id: str, user: User) -> dict:
    session, _ = await _load_authorized_session(db, session_id, user)
    if session.status not in ("checked_in", "awaiting_confirmation", "in_consultation"):
        raise ConflictException(f"Cannot end session in status '{session.status}'")
    session.status = "completed"
    session.ended_at = _now()
    session.ended_by_user_id = user.id
    from app.services.dpdp_service import record_access_audit
    await record_access_audit(
        db, patient_id=session.patient_id, actor=user, action="opd_consultation_ended", resource="opd_session"
    )
    await db.commit()
    await db.refresh(session)
    return await _serialize_session(db, session)


async def list_active_sessions(db: AsyncSession, user: User) -> list[dict]:
    now = _now()
    active_statuses = ("checked_in", "awaiting_confirmation", "in_consultation")
    stmt = select(OpdCheckInSession).where(OpdCheckInSession.status.in_(active_statuses)).order_by(OpdCheckInSession.created_at.desc())
    if user.role.value == "doctor":
        doc = await _get_doctor_profile(db, user.id)
        stmt = stmt.where(OpdCheckInSession.doctor_id == doc.id)
    elif user.role.value == "patient":
        pat = await _get_patient_profile(db, user.id)
        stmt = stmt.where(OpdCheckInSession.patient_id == pat.id)
    else:
        return []
    rows = (await db.execute(stmt)).scalars().all()
    out = []
    dirty = False
    for s in rows:
        if s.status == "in_consultation" and s.expires_at and _as_utc(s.expires_at) <= now:
            s.status = "expired"
            dirty = True
            continue
        out.append(await _serialize_session(db, s))
    if dirty:
        await db.commit()
    return out
