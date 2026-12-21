"""Tests for read-only GET /api/v1/doctors/me endpoint (Phase 21)."""

from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture
async def doc_me_env() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def _override_get_db():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest.mark.asyncio
async def test_doctors_me_returns_own_profile_and_blocks_non_doctors(doc_me_env: AsyncClient):
    # Unauthenticated -> 401
    unauth = await doc_me_env.get("/api/v1/doctors/me")
    assert unauth.status_code == 401

    # Register a doctor with real credentials
    doc_res = await doc_me_env.post(
        "/api/v1/auth/register",
        json={
            "role": "doctor",
            "email": "dr.me@example.com",
            "password": "Password123!",
            "full_name": "Dr. Real Profile",
            "dpdp_consent_accepted": True,
            "registration_number": "DMC-2026-4412",
            "medical_council": "Delhi Medical Council (DMC)",
            "specialty": "Pediatrics",
            "hpr_id": "dr.real.profile@hpr.abdm",
            "state_lgd_code": "07",
            "district_name": "New Delhi",
            "clinic_name": "Real Care OPD",
        },
    )
    assert doc_res.status_code == 201, doc_res.text
    doc_token = doc_res.json()["data"]["access_token"]

    me_res = await doc_me_env.get(
        "/api/v1/doctors/me",
        headers={"Authorization": f"Bearer {doc_token}"},
    )
    assert me_res.status_code == 200, me_res.text
    data = me_res.json()["data"]
    assert data["registration_number"] == "DMC-2026-4412"
    assert data["medical_council"] == "Delhi Medical Council (DMC)"
    assert data["specialty"] == "Pediatrics"
    assert data["hpr_id"] == "dr.real.profile@hpr.abdm"

    # Patient role -> 403
    pat_res = await doc_me_env.post(
        "/api/v1/auth/register",
        json={
            "role": "patient",
            "email": "pat.me@example.com",
            "password": "Password123!",
            "full_name": "Patient Viewer",
            "dpdp_consent_accepted": True,
        },
    )
    assert pat_res.status_code == 201, pat_res.text
    pat_token = pat_res.json()["data"]["access_token"]
    blocked = await doc_me_env.get(
        "/api/v1/doctors/me",
        headers={"Authorization": f"Bearer {pat_token}"},
    )
    assert blocked.status_code == 403
