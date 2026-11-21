# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/audit_ledger.py`
- **Subsystem**: Cryptographic Audit Hash-Chain and Emergency SMS Dispatch
- **Component**: Hash-Chain Verification, Block Append & Break-The-Glass Dispatch API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Hospital Staff / Emergency Clinician / Attacker]
                         │
  ┌──────────────────────┼──────────────────────┐
  ▼ (GET /verify)        ▼ (POST /append)       ▼ (POST /emergency-dispatch/test)
[verify_audit_chain]   [append_audit_event]   [dispatch_emergency_alert]
  │                      │ (UNAUTH LEDGER       │ (UNAUTH SMS DISPATCH)
  │                      │  POISONING)          │
  ▼                      ▼                      ▼
[audit_ledger_service. [audit_ledger_service. [emergency_dispatch_service.
 verify_chain()]        append_event()]        dispatch_emergency_sms()]
```

### Imports & Exports
- **Imports**: `List`, `Optional`, `fastapi` (`APIRouter`, `Query`, `status`), schemas from `app.schemas.audit_hash_chain`, services from `app.services.audit_hash_chain` and `app.services.emergency_dispatch`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/audit/ledger` with tags `["Audit Ledger & Emergency Dispatch"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/audit_ledger.py` governs the hospital's cryptographic audit ledger and emergency alerts:
1. `GET /verify`: Exhaustively traverses the SHA-256 hash-chain from Genesis to Head to verify integrity and detect tampering.
2. `GET /blocks`: Returns chronological audit blocks with pagination.
3. `GET /patient/{patient_abha}`: Queries all audit trail entries linked to a specific patient ABHA number.
4. `POST /append`: Appends a custom structured audit event to the hash-chain, computing SHA-256 payload digests.
5. `POST /emergency-dispatch/test`: Triggers a simulated Break-The-Glass emergency SMS alert to next-of-kin and appends a `CRITICAL_ALERT_DISPATCH` block.
6. `GET /emergency-dispatch/history`: Queries telecom carrier message dispatch records.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Cryptographic Audit Hash-Chain Poisoning (`append_audit_event`)**:
   Lines 66-76 declare `POST /append`. Notice the total absence of `Depends(get_current_user)`. Any anonymous actor on the network can post arbitrary payloads into the hospital's append-only cryptographic ledger! An attacker can inject fake audit records, forge access logs, or flood the hash-chain with garbage entries to corrupt legal compliance records.
2. **Unauthenticated Break-The-Glass Emergency SMS Dispatch**:
   Lines 79-92 declare `POST /emergency-dispatch/test`. It has NO authentication! Anyone can trigger emergency SMS alerts to patient emergency contacts and inject critical dispatch blocks into the audit ledger.
3. **Unauthenticated Patient Audit Trail & Emergency Dispatch Disclosure**:
   `GET /patient/{patient_abha}` and `GET /emergency-dispatch/history` are unauthenticated, allowing anonymous callers to inspect patient audit histories, next-of-kin phone records, and emergency access logs.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-AUD-LED-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/audit_ledger.py:66` | `append_audit_event` is unauthenticated, permitting anonymous remote callers to inject forged blocks into the cryptographic audit ledger. |
| `BE-AUD-LED-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/audit_ledger.py:79` | `dispatch_emergency_alert` is unauthenticated, allowing arbitrary callers to trigger emergency SMS alerts and ledger entries. |
| `BE-AUD-LED-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/audit_ledger.py:54,95` | `get_patient_audit_blocks` and `get_emergency_dispatch_history` expose patient audit records and next-of-kin alert logs without authentication. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-AUD-LED-P01`: Restrict Ledger Mutation and Dispatch to Authenticated Staff

```diff
--- a/backend/app/api/v1/endpoints/audit_ledger.py
+++ b/backend/app/api/v1/endpoints/audit_ledger.py
@@ -10,3 +10,5 @@ from typing import List, Optional
 
-from fastapi import APIRouter, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
@@ -70,3 +72,6 @@ def get_patient_audit_blocks(
-def append_audit_event(
+def append_audit_event(
     request: AuditAppendRequest,
+    current_user: User = Depends(get_current_user),
 ) -> AuditBlock:
     """Computes SHA-256 payload digest, cryptographically links to the previous head hash, and appends block."""
+    if getattr(current_user, "role", "") not in ("ADMIN", "DOCTOR") and not getattr(current_user, "is_superuser", False):
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff authorization required to append audit blocks")
@@ -83,3 +88,6 @@ def append_audit_event(
-def dispatch_emergency_alert(
+def dispatch_emergency_alert(
     request: EmergencyDispatchTestRequest,
+    current_user: User = Depends(get_current_user),
 ) -> EmergencyDispatchMessage:
     """Dispatches a Break-The-Glass emergency SMS alert to patient next-of-kin via simulated telecom gateway.
+    if getattr(current_user, "role", "") not in ("ADMIN", "DOCTOR") and not getattr(current_user, "is_superuser", False):
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff authorization required for emergency dispatch")
```
