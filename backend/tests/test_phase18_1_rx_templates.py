"""Phase 18.1 tests: private per-doctor CRUD Repeat Rx templates and cross-doctor/role isolation."""

from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.enums import UserRole
from tests.factories import auth_headers, create_user_with_profile


@pytest_asyncio.fixture
async def rx_tpl_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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
async def test_doctor_rx_template_crud_and_custom_specialty_drug(rx_tpl_env):
    db, ac = rx_tpl_env
    doc_a, _ = await create_user_with_profile(db, UserRole.DOCTOR, email="peds@example.com")
    doc_b, _ = await create_user_with_profile(db, UserRole.DOCTOR, email="neuro@example.com")
    pat, _ = await create_user_with_profile(db, UserRole.PATIENT, email="pat@example.com")
    ha, _ = await create_user_with_profile(db, UserRole.HOSPITAL_ADMIN, email="ha@example.com")
    da, _ = await create_user_with_profile(db, UserRole.DISTRICT_ADMIN, email="da@example.com")

    hdr_a = auth_headers(doc_a)
    hdr_b = auth_headers(doc_b)

    # Create free-text pediatric syrup template
    create = await ac.post(
        "/api/v1/rx-templates",
        headers=hdr_a,
        json={
            "label": "Peds Fever - Calpol Syrup",
            "medication_name": "Paracetamol 120mg/5ml Oral Suspension",
            "generic_name": "Paracetamol",
            "brand_name": "Calpol Paediatric",
            "strength": "120mg/5ml",
            "form": "syrup",
            "route": "oral",
            "dose_quantity": 5,
            "dose_unit": "ml",
            "frequency": 3,
            "meal_timing": "after_meals",
            "duration_days": 3,
            "dispense_quantity": 1,
            "dispense_unit": "bottle",
            "indication": "R50.9 - Acute Fever",
            "notes": "Shake well before use",
        },
    )
    assert create.status_code == 201, create.text
    tpl_id = create.json()["data"]["id"]

    # Doctor A lists and updates it
    list_a = (await ac.get("/api/v1/rx-templates", headers=hdr_a)).json()["data"]
    assert [t["id"] for t in list_a] == [tpl_id]
    upd = await ac.patch(f"/api/v1/rx-templates/{tpl_id}", headers=hdr_a, json={"duration_days": 5, "label": "Peds Fever 5d"})
    assert upd.status_code == 200
    assert upd.json()["data"]["duration_days"] == 5
    assert upd.json()["data"]["label"] == "Peds Fever 5d"

    # Cross-doctor isolation: Doctor B cannot see, update, or delete Doctor A's template
    list_b = (await ac.get("/api/v1/rx-templates", headers=hdr_b)).json()["data"]
    assert list_b == []
    assert (await ac.patch(f"/api/v1/rx-templates/{tpl_id}", headers=hdr_b, json={"label": "Hijack"})).status_code == 404
    assert (await ac.delete(f"/api/v1/rx-templates/{tpl_id}", headers=hdr_b)).status_code == 404

    # Role isolation: Patient, Hospital Admin, District Admin blocked (403)
    for other in (pat, ha, da):
        hdr = auth_headers(other)
        assert (await ac.get("/api/v1/rx-templates", headers=hdr)).status_code == 403
        assert (await ac.post("/api/v1/rx-templates", headers=hdr, json={"label": "X", "medication_name": "Y"})).status_code == 403

    # Validation check (out-of-range frequency)
    bad = await ac.post("/api/v1/rx-templates", headers=hdr_a, json={"label": "Bad", "medication_name": "Drug", "frequency": 99})
    assert bad.status_code == 422

    # Owner deletes template
    dele = await ac.delete(f"/api/v1/rx-templates/{tpl_id}", headers=hdr_a)
    assert dele.status_code == 200
    assert (await ac.get("/api/v1/rx-templates", headers=hdr_a)).json()["data"] == []
