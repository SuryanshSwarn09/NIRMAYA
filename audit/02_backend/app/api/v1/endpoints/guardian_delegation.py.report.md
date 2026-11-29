# Codebase Technical Audit Report: api/v1/endpoints/guardian_delegation.py

**Target File**: `backend/app/api/v1/endpoints/guardian_delegation.py`  
**Subsystem**: Backend API / Guardian Access Delegation & ABDM Consent Interceptor  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/guardian_delegation.py` implements the REST endpoints for Guardian Access Delegation and the ABDM Consent Interceptor under `/patients/proxy`. It issues ephemeral, purpose-restricted Bearer tokens for verified guardians, authorizes and revokes delegated ABDM electronic consent artifacts for dependent patients, lists pending consent requests, intercepts inbound ABDM consent requests, and surfaces a consent audit trail. Despite issuing executable Bearer access tokens and authoritative consent artifacts, **all 7 routes in this file omit user authentication**. Unauthenticated callers can use `issue_scoped_proxy_token` as an anonymous token-minting oracle for any guardian/dependent pair, issue or revoke ABDM consent artifacts, and query pending requests and audit trails across all patients platform-wide. Additionally, `revoke_delegated_consent` accepts an `artifact_id` path parameter that is completely ignored in the handler body.

### Architectural Topology & Flow
```
                        [Guardian / ABDM Consent Manager / Attacker]
                                             │
                                             ▼
                FastAPI Router (`/patients/proxy`, ZERO AUTHENTICATION)
                                             │
         ┌───────────────────────────────────┼───────────────────────────────────┐
         ▼                                   ▼                                   ▼
[Token Minting Oracle]             [Delegated Consent Control]         [Audit & Inspection]
 - `POST /delegation/token`         - `POST /consent/grant`             - `GET /consent/artifacts`
   (Mints Scoped Proxy Token)       - `POST /consent/{id}/revoke`       - `GET /consent/pending-requests`
                                    - `POST /consent/intercept`         - `GET /consent/audit`
         │                                   │                                   │
         └───────────────────────────────────┼───────────────────────────────────┘
                                             │ (Per-handler security header loop)
                                             ▼
                               `guardian_delegation_service`
                                             │
                             In-Memory Consent & Token Store
```

### Imports and Exports
- **External Imports**: `typing.Any`, `typing.Dict`, `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.Response`, `fastapi.status`, `pydantic.BaseModel`, `pydantic.Field`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.guardian_delegation.ConsentAuditTrailItem`, `DelegatedConsentArtifactResponse`, `DelegatedConsentGrantRequest`, `DelegatedConsentRevokeRequest`, `ScopedProxyTokenRequest`, `ScopedProxyTokenResponse`
  - `app.services.guardian_delegation_service.guardian_delegation_service`
- **Exposed Routes**:
  - `POST /patients/proxy/delegation/token` -> `issue_scoped_proxy_token`
  - `POST /patients/proxy/consent/grant` -> `grant_delegated_consent`
  - `POST /patients/proxy/consent/{artifact_id}/revoke` -> `revoke_delegated_consent`
  - `GET /patients/proxy/consent/artifacts` -> `list_delegated_consent_artifacts`
  - `GET /patients/proxy/consent/pending-requests` -> `list_pending_consent_requests`
  - `GET /patients/proxy/consent/audit` -> `get_consent_audit_trail`
  - `POST /patients/proxy/consent/intercept` -> `intercept_inbound_consent`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Inline Schema (`ConsentInterceptRequest`, lines 22–26)**:
   - Declares a local Pydantic request schema combining `guardian_id`, `dependent_id`, and `consent_request_id` directly in the endpoint file.

2. **Ephemeral Proxy Token Issuance (`issue_scoped_proxy_token`, lines 29–47)**:
   - Receives `ScopedProxyTokenRequest`, injects container security headers, and invokes `guardian_delegation_service.generate_scoped_proxy_token(payload)`.
   - Returns a `ScopedProxyTokenResponse` containing an active Bearer token without authenticating the requesting HTTP caller.

3. **Delegated ABDM Consent Lifecycle (`grant_delegated_consent`, `revoke_delegated_consent`)**:
   - `grant_delegated_consent` (lines 49–68): Accepts `DelegatedConsentGrantRequest` and creates a digitally signed electronic consent artifact granting external HIU access to a dependent's records.
   - `revoke_delegated_consent` (lines 70–91): Takes `artifact_id` in the path parameter and `DelegatedConsentRevokeRequest` in the body, yet forwards `payload` directly to `guardian_delegation_service.revoke_delegated_consent(payload)` without referencing or validating `artifact_id`.

4. **Discovery, Interception & Audit (`list_delegated_consent_artifacts`, `list_pending_consent_requests`, `get_consent_audit_trail`, `intercept_inbound_consent`)**:
   - `list_delegated_consent_artifacts` (lines 93–109): Queries artifacts filtered optionally by `guardian_id` and `dependent_id`. When omitted, returns all platform artifacts.
   - `list_pending_consent_requests` (lines 111–124): Returns all pending inbound ABDM consent requests without scoping to any patient or guardian.
   - `get_consent_audit_trail` (lines 126–141): Returns append-only forensic consent delegation records for an optional `artifact_id` or all artifacts globally.
   - `intercept_inbound_consent` (lines 143–160): Evaluates whether a guardian is permitted to intercept and act on an inbound consent request.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Bearer Token Issuance Must Authenticate Principal Identity
- **Requirement**: Issuing an ephemeral scoped Bearer access token delegating authority over a minor's or dependent's medical vault must verify the authenticated identity (`get_current_user`) of the requesting guardian beforehand.
- **Implementation State**: `issue_scoped_proxy_token` (lines 29–47) lacks any authentication dependency. Any anonymous HTTP client can forge a `ScopedProxyTokenRequest` specifying a victim guardian and dependent ID and obtain an authorized scoped Bearer token.

### 2. Invariant: Consent Authorization & Revocation Ownership
- **Requirement**: Granting or revoking ABDM consent artifacts must verify caller authentication, guardian relationship validity, and explicit match between URL resource path and request body identifier.
- **Implementation State**: Both `grant_delegated_consent` (lines 49–68) and `revoke_delegated_consent` (lines 70–91) are unauthenticated. Furthermore, `revoke_delegated_consent` (lines 76–86) ignores the `artifact_id` URL parameter completely, creating a parameter spoofing/confused-deputy discrepancy where `POST /consent/ABC/revoke` can revoke artifact `XYZ` specified in the JSON body.

### 3. Invariant: Cross-Tenant Privacy of Pending Consent Requests
- **Requirement**: Inbound ABDM consent requests reveal requesting hospital entities (HIUs), requested health information types, and patient identities. Users must only view pending requests directed to their dependents.
- **Implementation State**: `list_pending_consent_requests` (lines 111–124) takes zero user or filter arguments and exposes every pending request across the entire platform to anonymous callers.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-GDEL-EP-F01` | **S1** | `[SEC]` | `guardian_delegation.py:29-47` | `issue_scoped_proxy_token` completely lacks authentication, operating as an anonymous Bearer token minting oracle for arbitrary guardian/dependent accounts. |
| `BE-GDEL-EP-F02` | **S1** | `[SEC]` | `guardian_delegation.py:49-91` | `grant_delegated_consent` and `revoke_delegated_consent` lack authentication, allowing unauthenticated attackers to authorize external health data exfiltration or revoke active patient consents. |
| `BE-GDEL-EP-F03` | **S1** | `[SEC]` | `guardian_delegation.py:93-141` | Unauthenticated query and audit endpoints dump all pending ABDM consent requests, delegated consent artifacts, and forensic audit logs globally when optional filters are omitted. |
| `BE-GDEL-EP-F04` | **S2** | `[QUAL]` | `guardian_delegation.py:76-86` | `revoke_delegated_consent` accepts `artifact_id` in the URL path (`/consent/{artifact_id}/revoke`) but ignores it completely, passing `payload` directly to the service layer. |
| `BE-GDEL-EP-F05` | **S2** | `[SEC]` | `guardian_delegation.py:22-26,143-160` | Ad-hoc `ConsentInterceptRequest` schema declared directly in router module, and `intercept_inbound_consent` permits unauthenticated probing of guardian-dependent authorization pairs. |
| `BE-GDEL-EP-F06` | **S3** | `[QUAL]` | `guardian_delegation.py:40,61,82,105,120,137,153` | Repetitive per-route container security header injection loop duplicated across all 7 handlers instead of middleware. |
| `BE-GDEL-EP-F07` | **S4** | `[DOC]` | `guardian_delegation.py:16-19` | Router reuses exact `/patients/proxy` prefix from `family_proxy.py` without documenting OpenAPI tag grouping and route ownership boundaries. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Caller Authentication & Path Identifier Consistency (`BE-GDEL-EP-F01`, `BE-GDEL-EP-F02`, `BE-GDEL-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/guardian_delegation.py
+++ b/backend/app/api/v1/endpoints/guardian_delegation.py
@@ -1,7 +1,10 @@
 from typing import Any, Dict, List, Optional
-from fastapi import APIRouter, HTTPException, Query, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
 from pydantic import BaseModel, Field
 
+from app.core.dependencies import get_current_user, require_roles
 from app.core.container_security import get_container_security_headers
+from app.models.enums import UserRole
+from app.models.user import User
 from app.schemas.guardian_delegation import (
     ConsentAuditTrailItem,
     DelegatedConsentArtifactResponse,
@@ -16,6 +19,7 @@ from app.services.guardian_delegation_service import guardian_delegation_service
 router = APIRouter(
     prefix="/patients/proxy",
     tags=["Guardian Access Delegation & ABDM Consent Interceptor"],
+    dependencies=[Depends(get_current_user)],
 )
 
@@ -35,9 +39,13 @@ router = APIRouter(
 async def issue_scoped_proxy_token(
     payload: ScopedProxyTokenRequest,
     response: Response,
+    current_user: User = Depends(get_current_user),
 ) -> ScopedProxyTokenResponse:
     """Issue ephemeral scoped proxy access token."""
     for header, value in get_container_security_headers().items():
         response.headers[header] = value
 
+    if current_user.role != UserRole.ADMIN and payload.guardian_id != current_user.id:
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guardian caller mismatch")
+
     try:
         return guardian_delegation_service.generate_scoped_proxy_token(payload)
@@ -76,11 +84,18 @@ async def revoke_delegated_consent(
     artifact_id: str,
     payload: DelegatedConsentRevokeRequest,
     response: Response,
+    current_user: User = Depends(get_current_user),
 ) -> DelegatedConsentArtifactResponse:
     """Revoke delegated consent artifact."""
     for header, value in get_container_security_headers().items():
         response.headers[header] = value
 
+    if payload.artifact_id and payload.artifact_id != artifact_id:
+        raise HTTPException(
+            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
+            detail="Body artifact_id does not match URL path artifact_id",
+        )
+    payload.artifact_id = artifact_id
+
     try:
         return guardian_delegation_service.revoke_delegated_consent(payload)
```

### Patch 2: Restrict Platform-Wide Pending Consents & Audit Queries (`BE-GDEL-EP-F03`, `BE-GDEL-EP-F05`)
```diff
--- a/backend/app/api/v1/endpoints/guardian_delegation.py
+++ b/backend/app/api/v1/endpoints/guardian_delegation.py
@@ -115,6 +115,7 @@ async def list_delegated_consent_artifacts(
 async def list_pending_consent_requests(
     response: Response,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
 ) -> List[Dict[str, Any]]:
     """Retrieve pending consent requests."""
@@ -132,6 +133,7 @@ async def list_pending_consent_requests(
 async def get_consent_audit_trail(
     response: Response,
     artifact_id: Optional[str] = Query(None, description="Optional filter by artifact ID"),
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
 ) -> List[ConsentAuditTrailItem]:
```
