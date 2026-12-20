"""Phase 17 tests: Solo OPD, Hospital Admin, District Admin scoping, join codes, and zero-PHI access."""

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
async def p17_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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


async def _register(ac: AsyncClient, payload: dict):
    base = {"password": "Password123!", "dpdp_consent_accepted": True}
    base.update(payload)
    return await ac.post("/api/v1/auth/register", json=base)


@pytest.mark.asyncio
async def test_district_admin_self_registration_and_unauth_hierarchy_blocked(p17_env):
    _, ac = p17_env
    res = await _register(ac, {"role": "district_admin", "email": "evil@da.example.com", "full_name": "Evil DA"})
    assert res.status_code == 403

    res_h = await ac.post(
        "/api/v1/admin/hierarchy/units",
        json={"name": "Fake Unit", "unit_level": "district", "path": "india.99.fake"},
    )
    assert res_h.status_code in (401, 403)


@pytest.mark.asyncio
async def test_solo_opd_single_doctor_limit_and_upgrade_flow(p17_env):
    _, ac = p17_env
    r1 = await _register(
        ac,
        {
            "role": "doctor",
            "email": "solo@opd.example.com",
            "full_name": "Dr. Solo",
            "registration_number": "SMC-SOLO-01",
            "state_lgd_code": "09",
            "district_name": "Varanasi",
            "clinic_name": "Solo Care OPD",
        },
    )
    assert r1.status_code == 201, r1.text
    doc1_tok = r1.json()["data"]["access_token"]
    doc1_id = r1.json()["data"]["user"]["id"]
    doc1_hdr = {"Authorization": f"Bearer {doc1_tok}"}

    my = (await ac.get("/api/v1/facilities/my", headers=doc1_hdr)).json()["data"]
    assert my["is_owner"] is True
    assert my["facility"]["facility_type"] == "private_opd"
    assert my["facility"]["jurisdiction_path"] == "india.09.varanasi"
    assert my["facility"]["is_verified"] is False
    opd_code = my["facility"]["join_code"]

    # Solo OPD cannot self-verify
    self_v = await ac.patch(f"/api/v1/admin/users/{doc1_id}/verify", json={"is_verified": True}, headers=doc1_hdr)
    assert self_v.status_code == 403

    # 2nd doctor blocked from joining a private_opd
    r2_block = await _register(
        ac,
        {
            "role": "doctor",
            "email": "second@opd.example.com",
            "full_name": "Dr. Second",
            "registration_number": "SMC-SOLO-02",
            "practice_mode": "join_hospital",
            "join_code": opd_code,
        },
    )
    assert r2_block.status_code == 409

    # Upgrade Solo OPD -> Hospital with dedicated hospital_admin
    up = await ac.post(
        "/api/v1/facilities/my/upgrade",
        headers=doc1_hdr,
        json={
            "facility_type": "hospital",
            "clinic_name": "Solo Care Hospital",
            "admin_full_name": "Hospital Manager",
            "admin_email": "mgr@solohosp.example.com",
            "admin_password": "Password123!",
        },
    )
    assert up.status_code == 200, up.text
    assert up.json()["data"]["facility"]["facility_type"] == "hospital"

    # Now 2nd doctor CAN join via join_code
    r2_ok = await _register(
        ac,
        {
            "role": "doctor",
            "email": "second@opd.example.com",
            "full_name": "Dr. Second",
            "registration_number": "SMC-SOLO-02",
            "practice_mode": "join_hospital",
            "join_code": opd_code,
        },
    )
    assert r2_ok.status_code == 201, r2_ok.text


@pytest.mark.asyncio
async def test_delegated_verification_isolation_and_zero_phi(p17_env):
    db, ac = p17_env
    super_admin, _ = await create_user_with_profile(db, UserRole.ADMIN, email="root@nirmaya.example.com")
    patient, pat_profile = await create_user_with_profile(db, UserRole.PATIENT, email="pat@nirmaya.example.com")
    super_hdr = auth_headers(super_admin)

    # Super Admin appoints Varanasi District Admin
    da_res = await ac.post(
        "/api/v1/admin/district-admins",
        headers=super_hdr,
        json={
            "full_name": "CMO Varanasi",
            "email": "cmo.vns@nirmaya.example.com",
            "password": "Password123!",
            "state_lgd_code": "09",
            "district_name": "Varanasi",
        },
    )
    assert da_res.status_code == 201, da_res.text
    assert da_res.json()["data"]["jurisdiction_path"] == "india.09.varanasi"
    da_tok = (
        await ac.post("/api/v1/auth/login", json={"email": "cmo.vns@nirmaya.example.com", "password": "Password123!"})
    ).json()["data"]["access_token"]
    da_hdr = {"Authorization": f"Bearer {da_tok}"}

    # Register Hospital A (Varanasi) and Hospital B (Patna)
    ha = await _register(
        ac,
        {
            "role": "hospital_admin",
            "email": "ha@vns.example.com",
            "full_name": "HA Varanasi",
            "facility_name": "Kashi Hospital",
            "facility_type": "hospital",
            "state_lgd_code": "09",
            "district_name": "Varanasi",
        },
    )
    hb = await _register(
        ac,
        {
            "role": "hospital_admin",
            "email": "hb@patna.example.com",
            "full_name": "HB Patna",
            "facility_name": "Patna Nursing Home",
            "facility_type": "nursing_home",
            "state_lgd_code": "10",
            "district_name": "Patna",
        },
    )
    assert ha.status_code == 201 and hb.status_code == 201
    ha_hdr = {"Authorization": f"Bearer {ha.json()['data']['access_token']}"}
    hb_hdr = {"Authorization": f"Bearer {hb.json()['data']['access_token']}"}

    ha_fac = (await ac.get("/api/v1/facilities/my", headers=ha_hdr)).json()["data"]["facility"]
    hb_fac = (await ac.get("/api/v1/facilities/my", headers=hb_hdr)).json()["data"]["facility"]

    # Join doctors into A and B
    da_doc = await _register(
        ac,
        {
            "role": "doctor",
            "email": "doca@vns.example.com",
            "full_name": "Dr A",
            "registration_number": "UP-1001",
            "practice_mode": "join_hospital",
            "join_code": ha_fac["join_code"],
        },
    )
    db_doc = await _register(
        ac,
        {
            "role": "doctor",
            "email": "docb@patna.example.com",
            "full_name": "Dr B",
            "registration_number": "BR-2001",
            "practice_mode": "join_hospital",
            "join_code": hb_fac["join_code"],
        },
    )
    assert da_doc.status_code == 201 and db_doc.status_code == 201
    doc_a_id = da_doc.json()["data"]["user"]["id"]
    doc_b_id = db_doc.json()["data"]["user"]["id"]

    # Unverified hospital cannot verify its own doctor yet
    pre_v = await ac.patch(f"/api/v1/admin/users/{doc_a_id}/verify", json={"is_verified": True}, headers=ha_hdr)
    assert pre_v.status_code == 403

    # District Admin Varanasi sees ONLY Varanasi facility, cannot verify Patna facility
    da_list = (await ac.get("/api/v1/facilities", headers=da_hdr)).json()["data"]["items"]
    assert [f["id"] for f in da_list] == [ha_fac["id"]]
    cross_d = await ac.patch(f"/api/v1/facilities/{hb_fac['id']}/verify", json={"is_verified": True}, headers=da_hdr)
    assert cross_d.status_code == 403

    # District Admin verifies Kashi Hospital -> now Hospital Admin A can verify Dr A (but NOT Dr B)
    ok_h = await ac.patch(f"/api/v1/facilities/{ha_fac['id']}/verify", json={"is_verified": True}, headers=da_hdr)
    assert ok_h.status_code == 200
    ok_doc = await ac.patch(f"/api/v1/admin/users/{doc_a_id}/verify", json={"is_verified": True}, headers=ha_hdr)
    assert ok_doc.status_code == 200
    cross_h = await ac.patch(f"/api/v1/admin/users/{doc_b_id}/verify", json={"is_verified": True}, headers=ha_hdr)
    assert cross_h.status_code == 403

    # Hospital Admin A lists ONLY Hospital A staff (no Hospital B, no patient)
    ha_users = (await ac.get("/api/v1/admin/users", headers=ha_hdr)).json()["data"]["items"]
    assert [u["id"] for u in ha_users] == [doc_a_id]

    # Zero PHI access for Hospital Admin and District Admin
    for hdr in (ha_hdr, da_hdr):
        assert (await ac.get(f"/api/v1/patients/{pat_profile.id}", headers=hdr)).status_code == 403
        assert (await ac.get(f"/api/v1/patients/{pat_profile.id}/soap-notes", headers=hdr)).status_code == 403
        assert (await ac.get(f"/api/v1/patients/{pat_profile.id}/observations", headers=hdr)).status_code == 403
        assert (await ac.get(f"/api/v1/patients/{pat_profile.id}/prescriptions", headers=hdr)).status_code == 403
