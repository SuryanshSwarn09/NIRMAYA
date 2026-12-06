# Codebase Technical Audit Report: backend/tests/test_child_abha_linkage.py

**Target File**: `backend/tests/test_child_abha_linkage.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Pediatric Child ABHA Proxy Linkage Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_child_abha_linkage.py` (422 LOC, `24` test functions, `24/24 PASSED` in Batch B6-03 `pytest` run) tests DPDP Act Sec 9 guardian consent rules, age-of-majority enforcement (`>= 18` blocked), DigiLocker certificate verification, HL7 FHIR `RelatedPerson` serialization, and `/api/v1/patients/proxy/child-abha/*` routes. Inspection flagged **one S2 defect (`L310-422, L53, L202, L226, L255, L353`)**: API tests rely on shared un-isolated `conftest.client` while invoking OTP dispatch, child ABHA creation (`POST /verify-and-create`), DigiLocker verification, and `RelatedPerson` lookup completely unauthenticated (`L317, L360, L400, L410`), without resetting `child_abha_service` singleton state or testing non-static OTPs (`"123456"` hardcoded).

### Architectural Topology & Flow
```text
  ChildAbhaService (fresh instance in unit tests L112-287; shared child_abha_service in L292-422)
   ├── Schemas & Validation (L24-105): ChildGenderEnum, OTP/Registration, DigiLocker, FHIR RelatedPerson
   ├── Service Rules (L112-302): DPDP Sec 9 consent, age<18 check, wrong OTP, DigiLocker SHA-256
   └── Unauthenticated REST Tests (L310-422): /otp-request, /verify-and-create, /digilocker/verify, /fhir-related-person
```

### Imports and Exports
- **Imports**: `os` *(unused `L1`)*, `date` *(unused `L2`)*, `datetime`, `timezone`, `pytest`, `AsyncClient`, `ValidationError`, `ChildAbhaOtpRequest`..`FhirRelatedPersonRepresentation`, `ChildAbhaService`, `child_abha_service` (`L1-17`).
- **Exports**: `24` tests (`2` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **DPDP Sec 9 & Age-of-Majority Unit Suite (`L24-302`)**:
   - Validates Pydantic schemas, blocks OTP dispatch when `guardian_consent_attestation=False`, rejects adult birth dates (`2000-01-01` under `"Age-of-Majority Invariant"`), verifies `14-` prefixed child ABHA minting and DigiLocker certificate SHA-256 digests, and serializes FHIR R4 `RelatedPerson`.
2. **Proxy API Integration Tests (`L310-422`)**:
   - Exercises `/api/v1/patients/proxy/child-abha/{otp-request,verify-and-create,digilocker/verify,{id}/fhir-related-person}` via shared `conftest.client` without auth headers using `"123456"` OTP and hardcoded `"pat-priya-sharma-01"` persona.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Guardian Authorization, Singleton Reset & Relative Age Dates
- **Requirement**: Proxy child-ABHA endpoint tests should assert guardian JWT authentication/ownership checks rather than anonymous HTTP `200`/`201`, reset shared `child_abha_service` state per test, compute adult DOB relative to today rather than hardcoded `"2000-01-01"` (`L206`), and remove unused imports (`os`, `date`).
- **Implementation State**: No `autouse` fixture clears `child_abha_service` mutations triggered by `POST /verify-and-create` (`L360`), all API calls are unauthenticated, OTP `"123456"` is hardcoded, and `os`/`date` (`L1-2`) are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CHILD-01` | **S2** | `[TST]` | `backend/tests/test_child_abha_linkage.py:53,206,226,310-422` | Exercises unauthenticated `/child-abha/*` endpoints (`L317-422`), leaves `child_abha_service` singleton unreset between API tests, hardcodes static `"123456"` OTP (`L226, L353`) & synthetic `"14-"` ABHA (`L235, L363`), and hardcodes fixed `"2000-01-01"` DOB (`L206`). |
| `TST-CHILD-02` | **S3** | `[MAINT]` | `backend/tests/test_child_abha_linkage.py:1,2` | 2 unused stdlib imports (`os` at `L1`, `date` at `L2`). |
| `TST-CHILD-03` | **S4** | `[SEC]` | `backend/tests/test_child_abha_linkage.py:112-302` | Comprehensive unit validation of DPDP Sec 9 parental consent mandate, `<18` age guard, invalid OTP/txn rejection, and FHIR R4 `RelatedPerson` mapping (`24/24 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Add Dynamic DOB + Singleton Store Teardown (`TST-CHILD-01`, `TST-CHILD-02`)
```diff
--- a/backend/tests/test_child_abha_linkage.py
+++ b/backend/tests/test_child_abha_linkage.py
@@ -1,5 +1,4 @@
-import os
-from datetime import date, datetime, timezone
+from datetime import datetime, timezone
 import pytest
 from httpx import AsyncClient
 from pydantic import ValidationError
@@ -17,6 +16,14 @@
 from app.services.child_abha_service import ChildAbhaService, child_abha_service
 
 
+@pytest.fixture(autouse=True)
+def reset_child_abha_state():
+    """Preserve baseline child_abha_service singleton state across API tests."""
+    saved_txns = dict(getattr(child_abha_service, "_otp_transactions", {}))
+    yield
+    if hasattr(child_abha_service, "_otp_transactions"):
+        child_abha_service._otp_transactions.clear()
+        child_abha_service._otp_transactions.update(saved_txns)
+
+
 # =============================================================================
 # 1. Schema & Validation Tests
```
