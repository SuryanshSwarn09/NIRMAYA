"""Phase 15 tests: file upload guards, ReportLab PDFs, password reset tokens, and notifications."""

from datetime import datetime, timedelta, timezone
import hashlib
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.clinical_ops import Notification, PasswordResetToken, StoredFile
from app.models.diagnostic import DiagnosticReport
from app.models.enums import (
    AdministrationRoute,
    DiagnosticReportStatus,
    FormularyTier,
    MedicationForm,
    MedicationRequestIntent,
    MedicationRequestPriority,
    MedicationRequestStatus,
    MedicationStatus,
    UserRole,
)
from app.models.medication import Medication
from app.models.medication_request import MedicationRequest
from tests.factories import DEFAULT_TEST_PASSWORD, auth_headers, create_active_consultation, create_user_with_profile


@pytest_asyncio.fixture
async def p15_env() -> AsyncGenerator[tuple[AsyncSession, AsyncClient], None]:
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
async def test_upload_mime_size_and_cross_patient_signed_url_guards(p15_env):
    session, client = p15_env
    pat1, pat1_prof = await create_user_with_profile(session, UserRole.PATIENT)
    pat2, _ = await create_user_with_profile(session, UserRole.PATIENT)

    bad_mime = await client.post(
        "/api/v1/files/upload",
        data={"category": "lab_report"},
        files={"file": ("evil.exe", b"mz", "application/x-msdownload")},
        headers=auth_headers(pat1),
    )
    assert bad_mime.status_code == 415

    too_big = await client.post(
        "/api/v1/files/upload",
        data={"category": "lab_report"},
        files={"file": ("huge.pdf", b"0" * (10 * 1024 * 1024 + 1), "application/pdf")},
        headers=auth_headers(pat1),
    )
    assert too_big.status_code == 413

    sf = StoredFile(
        patient_id=pat1_prof.id,
        owner_user_id=pat1.id,
        category="lab_report",
        object_key="lab_report/test/file.pdf",
        filename="report.pdf",
        content_type="application/pdf",
        size_bytes=128,
    )
    session.add(sf)
    await session.commit()
    await session.refresh(sf)

    cross = await client.get(f"/api/v1/files/{sf.id}/signed-url", headers=auth_headers(pat2))
    assert cross.status_code == 403


@pytest.mark.asyncio
async def test_prescription_and_lab_report_pdfs_emit_valid_bytes(p15_env):
    session, client = p15_env
    pat, pat_prof = await create_user_with_profile(session, UserRole.PATIENT)
    other_pat, _ = await create_user_with_profile(session, UserRole.PATIENT)
    doc, doc_prof = await create_user_with_profile(session, UserRole.DOCTOR)
    await create_active_consultation(session, doc_prof.id, pat_prof.id)

    med = Medication(
        rxnorm_code="RX1001",
        name="Paracetamol 500mg Tablet",
        generic_name="Paracetamol",
        form=MedicationForm.TABLET,
        route=AdministrationRoute.ORAL,
        strength="500mg",
        active_ingredient="Paracetamol",
        formulary_tier=FormularyTier.TIER_1_GENERIC,
        status=MedicationStatus.ACTIVE,
    )
    session.add(med)
    await session.flush()

    rx = MedicationRequest(
        patient_id=pat_prof.id,
        doctor_id=doc_prof.id,
        medication_id=med.id,
        status=MedicationRequestStatus.ACTIVE,
        intent=MedicationRequestIntent.ORDER,
        priority=MedicationRequestPriority.ROUTINE,
        dosage_text="1 tablet twice daily after food",
        is_signed=True,
    )
    rpt = DiagnosticReport(
        patient_id=pat_prof.id,
        code_value="58410-2",
        code_display="Complete Blood Count",
        status=DiagnosticReportStatus.FINAL,
        conclusion="Within normal reference limits",
        performer_name="Pilot Diagnostics Lab",
    )
    session.add_all([rx, rpt])
    await session.commit()
    await session.refresh(rx)
    await session.refresh(rpt)

    rx_pdf = await client.get(f"/api/v1/prescriptions/{rx.id}/pdf", headers=auth_headers(doc))
    assert rx_pdf.status_code == 200
    assert rx_pdf.content.startswith(b"%PDF")
    assert rx_pdf.headers["content-type"] == "application/pdf"

    rpt_pdf = await client.get(f"/api/v1/diagnostic-reports/{rpt.id}/pdf", headers=auth_headers(pat))
    assert rpt_pdf.status_code == 200
    assert rpt_pdf.content.startswith(b"%PDF")

    assert (await client.get(f"/api/v1/prescriptions/{rx.id}/pdf", headers=auth_headers(other_pat))).status_code == 403
    assert (await client.get(f"/api/v1/diagnostic-reports/{rpt.id}/pdf", headers=auth_headers(other_pat))).status_code == 403


@pytest.mark.asyncio
async def test_forgot_reset_password_single_use_expiry_and_notifications(p15_env):
    session, client = p15_env
    user, _ = await create_user_with_profile(session, UserRole.PATIENT)

    # Generic 200 even for unknown emails
    assert (await client.post("/api/v1/auth/forgot-password", json={"email": "missing@example.com"})).status_code == 200
    assert (await client.post("/api/v1/auth/forgot-password", json={"email": user.email})).status_code == 200

    # Notification row created and mark-read works
    notifs = (await client.get("/api/v1/notifications", headers=auth_headers(user))).json()["data"]
    assert len(notifs) == 1
    assert notifs[0]["is_read"] is False
    mark = await client.post(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=auth_headers(user))
    assert mark.status_code == 200
    assert mark.json()["data"]["is_read"] is True

    # Inject known raw reset token matching stored hash for test assertion
    raw_ok = "valid-reset-token-1234567890abcdef"
    raw_exp = "expired-reset-token-1234567890abcd"
    session.add_all([
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw_ok.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        ),
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw_exp.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        ),
    ])
    await session.commit()

    assert (await client.post("/api/v1/auth/reset-password", json={"token": raw_exp, "new_password": "NewPassword!99"})).status_code == 410
    assert (await client.post("/api/v1/auth/reset-password", json={"token": raw_ok, "new_password": "NewPassword!99"})).status_code == 200
    # Replay rejected
    assert (await client.post("/api/v1/auth/reset-password", json={"token": raw_ok, "new_password": "OtherPassword!99"})).status_code == 409
    # Old password fails, new password works
    assert (await client.post("/api/v1/auth/login", json={"email": user.email, "password": DEFAULT_TEST_PASSWORD})).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"email": user.email, "password": "NewPassword!99"})).status_code == 200
