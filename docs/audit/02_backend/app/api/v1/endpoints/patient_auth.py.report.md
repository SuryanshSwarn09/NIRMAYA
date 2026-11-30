# Codebase Technical Audit Report: api/v1/endpoints/patient_auth.py

**Target File**: `backend/app/api/v1/endpoints/patient_auth.py`  
**Subsystem**: Backend API / Unified Passwordless Patient Authentication  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/patient_auth.py` exposes the public patient login and self-onboarding gateway under `/auth/patient` (`login-or-register` and `mobile-fallback-login`). It allows citizens to authenticate or auto-mint a 14-digit ABHA identity using DigiLocker e-Aadhaar, direct Aadhaar OTP claims, or active mobile OTP fallback. Because authentication endpoints are necessarily unauthenticated at entry, strict route-level rate limiting, client telemetry forwarding, and hardened error normalization are critical. However, neither endpoint applies route-level `RateLimiter` throttling nor forwards `Request` metadata (client IP / User-Agent) into the service layer, exposing OTP brute-forcing, credential stuffing, and mass phantom patient registration vectors, while issuing excessively long 30-day session tokens per docstring specifications.

### Architectural Topology & Flow
```
                             [Citizen / Mobile App / Attacker]
                                             │
                                             ▼
                     FastAPI Router (`/auth/patient`, NO RATE LIMITER)
                                             │
                 ┌───────────────────────────┴───────────────────────────┐
                 ▼                                                       ▼
[`POST /login-or-register`]                               [`POST /mobile-fallback-login`]
 - DigiLocker or Aadhaar OTP Claims                        - Active SIM Mobile OTP + ABHA
 - Auto-mints 14-digit ABHA + 30-day Token                 - No Request IP / UA Passed
                 │                                                       │
                 └───────────────────────────┬───────────────────────────┘
                                             ▼
                                 AsyncSession (`get_db`)
                                             │
                            `app.services.patient_auth`
                                             │
                        PostgreSQL (`users`, `patient_profiles`)
```

### Imports and Exports
- **External Imports**: `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.db.session.get_db`
  - `app.schemas.common.APIResponse`
  - `app.schemas.patient_auth.PatientMobileFallbackLoginRequest`, `PatientUnifiedAuthRequest`, `PatientUnifiedAuthResponse`
  - `app.services.patient_auth.authenticate_mobile_fallback`, `authenticate_or_register_patient`
- **Exposed Routes**:
  - `POST /auth/patient/login-or-register` -> `patient_unified_login_or_register`
  - `POST /auth/patient/mobile-fallback-login` -> `patient_mobile_fallback_login`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Unified Passwordless Login / Registration (`patient_unified_login_or_register`, lines 21–39)**:
   - Accepts `PatientUnifiedAuthRequest` (supporting DigiLocker e-Aadhaar or Aadhaar OTP assertions) and a database `AsyncSession`.
   - Delegates directly to `authenticate_or_register_patient(db, payload)` without injecting `Request` metadata or rate limiting.
   - Returns `APIResponse[PatientUnifiedAuthResponse]` with an issued bearer token (documented as a 30-day session token on line 26).

2. **Mobile OTP Fallback Authentication (`patient_mobile_fallback_login`, lines 41–58)**:
   - Accepts `PatientMobileFallbackLoginRequest` (active mobile OTP and optional ABHA handle) and delegates to `authenticate_mobile_fallback(db, payload)`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authentication Brute-Force & Account Enumeration Throttling
- **Requirement**: Unauthenticated login, OTP verification, and registration endpoints must enforce strict route-level rate limiting (`RateLimiter`) per IP and target identifier to block OTP guessing, SIM-enumeration, and automated phantom patient vault creation.
- **Implementation State**: Lines 21–58 attach zero `RateLimiter` dependencies, leaving both entrypoints completely unthrottled at the FastAPI router boundary.

### 2. Invariant: Session Lifetime & Security Context Auditing
- **Requirement**: Healthcare citizen tokens holding longitudinal EHR and ABHA privileges should follow short-lived JWT access-token lifetimes paired with revocable refresh tokens, and auth handlers should pass client `Request` IP/User-Agent metadata for forensic login auditing and anomalous location detection.
- **Implementation State**: Line 26 explicitly documents issuing long-lived 30-day session tokens, and neither handler injects `request: Request` to pass client telemetry down to `patient_auth`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-PAUT-EP-F01` | **S1** | `[SEC]` | `patient_auth.py:21-58` | `/login-or-register` and `/mobile-fallback-login` completely omit route-level rate limiting (`RateLimiter`), exposing passwordless patient auth and auto-registration to unbounded OTP brute-forcing and phantom ABHA account flooding. |
| `BE-PAUT-EP-F02` | **S2** | `[SEC]` | `patient_auth.py:26,33,53` | Issues overly broad 30-day session tokens on passwordless authentication and omits `Request` telemetry forwarding (client IP/User-Agent) needed for forensic auth logging. |
| `BE-PAUT-EP-F03` | **S3** | `[QUAL]` | `patient_auth.py:28-58` | Thin pass-through endpoints lack explicit exception-to-HTTP-status boundary annotations for locked accounts or expired OTP assertions. |
| `BE-PAUT-EP-F04` | **S4** | `[DOC]` | `patient_auth.py:26,46` | Missing DPDP Act consent disclosure note covering silent 14-digit ABHA minting during first-time login registration. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Attach Strict Route-Level Rate Limiting & Audit Request Context (`BE-PAUT-EP-F01`, `BE-PAUT-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/patient_auth.py
+++ b/backend/app/api/v1/endpoints/patient_auth.py
@@ -1,9 +1,11 @@
 """Endpoints for Unified DigiLocker & Aadhaar OTP Passwordless Patient Gateway."""
 
-from fastapi import APIRouter, Depends, status
+import logging
+from fastapi import APIRouter, Depends, Request, status
 from sqlalchemy.ext.asyncio import AsyncSession
 
+from app.core.rate_limit import RateLimiter
 from app.db.session import get_db
 from app.schemas.common import APIResponse
 from app.schemas.patient_auth import (
@@ -16,6 +18,7 @@ from app.services.patient_auth import (
 )
 
 router = APIRouter(prefix="/auth/patient", tags=["Passwordless Patient Authentication"])
+logger = logging.getLogger(__name__)
 
 
 @router.post(
@@ -24,12 +27,16 @@ router = APIRouter(prefix="/auth/patient", tags=["Passwordless Patient Authentic
     status_code=status.HTTP_200_OK,
     summary="One-tap passwordless login or registration for patients",
     description="Authenticates existing patient or auto-registers a new patient using verified DigiLocker e-Aadhaar or direct Aadhaar OTP claims. Auto-mints 14-digit ABHA on first registration and issues 30-day session token.",
+    dependencies=[Depends(RateLimiter(times=10, seconds=60))],
 )
 async def patient_unified_login_or_register(
     payload: PatientUnifiedAuthRequest,
+    request: Request,
     db: AsyncSession = Depends(get_db),
 ) -> APIResponse[PatientUnifiedAuthResponse]:
     """Authenticate or register patient via verified digital identity."""
+    client_ip = request.client.host if request.client else "unknown"
+    logger.info("Patient unified auth attempt from ip=%s", client_ip)
     auth_result = await authenticate_or_register_patient(db, payload)
     return APIResponse(
         success=True,
@@ -44,12 +51,16 @@ async def patient_unified_login_or_register(
     status_code=status.HTTP_200_OK,
     summary="Mobile OTP fallback authentication for patients with mismatched SIM cards",
     description="Authenticates patient using current active mobile OTP and optional ABHA handle when Aadhaar-linked mobile is inaccessible.",
+    dependencies=[Depends(RateLimiter(times=5, seconds=60))],
 )
 async def patient_mobile_fallback_login(
     payload: PatientMobileFallbackLoginRequest,
+    request: Request,
     db: AsyncSession = Depends(get_db),
 ) -> APIResponse[PatientUnifiedAuthResponse]:
     """Authenticate patient via active mobile fallback."""
+    client_ip = request.client.host if request.client else "unknown"
+    logger.info("Patient mobile fallback auth attempt from ip=%s", client_ip)
     auth_result = await authenticate_mobile_fallback(db, payload)
```
