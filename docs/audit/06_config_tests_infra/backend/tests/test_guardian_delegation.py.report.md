# Codebase Technical Audit Report: backend/tests/test_guardian_delegation.py

**Target File**: `backend/tests/test_guardian_delegation.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Delegated Guardian ABDM Consent & Proxy Token Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_guardian_delegation.py` (544 LOC, `30` test functions, `30/30 PASSED` in Batch B6-04 `pytest` run) tests proxy consent purpose enums, DPDP Sec 9 signature enforcement, date-range/expiry invariants, scoped proxy token TTL bounds (`[60, 86400]` seconds), inbound ABDM consent interception, and `/api/v1/patients/proxy/{delegation/token,consent/*}` endpoints. Inspection uncovered **one S2 defect (`L219, L290, L379-544`)**: `8` API tests hit all consent grant/revoke, pending-requests, audit dump, and scoped proxy token minting endpoints completely unauthenticated (`L383-540`), mutating the global `guardian_delegation_service` singleton (`L420, L477`) with **no `autouse` reset fixture**, issuing opaque non-JWT `"nirmaya_proxy_..."` bearer strings (`L290`), and checking hardcoded past date `2026-05-02` (`L219`) instead of relative timestamps.

### Architectural Topology & Flow
```text
  GuardianDelegationService unit instances (L118-371) vs shared singleton (L379-544, NO reset fixture)
   ├── Schema & Invariant Unit Tests (L29-371): Sec 9 sig, unauthorized actor, inverted/past dates, proxy token bounds
   └── Unauthenticated REST API Tests (L379-544): 8x inline AsyncClient calling /token, /grant, /revoke, /pending, /audit
```

### Imports and Exports
- **Imports**: `os` *(unused `L1`)*, `datetime`, `timezone`, `timedelta` *(unused `L2`)*, `pytest`, `AsyncClient`, `ASGITransport`, `ValidationError`, `app`, `ConsentPurposeEnum`..`ConsentAuditTrailItem` (`DelegatedConsentArtifactResponse`, `ScopedProxyTokenResponse`, `ConsentAuditTrailItem` *(3 unused `L8-17`)*), `family_proxy_service` *(unused `L18`)*, `GuardianDelegationService`, `guardian_delegation_service` *(unused `L21`)* (`L1-22`).
- **Exports**: `30` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Consent & Token Minting Rules (`L29-371`)**:
   - Validates purpose/status enums, token lifetime bounds `[60, 86400]s`, blocks missing DPDP Sec 9 signature, blocks unregistered guardians, detects inverted/expired consent windows, enforces original issuer ownership on revoke, and intercepts authorized vs stranger ABDM requests.
2. **Delegation & Consent REST Suite (`L379-544`)**:
   - Executes `/delegation/token`, `/consent/grant`, un-attested `400`, `/consent/{id}/revoke`, `/artifacts`, `/pending-requests`, `/audit`, and `/intercept` across 8 inline `AsyncClient` calls without `Authorization` headers.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Proxy Token/Consent Routes, Singleton Reset & Relative Dates
- **Requirement**: Integration tests calling global `guardian_delegation_service` endpoints must isolate state via `autouse` fixture resets, test caller auth guards (`401`/`403`) on `/delegation/token` & `/consent/*`, use relative `datetime.now(timezone.utc) - timedelta(...)` for expiry boundaries (`L219`), and prune `7` unused imports.
- **Implementation State**: `L420` & `L477` write to global `guardian_delegation_service` with zero teardown cleanup; `L379-544` runs all 8 routes unauthenticated; `L219` hardcodes `"2026-05-02"`; `7` imports (`L1, L2, L12, L14, L16, L18, L21`) are unused (`guardian_delegation_service` imported but unused because routes invoke it indirectly).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-GDELEG-01` | **S2** | `[TST]` | `backend/tests/test_guardian_delegation.py:219,290,379-544` | No `autouse` reset fixture isolates `POST /consent/grant`/`revoke` mutations (`L420, L477`), all 8 proxy token & ABDM consent endpoints run unauthenticated, opaque `"nirmaya_proxy_"` tokens are expected (`L290`), and expiry checks hardcode `"2026-05-02"` (`L219`). |
| `TST-GDELEG-02` | **S3** | `[MAINT]` | `backend/tests/test_guardian_delegation.py:1-22,381-532` | 7 unused imports (`os`, `timedelta`, `DelegatedConsentArtifactResponse`, `ScopedProxyTokenResponse`, `ConsentAuditTrailItem`, `family_proxy_service`, `guardian_delegation_service`) and 8 copied `ASGITransport` setups. |
| `TST-GDELEG-03` | **S4** | `[SEC]` | `backend/tests/test_guardian_delegation.py:118-371` | Comprehensive unit validation enforcing DPDP Sec 9 attestation, unauthorized guardian blocking, temporal inversion checks, issuer-locked revocation, and TTL bounds (`30/30 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Add `autouse` Singleton Snapshot Fixture (`TST-GDELEG-01`, `TST-GDELEG-02`)
```diff
--- a/backend/tests/test_guardian_delegation.py
+++ b/backend/tests/test_guardian_delegation.py
@@ -1,24 +1,26 @@
-import os
-from datetime import datetime, timezone, timedelta
+import copy
+from datetime import datetime, timezone
 import pytest
 from httpx import AsyncClient, ASGITransport
 from pydantic import ValidationError
 
 from app.main import app
 from app.schemas.guardian_delegation import (
     ConsentPurposeEnum,
     DelegatedConsentStatusEnum,
     DelegatedConsentGrantRequest,
-    DelegatedConsentArtifactResponse,
     ScopedProxyTokenRequest,
-    ScopedProxyTokenResponse,
     DelegatedConsentRevokeRequest,
-    ConsentAuditTrailItem,
 )
-from app.services.family_proxy_service import family_proxy_service
 from app.services.guardian_delegation_service import (
     GuardianDelegationService,
     guardian_delegation_service,
 )
 
 
+@pytest.fixture(autouse=True)
+def restore_delegation_singleton():
+    """Snapshot and restore global guardian_delegation_service across API tests."""
+    saved_consents = copy.deepcopy(guardian_delegation_service._consents)
+    saved_audit = copy.deepcopy(guardian_delegation_service._audit_trail)
+    yield
+    guardian_delegation_service._consents = saved_consents
+    guardian_delegation_service._audit_trail = saved_audit
```
