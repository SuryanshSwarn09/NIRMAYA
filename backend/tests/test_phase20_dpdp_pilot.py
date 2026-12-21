"""Phase 20 tests: DPDP Act 2023 versioned consent, honest pilot legal copy, and 108/112 alignment."""

from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app

ROOT = Path(__file__).resolve().parents[2]
PRIVACY_PAGE = ROOT / "frontend" / "src" / "app" / "privacy" / "page.tsx"
TERMS_PAGE = ROOT / "frontend" / "src" / "app" / "terms" / "page.tsx"


@pytest_asyncio.fixture
async def p20_env() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def _override_get_db():
        async with maker() as s:
            yield s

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
async def test_dpdp_consent_required_and_version_persisted(p20_env: AsyncClient):
    ac = p20_env
    denied = await ac.post(
        "/api/v1/auth/register",
        json={
            "role": "patient",
            "email": "noconsent@example.com",
            "password": "Password123!",
            "full_name": "No Consent User",
            "dpdp_consent_accepted": False,
        },
    )
    assert denied.status_code == 422

    ok = await ac.post(
        "/api/v1/auth/register",
        json={
            "role": "patient",
            "email": "consent@example.com",
            "password": "Password123!",
            "full_name": "Consent User",
            "dpdp_consent_accepted": True,
        },
    )
    assert ok.status_code == 201, ok.text
    token = ok.json()["data"]["access_token"]
    me = await ac.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    data = me.json()["data"]
    assert data["dpdp_consent_at"] is not None
    assert data["dpdp_consent_version"] == "v1.0-2026-12"


def test_privacy_and_terms_pages_honest_pilot_notices():
    privacy_src = PRIVACY_PAGE.read_text(encoding="utf-8")
    terms_src = TERMS_PAGE.read_text(encoding="utf-8")

    assert "ABDM M1-M3 Certified" not in privacy_src
    assert "v1.0-2026-12" in privacy_src
    assert "privacy@nirmaya.health" in privacy_src
    assert "Hospital Admins" in privacy_src and "District Admins" in privacy_src
    assert "zero access" in privacy_src.lower()

    assert "v1.0-2026-12" in terms_src
    assert "108 / 112" in terms_src
    assert "1075 / 112" not in terms_src
