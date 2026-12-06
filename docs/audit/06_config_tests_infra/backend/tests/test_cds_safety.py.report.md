# Codebase Technical Audit Report: backend/tests/test_cds_safety.py

**Target File**: `backend/tests/test_cds_safety.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Clinical Decision Support (CDS) Safety Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_cds_safety.py` (364 LOC, `5` test functions, `5/5 PASSED` in Batch B6-03 `pytest` run) tests all 10 curated DDI pairs (`DDI-001`..`DDI-010`), allergy cross-sensitivity matching, drug-disease contraindications, DB safety evaluation, and `POST /api/v1/patients/{patient_id}/prescriptions/safety-check`. Inspection flagged **one S2 defect (`L67-74, L299-364`)**: `cds_test_env` clears `app.dependency_overrides.clear()` globally outside `try/finally` before `await engine.dispose()`, and the REST integration test (`L299-364`) skips negative `401` unauthenticated / `403` cross-patient isolation checks.

### Architectural Topology & Flow
```text
  cds_test_env (L50-74: SQLite + app.dependency_overrides[get_db], .clear() outside try/finally)
   ├── Rule Engine Unit Tests (L87-193): 10 DDI pairs, 3 allergy classes, 3 condition contraindications
   └── Async Service & REST API (L200-364): SQLite ClinicalCondition+MedicationRequest -> POST /safety-check
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `ClinicalCondition`, `AdministrationRoute`..`VerificationStatus`, `Medication`, `MedicationRequest`, `PatientProfile`, `User`, `evaluate_allergy_cross_sensitivity`, `evaluate_condition_contraindications`, `evaluate_drug_drug_interactions`, `evaluate_prescription_safety` (`L10-42`).
- **Exports**: `cds_test_env` (`L50`), `auth_header_for` (`L77`), and `5` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **DDI, Allergy & Condition Unit Rules (`L87-193`)**:
   - Exercises all 10 curated drug interaction rules (`Warfarin+Aspirin`, `Ramipril+Spironolactone`, `Metformin+Contrast`, `Clopidogrel+Omeprazole`, `Fluoxetine+Tramadol`, `Atorvastatin+Clarithromycin`, `Methotrexate+Amoxicillin`, `Levothyroxine+Calcium`, `Digoxin+Amiodarone`, `Ciprofloxacin+Theophylline`), Penicillin/Sulfa/Aspirin allergies, and CKD/Ulcer/Asthma blocks.
2. **DB Service & REST Check (`L200-364`)**:
   - Persists active `Warfarin` prescription and Stage 3 CKD in SQLite, runs `evaluate_prescription_safety` for `Aspirin` verifying `CRITICAL`-first alert sorting, and invokes `/safety-check` for `Amoxicillin` with penicillin allergy (`requires_override=True`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Scoped Override Teardown & Cross-Tenant Negative Safety Tests
- **Requirement**: `cds_test_env` should restore only its own `get_db` override inside `try/finally`, and REST safety tests should confirm anonymous callers (`401`) or third-party patients (`403`) cannot probe another patient's medication/condition safety profile.
- **Implementation State**: `L73-74` uses `app.dependency_overrides.clear()` outside `try/finally`, and `L351-355` tests only authenticated self-access. All `0` imports are used cleanly.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CDS-01` | **S2** | `[TST]` | `backend/tests/test_cds_safety.py:67-74,299-364` | `cds_test_env` calls `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally`, and `test_cds_safety_endpoint_via_api` omits `401`/`403` cross-tenant negative assertions. |
| `TST-CDS-02` | **S3** | `[MAINT]` | `backend/tests/test_cds_safety.py:50-80` | Duplicates local SQLite engine setup and `auth_header_for` helper instead of sharing `conftest.py`. |
| `TST-CDS-03` | **S4** | `[SEC]` | `backend/tests/test_cds_safety.py:87-295` | Rigorous coverage of all 10 curated DDI pairs, allergy cross-reactivity, contraindications, DB prescription merging, and `CRITICAL`-first sorting (`5/5 passed`, `0` unused imports). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Isolate `pop(get_db, None)` & `engine.dispose()` Inside `try/finally` + Verify Anonymous `401` (`TST-CDS-01`)
```diff
--- a/backend/tests/test_cds_safety.py
+++ b/backend/tests/test_cds_safety.py
@@ -66,12 +66,13 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        await engine.dispose()
```
