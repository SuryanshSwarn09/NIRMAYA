"""Tests for manual email+password auth, Pharmacy role RBAC, admin verification, and sandbox purge."""

from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import get_password_hash, verify_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.enums import UserRole
from tests.factories import DEFAULT_TEST_PASSWORD, auth_headers, create_user_with_profile


@pytest_asyncio.fixture
async def db_and_client() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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


@pytest.mark.asyncio
async def test_register_login_me_logout_all_four_roles(db_and_client):
    _, client = db_and_client
    payloads = [
        {
            "role": "patient",
            "full_name": "Pilot Patient",
            "email": "pat1@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "dpdp_consent_accepted": True,
        },
        {
            "role": "doctor",
            "full_name": "Dr Pilot One",
            "email": "doc1@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "registration_number": "SMC-PILOT-001",
            "dpdp_consent_accepted": True,
        },
        {
            "role": "lab",
            "full_name": "Pilot Lab Lead",
            "facility_name": "Pilot Diagnostics",
            "email": "lab1@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "license_number": "LAB-PILOT-001",
            "dpdp_consent_accepted": True,
        },
        {
            "role": "pharmacy",
            "full_name": "Pilot Pharmacist",
            "pharmacy_name": "Pilot Medicos",
            "email": "rx1@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "drug_license_number": "DL-PILOT-001",
            "remember_me": True,
            "dpdp_consent_accepted": True,
        },
    ]

    from app.core.rate_limit import rate_limiter

    for body in payloads:
        rate_limiter.clear()
        reg = await client.post("/api/v1/auth/register", json=body)
        assert reg.status_code == 201, reg.text
        user = reg.json()["data"]["user"]
        assert user["role"] == body["role"]
        assert user["is_active"] is True
        assert user["is_verified"] is False
        assert "nirmaya_token" in reg.cookies
        set_cookie = reg.headers.get("set-cookie", "").lower()
        assert "httponly" in set_cookie
        assert "samesite=lax" in set_cookie

        me = await client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["data"]["email"] == body["email"]

        out = await client.post("/api/v1/auth/logout")
        assert out.status_code == 200
        me_after = await client.get("/api/v1/auth/me")
        assert me_after.status_code == 401

        login = await client.post(
            "/api/v1/auth/login",
            json={
                "email": body["email"],
                "password": DEFAULT_TEST_PASSWORD,
                "remember_me": bool(body.get("remember_me")),
            },
        )
        assert login.status_code == 200
        if body.get("remember_me"):
            assert login.json()["data"]["expires_in"] == 30 * 86400
        else:
            assert login.json()["data"]["expires_in"] == 7 * 86400
        await client.post("/api/v1/auth/logout")


@pytest.mark.asyncio
async def test_duplicate_email_license_and_admin_self_registration_blocked(db_and_client):
    _, client = db_and_client

    admin_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "admin",
            "full_name": "Bad Admin",
            "email": "evil@example.com",
            "password": DEFAULT_TEST_PASSWORD,
        },
    )
    assert admin_reg.status_code == 403

    r1 = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "pharmacy",
            "full_name": "Pharm A",
            "pharmacy_name": "Pharm A",
            "email": "pharma@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "drug_license_number": "DL-DUP-001",
            "dpdp_consent_accepted": True,
        },
    )
    assert r1.status_code == 201

    dup_email = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "patient",
            "full_name": "Dup Email",
            "email": "pharma@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "dpdp_consent_accepted": True,
        },
    )
    assert dup_email.status_code == 409

    dup_license = await client.post(
        "/api/v1/auth/register",
        json={
            "role": "pharmacy",
            "full_name": "Pharm B",
            "pharmacy_name": "Pharm B",
            "email": "pharmb@example.com",
            "password": DEFAULT_TEST_PASSWORD,
            "drug_license_number": "DL-DUP-001",
            "dpdp_consent_accepted": True,
        },
    )
    assert dup_license.status_code == 409


@pytest.mark.asyncio
async def test_wrong_password_suspended_and_admin_verify_flow(db_and_client):
    session, client = db_and_client
    admin, _ = await create_user_with_profile(session, UserRole.ADMIN)
    pharm, _ = await create_user_with_profile(session, UserRole.PHARMACY, is_verified=False)

    bad_pw = await client.post("/api/v1/auth/login", json={"email": pharm.email, "password": "wrong-password"})
    assert bad_pw.status_code == 401
    assert "invalid email or password" in bad_pw.text.lower()

    unknown = await client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"})
    assert unknown.status_code == 401
    assert "invalid email or password" in unknown.text.lower()

    # Admin verifies pharmacy user -> flips both User.is_verified and PharmacyFacility.is_verified
    verify_res = await client.patch(
        f"/api/v1/admin/users/{pharm.id}/verify",
        json={"is_verified": True},
        headers=auth_headers(admin),
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["data"]["is_verified"] is True

    # Admin suspends user -> login returns 403
    suspend_res = await client.patch(
        f"/api/v1/admin/users/{pharm.id}/status",
        json={"is_active": False},
        headers=auth_headers(admin),
    )
    assert suspend_res.status_code == 200
    assert suspend_res.json()["data"]["is_active"] is False

    blocked_login = await client.post(
        "/api/v1/auth/login",
        json={"email": pharm.email, "password": DEFAULT_TEST_PASSWORD},
    )
    assert blocked_login.status_code == 403


@pytest.mark.asyncio
async def test_pharmacy_rbac_and_change_password(db_and_client):
    session, client = db_and_client
    pharm, _ = await create_user_with_profile(session, UserRole.PHARMACY)
    headers = auth_headers(pharm)

    assert (await client.get("/api/v1/auth/roles/pharmacy-only", headers=headers)).status_code == 200
    assert (await client.get("/api/v1/auth/roles/doctor-only", headers=headers)).status_code == 403
    assert (await client.get("/api/v1/auth/roles/admin-only", headers=headers)).status_code == 403
    assert (await client.get("/api/v1/admin/users", headers=headers)).status_code == 403

    # Change password rejects wrong current password
    bad_chg = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "wrong-password", "new_password": "NewPilot!Password2"},
        headers=headers,
    )
    assert bad_chg.status_code == 401

    ok_chg = await client.post(
        "/api/v1/auth/change-password",
        json={"current_password": DEFAULT_TEST_PASSWORD, "new_password": "NewPilot!Password2"},
        headers=headers,
    )
    assert ok_chg.status_code == 200

    assert (
        await client.post("/api/v1/auth/login", json={"email": pharm.email, "password": DEFAULT_TEST_PASSWORD})
    ).status_code == 401
    assert (
        await client.post("/api/v1/auth/login", json={"email": pharm.email, "password": "NewPilot!Password2"})
    ).status_code == 200


@pytest.mark.asyncio
async def test_test_token_blocked_in_production_and_rate_limit(db_and_client, monkeypatch):
    _, client = db_and_client

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    blocked = await client.post("/api/v1/auth/test-token", json={"email": "x@example.com", "role": "patient"})
    assert blocked.status_code == 403

    # Restore test env and verify auth rate limiter triggers 429
    monkeypatch.setattr(settings, "ENVIRONMENT", "test")
    statuses = []
    for _ in range(settings.RATE_LIMIT_AUTH_PER_MINUTE + 3):
        r = await client.post("/api/v1/auth/login", json={"email": "miss@example.com", "password": "bad-password"})
        statuses.append(r.status_code)
    assert 429 in statuses


def test_bcrypt_hashing_and_zero_runtime_sandbox_imports():
    pw = "Pilot!Check123"
    hashed = get_password_hash(pw)
    assert hashed.startswith("$2")
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    assert verify_password(pw, None) is False
    assert verify_password(pw, "not-a-bcrypt-hash") is False

    app_root = Path(__file__).resolve().parents[1] / "app"
    banned = ("app.db.fixtures", "app.db.seeder", "app.services.demo_service", "app.schemas.demo", "endpoints.demo")
    offenders = []
    for py in app_root.rglob("*.py"):
        text = py.read_text(encoding="utf-8", errors="ignore")
        for token in banned:
            if token in text:
                offenders.append((str(py), token))
    assert offenders == [], f"Unexpected sandbox imports in runtime app: {offenders}"
