# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/abdm_security_audit.py`
- **Subsystem**: ABDM Security Penetration Testing & Consent Lifecycle Audit
- **Component**: Automated Attack Vector Execution & Security Scorecard Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Security Auditor / Remote Client / Attacker]
                        │
  ┌─────────────────────┼─────────────────────┐
  ▼ (POST /audit/run)   ▼ (GET /audit/report) ▼ (GET /audit/vectors)
[run_security_...]    [get_latest_sec...]   [get_penetration_...]
  │ (NO AUTH)           │ (NO AUTH)           │ (NO AUTH)
  └─────────────────────┼─────────────────────┘
                        ▼
         [abdm_security_auditor Service]
                        │
   ┌────────────────────┴────────────────────┐
   ▼                                         ▼
[Replay & Scope Escalation]           [AEAD Tamper Defense]
```

### Imports & Exports
- **Imports**: `logging`, `Optional`, `fastapi` (`APIRouter`, `HTTPException`, `status`), schemas from `app.schemas.abdm_security_audit`, services from `app.services.abdm_security_audit`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/abdm/security` with tags `["ABDM Security Penetration & Consent Hardening"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/abdm_security_audit.py` provides REST APIs for validating ABDM security controls against automated adversarial penetration vectors:
1. `POST /audit/run`: Executes test vectors simulating gateway replay attacks, mid-flight consent revocation, expired consent usage, scope escalation, and AEAD ciphertext tampering.
2. `GET /audit/report`: Retrieves the most recent penetration test scorecard or triggers an execution if none exists.
3. `GET /audit/vectors`: Catalogs all registered penetration attack vectors and their target control definitions.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Automated Penetration Audit Execution**:
   Lines 36-54 define `run_security_penetration_audit`. There is NO authentication dependency (`Depends(get_current_user)`). Any anonymous caller can invoke `/audit/run`, forcing the server to execute multiple simulated attack vectors, cryptographic calculations, and network hops. This exposes the system to Denial of Service (DoS) attacks.
2. **Unauthenticated Vulnerability and Attack Vector Disclosure**:
   `GET /audit/report` and `GET /audit/vectors` are completely unauthenticated. External threat actors can enumerate which attacks the system passes or fails, exposing specific defensive boundaries.
3. **Exception Leakage**:
   Line 52 leaks the raw exception string `detail=f"Security audit harness failed during execution: {str(exc)}"`, revealing internal stack trace fragments.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-ABDM-SEC-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_security_audit.py:36` | `run_security_penetration_audit` lacks authentication, allowing remote attackers to trigger heavy automated attack suites on demand. |
| `BE-ABDM-SEC-F02` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_security_audit.py:64,79` | Unauthenticated security report and vector catalog endpoints expose internal penetration test results and attack vectors. |
| `BE-ABDM-SEC-F03` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/abdm_security_audit.py:52` | Raw exception string `str(exc)` returned in HTTP 500 error detail. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-ABDM-SEC-P01`: Restrict Security Audit Endpoints to Administrators

```diff
--- a/backend/app/api/v1/endpoints/abdm_security_audit.py
+++ b/backend/app/api/v1/endpoints/abdm_security_audit.py
@@ -10,7 +10,9 @@ import logging
 from typing import Optional
-from fastapi import APIRouter, HTTPException, status
+from fastapi import APIRouter, Depends, HTTPException, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.schemas.abdm_security_audit import (
@@ -37,4 +39,7 @@ router = APIRouter()
 def run_security_penetration_audit(
     request: RunSecurityAuditRequest,
+    current_user: User = Depends(get_current_user),
 ) -> SecurityPenetrationReport:
     """Executes security penetration testing harness and returns audit report."""
+    if getattr(current_user, "role", "") != "ADMIN" and not getattr(current_user, "is_superuser", False):
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin authorization required")
```
