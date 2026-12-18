"""Phase 16 tests: /health 200/503, Sentry PII-safe init, feedback RBAC, and workflow YAML validity."""

from pathlib import Path
from typing import AsyncGenerator
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app, init_sentry
from app.models.enums import UserRole
from tests.factories import auth_headers, create_user_with_profile


@pytest_asyncio.fixture
async def p16_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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
async def test_health_returns_503_when_db_fails_and_200_when_live(client: AsyncClient):
    down_probe = {"status": "unreachable", "latency_ms": None, "database_type": "postgresql", "error": "down"}
    with patch("app.api.v1.endpoints.health.check_db_health", return_value=down_probe):
        res = await client.get("/api/v1/health")
        assert res.status_code == 503
        assert res.json()["data"]["status"] == "degraded"

    up_probe = {"status": "healthy", "latency_ms": 1.2, "database_type": "postgresql", "error": None}
    with patch("app.api.v1.endpoints.health.check_db_health", return_value=up_probe):
        res = await client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["data"]["status"] == "healthy"
        assert (await client.head("/api/v1/health")).status_code == 200

    with patch("app.api.v1.endpoints.health.check_db_health", return_value=down_probe):
        assert (await client.head("/api/v1/health")).status_code == 503


@pytest.mark.asyncio
async def test_feedback_submission_persists_and_admin_only_list(p16_env):
    session, client = p16_env
    pat, _ = await create_user_with_profile(session, UserRole.PATIENT)
    admin, _ = await create_user_with_profile(session, UserRole.ADMIN)

    sub = await client.post(
        "/api/v1/feedback",
        json={"category": "bug", "message": "QR scan button clipped on narrow mobile", "page_path": "/patient"},
        headers=auth_headers(pat),
    )
    assert sub.status_code == 201

    assert (await client.get("/api/v1/admin/feedback")).status_code == 401
    assert (await client.get("/api/v1/admin/feedback", headers=auth_headers(pat))).status_code == 403

    listing = await client.get("/api/v1/admin/feedback", headers=auth_headers(admin))
    assert listing.status_code == 200
    rows = listing.json()["data"]
    assert len(rows) == 1
    assert rows[0]["page_path"] == "/patient"
    assert rows[0]["user_id"] == pat.id


def test_sentry_noop_without_dsn_and_pii_disabled():
    assert init_sentry(Settings(SENTRY_DSN="")) is False

    import sys
    import types
    captured = {}
    fake_sentry = types.SimpleNamespace(init=lambda **kw: captured.update(kw))
    with patch.dict(sys.modules, {"sentry_sdk": fake_sentry}):
        assert init_sentry(Settings(SENTRY_DSN="https://example@sentry.io/1")) is True
    assert captured.get("send_default_pii") is False


def test_github_workflows_exist_and_have_expected_sections():
    root = Path(__file__).resolve().parents[2]
    ci_text = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    backup_text = (root / ".github" / "workflows" / "db-backup.yml").read_text(encoding="utf-8")
    assert "pytest" in ci_text and "typecheck" in ci_text and "npm run build" in ci_text
    assert "pg_dump" in backup_text and "AES256" in backup_text and "retention-days: 14" in backup_text
