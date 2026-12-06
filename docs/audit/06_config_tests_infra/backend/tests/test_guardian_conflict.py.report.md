# Codebase Technical Audit Report: backend/tests/test_guardian_conflict.py

**Target File**: `backend/tests/test_guardian_conflict.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Multi-Guardian Conflict Arbitration Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_guardian_conflict.py` (616 LOC, `28` test functions, `28/28 PASSED` in Batch B6-04 `pytest` run) tests concurrent multi-guardian discovery, unilateral pessimistic revocation (even under disputed custody), legal custody freeze (`DISPUTED_LOCKED` / `COURT_SUB_JUDICE`), two-phase dual-signing artifacts, and `/api/v1/patients/proxy/conflict/*` REST endpoints. Inspection uncovered **one S2 defect (`L472-616`)**: `7` duplicated `AsyncClient(ASGITransport(app=app))` tests call ALL conflict arbitration, legal dispute raise/resolve, dual-sign counter-signature, and audit ledger endpoints completely unauthenticated (`L477-612`), codifying anonymous legal freeze/unfreeze and client-boolean `"guardian_signature_attestation": True` forgery.

### Architectural Topology & Flow
```text
  reset_conflict_service_state (L27-31: autouse guardian_conflict_service.reset_state())
   ├── Discovery & Pessimistic Arbitration (L38-297): concurrent guardians, unilateral revoke, sub-judice lock
   ├── Two-Phase Dual Signing (L303-466): pending -> counter-sign -> composite hash, stranger block
   └── Unauthenticated Conflict API Tests (L472-616): 7x inline AsyncClient on /guardians, /arbitrate, /dispute/*, /dual-sign/*
```

### Imports and Exports
- **Imports**: `hashlib` *(unused `L1`)*, `datetime` *(unused `L2`)*, `timezone` *(unused `L2`)*, `pytest`, `AsyncClient`, `ASGITransport`, `app`, `ConflictResolutionPolicyEnum`..`MultiGuardianRelationshipSummary` (`DualSignConsentArtifactResponse`, `GuardianConflictResolutionResponse`, `MultiGuardianRelationshipSummary` *(3 unused `L7-19`)*), `GuardianConflictService` *(unused `L20`)*, `guardian_conflict_service` (`L1-23`).
- **Exports**: `reset_conflict_service_state` (`L27`) and `28` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Pessimistic Revocation & Custody Freeze Engine (`L38-466`)**:
   - Confirms Aarav Sharma's dual guardians, validates immediate unilateral revocation even during ongoing disputes, rejects grants lacking DPDP Sec 9 signature attestation, freezes non-emergency grants on `DISPUTED_LOCKED`/`COURT_SUB_JUDICE`, restores access on resolution, and rejects unauthorized counter-signers (`L368-385`).
2. **Conflict Arbitration REST Endpoints (`L472-616`)**:
   - Exercises GET `/guardians`, POST `/arbitrate`, `/dispute/{raise,resolve}`, `/dual-sign/{create,counter-sign}`, and `/audit-ledger` across 7 anonymous client calls trusting client-provided guardian IDs and boolean attestation flags.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Custodial Arbitration & Pruned Imports
- **Requirement**: Endpoints raising/resolving court custody disputes and counter-signing pediatric consent artifacts must verify authenticated guardian JWT identity (`401`/`403`) rather than accepting anonymous client-chosen `initiating_guardian_id` & boolean attestations, and `7` unused imports must be removed.
- **Implementation State**: `reset_conflict_service_state` properly clears singleton state per test (`L27-31`), but `L472-616` exercises 7 routes unauthenticated with duplicated `AsyncClient` setup and `7` dead imports (`L1, L2, L7, L20`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-GCONF-01` | **S2** | `[TST]` | `backend/tests/test_guardian_conflict.py:472-616` | Invokes all `/patients/proxy/conflict/*` arbitration, custody freeze/resolve, and dual counter-signing routes completely unauthenticated across 7 tests using spoofable boolean attestation flags. |
| `TST-GCONF-02` | **S3** | `[MAINT]` | `backend/tests/test_guardian_conflict.py:1,2,7-20,475-611` | 7 unused imports (`hashlib`, `datetime`, `timezone`, `DualSignConsentArtifactResponse`, `GuardianConflictResolutionResponse`, `MultiGuardianRelationshipSummary`, `GuardianConflictService`) and 7 repeated `AsyncClient` setups. |
| `TST-GCONF-03` | **S4** | `[SEC]` | `backend/tests/test_guardian_conflict.py:27-466` | Strong unit enforcement of pessimistic revocation precedence, court sub-judice freeze blocks, unauthorized co-signer rejection, and proper `autouse` singleton resets (`28/28 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 7 Unused Imports & Consolidate Async Test Client Fixture (`TST-GCONF-01`, `TST-GCONF-02`)
```diff
--- a/backend/tests/test_guardian_conflict.py
+++ b/backend/tests/test_guardian_conflict.py
@@ -1,23 +1,16 @@
-import hashlib
-from datetime import datetime, timezone
 import pytest
 from httpx import AsyncClient, ASGITransport
 
 from app.main import app
 from app.schemas.guardian_conflict import (
     ConflictResolutionPolicyEnum,
     CustodyModeEnum,
     DualSignConsentArtifactRequest,
-    DualSignConsentArtifactResponse,
     DualSignCounterSignatureRequest,
     DualSignStatusEnum,
     GuardianActionTypeEnum,
     GuardianConflictResolutionRequest,
-    GuardianConflictResolutionResponse,
     GuardianDisputeStatusEnum,
-    MultiGuardianRelationshipSummary,
 )
-from app.services.guardian_conflict_service import (
-    GuardianConflictService,
-    guardian_conflict_service,
-)
+from app.services.guardian_conflict_service import guardian_conflict_service
```
