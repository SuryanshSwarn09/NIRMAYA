# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/child_abha.py`
- **Subsystem**: ABDM Child-ABHA Linkage & Verified Demographic Proxy Binding
- **Component**: Guardian OTP Challenge, Child ABHA Issuance & DigiLocker Verification API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Parent / Guardian / Unauthenticated Client]
                       │
  ┌────────────────────┼────────────────────┐
  ▼ (POST /otp-request)▼ (POST /verify-...) ▼ (POST /digilocker/verify)
[request_child_...]  [verify_otp_and_...]  [verify_digilocker_...]
  │ (NO AUTH SMS)      │ (NO AUTH MINT)     │ (NO AUTH DOC VERIFY)
  ▼                    ▼                    ▼
[child_abha_service. [child_abha_service.  [child_abha_service.
 request_guardian_    verify_and_issue_     verify_digilocker_
 otp()]               child_abha()]         certificate()]
                       │
                       ▼
         [Zero-Contamination Proxy Delegation]
```

### Imports & Exports
- **Imports**: `fastapi` (`APIRouter`, `HTTPException`, `Response`, `status`), `get_container_security_headers` from `app.core.container_security`, schemas from `app.schemas.child_abha`, `child_abha_service` from `app.services.child_abha_service`.
- **Exports**: `router: APIRouter(prefix="/patients/proxy/child-abha")`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at root with tags `["ABDM Child-ABHA Linkage & Verified Demographic Proxy Binding"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/child_abha.py` governs minor child onboarding under DPDP Act 2023 Section 9:
1. `POST /otp-request`: Initiates an Aadhaar OTP challenge to the guardian's registered mobile number.
2. `POST /verify-and-create`: Verifies the guardian's submitted OTP, enforces the age-of-majority constraint (<18 years), mints a 14-digit Child ABHA number, and provisions a zero-contamination proxy delegation.
3. `POST /digilocker/verify`: Validates municipal birth certificates via DigiLocker and returns cryptographic SHA-256 document proofs.
4. `GET /{relationship_id}/fhir-related-person`: Exports proxy relationships into standardized HL7 FHIR R4 `RelatedPerson` resources.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Child ABHA Minting & Proxy Creation (Critical Security Flaw)**:
   Lines 49-61 define `verify_otp_and_issue_child_abha`. It contains ZERO authentication dependencies (`Depends(get_current_user)`). Any anonymous caller on the internet can POST to this endpoint and mint official government health accounts for minor children, binding them to arbitrary guardian relationships without having an authenticated session in the system.
2. **Unauthenticated Guardian OTP Dispatch (SMS Bombing)**:
   `POST /otp-request` (lines 28-40) is unauthenticated and unthrottled at the route layer, permitting SMS toll fraud and harassment of mobile subscribers.
3. **Unauthenticated FHIR RelatedPerson PII Disclosure**:
   Lines 89-100 expose `GET /{relationship_id}/fhir-related-person` without authentication, leaking minor child and guardian identities, demographic details, and proxy relationships.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-CHD-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/child_abha.py:49` | `verify_otp_and_issue_child_abha` is unauthenticated, allowing anonymous callers to mint Child ABHA identities and bind proxy relationships. |
| `BE-CHD-EP-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/child_abha.py:28` | `request_child_abha_otp` is unauthenticated and unthrottled, enabling SMS abuse and OTP spam attacks. |
| `BE-CHD-EP-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/child_abha.py:89` | `export_fhir_related_person` allows unauthenticated callers to inspect minor child and guardian PII in FHIR format. |
| `BE-CHD-EP-F04` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/child_abha.py:33,54,74,94` | Manual per-route loops injecting container security headers instead of middleware. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-CHD-EP-P01`: Authenticate Guardian Child-ABHA Endpoints

```diff
--- a/backend/app/api/v1/endpoints/child_abha.py
+++ b/backend/app/api/v1/endpoints/child_abha.py
@@ -1,4 +1,6 @@
 from typing import Any, Dict
-from fastapi import APIRouter, HTTPException, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Response, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.core.container_security import get_container_security_headers
@@ -30,2 +32,3 @@ async def request_child_abha_otp(
     response: Response,
+    current_user: User = Depends(get_current_user),
 ) -> ChildAbhaOtpResponse:
@@ -51,2 +54,3 @@ async def verify_otp_and_issue_child_abha(
     response: Response,
+    current_user: User = Depends(get_current_user),
 ) -> ChildAbhaRegistrationResponse:
```
