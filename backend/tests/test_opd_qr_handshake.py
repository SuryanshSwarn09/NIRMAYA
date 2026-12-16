"""Tests for dual-mode mutual OPD QR check-in, nonce burn, and consultation consent window."""

from datetime import datetime, timedelta, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.enums import UserRole
from app.models.opd_session import OpdCheckInSession, PatientQrNonce
from tests.factories import auth_headers, create_user_with_profile


@pytest_asyncio.fixture
async def opd_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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
async def test_unauthenticated_and_cross_role_opd_routes_rejected(opd_env):
    session, client = opd_env
    pat_user, _ = await create_user_with_profile(session, UserRole.PATIENT)
    doc_user, _ = await create_user_with_profile(session, UserRole.DOCTOR)
    pharm_user, _ = await create_user_with_profile(session, UserRole.PHARMACY)

    assert (await client.post("/api/v1/opd/qr/patient/mint")).status_code == 401
    assert (await client.post("/api/v1/opd/qr/doctor/rotate", json={"room_label": "R1"})).status_code == 401
    assert (await client.get("/api/v1/opd/sessions/active")).status_code == 401
    assert (await client.post("/api/v1/opd/qr/patient/mint", headers=auth_headers(doc_user))).status_code == 403
    assert (await client.post("/api/v1/opd/qr/doctor/rotate", json={"room_label": "R1"}, headers=auth_headers(pat_user))).status_code == 403
    assert (await client.post("/api/v1/opd/qr/doctor/rotate", json={"room_label": "R1"}, headers=auth_headers(pharm_user))).status_code == 403


@pytest.mark.asyncio
async def test_path_a_desk_qr_mutual_handshake_consent_and_revocation(opd_env):
    session, client = opd_env
    doc1, _ = await create_user_with_profile(session, UserRole.DOCTOR)
    doc2, _ = await create_user_with_profile(session, UserRole.DOCTOR)
    pat1, pat1_prof = await create_user_with_profile(session, UserRole.PATIENT)
    pat2, _ = await create_user_with_profile(session, UserRole.PATIENT)

    d1_h, d2_h = auth_headers(doc1), auth_headers(doc2)
    p1_h, p2_h = auth_headers(pat1), auth_headers(pat2)

    # Pre-handshake: doctor cannot read patient longitudinal history
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/conditions", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/observations", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/soap-notes", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/prescriptions", headers=d1_h)).status_code == 403

    # Doctor rotates desk QR; Patient 1 scans QR, Patient 2 uses 6-digit code
    rot = await client.post("/api/v1/opd/qr/doctor/rotate", json={"room_label": "Room 4"}, headers=d1_h)
    assert rot.status_code == 201
    desk_qr = rot.json()["data"]["qr_payload"]
    desk_code = rot.json()["data"]["short_code"]

    chk1 = await client.post("/api/v1/opd/qr/scan-doctor", json={"qr_payload": desk_qr}, headers=p1_h)
    assert chk1.status_code == 201
    s1 = chk1.json()["data"]
    assert s1["status"] == "checked_in"
    assert s1["queue_token_no"] == 1

    chk2 = await client.post("/api/v1/opd/qr/scan-doctor", json={"short_code": desk_code}, headers=p2_h)
    assert chk2.status_code == 201
    assert chk2.json()["data"]["queue_token_no"] == 2

    # Doctor calls waiting patient -> awaiting_confirmation (still NO record access, NO self-confirm)
    called = await client.post(f"/api/v1/opd/sessions/{s1['id']}/call", json={}, headers=d1_h)
    assert called.status_code == 200
    assert called.json()["data"]["status"] == "awaiting_confirmation"
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/conditions", headers=d1_h)).status_code == 403
    assert (await client.post(f"/api/v1/opd/sessions/{s1['id']}/confirm", headers=d1_h)).status_code == 403

    # Patient confirms -> in_consultation -> doctor unlocks records & authors SOAP note
    conf = await client.post(f"/api/v1/opd/sessions/{s1['id']}/confirm", headers=p1_h)
    assert conf.status_code == 200
    assert conf.json()["data"]["status"] == "in_consultation"
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/conditions", headers=d1_h)).status_code == 200
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/observations", headers=d1_h)).status_code == 200
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/soap-notes", headers=d1_h)).status_code == 200
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/prescriptions", headers=d1_h)).status_code == 200

    soap_res = await client.post(
        f"/api/v1/patients/{pat1_prof.id}/soap-notes",
        json={
            "chief_complaint": "Headache x2 days",
            "subjective": "Headache x2 days",
            "objective": "BP 120/80, afebrile",
            "assessment": "Tension headache",
            "plan": "Hydration and rest",
        },
        headers=d1_h,
    )
    assert soap_res.status_code == 201, soap_res.text
    note_id = soap_res.json()["data"]["id"]

    # Unrelated doctor still gets 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/conditions", headers=d2_h)).status_code == 403
    assert (await client.get(f"/api/v1/soap-notes/{note_id}", headers=d2_h)).status_code == 403

    # End consultation -> live history browsing revoked immediately, doctor-authored note remains readable by author
    ended = await client.post(f"/api/v1/opd/sessions/{s1['id']}/end", headers=p1_h)
    assert ended.status_code == 200
    assert ended.json()["data"]["status"] == "completed"
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/conditions", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/patients/{pat1_prof.id}/soap-notes", headers=d1_h)).status_code == 403
    assert (await client.get(f"/api/v1/soap-notes/{note_id}", headers=d1_h)).status_code == 200

    # Revoked desk QR rejected
    assert (await client.delete("/api/v1/opd/qr/doctor/revoke", headers=d1_h)).status_code == 200
    assert (await client.post("/api/v1/opd/qr/scan-doctor", json={"qr_payload": desk_qr}, headers=p1_h)).status_code == 403


@pytest.mark.asyncio
async def test_path_b_patient_nonce_burn_replay_expiry_deny_and_ttl(opd_env):
    session, client = opd_env
    doc, _ = await create_user_with_profile(session, UserRole.DOCTOR)
    pat, pat_prof = await create_user_with_profile(session, UserRole.PATIENT)
    d_h, p_h = auth_headers(doc), auth_headers(pat)

    # Mint 2-min QR, doctor scans via 6-digit code -> single-use burn -> replay returns 409
    m1 = (await client.post("/api/v1/opd/qr/patient/mint", headers=p_h)).json()["data"]
    scan = await client.post("/api/v1/opd/qr/scan-patient", json={"short_code": m1["short_code"]}, headers=d_h)
    assert scan.status_code == 201
    sess_id = scan.json()["data"]["id"]
    assert scan.json()["data"]["status"] == "awaiting_confirmation"

    replay = await client.post("/api/v1/opd/qr/scan-patient", json={"qr_payload": m1["qr_payload"]}, headers=d_h)
    assert replay.status_code == 409

    # Deny / Not Me closes session with zero access
    deny = await client.post(f"/api/v1/opd/sessions/{sess_id}/deny", headers=p_h)
    assert deny.status_code == 200
    assert deny.json()["data"]["status"] == "denied"
    assert (await client.get(f"/api/v1/patients/{pat_prof.id}/conditions", headers=d_h)).status_code == 403

    # Expired 2-min patient QR rejected with 410
    m2 = (await client.post("/api/v1/opd/qr/patient/mint", headers=p_h)).json()["data"]
    nonce = (
        await session.execute(select(PatientQrNonce).where(PatientQrNonce.short_code == m2["short_code"]))
    ).scalar_one()
    nonce.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    await session.commit()
    expired_scan = await client.post("/api/v1/opd/qr/scan-patient", json={"qr_payload": m2["qr_payload"]}, headers=d_h)
    assert expired_scan.status_code == 410

    # Confirm a fresh session, then backdate expires_at > 24h -> live browsing revoked immediately
    m3 = (await client.post("/api/v1/opd/qr/patient/mint", headers=p_h)).json()["data"]
    s3 = (await client.post("/api/v1/opd/qr/scan-patient", json={"qr_payload": m3["qr_payload"]}, headers=d_h)).json()["data"]
    assert (await client.post(f"/api/v1/opd/sessions/{s3['id']}/confirm", headers=p_h)).status_code == 200
    assert (await client.get(f"/api/v1/patients/{pat_prof.id}/conditions", headers=d_h)).status_code == 200

    row = (await session.execute(select(OpdCheckInSession).where(OpdCheckInSession.id == s3["id"]))).scalar_one()
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    await session.commit()
    assert (await client.get(f"/api/v1/patients/{pat_prof.id}/conditions", headers=d_h)).status_code == 403
