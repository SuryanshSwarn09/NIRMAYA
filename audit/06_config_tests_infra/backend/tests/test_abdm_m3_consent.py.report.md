# Codebase Technical Audit Report: backend/tests/test_abdm_m3_consent.py

**Target File**: `backend/tests/test_abdm_m3_consent.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM M3 Consent Lifecycle Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_m3_consent.py` (367 LOC, `9` test functions, `9/9 PASSED` in Batch B6-02 `pytest` run) exercises M3 consent artifact notification ingestion, signature checking, revocation/expiration enforcement, HI-type/date-range scoping, and `/api/v1/abdm/consents/*` APIs. Inspection uncovered **one S2 defect (`L48-53, L97, L119, L323, L358`)**: `L97` passes placeholder `"SHA256withRSA/EYJhbGci..."` expecting `verify_consent_signature(...) is True` (`L119`, codifying trivial non-cryptographic signature bypass), `reset_stores` omits `webhook_audit_store.clear()`, and `L323, L358` invoke consent lookup/simulation endpoints without authentication headers or `get_db` overrides.

### Architectural Topology & Flow
```text
  reset_stores (L48-53: clears consent_registry_store only)
   ├── Signature & Policy Validation (L114-295): verify_consent_signature, GRANTED/REVOKED/EXPIRED, date/HI scope
   └── Webhook & REST Routes (L145-169, L320-367): /v0.5/consents/hip/notify, /consents/{id}, /simulate
```

### Imports and Exports
- **Imports**: `uuid`, `datetime`, `timedelta`, `timezone`, `pytest`, `pytest_asyncio` *(unused `L18`)*, `AsyncClient`, `ASGITransport`, `app`, `ConsentNotificationSimulateRequest` *(unused `L22`)*, `ConsentRecordRepresentation` *(unused `L22`)*, `ConsentRequester` *(unused `L22`)*, `HIPConsentNotificationRequest`, `ValidationException`, `consent_registry_store`, `process_consent_notification`, `simulate_consent_notification` *(unused `L38`)*, `validate_request_against_consent`, `verify_consent_signature` (`L1-45`).
- **Exports**: `reset_stores` (`L48`), `sample_consent_payload` (`L56`), and 9 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Consent Signature & Webhook Tests (`L114-169`)**:
   - Validates positive (`"SHA256withRSA/..."`) and empty signature rejection (`L114-141`), inbound `/v0.5/consents/hip/notify` `202` handling (`L145-160`), and replay timestamp drift rejection (`> 300s`, `L163-169`).
2. **Lifecycle & Scope Validation Tests (`L173-367`)**:
   - Exercises GRANTED/REVOKED transitions, date-range and HI-type boundary errors (`ValidationException`), and unauthenticated API calls to `GET /api/v1/abdm/consents/{id}` (`L323`) and `POST /api/v1/abdm/consents/simulate` (`L358`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Real Asymmetric Signature Verification & Store Isolation
- **Requirement**: Signature verification tests must verify valid cryptographic signatures (not arbitrary prefix strings) and tests using shared singleton stores/endpoints must reset all touched stores and test auth enforcement.
- **Implementation State**: `L97, L119` accept static literal prefix `"SHA256withRSA/EYJhbGci..."`; `reset_stores` misses `webhook_audit_store.clear()`; `L19-45` contains `5` unused imports; ad-hoc `ASGITransport(app=app)` blocks bypass shared fixtures (`3x`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-M3C-01` | **S2** | `[TST]` | `backend/tests/test_abdm_m3_consent.py:48-53,97,119,323,358` | Codifies non-cryptographic dummy signature `"SHA256withRSA/..."` passing verification (`L97, L119`), omits `webhook_audit_store.clear()` in `reset_stores`, and calls `/consents/{id}` & `/consents/simulate` unauthenticated without `get_db` isolation. |
| `TST-ABDM-M3C-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_m3_consent.py:18-45,145,320,345` | 5 unused imports (`pytest_asyncio`, `ConsentNotificationSimulateRequest`, `ConsentRecordRepresentation`, `ConsentRequester`, `simulate_consent_notification`) and 3 duplicated `AsyncClient(ASGITransport(app=app))` blocks. |
| `TST-ABDM-M3C-03` | **S4** | `[SEC]` | `backend/tests/test_abdm_m3_consent.py:173-315` | Comprehensive testing of consent expiration, revocation state transitions, and out-of-range HI-type / temporal escalation rejections (`9/9 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Reset `webhook_audit_store` (`TST-ABDM-M3C-01`)
```diff
--- a/backend/tests/test_abdm_m3_consent.py
+++ b/backend/tests/test_abdm_m3_consent.py
@@ -15,34 +15,24 @@
 from datetime import datetime, timedelta, timezone
 
 import pytest
-import pytest_asyncio
 from httpx import AsyncClient, ASGITransport
 
 from app.main import app
-from app.schemas.abdm_m3_consent import (
-    ConsentNotificationSimulateRequest,
-    ConsentRecordRepresentation,
-    ConsentRequester,
-    HIPConsentNotificationRequest,
-)
+from app.schemas.abdm_m3_consent import HIPConsentNotificationRequest
 from app.core.exceptions import ValidationException
 from app.services.abdm_consent import (
     consent_registry_store,
     process_consent_notification,
-    simulate_consent_notification,
     validate_request_against_consent,
     verify_consent_signature,
 )
+from app.services.abdm_hip_bridge import webhook_audit_store
 
 
 @pytest.fixture(autouse=True)
 def reset_stores():
     """Ensure clean in-memory consent registry before/after each test."""
     consent_registry_store.clear()
+    webhook_audit_store.clear()
     yield
     consent_registry_store.clear()
+    webhook_audit_store.clear()
```
