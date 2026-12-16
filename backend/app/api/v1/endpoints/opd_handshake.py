"""Authenticated REST endpoints for dual-mode mutual OPD QR check-in and consultation consent."""

from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_doctor, require_patient
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import APIResponse
from app.services import opd_handshake_service as svc

router = APIRouter()


class DeskQrRotateRequest(BaseModel):
    room_label: str = Field(default="OPD Room 1", max_length=100)


class QrScanRequest(BaseModel):
    qr_payload: Optional[str] = None
    short_code: Optional[str] = Field(default=None, min_length=6, max_length=6)
    room_label: Optional[str] = Field(default="OPD Room 1", max_length=100)


class CallPatientRequest(BaseModel):
    room_label: Optional[str] = Field(default=None, max_length=100)


@router.post("/qr/patient/mint", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def mint_patient_qr(user: User = Depends(require_patient), db: AsyncSession = Depends(get_db)):
    return APIResponse(message="Patient 2-minute QR minted", data=await svc.mint_patient_qr(db, user))


@router.get("/qr/doctor/current", response_model=APIResponse[Optional[dict]])
async def current_desk_qr(user: User = Depends(require_doctor), db: AsyncSession = Depends(get_db)):
    return APIResponse(message="Active desk QR metadata", data=await svc.get_current_desk_qr(db, user))


@router.post("/qr/doctor/rotate", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def rotate_desk_qr(
    payload: DeskQrRotateRequest,
    user: User = Depends(require_doctor),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(message="Doctor desk QR rotated", data=await svc.rotate_desk_qr(db, user, payload.room_label))


@router.delete("/qr/doctor/revoke", response_model=APIResponse[dict])
async def revoke_desk_qr(user: User = Depends(require_doctor), db: AsyncSession = Depends(get_db)):
    return APIResponse(message="Doctor desk QR revoked", data=await svc.revoke_desk_qr(db, user))


@router.post("/qr/scan-doctor", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def scan_doctor_qr(
    payload: QrScanRequest,
    user: User = Depends(require_patient),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(
        message="Checked into doctor OPD queue",
        data=await svc.scan_doctor_qr(db, user, payload.qr_payload, payload.short_code),
    )


@router.post("/qr/scan-patient", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def scan_patient_qr(
    payload: QrScanRequest,
    user: User = Depends(require_doctor),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(
        message="Handshake sent; awaiting patient confirmation",
        data=await svc.scan_patient_qr(db, user, payload.qr_payload, payload.short_code, payload.room_label or "OPD Room 1"),
    )


@router.post("/sessions/{session_id}/call", response_model=APIResponse[dict])
async def call_patient(
    session_id: str,
    payload: CallPatientRequest,
    user: User = Depends(require_doctor),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(message="Patient called for confirmation", data=await svc.call_waiting_patient(db, session_id, user, payload.room_label))


@router.post("/sessions/{session_id}/confirm", response_model=APIResponse[dict])
async def confirm_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(message="OPD consultation confirmed", data=await svc.confirm_session(db, session_id, user))


@router.post("/sessions/{session_id}/deny", response_model=APIResponse[dict])
async def deny_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(message="OPD handshake denied", data=await svc.deny_session(db, session_id, user))


@router.post("/sessions/{session_id}/end", response_model=APIResponse[dict])
async def end_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(message="OPD consultation ended; live access revoked", data=await svc.end_session(db, session_id, user))


@router.get("/sessions/active", response_model=APIResponse[list[dict]])
async def active_sessions(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(message="Active OPD sessions", data=await svc.list_active_sessions(db, user))
