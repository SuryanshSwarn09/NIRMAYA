# Codebase Technical Audit Report: backend/tests/test_diagnostics.py

**Target File**: `backend/tests/test_diagnostics.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Diagnostic Lab Orders & Reports Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_diagnostics.py` (669 LOC, `12` test functions, `12/12 PASSED` in Batch B6-04 `pytest` run) tests diagnostic test requisitioning (`ServiceRequest`), `PATIENT` `403` guard, order updates, FHIR `ServiceRequest` & `DiagnosticReport` exports, linked abnormal observations auto-flagging, DICOM study/series persistence, and cross-patient isolation. Inspection revealed **one S2 defect (`L66-76, L300, L632`)**: `diagnostic_test_env` leaves `app.dependency_overrides.pop(get_db, None)` and `engine.dispose()` outside `try/finally`, while omitting unauthenticated (`401`) negative assertions and cross-clinician assignment checks.

### Architectural Topology & Flow
```text
  diagnostic_test_env (L49-76: SQLite + get_db override, no try/finally)
   ├── Requisitions & Orders (L207-374): Doctor POST 201, Patient 403, LAB PATCH, FHIR ServiceRequest
   └── Reports, Observations & DICOM (L377-669): fulfill order -> completed, linked observations, cross-patient 403
```

### Imports and Exports
- **Imports**: `date`, `datetime`, `timedelta`, `timezone`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `to_fhir_diagnostic_report` *(unused `L23`)*, `to_fhir_service_request` *(unused `L23`)*, `app`, `DiagnosticOrder`, `DiagnosticReport`, `DoctorProfile`, `AppointmentStatus`, `AppointmentType`, `DiagnosticReportStatus`, `Gender`, `MedicalSpecialty`, `ObservationCategory`, `ObservationInterpretation`, `ObservationStatus`, `ServiceRequestPriority`, `ServiceRequestStatus`, `SlotStatus`, `SpecimenType` *(unused `L28`)*, `UserRole`, `ClinicalObservation`, `PatientProfile`, `User` (`L14-45`).
- **Exports**: `diagnostic_test_env` (`L49`), `auth_header_for` (`L79`), `seed_diagnostic_actors` (`L89`), and `12` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Diagnostic Order Lifecycle (`L207-374`)**:
   - Seeds 2 patients, cardiologist, lab technician, and encounter; verifies doctors create `active` orders (`PATIENT` gets `403`), `LAB` can transition status to `on-hold`, and patients export FHIR R4 `ServiceRequest`.
2. **Diagnostic Reports, Observations & Imaging (`L377-669`)**:
   - Validates report issuance completes linked orders (`ServiceRequestStatus.COMPLETED`), links abnormal LOINC observations (`is_abnormal=True`), exports FHIR `DiagnosticReport`, enforces cross-patient `403` isolation (`L517-550`), and stores DICOM UIDs/windowing presets (`L596-640`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe Teardown, Auth Boundary Completeness & Import Hygiene
- **Requirement**: Integration test fixtures must dispose SQLite engines and pop overrides in `try/finally`, diagnostic endpoints must assert anonymous `401` rejections and non-attending clinician boundaries, and unused imports (`L23, L28`) must be pruned.
- **Implementation State**: `L68-76` lacks `try/finally`; `L23` (`to_fhir_*`) and `L28` (`SpecimenType`) are unused; all REST calls include valid user/staff JWTs without asserting `401` on anonymous probes.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-DIAG-01` | **S2** | `[TST]` | `backend/tests/test_diagnostics.py:66-76,207-669` | `diagnostic_test_env` teardown sits outside `try/finally`, omitting guaranteed `pop(get_db, None)` / `engine.dispose()`, and tests omit unauthenticated (`401`) and unrelated-clinician access boundary checks. |
| `TST-DIAG-02` | **S3** | `[MAINT]` | `backend/tests/test_diagnostics.py:23,28` | 3 unused imports (`to_fhir_diagnostic_report`, `to_fhir_service_request` at `L23`, `SpecimenType` at `L28`). |
| `TST-DIAG-03` | **S4** | `[SEC]` | `backend/tests/test_diagnostics.py:245-264,425-550` | Strong validation of `PATIENT` requisition block (`403`), automated order completion, abnormal observation rollup, DICOM persistence, and horizontal `403` isolation (`12/12 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 3 Unused Imports & Guard Fixture Teardown in `try/finally` (`TST-DIAG-01`, `TST-DIAG-02`)
```diff
--- a/backend/tests/test_diagnostics.py
+++ b/backend/tests/test_diagnostics.py
@@ -20,7 +20,6 @@
 from app.core.security import create_access_token
 from app.db.base import Base
 from app.db.session import get_db
-from app.fhir import to_fhir_diagnostic_report, to_fhir_service_request
 from app.main import app
 from app.models.appointment import Appointment, DoctorSlot
@@ -37,7 +36,6 @@
     ServiceRequestPriority,
     ServiceRequestStatus,
     SlotStatus,
-    SpecimenType,
     UserRole,
 )
@@ -66,13 +64,14 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
-        yield ac, session_factory
-
-    app.dependency_overrides.pop(get_db, None)
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
+            yield ac, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
