# Codebase Technical Audit Report: backend/tests/test_medications.py

**Target File**: `backend/tests/test_medications.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Formulary Catalog & RBAC Policy Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_medications.py` (361 LOC, `10` test functions, `10/10 PASSED` in Batch B6-05 `pytest` run) tests clinical formulary seeding, paginated text search, ATC-prefix filtering, form/formulary tier filtering, RxNorm lookup, FHIR `Medication` export, therapeutic class grouping, doctor creation/update (`POST`/`PATCH /api/v1/medications`), patient `403` prohibition, and `404` handling. Inspection identified **one S2 defect (`L59-60, L284-332`)**: `medication_test_env` (`L36-60`) leaves `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally` (`L59-60`), codifies `UserRole.DOCTOR` holding write/mutate authority over the shared master formulary (`POST`/`PATCH /api/v1/medications` returning `201`/`200`, `L284-332`) rather than restricting master catalog writes to `ADMIN`/`PHARMACIST`, and omits `401` unauthenticated checks, plus **one S3 maintainability defect (`L23, L30`)**: `5` unused imports (`AdministrationRoute`, `FormularyTier`, `MedicationForm`, `MedicationStatus`, `Medication`).

### Architectural Topology & Flow
```text
  medication_test_env (L36-60, overrides clear outside try/finally)
   ├── Read & Filter Paths (L94-281): Seeding, pagination, ATC/form/tier search, RxNorm, FHIR export
   └── Write RBAC (L284-361): DOCTOR POST 201 / PATCH 200 on shared formulary (L284-332), Patient 403, 404
```

### Imports and Exports
- **Imports**: `asyncio`, `pytest`, `AsyncClient`, `create_async_engine`, `async_sessionmaker`, `Base`, `get_db`, `app`, `User`, `UserRole`, `MedicationForm` (unused), `AdministrationRoute` (unused), `FormularyTier` (unused), `MedicationStatus` (unused), `seed_clinical_formulary`, `create_access_token`, `Medication` (unused) (`L13-32`).
- **Exports**: `10` tests (`5` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Formulary Read & Filter Verification (`L94-281`)**:
   - Seeds formulary data via `seed_clinical_formulary`, validates pagination, substring search, ATC prefix filtering, RxNorm resolution, and FHIR R4 JSON structure.
2. **Write Governance (`L284-361`)**:
   - Uses a `UserRole.DOCTOR` token to `POST` and `PATCH` shared formulary medications (`201`/`200`), checks `UserRole.PATIENT` receives `403`, and verifies `404` for invalid UUIDs.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown & Least-Privilege Formulary Write Separation
- **Requirement**: `app.dependency_overrides.clear()` must sit in `finally`; master shared drug-catalog mutations (`POST`/`PATCH /api/v1/medications`) should require administrative or chief-pharmacist governance rather than allowing any doctor account to modify facility-wide formulary definitions (`CWE-862` / least privilege), alongside `401` anonymous checks.
- **Implementation State**: `L59-60` clears overrides outside `try/finally`, `L284-332` explicitly requires `DOCTOR` tokens to pass `POST`/`PATCH` formulary writes, and `L23`/`L30` have `5` unused imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-MED-01` | **S2** | `[TST]` | `backend/tests/test_medications.py:59-60,284-332` | `app.dependency_overrides.clear()` outside `try/finally` (`L59-60`); codifies `UserRole.DOCTOR` write/mutation access to shared master formulary (`L284-332`) instead of enforcing `ADMIN` write separation; omits `401` anonymous negative check. |
| `TST-MED-02` | **S3** | `[MAINT]` | `backend/tests/test_medications.py:23,30` | `5` unused imports (`AdministrationRoute`, `FormularyTier`, `MedicationForm`, `MedicationStatus`, `Medication`). |
| `TST-MED-03` | **S4** | `[COMP]` | `backend/tests/test_medications.py:94-281` | Comprehensive query validation across ATC prefixes, dosage forms, formulary tiers, RxNorm lookups, and FHIR `Medication` export (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Protect Teardown With `try/finally` (`TST-MED-01`, `TST-MED-02`)
```diff
--- a/backend/tests/test_medications.py
+++ b/backend/tests/test_medications.py
@@ -20,16 +20,12 @@
 from app.db.session import get_db
 from app.main import app
 from app.models.user import User, UserRole
-from app.models.medication import MedicationForm, AdministrationRoute, FormularyTier, MedicationStatus
 from app.services.formulary_seeder import seed_clinical_formulary
 from app.core.security import create_access_token
-
-# Ensure Medication model is registered in SQLAlchemy metadata
-from app.models.medication import Medication  # noqa
 
 
 @pytest.fixture
@@ -54,7 +50,8 @@
     app.dependency_overrides[get_db] = override_get_db
     try:
         async with AsyncClient(app=app, base_url="http://test") as client:
             yield client, async_session_factory
     finally:
         app.dependency_overrides.clear()
         await engine.dispose()
```
