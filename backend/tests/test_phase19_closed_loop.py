"""Phase 19 tests: closed-loop lab report notifications, pharmacy routing, isolation, and fulfillment sync."""

from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.clinical_ops import Notification
from app.models.diagnostic import DiagnosticOrder
from app.models.enums import MedicationRequestStatus, ServiceRequestStatus, UserRole
from app.models.medication import Medication
from app.models.medication_request import MedicationRequest
from tests.factories import auth_headers, create_user_with_profile


@pytest_asyncio.fixture
async def p19_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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
async def test_lab_report_completes_order_and_notifies_doctor_and_patient(p19_env):
    db, ac = p19_env
    doc, doc_prof = await create_user_with_profile(db, UserRole.DOCTOR, email="doc19@example.com")
    pat, pat_prof = await create_user_with_profile(db, UserRole.PATIENT, email="pat19@example.com")
    lab, _ = await create_user_with_profile(db, UserRole.LAB, email="lab19@example.com")

    order = DiagnosticOrder(
        patient_id=pat_prof.id,
        doctor_id=doc_prof.id,
        code_value="24331-1",
        code_display="Lipid Panel",
        status=ServiceRequestStatus.ACTIVE,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)

    res = await ac.post(
        f"/api/v1/patients/{pat_prof.id}/diagnostic-reports",
        headers=auth_headers(lab),
        json={
            "order_id": order.id,
            "code_value": "24331-1",
            "code_display": "Lipid Panel",
            "status": "final",
            "conclusion": "Within pilot test parameters",
        },
    )
    assert res.status_code == 201, res.text

    await db.refresh(order)
    assert order.status == ServiceRequestStatus.COMPLETED

    doc_notifs = (
        await db.execute(select(Notification).where(Notification.user_id == doc.id, Notification.category == "lab_report"))
    ).scalars().all()
    pat_notifs = (
        await db.execute(select(Notification).where(Notification.user_id == pat.id, Notification.category == "lab_report"))
    ).scalars().all()
    assert len(doc_notifs) == 1
    assert len(pat_notifs) == 1


@pytest.mark.asyncio
async def test_pharmacy_routing_queue_isolation_and_fulfillment_notifications(p19_env):
    db, ac = p19_env
    doc, doc_prof = await create_user_with_profile(db, UserRole.DOCTOR, email="docrx@example.com")
    pat, pat_prof = await create_user_with_profile(db, UserRole.PATIENT, email="patrx@example.com")
    ph_a, ph_a_prof = await create_user_with_profile(db, UserRole.PHARMACY, email="pha@example.com")
    ph_b, _ = await create_user_with_profile(db, UserRole.PHARMACY, email="phb@example.com")

    med = Medication(
        name="Paracetamol 650mg Oral Tablet",
        generic_name="Paracetamol",
        brand_name="Dolo-650",
        rxnorm_code="209459",
        form="tablet",
        route="oral",
        strength="650 mg",
        active_ingredient="Paracetamol",
    )
    db.add(med)
    await db.flush()

    rx = MedicationRequest(
        patient_id=pat_prof.id,
        doctor_id=doc_prof.id,
        medication_id=med.id,
        status=MedicationRequestStatus.ACTIVE,
        dosage_text="1-1-1 after meals for 5 days",
        dispense_quantity=15,
        dispense_unit="tablets",
        is_signed=True,
        signed_at=datetime.now(timezone.utc),
    )
    db.add(rx)
    await db.commit()
    await db.refresh(rx)

    # Directory lists pharmacies (zero PHI); patient blocked from queue & routing
    dir_res = await ac.get("/api/v1/pharmacy/directory", headers=auth_headers(doc))
    assert dir_res.status_code == 200
    assert len(dir_res.json()["data"]) == 2
    assert (await ac.get("/api/v1/pharmacy/queue", headers=auth_headers(pat))).status_code == 403
    assert (
        await ac.post(f"/api/v1/prescriptions/{rx.id}/route", headers=auth_headers(pat), json={"pharmacy_id": ph_a_prof.id})
    ).status_code == 403

    # Route Rx to Pharmacy A -> Pharmacy A sees it, Pharmacy B does NOT
    rt = await ac.post(
        f"/api/v1/prescriptions/{rx.id}/route",
        headers=auth_headers(doc),
        json={"pharmacy_id": ph_a_prof.id},
    )
    assert rt.status_code == 200, rt.text

    q_a = (await ac.get("/api/v1/pharmacy/queue", headers=auth_headers(ph_a))).json()["data"]
    q_b = (await ac.get("/api/v1/pharmacy/queue", headers=auth_headers(ph_b))).json()["data"]
    assert [i["id"] for i in q_a] == [rx.id]
    assert q_b == []

    # Pharmacy B blocked from updating Pharmacy A's routed Rx
    cross = await ac.patch(
        f"/api/v1/prescriptions/{rx.id}/fulfillment",
        headers=auth_headers(ph_b),
        json={"fulfillment_status": "dispensed"},
    )
    assert cross.status_code == 403

    # Partial then dispensed updates notify patient + doctor
    p_res = await ac.patch(
        f"/api/v1/prescriptions/{rx.id}/fulfillment",
        headers=auth_headers(ph_a),
        json={"fulfillment_status": "partial"},
    )
    assert p_res.status_code == 200
    assert p_res.json()["data"]["fulfillment_status"] == "partial"

    d_res = await ac.patch(
        f"/api/v1/prescriptions/{rx.id}/fulfillment",
        headers=auth_headers(ph_a),
        json={"fulfillment_status": "dispensed"},
    )
    assert d_res.status_code == 200
    assert d_res.json()["data"]["fulfillment_status"] == "dispensed"

    pat_disp_notifs = (
        await db.execute(select(Notification).where(Notification.user_id == pat.id, Notification.category == "dispense"))
    ).scalars().all()
    doc_disp_notifs = (
        await db.execute(select(Notification).where(Notification.user_id == doc.id, Notification.category == "dispense"))
    ).scalars().all()
    assert len(pat_disp_notifs) == 2
    assert len(doc_disp_notifs) == 2
