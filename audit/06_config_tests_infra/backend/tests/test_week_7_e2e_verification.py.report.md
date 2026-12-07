# Codebase Technical Audit Report: backend/tests/test_week_7_e2e_verification.py

**Target File**: `backend/tests/test_week_7_e2e_verification.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Week 7 Patient Vault, ABHA QR, Conditions & Vitals E2E Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_week_7_e2e_verification.py` (620 LOC, `7` test functions, `7/7 PASSED` in Batch B6-07 `pytest` run) verifies Milestone 07 patient-portal flows: digital ABHA card generation and QR HMAC/SHA verification (`verify-abha-qr`), tampered QR rejection, SNOMED/ICD Condition creation + FHIR R4 export + patient self-report `PATCH`, LOINC Blood Pressure (`85354-9`), SpO2 (`2708-6`), and Heart Rate (`8867-4`) panels, and patient-to-patient `403` isolation. Inspection identified **one S2 defect (`L56-85, L278-297, L347-359, L588-620`)**: `week_7_e2e_client` (`L56-85`) performs `app.dependency_overrides.pop(get_db, None)`, `drop_all`, and `engine.dispose()` outside `try/finally` (`L80-84`), permits `UserRole.PATIENT` (`pat_header`) to directly mutate physician-recorded clinical `Condition.severity` (`"moderate"` -> `"mild"`, `L347-359`), validates symmetric `"SHA256:..."` QR verification without PKI (`L278-297`), and omits anonymous `401` and cross-clinician (`doc2`) BOLA checks (`L588-620`), plus **one S3 maintainability defect (`L37-50`)**: `5` unused imports (`ClinicalCondition`, `ClinicalStatus`, `ConditionCategory`, `ConditionSeverity`, `VerificationStatus`).

### Architectural Topology & Flow
```text
  week_7_e2e_client (L56-85, teardown outside try/finally)
   ├── ABHA Card & QR Verify (L221-298): GET /abha-card, POST /verify-abha-qr (tamper rejection)
   ├── Condition & Vitals (L304-581): SNOMED 38341003, patient PATCH severity='mild' (L348), BP/SpO2/HR
   └── Cross-Tenant Isolation (L587-620): pat2 403 on card/conditions/vitals (omits 401 & doc2)
```

### Imports and Exports
- **Imports**: `date`, `datetime`, `timedelta`, `timezone`, `json`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, SQLAlchemy async, models, enums (`5` unused: `ClinicalCondition`, `ClinicalStatus`, `ConditionCategory`, `ConditionSeverity`, `VerificationStatus`) (`L25-53`).
- **Exports**: `7` tests (`5` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **ABHA Identity & QR Validation (`L221-298`)**:
   - Retrieves `Arun Patel`'s ABHA card and signed `qr_payload`, verifies valid claims via `/verify-abha-qr`, and confirms altered payload JSON returns `is_valid=False`.
2. **Problem List, Vitals & Tenant RBAC (`L304-620`)**:
   - Records Hypertension (`38341003`) as Doctor, lets Patient downgrade severity to `"mild"` via `PATCH`, records LOINC BP/SpO2/HR vitals with FHIR export, and confirms third-party patient receives `403`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown & Separation of Patient Notes From Clinical Severity Staging
- **Requirement**: Test teardown (`pop`, `drop_all`, `dispose`) belongs inside `try/finally`; patient self-reports should append patient-authored symptom annotations rather than directly altering physician-confirmed clinical severity grades (`Condition.severity`), and RBAC tests must verify anonymous `401` rejections.
- **Implementation State**: `L80-84` sits outside `try/finally`, `L348-359` confirms patients can overwrite physician `severity` to `"mild"`, `L588-620` checks no `401` routes, and `5` imports remain unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-W7-01` | **S2** | `[TST]` | `backend/tests/test_week_7_e2e_verification.py:56-85,278-297,347-359,588-620` | `app.dependency_overrides.pop`, `drop_all`, and `engine.dispose()` outside `try/finally` (`L80-84`); authorizes `PATIENT` role to overwrite physician `Condition.severity` (`L348-359`); omits `401` unauthenticated negative tests (`L588-620`). |
| `TST-W7-02` | **S3** | `[MAINT]` | `backend/tests/test_week_7_e2e_verification.py:37-50` | `5` unused imports (`ClinicalCondition`, `ClinicalStatus`, `ConditionCategory`, `ConditionSeverity`, `VerificationStatus`). |
| `TST-W7-03` | **S4** | `[SEC]` | `backend/tests/test_week_7_e2e_verification.py:221-298,408-620` | Thorough E2E validation of tampered ABHA QR rejection, multi-component LOINC FHIR export, and patient-to-patient `403` isolation across 4 portal endpoints (`7/7 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 5 Unused Imports & Guard Fixture Teardown Inside `try/finally` (`TST-W7-01`, `TST-W7-02`)
```diff
--- a/backend/tests/test_week_7_e2e_verification.py
+++ b/backend/tests/test_week_7_e2e_verification.py
@@ -34,20 +34,15 @@
 from app.db.session import get_db
 from app.main import app
 from app.models.appointment import Appointment, DoctorSlot
-from app.models.condition import ClinicalCondition
 from app.models.doctor import DoctorProfile
 from app.models.enums import (
     AppointmentStatus,
     AppointmentType,
     BloodGroup,
-    ClinicalStatus,
-    ConditionCategory,
-    ConditionSeverity,
     Gender,
     MedicalSpecialty,
     SlotStatus,
     UserRole,
-    VerificationStatus,
 )
 from app.models.patient import PatientProfile
 from app.models.user import User
@@ -74,11 +69,11 @@
     app.dependency_overrides[get_db] = override_get_db
 
     transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
-        yield ac, session_factory
-
-    app.dependency_overrides.pop(get_db, None)
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
+            yield ac, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
