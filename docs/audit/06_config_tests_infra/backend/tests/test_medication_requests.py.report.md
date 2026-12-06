# Codebase Technical Audit Report: backend/tests/test_medication_requests.py

**Target File**: `backend/tests/test_medication_requests.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / e-Prescription Lifecycle, Crypto Seal & FHIR Export Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_medication_requests.py` (620 LOC, `13` test functions, `13/13 PASSED` in Batch B6-05 `pytest` run) tests the end-to-end `MedicationRequest` lifecycle: draft creation, foreign-key validation (`404`), patient RBAC block (`403`), draft updates, SHA cryptographic prescription signing, post-signature immutability guard (`400`/`403`), prescription cancellation rationale, patient filtering, FHIR R4 export, refills, and `/sign` hash idempotency. Inspection identified **one S2 defect (`L69-70, L180-620`)**: `rx_test_env` (`L46-70`) invokes `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally` (risking override pollution on failure), and omits critical negative authorization and safety gates — cross-clinician BOLA (`doc2` editing/signing/cancelling `doc1`'s prescription), anonymous `401` checks, and CDS contraindication/allergy gating on `/sign`, plus **one S3 maintainability defect (`L17, L28`)**: `6` unused imports (`datetime`, `timedelta`, `timezone`, `MedicationRequestIntent`, `MedicationRequestPriority`, `MedicationRequestStatus`).

### Architectural Topology & Flow
```text
  rx_test_env (L46-70, overrides clear outside try/finally)
   ├── Draft & Validation (L131-265): Draft create (doc1), 404 med/patient, patient 403
   ├── Sign & Immutability (L268-395, 577-620): Cryptographic seal, post-sign edit block, idempotency
   └── Cancel, List & FHIR Export (L398-574): Cancellation reason, patient filter, R4 MedicationRequest JSON
```

### Imports and Exports
- **Imports**: `asyncio`, `uuid`, `datetime` (unused), `timedelta` (unused), `timezone` (unused), `pytest`, `AsyncClient`, `create_async_engine`, `async_sessionmaker`, `Base`, `get_db`, `app`, `User`, `UserRole`, `PatientProfile`, `Medication`, `MedicationForm`, `AdministrationRoute`, `FormularyTier`, `MedicationRequestStatus` (unused), `MedicationRequestIntent` (unused), `MedicationRequestPriority` (unused), `create_access_token`, `MedicationRequest` (`L15-42`).
- **Exports**: `13` tests (`6` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Test Fixture & Formulary Seeding (`L46-128`)**:
   - Provisions an in-memory SQLite engine, overrides `get_db`, seeds `UserRole.DOCTOR`, `UserRole.PATIENT`, `PatientProfile`, and `Medication` rows with Bearer JWTs.
2. **Lifecycle & Cryptography Verification (`L131-620`)**:
   - Covers creation, nonexistent drug/patient `404`, patient `403`, `/sign` hash generation and repeated-call hash stability (`sign_res_2`), post-signature patch rejection, cancellation, FHIR R4 mapping, and repeat dispensing fields.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe Teardown & Cross-Clinician BOLA / Safety Verification
- **Requirement**: `app.dependency_overrides.clear()` must sit in `finally`, and clinical prescription endpoints must explicitly assert `401` on anonymous calls and `403` when a second practitioner (`doc2`) attempts to read, edit, sign, or cancel another doctor's draft (`doc1`).
- **Implementation State**: `L69-70` places cleanup outside `try/finally`, only `doc1` and `patient1` are exercised (missing `doc2` BOLA and `401` negative tests plus CDS check), and `L17`/`L28` retain `6` unused imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-RX-01` | **S2** | `[TST]` | `backend/tests/test_medication_requests.py:69-70,131-620` | `app.dependency_overrides.clear()` outside `try/finally` (`L69-70`); omits cross-clinician BOLA (`doc2` -> `doc1` Rx) negative tests, `401` unauthenticated checks, and CDS contraindication gating during `/sign`. |
| `TST-RX-02` | **S3** | `[MAINT]` | `backend/tests/test_medication_requests.py:17,28` | `6` unused imports (`datetime`, `timedelta`, `timezone`, `MedicationRequestIntent`, `MedicationRequestPriority`, `MedicationRequestStatus`). |
| `TST-RX-03` | **S4** | `[SEC]` | `backend/tests/test_medication_requests.py:325-395,577-620` | Strong validation of post-signature immutability locks, cryptographic seal digest stability/idempotency, and FHIR R4 export schema fidelity (`13/13 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Enforce `try/finally` Override Teardown (`TST-RX-01`, `TST-RX-02`)
```diff
--- a/backend/tests/test_medication_requests.py
+++ b/backend/tests/test_medication_requests.py
@@ -14,7 +14,6 @@
 
 import asyncio
 import uuid
-from datetime import datetime, timedelta, timezone
 import pytest
 from httpx import AsyncClient
 from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
@@ -24,11 +23,6 @@
 from app.models.user import User, UserRole
 from app.models.patient import PatientProfile
 from app.models.medication import Medication, MedicationForm, AdministrationRoute, FormularyTier
-from app.models.medication_request import (
-    MedicationRequestStatus,
-    MedicationRequestIntent,
-    MedicationRequestPriority,
-)
 from app.core.security import create_access_token
 
 # Force model registration
@@ -64,7 +58,8 @@
     app.dependency_overrides[get_db] = override_get_db
     try:
         async with AsyncClient(app=app, base_url="http://test") as client:
             yield client, async_session_factory
     finally:
         app.dependency_overrides.clear()
         await engine.dispose()
```
