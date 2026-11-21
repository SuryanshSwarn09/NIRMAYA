# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/asvs_audit.py`
- **Subsystem**: OWASP ASVS Verification & DoS Shield
- **Component**: Fuzzing Test Suites, ASVS Checklist & IP Jail Reset Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Security Auditor / Remote Client / Attacker]
                        │
  ┌─────────────────────┼─────────────────────┐
  ▼ (GET /asvs/checklist)▼ (POST /fuzz/all)   ▼ (POST /shield/jail/clear)
[get_asvs_checklist]  [test_comprehensive]   [clear_ip_jails]
  │                     │                     │ (CRITICAL DOS SHIELD BYPASS)
  ▼                     ▼                     ▼
[asvs_audit_service]   [asvs_fuzzer_service]  [dos_shield_service.clear()]
```

### Imports & Exports
- **Imports**: `Optional`, `fastapi` (`APIRouter`, `HTTPException`, `Query`, `status`), schemas from `app.schemas.asvs_fuzzer`, services from `app.services.asvs_audit_service`, `app.services.asvs_fuzzer`, and `app.services.dos_shield`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/security` with tags `["OWASP ASVS & DoS Shield"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/asvs_audit.py` exposes endpoints for verifying OWASP Application Security Verification Standard (ASVS) Level 2 conformance and monitoring the server's DoS defense shield:
1. `GET /asvs/checklist`: Evaluates and returns the compliance scorecard across all 14 ASVS control families.
2. `POST /fuzz/sqli`, `/fuzz/xss`, `/fuzz/all`: Executes defensive fuzzing benchmarks against SQL injection and Cross-Site Scripting patterns.
3. `GET /shield/jail`: Inspects active banned IP addresses, infraction counts, and penalty expiry timestamps.
4. `POST /shield/jail/clear`: Wipes all active IP bans and clears rate limit infraction tracking.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated IP Jail Reset (Critical DoS Shield Neutralization)**:
   Lines 79-89 declare `clear_ip_jails` (`POST /shield/jail/clear`). The docstring states: "Administrative endpoint to clear banned hosts and reset infraction tracking counters." However, there is NO authentication dependency! Any attacker who gets jailed by the rate limiter or DoS shield can simply send an unauthenticated HTTP POST to `/shield/jail/clear` to instantly unban their IP address and reset infraction counters, completely neutralizing the platform's DoS defenses.
2. **Unauthenticated Resource-Intensive Fuzzing Suites**:
   Endpoints `/fuzz/sqli`, `/fuzz/xss`, and `/fuzz/all` can be called anonymously with arbitrary strings or defaults, forcing the backend to evaluate extensive regex test suites and generate structured reports.
3. **Banned Host Information Disclosure**:
   `GET /shield/jail` exposes the IP addresses of other clients who have triggered defensive penalties, exposing network telemetry without authentication.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-ASVS-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/asvs_audit.py:79` | `clear_ip_jails` lacks authentication, allowing banned attackers to reset their own IP jail penalties and neutralize DoS defenses. |
| `BE-ASVS-EP-F02` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/asvs_audit.py:38,50,62` | Unauthenticated fuzzing endpoints permit arbitrary remote callers to consume server CPU via adversarial benchmarking. |
| `BE-ASVS-EP-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/asvs_audit.py:68` | `get_dos_shield_status` exposes banned client IP addresses and penalty timestamps without authentication. |
| `BE-ASVS-EP-F04` | **S3** | `[PERF]` | `backend/app/api/v1/endpoints/asvs_audit.py:27` | `get_asvs_checklist` generates static evaluation without HTTP cache headers. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-ASVS-EP-P01`: Restrict DoS Shield Controls to SuperAdmins

```diff
--- a/backend/app/api/v1/endpoints/asvs_audit.py
+++ b/backend/app/api/v1/endpoints/asvs_audit.py
@@ -5,4 +5,6 @@
 from typing import Optional
-from fastapi import APIRouter, HTTPException, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.schemas.asvs_fuzzer import (
@@ -78,3 +80,6 @@ def get_dos_shield_status() -> DoSShieldStatus:
-def clear_ip_jails() -> dict:
+def clear_ip_jails(
+    current_user: User = Depends(get_current_user),
+) -> dict:
     """Clear all active IP jail bans."""
+    if not getattr(current_user, "is_superuser", False) and getattr(current_user, "role", "") != "ADMIN":
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin authorization required")
     dos_shield_service.clear()
```
