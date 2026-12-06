# Codebase Technical Audit Report: backend/tests/test_api_patients.py

**Target File**: `backend/tests/test_api_patients.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Patient Vault API Integration Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_api_patients.py` (420 LOC, `8` test functions, `8/8 PASSED` in Batch B6-03 `pytest` run) tests Patient Vault CRUD endpoints, ABHA uniqueness validation, horizontal patient `403` boundaries, and staff-only pagination/filtering. Inspection uncovered **one S2 defect (`L34-44, L244, L297, L384-420`)**: `patient_api_client` omits `try/finally` around `app.dependency_overrides.pop(get_db, None)` and `engine.dispose()`, `L244` & `L297` codify un-consented global `DOCTOR` read access to any patient's ABHA/directory profile, and `L384-420` asserts hard-deletion (`DELETE -> 404`) of clinical patient profiles.

### Architectural Topology & Flow
```text
  patient_api_client (L17-44: SQLite + get_db override, no try/finally)
   ├── Provisioning & Conflicts (L58-173): 401 anon block, 201 create, 409 duplicate profile & ABHA
   ├── ABHA Lookup & Staff Directory (L176-330): owner vs unrelated 403, doctor global /by-abha & list
   └── Profile Mutation & Delete (L333-420): PUT/DELETE ownership 403 vs owner hard-delete 404
```

### Imports and Exports
- **Imports**: `date` *(unused `L3`)*, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `BloodGroup` *(unused `L12`)*, `Gender` *(unused `L12`)*, `UserRole`, `User` (`L3-13`).
- **Exports**: `patient_api_client` (`L17`), `auth_header_for` (`L47`), and `8` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Creation & ABHA Conflict Enforcement (`L58-173`)**:
   - Rejects unauthenticated `POST /api/v1/patients/` (`401`), creates full demographic vault (`201`), and enforces `409` on duplicate profiles and duplicate 14-digit ABHA numbers.
2. **RBAC Isolation, Staff Queries & Hard Delete (`L176-420`)**:
   - Verifies unrelated patients get `403` on `GET`/`PUT`/`DELETE`, tests arbitrary doctor lookups via `/by-abha/{identifier}` and `GET /api/v1/patients/`, and verifies owner `DELETE` permanently removes the profile (`404` afterward).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Scoped Consent Access & Fixture Teardown Integrity
- **Requirement**: `get_db` overrides and engines must clean up in `try/finally`, clinical staff directory/ABHA read assertions should enforce consent/encounter scoping, and unused imports must be removed.
- **Implementation State**: `L36-44` omits `try/finally`; `L244` and `L297` assert global `DOCTOR` read access without any clinical relationship; `L3` (`date`) and `L12` (`BloodGroup`, `Gender`) are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-APIPAT-01` | **S2** | `[TST]` | `backend/tests/test_api_patients.py:34-44,244,297,413-420` | Omits `try/finally` around `pop(get_db, None)` & `engine.dispose()`, codifies un-consented global `DOCTOR` reads (`L244, L297`), and validates destructive profile hard deletion (`L413-420`). |
| `TST-APIPAT-02` | **S3** | `[MAINT]` | `backend/tests/test_api_patients.py:3,12` | 3 unused imports (`date`, `BloodGroup`, `Gender`). |
| `TST-APIPAT-03` | **S4** | `[SEC]` | `backend/tests/test_api_patients.py:92-215,289-410` | Comprehensive horizontal patient-to-patient `403` isolation checks, `409` duplicate ABHA guards, and pagination verification (`8/8 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Wrap Fixture Teardown in `try/finally` (`TST-APIPAT-01`, `TST-APIPAT-02`)
```diff
--- a/backend/tests/test_api_patients.py
+++ b/backend/tests/test_api_patients.py
@@ -1,6 +1,5 @@
 """Integration tests for Patient Vault API endpoints with RBAC and session security."""
 
-from datetime import date
 import pytest
 import pytest_asyncio
 from httpx import ASGITransport, AsyncClient
@@ -9,7 +8,7 @@
 from app.db.base import Base
 from app.db.session import get_db
 from app.main import app
-from app.models.enums import BloodGroup, Gender, UserRole
+from app.models.enums import UserRole
 from app.models.user import User
 
 
@@ -33,12 +32,13 @@
 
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
