# Codebase Technical Audit Report: api/v1/endpoints/digilocker.py

**Target File**: `backend/app/api/v1/endpoints/digilocker.py`  
**Subsystem**: Backend API / DigiLocker Identity & e-Aadhaar Verification  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/digilocker.py` provides the OAuth 2.0 PKCE authentication flow and certified UIDAI e-Aadhaar verification bridge linking the Government of India DigiLocker service into the NIRMAYA patient vault. It supports authorization URL generation, code verification with XML claim extraction, and patient demographic synchronization. However, the module contains a **critical Broken Object Level Authorization (BOLA/IDOR)** vulnerability: `sync_patient_identity` (`POST /auth/digilocker/sync-patient/{patient_id}`) requires an authenticated user session but **never verifies that the calling user owns the target `patient_id`**. Any authenticated user on the platform can overwrite another citizen's certified demographic profile (name, gender, DOB, address, masked Aadhaar) with arbitrary spoofed claims. Additionally, `get_authorize_url` discards the generated PKCE `code_verifier`, causing state mismatch risks, and `verify_digilocker_code` is completely unauthenticated and unthrottled.

### Architectural Topology & Flow
```
                         [Citizen / Patient / Client]
                                       │
                                       ▼
             FastAPI Router (`/auth/digilocker`, tags=["DigiLocker Identity"])
                                       │
         ┌─────────────────────────────┼─────────────────────────────┐
         ▼                             ▼                             ▼
[`/authorize-url`]               [`/verify`]               [`/sync-patient/{id}`]
  - Generates PKCE Challenge       - Unauthenticated Code     - Authenticated (`get_current_user`)
  - Builds DigiLocker Auth URL       Exchange with DigiLocker - CRITICAL IDOR: No check that
  - Discards `code_verifier`       - Extracts e-Aadhaar XML     `current_user` owns `patient_id`!
         │                             │                             │
         └─────────────────────────────┼─────────────────────────────┘
                                       ▼
                          `app.services.digilocker`
                                       │
                       PostgreSQL (`patient_profiles`)
```

### Imports and Exports
- **External Imports**: `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`
  - `app.db.session.get_db`
  - `app.models.user.User`
  - `app.schemas.common.APIResponse`
  - `app.schemas.digilocker.DigiLockerAuthorizeUrlResponse`, `DigiLockerCallbackRequest`, `DigiLockerVerificationResult`, `DigiLockerSyncPatientResponse`
  - `app.services.digilocker.generate_authorization_url`, `verify_digilocker_callback`, `sync_patient_profile`
- **Exposed Routes**:
  - `GET /auth/digilocker/authorize-url` -> `get_authorize_url`
  - `POST /auth/digilocker/verify` -> `verify_digilocker_code`
  - `POST /auth/digilocker/sync-patient/{patient_id}` -> `sync_patient_identity`

---

## Layer B: Plain-Language Developer Walkthrough

1. **PKCE Authorization URL Generation (`get_authorize_url`)**:
   - Accepts an optional `state` query parameter.
   - Calls `generate_authorization_url(state=state)`.
   - Returns `response_data` (containing the authorization URL and state) in `APIResponse`. Note that the second tuple return value (`code_verifier`) is discarded (`_`).

2. **Authorization Code Verification (`verify_digilocker_code`)**:
   - Accepts a `DigiLockerCallbackRequest` payload with `code`, `state`, and `code_verifier`.
   - Calls `verify_digilocker_callback` to exchange the authorization code for an access token with DigiLocker, fetch the certified e-Aadhaar XML document, and parse verified demographic attributes.
   - Operates without user authentication or rate limiting.

3. **Demographic Claims Synchronization (`sync_patient_identity`)**:
   - Accepts a `patient_id` in the URL path and `DigiLockerVerificationResult` payload in the body.
   - Requires `current_user: User = Depends(get_current_user)` and database session `get_db`.
   - Forwards directly to `sync_patient_profile(db=db, patient_id=patient_id, demographics=payload.demographics, digilocker_id=payload.digilocker_id)`.
   - **Critical Vulnerability**: The function never verifies that `patient_id` belongs to `current_user.id`, nor does it verify that the demographic payload was genuinely issued by DigiLocker rather than fabricated by the client.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Patient Identity Ownership & Vault Integrity
- **Requirement**: A patient's certified e-Aadhaar demographics in the patient vault must only be modified by the patient themselves through a cryptographically verified server-side token exchange, or by an administrator with legal justification.
- **Implementation State**: `sync_patient_identity` (lines 72–89) accepts arbitrary `DigiLockerVerificationResult` payloads from the client and writes them directly to the patient record identified by `patient_id`. Any authenticated user can supply another patient's UUID and overwrite their certified name, date of birth, gender, address, and DigiLocker ID, resulting in identity spoofing and account takeover.

### 2. Invariant: RFC 7636 PKCE State Machine Integrity
- **Requirement**: The OAuth 2.0 PKCE `code_verifier` must be securely preserved across the user's browser session (e.g., in an encrypted HTTP-only session cookie or Redis cache) to verify the subsequent token exchange request against the initial `code_challenge`.
- **Implementation State**: `get_authorize_url` (line 36) executes `response_data, _ = generate_authorization_url(state=state)`. The server discards the generated `code_verifier`, forcing client-side storage or leaving the verification step vulnerable to desynchronization.

### 3. Invariant: OAuth 2.0 CSRF State Validation
- **Requirement**: The `state` parameter in OAuth 2.0 must be mandatory and cryptographically unguessable to prevent Cross-Site Request Forgery (CSRF).
- **Implementation State**: `get_authorize_url` defines `state: Optional[str] = Query(default=None)` (line 33), allowing clients to initiate authorization without CSRF protection.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-DLK-EP-F01` | **S1** | `[SEC]` | `digilocker.py:72-89` | `sync_patient_identity` lacks ownership verification between `current_user` and `patient_id`, allowing any authenticated user to overwrite arbitrary patient profiles with spoofed e-Aadhaar demographics (Critical IDOR). |
| `BE-DLK-EP-F02` | **S2** | `[SEC]` | `digilocker.py:36` | `get_authorize_url` generates and discards `code_verifier` (`_`), causing PKCE state desynchronization between authorization request and token exchange. |
| `BE-DLK-EP-F03` | **S2** | `[SEC]` | `digilocker.py:44-64` | `verify_digilocker_code` is completely unauthenticated and unthrottled, enabling brute-force testing of authorization codes and XML injection. |
| `BE-DLK-EP-F04` | **S3** | `[QUAL]` | `digilocker.py:33` | `state` query parameter is optional, permitting CSRF vulnerability in OAuth 2.0 authorization initiation if omitted by client. |
| `BE-DLK-EP-F05` | **S4** | `[DOC]` | `digilocker.py:1` | Missing documentation on DigiLocker consent artifact retention and UIDAI Circular compliance standards. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Patient Ownership & Privilege Check on Demographic Sync (`BE-DLK-EP-F01`)
```diff
--- a/backend/app/api/v1/endpoints/digilocker.py
+++ b/backend/app/api/v1/endpoints/digilocker.py
@@ -5,8 +5,11 @@ from typing import Optional
 from fastapi import APIRouter, Depends, Query, status
 from sqlalchemy.ext.asyncio import AsyncSession
 
-from app.core.dependencies import get_current_user
+from app.core.dependencies import get_current_user
+from app.core.exceptions import EntityNotFoundException, PermissionDeniedException
 from app.db.session import get_db
+from app.models.enums import UserRole
 from app.models.user import User
 from app.schemas.common import APIResponse
 from app.schemas.digilocker import (
@@ -21,6 +24,7 @@ from app.services.digilocker import (
     verify_digilocker_callback,
     sync_patient_profile,
 )
+from app.services import patient as patient_service
 
 router = APIRouter(prefix="/auth/digilocker", tags=["DigiLocker Identity & e-Aadhaar"])
@@ -77,6 +81,14 @@ async def sync_patient_identity(
     db: AsyncSession = Depends(get_db),
     current_user: User = Depends(get_current_user),
 ) -> APIResponse[DigiLockerSyncPatientResponse]:
     """Synchronize verified e-Aadhaar demographic claims into the patient profile."""
+    patient = await patient_service.get_patient_by_id(db, patient_id)
+    if not patient:
+        raise EntityNotFoundException("Patient", patient_id)
+
+    if current_user.role != UserRole.ADMIN and patient.user_id != current_user.id:
+        raise PermissionDeniedException(
+            message="You are not authorized to update another patient's verified identity profile"
+        )
+
     sync_result = await sync_patient_profile(
```
