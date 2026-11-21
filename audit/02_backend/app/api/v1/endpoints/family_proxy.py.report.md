# Codebase Technical Audit Report: api/v1/endpoints/family_proxy.py

**Target File**: `backend/app/api/v1/endpoints/family_proxy.py`  
**Subsystem**: Backend API / Dependent & Family Health Proxy (DPDP Act Sec 9)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/family_proxy.py` provides RESTful endpoints managing familial health proxy relationships, minor child and senior citizen dependent delegations, action authorization guards, and tamper-evident forensic audit trails in compliance with Section 9 of the Digital Personal Data Protection (DPDP) Act 2023. However, **the entire router lacks user authentication and session binding**. Unauthenticated callers can bind proxy relationships over arbitrary patients (`establish_relationship`), dump the platform's complete proxy linkage database (`list_relationships`), revoke legitimate parental and guardian proxy links (`revoke_relationship`), and inspect forensic proxy audit trails. Furthermore, hardcoded mock patient identifiers (`"pat-priya-sharma-01"`) are embedded as default values in public request parameters and schemas.

### Architectural Topology & Flow
```
                           [Guardian / Dependent / Attacker]
                                           │
                                           ▼
             FastAPI Router (`/patients/proxy`, tags=["Family Health Proxy"])
                        (CRITICAL: ZERO AUTHENTICATION ON ALL ROUTES)
                                           │
         ┌─────────────────────────────────┼─────────────────────────────────┐
         ▼                                 ▼                                 ▼
[`/relationships`]                   [`/relationships/{id}/revoke`]    [`/authorize-action`]
  - Unauthenticated Establishment      - Unauthenticated Revocation      - Action Permission Guard
  - Complete Registry Dump             - Audited Revocation Log          - Evaluates Action Access
         │                                 │                                 │
         └─────────────────────────────────┼─────────────────────────────────┘
                                           ▼ (Per-handler security header loop)
                              `family_proxy_service`
                                           │
                               In-Memory Proxy Store
```

### Imports and Exports
- **External Imports**: `datetime.datetime`, `datetime.timezone`, `typing.Any`, `typing.Dict`, `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.Response`, `fastapi.status`, `pydantic.BaseModel`, `pydantic.Field`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.family_proxy.FamilyProxyCreateRequest`, `FamilyProxyResponse`, `ProxyAuditLogItem`
  - `app.services.family_proxy_service.family_proxy_service`
- **Exposed Routes**:
  - `GET /patients/proxy/relationships` -> `list_relationships`
  - `GET /patients/proxy/dependents` -> `list_dependents`
  - `POST /patients/proxy/relationships` -> `establish_relationship`
  - `GET /patients/proxy/relationships/{relationship_id}` -> `get_relationship`
  - `POST /patients/proxy/relationships/{relationship_id}/revoke` -> `revoke_relationship`
  - `GET /patients/proxy/relationships/{relationship_id}/audit` -> `get_proxy_audit_trail`
  - `POST /patients/proxy/authorize-action` -> `check_proxy_authorization`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Local Model Declarations**:
   - Declares `ProxyAuthorizationCheckRequest`, `ProxyAuthorizationCheckResponse`, and `ProxyRevokeRequest` within the router module.
   - `ProxyRevokeRequest` embeds a hardcoded default `actor_id = "pat-priya-sharma-01"`.

2. **Listing Relationships & Dependents (`list_relationships`, `list_dependents`)**:
   - `list_relationships`: If `guardian_id` query param is present, filters dependents. If omitted, dumps the values of the internal dictionary `family_proxy_service._relationships.values()`, exposing all platform relationships to anonymous callers!
   - `list_dependents`: Defaults `guardian_id` to `"pat-priya-sharma-01"`. Returns linked dependents.

3. **Establishing and Revoking Proxy Relationships (`establish_relationship`, `revoke_relationship`)**:
   - `establish_relationship`: Accepts `FamilyProxyCreateRequest` and invokes `family_proxy_service.establish_proxy_relationship`. Unauthenticated callers can establish proxy rights over any citizen.
   - `revoke_relationship`: Accepts `relationship_id` and `ProxyRevokeRequest`. Revokes privileges without verifying caller identity.

4. **Audit and Authorization Verification (`get_proxy_audit_trail`, `check_proxy_authorization`)**:
   - `get_proxy_audit_trail`: Fetches forensic audit log items for a relationship without access controls.
   - `check_proxy_authorization`: Evaluates whether a guardian is permitted to perform a requested action (`VIEW_RECORDS`, `SCHEDULE_APPOINTMENT`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: DPDP Act Section 9 Parental & Guardian Consent Verification
- **Requirement**: Establishing a proxy relationship granting access to a minor child's or dependent's health data requires legal guardian verification and an authenticated guardian session.
- **Implementation State**: `establish_relationship` (lines 74–93) contains zero authentication. Any malicious client can link themselves as a guardian over any patient and gain legal proxy access to their clinical records.

### 2. Invariant: Proxy Registry Privacy & Multi-Tenant Separation
- **Requirement**: Users should only ever query proxy relationships for which they are the verified guardian or dependent.
- **Implementation State**: `list_relationships` (lines 39–57) executes `list(family_proxy_service._relationships.values())` when `guardian_id` is omitted, disclosing all registered guardians, dependents, relationship tiers, and verification documents to public callers.

### 3. Invariant: Parameter Hygiene & Hardcoded Personas
- **Requirement**: Production endpoints and schema models must not contain hardcoded test identities in default fields.
- **Implementation State**: Hardcoded `"pat-priya-sharma-01"` appears as the default query in `list_dependents` (line 66) and in `ProxyRevokeRequest.actor_id` (line 35).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-PRX-EP-F01` | **S1** | `[SEC]` | `family_proxy.py:74-93` | `establish_relationship` is unauthenticated, allowing anonymous callers to bind unauthorized parental and guardian proxy linkages over arbitrary patients (DPDP Act Sec 9 violation). |
| `BE-PRX-EP-F02` | **S1** | `[SEC]` | `family_proxy.py:39-57` | `list_relationships` with omitted `guardian_id` dumps the platform's entire in-memory proxy relationship registry to unauthenticated callers. |
| `BE-PRX-EP-F03` | **S1** | `[SEC]` | `family_proxy.py:118-144` | `revoke_relationship` is unauthenticated, allowing arbitrary external callers to revoke active family and guardian relationships. |
| `BE-PRX-EP-F04` | **S2** | `[SEC]` | `family_proxy.py:35,66` | Hardcoded mock patient ID `"pat-priya-sharma-01"` in default query and body schemas leaked in OpenAPI specs. |
| `BE-PRX-EP-F05` | **S3** | `[QUAL]` | `family_proxy.py:50,69,86,106,130,157,174` | Repetitive boilerplate container security header loop duplicated across all 7 endpoints. |
| `BE-PRX-EP-F06` | **S4** | `[DOC]` | `family_proxy.py:14` | Missing documentation on automated proxy revocation when minor dependents reach the age of majority (18 years). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce User Authentication & Ownership on Proxy Relationships (`BE-PRX-EP-F01`, `BE-PRX-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/family_proxy.py
+++ b/backend/app/api/v1/endpoints/family_proxy.py
@@ -2,7 +2,10 @@ from datetime import datetime, timezone
 from typing import Any, Dict, List, Optional
-from fastapi import APIRouter, HTTPException, Query, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
 from pydantic import BaseModel, Field
 
+from app.core.dependencies import get_current_user
+from app.core.exceptions import PermissionDeniedException
+from app.models.user import User
 from app.core.container_security import get_container_security_headers
 from app.schemas.family_proxy import (
     FamilyProxyCreateRequest,
@@ -46,7 +49,14 @@ async def list_relationships(
     response: Response,
     guardian_id: Optional[str] = Query(None, description="Optional filter by guardian patient ID"),
+    current_user: User = Depends(get_current_user),
 ) -> List[FamilyProxyResponse]:
     """Retrieve all proxy relationships or those matching the guardian."""
     for header, value in get_container_security_headers().items():
         response.headers[header] = value
 
+    if not guardian_id:
+        raise HTTPException(
+            status_code=status.HTTP_400_BAD_REQUEST,
+            detail="guardian_id parameter is required",
+        )
     if guardian_id:
```
