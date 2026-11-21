# Codebase Technical Audit Report: api/v1/endpoints/delegation.py

**Target File**: `backend/app/api/v1/endpoints/delegation.py`  
**Subsystem**: Backend API / Administrative Chain-of-Command Provisioning & Scoped TRBAC  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/delegation.py` provides the REST API surface for the sovereign administrative chain of command, officer credentialing, Aadhaar OTP-verified authority delegation down the 5-tier government ladder (National Director -> State Secretary -> Divisional Commissioner -> Chief Medical Officer -> Block Medical Officer), and sub-2ms Scoped Territorial Role-Based Access Control (TRBAC) validation. Despite managing critical sovereign authority delegation, **the entire router lacks user authentication and session binding**. Completely unauthenticated callers can provision new administrative delegations, revoke active government delegations, inspect the cryptographic SHA-256 audit ledger, and query government officer contact details and territorial assignments.

### Architectural Topology & Flow
```
                     [Anonymous / Officer / Attacker]
                                   │
                                   ▼
          FastAPI Router (`/api/v1/delegations`, `/delegations/...`)
               (CRITICAL: ZERO AUTHENTICATION ON ALL ROUTES)
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         ▼                         ▼                         ▼
[Provision / Revoke]      [Audit & Ladder]          [Scoped TRBAC Engine]
 - `create_delegation`     - `get_hierarchy_ladder`   - `validate_scope`
 - `revoke_delegation`     - `get_audit_ledger`       - `verify_gov_email`
 - `list_delegations`        (SHA-256 Ledger Leak)      (Sub-2ms Evaluation)
         │                         │                         │
         └─────────────────────────┼─────────────────────────┘
                                   ▼
                      `delegation_service`
                                   │
                     In-Memory / Database State
```

### Imports and Exports
- **External Imports**: `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.status`.
- **Internal Imports**:
  - `app.schemas.administrative_hierarchy.GovtDesignationEnum`
  - `app.schemas.delegation.AdministrativeDelegationCreate`, `AdministrativeDelegationResponse`, `DelegationRevokeRequest`, `TerritorialScopeValidationRequest`, `TerritorialScopeValidationResponse`, `GovEmailValidationResult`, `DelegationAuditRecord`
  - `app.services.delegation_service.delegation_service`
- **Exposed Routes**:
  - `POST /delegations` & `POST /delegations/provision` -> `create_delegation`
  - `GET /delegations/hierarchy-ladder` -> `get_hierarchy_ladder`
  - `GET /delegations/active` -> `list_active_delegations`
  - `GET /delegations` -> `list_delegations`
  - `GET /delegations/audit-chain` & `GET /delegations/audit-ledger` -> `get_delegation_audit_ledger`
  - `GET /delegations/verify-email` -> `verify_gov_email`
  - `GET /delegations/{delegation_id}` -> `get_delegation_by_id`
  - `POST /delegations/{delegation_id}/revoke` -> `revoke_delegation`
  - `POST /delegations/validate-scope` & `POST /delegations/trbac/simulate` -> `validate_scope`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Delegation Provisioning (`create_delegation`)**:
   - Accepts an `AdministrativeDelegationCreate` payload containing delegator and delegatee identifiers, designation, jurisdiction path, and Aadhaar OTP verification proof.
   - Forwards directly to `delegation_service.create_delegation(payload)`. Returns the created delegation with cryptographic signature and audit entry.
   - Any client can invoke this endpoint anonymously without presenting an administrative session.

2. **Hierarchy Inspection & Verification (`get_hierarchy_ladder`, `verify_gov_email`)**:
   - `get_hierarchy_ladder`: Returns a static descending list of the 5 sovereign tiers (Rank 5 National Director down to Rank 1 Block Medical Officer).
   - `verify_gov_email`: Takes an `email` query parameter and invokes `delegation_service.validate_gov_email(email)` to verify whether it ends with `.gov.in` or `.nic.in`.

3. **Querying Delegations & Audit Ledger (`list_delegations`, `get_delegation_audit_ledger`, `get_delegation_by_id`)**:
   - `list_delegations`: Filters recorded delegations by `administrative_unit_id`, `jurisdiction_path`, or `is_active`, returning a list of `AdministrativeDelegationResponse`.
   - `get_delegation_audit_ledger`: Returns chronological records of the SHA-256 hash-chained delegation ledger up to the specified `limit`.
   - `get_delegation_by_id`: Fetches a single delegation by its UUID, raising 404 if not found.

4. **Delegation Revocation (`revoke_delegation`)**:
   - Accepts a `delegation_id` in the URL path and a `DelegationRevokeRequest` body.
   - Overwrites `payload.delegation_id` with the URL parameter and invokes `delegation_service.revoke_delegation(payload)`.
   - Transitions the delegation to inactive and appends a revocation block to the ledger. Completely unauthenticated.

5. **Scoped TRBAC Authority Validation (`validate_scope`)**:
   - Receives `TerritorialScopeValidationRequest` containing the officer's assigned jurisdiction path and the requested target facility path.
   - Forwards to `delegation_service.validate_territorial_scope(payload)` for hierarchical prefix matching.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Sovereign Chain-of-Command Authentication & Rank Authorization
- **Requirement**: Only a legally recognized, authenticated government officer of equal or higher rank (e.g., National Director or State Secretary) should be capable of issuing or revoking an administrative delegation down the chain of command.
- **Implementation State**: `create_delegation` (lines 34–43) and `revoke_delegation` (lines 149–163) lack any authentication dependency (`Depends(get_current_user)`). Any unauthenticated attacker can create illegitimate delegations or revoke legitimate executive powers.

### 2. Invariant: Cryptographic Audit Ledger Privacy
- **Requirement**: While the audit ledger is cryptographically tamper-evident, it contains sensitive internal records of government personnel, officer names, roles, and administrative jurisdictions. Access must be restricted to authorized auditors and senior executive officers.
- **Implementation State**: `get_delegation_audit_ledger` (lines 106–111) is publicly accessible without authentication.

### 3. Invariant: Path Identifier Symmetry
- **Requirement**: In RESTful APIs, the entity ID in the URL path must match the entity ID in the request body to avoid parameter mismatch bugs or confused deputy vulnerabilities.
- **Implementation State**: In `revoke_delegation` (line 155), the code explicitly forces `payload.delegation_id = delegation_id`. While this overrides any body mismatch, it silently accepts conflicting payloads instead of validating consistency.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-DLG-EP-F01` | **S1** | `[SEC]` | `delegation.py:34-43` | `create_delegation` lacks authentication, allowing arbitrary unauthenticated callers to provision administrative authority and territorial jurisdictions. |
| `BE-DLG-EP-F02` | **S1** | `[SEC]` | `delegation.py:149-163` | `revoke_delegation` lacks authentication, allowing arbitrary external callers to revoke active sovereign administrative delegations. |
| `BE-DLG-EP-F03` | **S2** | `[SEC]` | `delegation.py:96-111` | `get_delegation_audit_ledger` exposes the complete immutable SHA-256 audit ledger of government delegations to unauthenticated public callers. |
| `BE-DLG-EP-F04` | **S2** | `[SEC]` | `delegation.py:78-93,132-141` | Unauthenticated endpoints expose government officer contact details, official designations, and territorial units. |
| `BE-DLG-EP-F05` | **S3** | `[QUAL]` | `delegation.py:155` | Silent mutation of `payload.delegation_id` from URL path parameter instead of raising 422 Unprocessable Entity when mismatch occurs. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Administrator / Officer Authentication on Provisioning & Revocation (`BE-DLG-EP-F01`, `BE-DLG-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/delegation.py
+++ b/backend/app/api/v1/endpoints/delegation.py
@@ -3,7 +3,10 @@
 from typing import List, Optional
-from fastapi import APIRouter, HTTPException, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
 
+from app.core.dependencies import get_current_user, require_roles
+from app.models.enums import UserRole
+from app.models.user import User
 from app.schemas.administrative_hierarchy import GovtDesignationEnum
 from app.schemas.delegation import (
     AdministrativeDelegationCreate,
@@ -33,7 +36,10 @@ router = APIRouter()
     include_in_schema=False,
 )
-async def create_delegation(payload: AdministrativeDelegationCreate) -> AdministrativeDelegationResponse:
+async def create_delegation(
+    payload: AdministrativeDelegationCreate,
+    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.GOVERNMENT_OFFICIAL])),
+) -> AdministrativeDelegationResponse:
     """Create a new administrative chain-of-command delegation."""
     try:
         return delegation_service.create_delegation(payload)
@@ -150,6 +156,7 @@ async def revoke_delegation(
     delegation_id: str,
     payload: DelegationRevokeRequest,
+    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.GOVERNMENT_OFFICIAL])),
 ) -> AdministrativeDelegationResponse:
     """Revoke an active delegation."""
     # Ensure payload ID matches URL param
```

### Patch 2: Restrict Audit Ledger and Delegation Querying (`BE-DLG-EP-F03`, `BE-DLG-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/delegation.py
+++ b/backend/app/api/v1/endpoints/delegation.py
@@ -83,6 +83,7 @@ async def list_delegations(
     limit: int = Query(50, ge=1, le=200, description="Page limit"),
     offset: int = Query(0, ge=0, description="Offset for pagination"),
+    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.GOVERNMENT_OFFICIAL])),
 ) -> List[AdministrativeDelegationResponse]:
     """List recorded delegations matching query filters."""
     return delegation_service.list_delegations(
@@ -107,6 +108,7 @@ async def get_delegation_audit_ledger(
     limit: int = Query(50, ge=1, le=200, description="Number of recent ledger records to fetch"),
+    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.GOVERNMENT_OFFICIAL])),
 ) -> List[DelegationAuditRecord]:
     """Retrieve chronological audit hash-chain entries."""
     return delegation_service.get_audit_ledger(limit=limit)
```
