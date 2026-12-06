# Codebase Technical Audit Report: backend/tests/test_appointment_concurrency.py

**Target File**: `backend/tests/test_appointment_concurrency.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Slot Locking & Booking Concurrency Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_appointment_concurrency.py` (513 LOC, `9` test functions, `9/9 PASSED` in Batch B6-03 `pytest` run) tests 10-minute slot holds, `409` contention conflict enforcement, non-holder `403` release blocking, expired hold auto-sweeping, and 5-way `asyncio.gather` parallel booking races. Inspection revealed **one S2 defect (`L27-70, L402, L450-513`)**: `concurrency_test_env` lacks `try/finally` around `app.dependency_overrides.pop(get_db, None)`, `engine.dispose()`, and `shutil.rmtree(temp_dir)` (risking leaked `test_concurrency.db` files on early failure), relies on SQLite WAL locking rather than PostgreSQL `FOR UPDATE` contention, and queries `GET /slots` unauthenticated (`L402`).

### Architectural Topology & Flow
```text
  concurrency_test_env (L27-70: temp file SQLite WAL + PRAGMA busy_timeout=5000, no try/finally)
   ├── Hold/Release Lifecycle (L140-371): acquire hold, 409 conflict, owner vs 403 release, book transition
   ├── Expired Hold Auto-Sweep (L379-442): query auto-sweep -> available; new booking reclaims expired hold
   └── Parallel Booking Race (L450-513): 5 concurrent asyncio.gather POST /appointments -> 1x 201 + 4x 409
```

### Imports and Exports
- **Imports**: `asyncio`, `date`, `datetime`, `timedelta`, `timezone`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `StaticPool` *(unused `L12`)*, `create_access_token`, `Base`, `get_db`, `app`, `Appointment`, `DoctorSlot`, `DoctorProfile`, `AppointmentStatus` *(unused `L19`)*, `MedicalSpecialty`, `SlotStatus`, `UserRole`, `PatientProfile`, `User`, `SlotGenerateRequest`, `slot_engine`, plus inline `os`/`shutil`/`tempfile`/`text`/`select`/`func` (`L6-32, L507`).
- **Exports**: `concurrency_test_env` (`L27`), `auth_header_for` (`L73`), `seed_concurrency_fixture` (`L83`), and `9` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Temp-File WAL Database Setup (`L27-131`)**:
   - Provisions a temporary file-backed SQLite DB with `WAL` mode and `5000ms` busy timeout to allow multi-session transactions, seeding 1 doctor and 5 patients.
2. **Hold, Auto-Sweep & Race Scenarios (`L140-513`)**:
   - Tests hold exclusivity (`409 SLOT_HELD_BY_ANOTHER_PATIENT`), holder vs non-holder release (`403`), expired-hold reclamation, and 5 simultaneous parallel bookings yielding exactly one `201 Created` and four `409 Conflict` responses with `DB COUNT(*) == 1`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe Temp DB Cleanup & Concurrency Dialect Parity
- **Requirement**: File-backed temporary SQLite fixtures must wrap `yield` in `try/finally` to ensure `app.dependency_overrides.pop`, `engine.dispose()`, and `shutil.rmtree(temp_dir)` always execute, and dead imports (`StaticPool`, `AppointmentStatus`) must be removed.
- **Implementation State**: `L60-70` omits `try/finally` before cleanup; `StaticPool` (`L12`) and `AppointmentStatus` (`L19`) are unused; SQLite WAL serializes writes rather than exercising PostgreSQL row-level `SELECT ... FOR UPDATE`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CONC-01` | **S2** | `[TST]` | `backend/tests/test_appointment_concurrency.py:58-70,402,450-513` | `concurrency_test_env` runs `pop(get_db, None)`, `engine.dispose()`, and `shutil.rmtree(temp_dir)` outside `try/finally`, hits `/slots` unauthenticated (`L402`), and simulates PostgreSQL `FOR UPDATE` races on SQLite WAL. |
| `TST-CONC-02` | **S3** | `[MAINT]` | `backend/tests/test_appointment_concurrency.py:12,19,29-32,507` | Unused imports `StaticPool` (`L12`) and `AppointmentStatus` (`L19`), plus late inline imports (`os`, `shutil`, `tempfile`, `text`, `select`, `func`). |
| `TST-CONC-03` | **S4** | `[SEC]` | `backend/tests/test_appointment_concurrency.py:140-513` | Empirically proves strict single-winner booking invariant (`1x 201`, `4x 409`, `count == 1`) under 5-way concurrent contention (`9/9 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Wrap Temp DB Cleanup in `try/finally` (`TST-CONC-01`, `TST-CONC-02`)
```diff
--- a/backend/tests/test_appointment_concurrency.py
+++ b/backend/tests/test_appointment_concurrency.py
@@ -9,14 +9,13 @@
 import pytest_asyncio
 from httpx import ASGITransport, AsyncClient
 from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
-from sqlalchemy.pool import StaticPool
 from app.core.security import create_access_token
 from app.db.base import Base
 from app.db.session import get_db
 from app.main import app
 from app.models.appointment import Appointment, DoctorSlot
 from app.models.doctor import DoctorProfile
-from app.models.enums import AppointmentStatus, MedicalSpecialty, SlotStatus, UserRole
+from app.models.enums import MedicalSpecialty, SlotStatus, UserRole
 from app.models.patient import PatientProfile
@@ -57,14 +56,14 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
-        yield ac, session_factory
-
-    app.dependency_overrides.pop(get_db, None)
-
-    await engine.dispose()
-    try:
-        shutil.rmtree(temp_dir, ignore_errors=True)
-    except Exception:
-        pass
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
+            yield ac, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        await engine.dispose()
+        shutil.rmtree(temp_dir, ignore_errors=True)
```
