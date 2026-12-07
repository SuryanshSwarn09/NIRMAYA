# Codebase Technical Audit Report: backend/tests/test_week_6_e2e_verification.py

**Target File**: `backend/tests/test_week_6_e2e_verification.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Week 6 Pharmacy, DDI CDS, Repeat Quota & DAW Substitution E2E Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_week_6_e2e_verification.py` (882 LOC, `3` test functions, `3/3 PASSED` in Batch B6-07 `pytest` run) exercises Week 6 closed-loop medication workflows: Ketorolac/CKD & Amoxicillin/Penicillin CDS alerts, Amlodipine prescribing, SHA-256 signing & `409` immutability, unsigned dispense blocking (`400`), Fill 1 + generic refill Fill 2 auto-completing `MedicationRequest`, excess-fill blocking (`400`), Warfarin+Aspirin DDI detection, Dispense-As-Written substitution blocking (`400`), FHIR exports, and patient isolation (`403`). Inspection identified **one S2 defect (`L71-96, L178, L603-608, L729, L813, L863`)**: `week6_e2e_env` (`L71-96`) calls `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally`, assigns `UserRole.DOCTOR` (`L178, L813`) to pharmacist users, seeds raw dummy string hashes `"sha256-verified-warfarin-seal"` / `"sha256-daw-strict-seal"` (`L729, L863`), checks Warfarin+Aspirin DDI only on `/safety-check` rather than verifying blocking during `/sign`, and asserts HTTP `200` (empty list `L603-608`) rather than `403` when `unauth_user` queries `GET /api/v1/dispensations?patient_id={pat_profile.id}`, plus **one S3 maintainability defect (`L44-61`)**: `4` unused imports (`CDSAlertType`, `CDSSeverity`, `MedicationDispenseStatus`, `MedicationDispense`).

### Architectural Topology & Flow
```text
  week6_e2e_env (L71-96, clear/dispose outside try/finally)
   ├── Closed-Loop Lifecycle (L114-624): CDS checks -> Rx Sign -> Fill 1/2 -> DAW -> FHIR -> ?patient_id 200 (L603)
   ├── Warfarin/Aspirin DDI Test (L630-751): Checks /safety-check only (no /sign block test, dummy seal L729)
   └── DAW Strict Prohibition (L757-882): Rejects generic substitution 400 (pharmacist as DOCTOR L813)
```

### Imports and Exports
- **Imports**: `date`, `datetime`, `timedelta`, `timezone`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, SQLAlchemy async, models, enums (`4` unused: `CDSAlertType`, `CDSSeverity`, `MedicationDispenseStatus`, `MedicationDispense`) (`L30-64`).
- **Exports**: `3` tests (`4` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Full Closed-Loop Rx -> Dispense -> Exhaustion (`L114-624`)**:
   - Triggers critical CKD and Penicillin CDS alerts, prescribes & SHA-signs Amlodipine (`repeats=1`), blocks unsigned fill (`400`), completes Original Fill 1 and generic-substituted Refill 2 verifying transition to `completed`, blocks Fill 3, exports FHIR R4 resources, and tests `unauth_user` read attempts.
2. **DDI & DAW Guards (`L630-882`)**:
   - Detects critical Warfarin+Aspirin DDI on `/safety-check` and confirms `allow_generic_substitution=False` rejects generic dispense (`400`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown, Pharmacist Role Boundary, Explicit `403` Scoping & Mandatory CDS Gate
- **Requirement**: Teardown (`clear`, `dispose`) must execute inside `try/finally`; cross-patient `patient_id` query overrides (`GET /api/v1/dispensations?patient_id=<victim>`) should return `403 Forbidden` instead of silently overwriting filters and returning `200 []` (`L603-608`); pharmacist actors should use dedicated role verification; critical DDI safety gates should also be asserted during `/sign`.
- **Implementation State**: `L95-96` omits `try/finally`, `L178/L813` reuse `UserRole.DOCTOR`, `L603-608` codifies `200` on cross-patient `patient_id` query parameter injection, `L735` tests `/safety-check` without enforcing `/sign`, and `4` imports are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-W6-01` | **S2** | `[TST]` | `backend/tests/test_week_6_e2e_verification.py:71-96,178,603-608,729,813` | `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally` (`L95-96`); reuses `UserRole.DOCTOR` for pharmacists (`L178, L813`); asserts `200 []` instead of `403` on cross-patient `GET /dispensations?patient_id=...` (`L603-608`); omits `/sign` DDI gate & `401` checks. |
| `TST-W6-02` | **S3** | `[MAINT]` | `backend/tests/test_week_6_e2e_verification.py:44-61` | `4` unused imports (`CDSAlertType`, `CDSSeverity`, `MedicationDispenseStatus`, `MedicationDispense`). |
| `TST-W6-03` | **S4** | `[SEC]` | `backend/tests/test_week_6_e2e_verification.py:432-591,735-882` | Comprehensive closed-loop validation covering SHA-256 Rx signing immutability, repeat quota transition to `completed`, DAW substitution blocking (`400`), and Warfarin/Aspirin DDI alerting (`3/3 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Protect `week6_e2e_env` Teardown With `try/finally` (`TST-W6-01`, `TST-W6-02`)
```diff
--- a/backend/tests/test_week_6_e2e_verification.py
+++ b/backend/tests/test_week_6_e2e_verification.py
@@ -41,14 +41,10 @@
 from app.models.doctor import DoctorProfile
 from app.models.enums import (
     AdministrationRoute,
-    CDSAlertType,
-    CDSSeverity,
     ClinicalStatus,
     ConditionCategory,
     FormularyTier,
     Gender,
     MedicalSpecialty,
-    MedicationDispenseStatus,
     MedicationForm,
     MedicationRequestIntent,
     MedicationRequestPriority,
@@ -58,7 +54,6 @@
     VerificationStatus,
 )
 from app.models.medication import Medication
-from app.models.medication_dispense import MedicationDispense
 from app.models.medication_request import MedicationRequest
 from app.models.patient import PatientProfile
 from app.models.user import User
@@ -89,11 +84,11 @@
     app.dependency_overrides[get_db] = override_get_db
 
     transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.clear()
+        await engine.dispose()
```
