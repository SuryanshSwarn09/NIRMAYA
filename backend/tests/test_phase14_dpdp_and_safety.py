"""Phase 14 tests: prod security guards, ABDM 503 flag, DPDP consent/audit/export/delete, clinic grouping."""

from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import DEFAULT_DEV_SECRET_KEY, Settings, settings, validate_runtime_security
from app.core.cors import get_allowed_origins, get_security_headers
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.clinic import Clinic
from app.models.doctor import DoctorProfile
from app.models.enums import UserRole
from tests.factories import DEFAULT_TEST_PASSWORD, auth_headers, create_active_consultation, create_user_with_profile


@pytest_asyncio.fixture
async def p14_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def _override_get_db():
        async with maker() as s:
            yield s

    app.dependency_overrides[get_db] = _override_get_db
    try:
        async with maker() as session:
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                yield session, ac
    finally:
        app.dependency_overrides.clear()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


def test_production_startup_guard_rejects_default_secret_and_debug():
    unsafe_secret = Settings(ENVIRONMENT="production", DEBUG=False, SECRET_KEY=DEFAULT_DEV_SECRET_KEY)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_runtime_security(unsafe_secret)

    short_secret = Settings(ENVIRONMENT="staging", DEBUG=False, SECRET_KEY="too-short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_runtime_security(short_secret)

    unsafe_debug = Settings(ENVIRONMENT="production", DEBUG=True, SECRET_KEY="x" * 40)
    with pytest.raises(RuntimeError, match="DEBUG"):
        validate_runtime_security(unsafe_debug)

    safe_prod = Settings(ENVIRONMENT="production", DEBUG=False, SECRET_KEY="x" * 40)
    validate_runtime_security(safe_prod)

    headers = get_security_headers()
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "camera=(self)" in headers["Permissions-Policy"]
    assert "Content-Security-Policy" in headers
    assert "*" not in get_allowed_origins()


@pytest.mark.asyncio
async def test_disabled_abdm_live_routes_return_503(p14_env, monkeypatch):
    _, client = p14_env
    monkeypatch.setattr(settings, "ABDM_LIVE_ENABLED", False)
    r = await client.get("/api/v1/abdm/m3/consent/consents/test-id")
    assert r.status_code == 503


@pytest.mark.asyncio
async def test_dpdp_consent_required_and_clinic_grouping(p14_env):
    session, client = p14_env

    no_consent = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "patient",
            "full_name": "No Consent",
            "email": "noconsent@example.com",
            "password": DEFAULT_TEST_PASSWORD,
        },
    )
    assert no_consent.status_code == 422

    doc_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "doctor",
            "full_name": "Dr Clinic A",
            "email": "doc.clinic@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "registration_number": "SMC-CLINIC-001",
            "clinic_name": "Sunrise Pilot Clinic",
            "city": "Pune",
            "dpdp_consent_accepted": True,
        },
    )
    assert doc_reg.status_code == 201, doc_reg.text
    assert doc_reg.json()["data"]["user"]["dpdp_consent_at"] is not None

    clinic = (await session.execute(select(Clinic).where(Clinic.name == "Sunrise Pilot Clinic"))).scalar_one()
    doc_prof = (
        await session.execute(
            select(DoctorProfile).where(DoctorProfile.registration_number == "SMC-CLINIC-001")
        )
    ).scalar_one()
    assert doc_prof.clinic_id == clinic.id


@pytest.mark.asyncio
async def test_dpdp_access_log_export_and_delete_account(p14_env):
    session, client = p14_env
    pat, pat_prof = await create_user_with_profile(session, UserRole.PATIENT)
    other_pat, _ = await create_user_with_profile(session, UserRole.PATIENT)
    doc, doc_prof = await create_user_with_profile(session, UserRole.DOCTOR)
    await create_active_consultation(session, doc_prof.id, pat_prof.id)

    # Doctor reads patient profile -> persistent AccessAuditLog row created
    read_res = await client.get(f"/api/v1/patients/{pat_prof.id}", headers=auth_headers(doc))
    assert read_res.status_code == 200

    # Patient sees who viewed their record; unrelated patient sees empty list
    log_res = await client.get("/api/v1/patients/me/access-log", headers=auth_headers(pat))
    assert log_res.status_code == 200
    logs = log_res.json()["data"]
    assert len(logs) >= 1
    assert logs[0]["actor_role"] == "doctor"
    assert logs[0]["action"] == "read_patient"

    other_log = await client.get("/api/v1/patients/me/access-log", headers=auth_headers(other_pat))
    assert other_log.json()["data"] == []

    # Export returns own data only
    export_res = await client.get("/api/v1/patients/me/export", headers=auth_headers(pat))
    assert export_res.status_code == 200
    bundle = export_res.json()["data"]
    assert bundle["user"]["email"] == pat.email
    assert bundle["patient_profile"]["id"] == pat_prof.id
    assert len(bundle["access_logs"]) >= 1

    # Delete rejects wrong password, succeeds with real password, anonymizes & blocks login
    bad_del = await client.request(
        "DELETE", "/api/v1/patients/me", json={"password": "wrong-password"}, headers=auth_headers(pat)
    )
    assert bad_del.status_code == 401

    ok_del = await client.request(
        "DELETE", "/api/v1/patients/me", json={"password": DEFAULT_TEST_PASSWORD}, headers=auth_headers(pat)
    )
    assert ok_del.status_code == 200

    login_after = await client.post(
        "/api/v1/auth/login", json={"email": pat.email, "password": DEFAULT_TEST_PASSWORD}
    )
    assert login_after.status_code == 401
