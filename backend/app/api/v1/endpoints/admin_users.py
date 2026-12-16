"""Admin user directory, verification, suspension, and pilot password-reset API."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin
from app.core.exceptions import EntityNotFoundException
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import (
    AdminResetPasswordRequest,
    AdminStatusUpdateRequest,
    AdminVerifyRequest,
)
from app.schemas.common import APIResponse
from app.schemas.user import UserResponse

router = APIRouter()


@router.get("/users", response_model=APIResponse[dict], status_code=status.HTTP_200_OK)
async def list_users(
    role: Optional[UserRole] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    stmt = select(User).order_by(User.created_at.desc()).offset(skip).limit(limit)
    count_stmt = select(func.count(User.id))
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    users = (await db.execute(stmt)).scalars().all()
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
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    user = await _load_user(db, user_id)
    user.is_verified = payload.is_verified
    if user.pharmacy_facility:
        user.pharmacy_facility.is_verified = payload.is_verified
    await db.commit()
    await db.refresh(user)
    return APIResponse(message="Verification status updated", data=UserResponse.model_validate(user))


@router.patch("/users/{user_id}/status", response_model=APIResponse[UserResponse])
async def update_user_status(
    user_id: str,
    payload: AdminStatusUpdateRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[UserResponse]:
    user = await _load_user(db, user_id)
    user.is_active = payload.is_active
    await db.commit()
    await db.refresh(user)
    return APIResponse(message="Account status updated", data=UserResponse.model_validate(user))


@router.post("/users/{user_id}/reset-password", response_model=APIResponse[dict])
async def reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    user = await _load_user(db, user_id)
    user.password_hash = get_password_hash(payload.new_password)
    await db.commit()
    return APIResponse(message="Password reset", data={"user_id": user.id, "reset": True})
