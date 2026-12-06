# Codebase Technical Audit Report: backend/tests/test_calcom_booking_flow.py

**Target File**: `backend/tests/test_calcom_booking_flow.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Cal.com Booking Flow E2E Test  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_calcom_booking_flow.py` (229 LOC, `1` comprehensive E2E test, `1/1 PASSED` in Batch B6-03 `pytest` run) walks through doctor slot generation (`14` slots excluding lunch break), patient availability search, 10-minute hold reservation, competing `409` hold block, confirmed appointment booking, and 4-resource FHIR R4 Bundle export. Inspection revealed **one S2 defect (`L44-54, L162, L213, L221-229`)**: `calcom_test_env` lacks `try/finally` around `pop(get_db, None)` and `engine.dispose()`, `L162` & `L213` query `GET /slots` unauthenticated, and the E2E suite omits negative authorization assertions (`401`/`403`) on `/fhir-bundle`.

### Architectural Topology & Flow
```text
  calcom_test_env (L27-54: SQLite + get_db override, no try/finally)
   └── test_calcom_slot_picker_complete_booking_flow (L68-229):
       POST /slots/generate -> GET /slots (unauth) -> POST /hold -> 409 conflict -> POST /appointments -> GET /fhir-bundle
```

### Imports and Exports
- **Imports**: `date`, `datetime` *(unused `L11`)*, `timedelta` *(unused `L11`)*, `timezone` *(unused `L11`)*, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `DoctorProfile`, `Gender`, `MedicalSpecialty`, `SlotStatus` *(unused `L21`)*, `UserRole`, `PatientProfile`, `User` (`L11-23`).
- **Exports**: `calcom_test_env` (`L27`), `auth_header_for` (`L57`), and `1` test (`L68`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Doctor Slot Setup & Availability Lookup (`L73-170`)**:
   - Seeds 1 cardiologist + 2 patients, generates 14 half-hour slots across `[09:00, 17:00)` excluding `[13:00, 14:00)`, and fetches `status=available` slots.
2. **Hold Contention, Booking & FHIR Bundle (`L173-229`)**:
   - Primary patient holds `slot_id`, competing patient fails with `409 SLOT_HELD_BY_ANOTHER_PATIENT`, primary books `scheduled` appointment transitions slot to `booked`, and exports a 4-entry `Bundle` (`collection`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe Teardown & Negative E2E Auth Checks
- **Requirement**: DB override fixtures must tear down inside `try/finally`, E2E tests should verify third-party patients cannot fetch another patient's `/fhir-bundle`, and unused imports (`L11, L21`) must be dropped.
- **Implementation State**: `L46-54` omits `try/finally`, `datetime`/`timedelta`/`timezone`/`SlotStatus` are unused, and `/fhir-bundle` only tests authorized owner retrieval (`L221-225`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CALCOM-01` | **S2** | `[TST]` | `backend/tests/test_calcom_booking_flow.py:44-54,162,213,221-229` | `calcom_test_env` omits `try/finally` around `pop(get_db, None)` & `engine.dispose()`, calls `GET /slots` unauthenticated (`L162, L213`), and lacks unauthorized caller `403` check on `/fhir-bundle`. |
| `TST-CALCOM-02` | **S3** | `[MAINT]` | `backend/tests/test_calcom_booking_flow.py:11,21` | 4 unused imports (`datetime`, `timedelta`, `timezone` at `L11`; `SlotStatus` at `L21`). |
| `TST-CALCOM-03` | **S4** | `[ARCH]` | `backend/tests/test_calcom_booking_flow.py:68-229` | End-to-end Cal.com slot generation, hold exclusivity, confirmation transition, and 4-resource FHIR R4 Bundle export verified cleanly (`1/1 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 4 Unused Imports & Guard Fixture Teardown in `try/finally` (`TST-CALCOM-01`, `TST-CALCOM-02`)
```diff
--- a/backend/tests/test_calcom_booking_flow.py
+++ b/backend/tests/test_calcom_booking_flow.py
@@ -8,7 +8,7 @@
 8. Export of FHIR R4 Encounter Bundle and ABDM CareContext linkage.
 """
 
-from datetime import date, datetime, timedelta, timezone
+from datetime import date
 import pytest
 import pytest_asyncio
 from httpx import ASGITransport, AsyncClient
@@ -18,7 +18,7 @@
 from app.main import app
 from app.models.doctor import DoctorProfile
-from app.models.enums import Gender, MedicalSpecialty, SlotStatus, UserRole
+from app.models.enums import Gender, MedicalSpecialty, UserRole
 from app.models.patient import PatientProfile
 from app.models.user import User
@@ -43,13 +43,14 @@
 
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
