"""Phase 15 endpoints: private file upload/signed-url, notifications, and email password reset."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user, require_admin, verify_patient_access
from app.core.exceptions import (
    AppException,
    ConflictException,
    EntityNotFoundException,
    PermissionDeniedException,
)
from app.core.security import decode_access_token, get_password_hash
from app.db.session import get_db
from app.models.clinical_ops import FeedbackReport, Notification, PasswordResetToken, StoredFile
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.email_service import create_notification, send_email
from app.services.storage_service import (
    build_object_key,
    create_signed_download_url,
    upload_private_object,
    validate_upload,
)

router = APIRouter()


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


@router.post("/files/upload", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    category: str = Form(...),
    patient_id: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    data = await file.read()
    content_type = (file.content_type or "").lower()
    validate_upload(content_type, len(data), category)

    if patient_id:
        await verify_patient_access(patient_id, current_user, db)

    object_key = build_object_key(category, current_user.id, file.filename or "document")
    await upload_private_object(object_key, data, content_type)

    rec = StoredFile(
        patient_id=patient_id,
        owner_user_id=current_user.id,
        category=category,
        object_key=object_key,
        filename=file.filename or "document",
        content_type=content_type,
        size_bytes=len(data),
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)
    return APIResponse(
        message="File uploaded to private storage",
        data={
            "id": rec.id,
            "filename": rec.filename,
            "category": rec.category,
            "content_type": rec.content_type,
            "size_bytes": rec.size_bytes,
            "patient_id": rec.patient_id,
            "created_at": rec.created_at.isoformat(),
        },
    )


@router.get("/files", response_model=APIResponse[list[dict]])
async def list_files(
    patient_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[dict]]:
    if patient_id:
        await verify_patient_access(patient_id, current_user, db)
        stmt = select(StoredFile).where(StoredFile.patient_id == patient_id)
    elif current_user.role == UserRole.ADMIN:
        stmt = select(StoredFile)
    else:
        stmt = select(StoredFile).where(StoredFile.owner_user_id == current_user.id)
    rows = (await db.execute(stmt.order_by(StoredFile.created_at.desc()).limit(100))).scalars().all()
    return APIResponse(
        message="Files retrieved",
        data=[
            {
                "id": r.id,
                "filename": r.filename,
                "category": r.category,
                "content_type": r.content_type,
                "size_bytes": r.size_bytes,
                "patient_id": r.patient_id,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    )


@router.get("/files/{file_id}/signed-url", response_model=APIResponse[dict])
async def get_signed_file_url(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    rec = (await db.execute(select(StoredFile).where(StoredFile.id == file_id))).scalar_one_or_none()
    if not rec:
        raise EntityNotFoundException("StoredFile", file_id)

    authorized = rec.owner_user_id == current_user.id or current_user.role == UserRole.ADMIN
    if not authorized and rec.patient_id:
        await verify_patient_access(rec.patient_id, current_user, db)
        authorized = True
    if not authorized:
        raise PermissionDeniedException("Not authorized to access this file")

    signed_url = await create_signed_download_url(rec.object_key, expires_in=600)
    return APIResponse(
        message="Signed download URL generated",
        data={"id": rec.id, "signed_url": signed_url, "expires_in": 600},
    )


@router.get("/notifications", response_model=APIResponse[list[dict]])
async def list_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[dict]]:
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.user_id == current_user.id)
            .order_by(Notification.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return APIResponse(
        message="Notifications retrieved",
        data=[
            {
                "id": r.id,
                "title": r.title,
                "body": r.body,
                "category": r.category,
                "is_read": r.is_read,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    )


@router.post("/notifications/{notification_id}/read", response_model=APIResponse[dict])
async def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    row = (
        await db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not row:
        raise EntityNotFoundException("Notification", notification_id)
    row.is_read = True
    await db.commit()
    return APIResponse(message="Marked as read", data={"id": row.id, "is_read": True})


@router.post("/auth/forgot-password", response_model=APIResponse[dict])
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Always returns generic 200 to prevent email enumeration; sends 30-min reset token if active."""
    email = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email, User.is_active.is_(True)))).scalar_one_or_none()
    if user:
        raw_token = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=_hash_token(raw_token),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
        )
        await create_notification(
            db,
            user_id=user.id,
            title="Password reset requested",
            body="A 30-minute password reset link was requested for your account.",
            category="security",
        )
        await db.commit()
        reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={raw_token}"
        await send_email(
            user.email,
            "Reset your NIRMAYA password",
            f"Use this single-use link within 30 minutes to reset your password:\n{reset_link}",
        )
    return APIResponse(
        message="If an active account matches that email, a password reset link has been sent.",
        data={"requested": True},
    )


@router.post("/auth/reset-password", response_model=APIResponse[dict])
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    token_hash = _hash_token(payload.token.strip())
    rec = (
        await db.execute(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
    ).scalar_one_or_none()
    if not rec:
        raise AppException("Reset token is invalid", status_code=400, error_code="INVALID_RESET_TOKEN")
    if rec.used_at is not None:
        raise ConflictException("Reset token has already been used", error_code="TOKEN_USED")
    now = datetime.now(timezone.utc)
    if _as_utc(rec.expires_at) <= now:
        raise AppException("Reset token has expired", status_code=410, error_code="TOKEN_EXPIRED")

    burn = await db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.id == rec.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    if (burn.rowcount or 0) != 1:
        await db.rollback()
        raise ConflictException("Reset token has already been used", error_code="TOKEN_USED")

    user = (await db.execute(select(User).where(User.id == rec.user_id))).scalar_one_or_none()
    if not user or not user.is_active:
        await db.rollback()
        raise AppException("Account is unavailable", status_code=403, error_code="ACCOUNT_INACTIVE")
    user.password_hash = get_password_hash(payload.new_password)
    await db.commit()
    return APIResponse(message="Password has been reset. You can now sign in.", data={"reset": True})


class FeedbackCreateRequest(BaseModel):
    category: str = Field(default="bug", pattern=r"^(bug|ui|feature|other)$")
    message: str = Field(min_length=5, max_length=2000)
    page_path: Optional[str] = Field(default=None, max_length=255)


@router.post("/feedback", response_model=APIResponse[dict], status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    payload: FeedbackCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    user_id: Optional[str] = None
    raw = request.cookies.get("nirmaya_token")
    if not raw:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            raw = auth.split(" ", 1)[1].strip()
    if raw:
        try:
            claims = decode_access_token(raw)
            sub = claims.get("sub")
            if sub and (await db.execute(select(User.id).where(User.id == sub))).scalar_one_or_none():
                user_id = sub
        except Exception:
            user_id = None

    row = FeedbackReport(
        user_id=user_id,
        category=payload.category,
        message=payload.message.strip(),
        page_path=payload.page_path.strip() if payload.page_path else None,
        status="open",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return APIResponse(
        message="Thank you — feedback submitted",
        data={"id": row.id, "category": row.category, "status": row.status, "created_at": row.created_at.isoformat()},
    )


@router.get("/admin/feedback", response_model=APIResponse[list[dict]])
async def list_feedback(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[dict]]:
    rows = (
        await db.execute(select(FeedbackReport).order_by(FeedbackReport.created_at.desc()).limit(100))
    ).scalars().all()
    return APIResponse(
        message="Feedback reports retrieved",
        data=[
            {
                "id": r.id,
                "user_id": r.user_id,
                "category": r.category,
                "message": r.message,
                "page_path": r.page_path,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    )
