# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/administrative_hierarchy.py`
- **Subsystem**: Indian Local Government Directory (LGD) 6-Tier Administrative Hierarchy
- **Component**: Territorial Jurisdictions, ltree Sub-tree Navigation & Officer Appointments API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
           [Healthcare Administrator / Public Health Official / Attacker]
                                          │
    ┌─────────────────────────────────────┼─────────────────────────────────────┐
    ▼ (POST /hierarchy/units)             ▼ (POST /hierarchy/officers)          ▼ (GET /hierarchy/tree)
[create_administrative_unit]            [appoint_officer]                     [get_territorial_tree]
    │ (CRITICAL UNAUTH MUTATION)          │ (CRITICAL UNAUTH PRIVILEGE ESC.)    │
    ▼                                     ▼                                     ▼
[hierarchy_service.create_unit()]       [hierarchy_service.appoint_officer()] [hierarchy_service.build_tree()]
    │                                     │                                     │
    └─────────────────────────────────────┼─────────────────────────────────────┘
                                          ▼
                         [PostgreSQL ltree Hierarchy Store]
```

### Imports & Exports
- **Imports**: `List`, `Optional`, `fastapi` (`APIRouter`, `HTTPException`, `Query`, `status`), schemas from `app.schemas.administrative_hierarchy`, `hierarchy_service` from `app.services.administrative_hierarchy_service`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/admin` with tags `["Indian LGD Administrative Governance & Hierarchy"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/administrative_hierarchy.py` implements the governance API for India's 6-tier administrative hierarchy (Country, State, Division, District, Sub-District, Facility):
1. Metrics & Navigation:
   - `GET /hierarchy/metrics`: Returns counts of states, divisions, districts, and ltree query telemetry.
   - `GET /hierarchy/units`: Lists administrative units with level and parent filters.
   - `GET /hierarchy/units/search`: Fast search across unit names, LGD codes, and path tokens.
   - `GET /hierarchy/units/{unit_id}`, `/hierarchy/by-path`, `/hierarchy/by-lgd/{lgd_code}`: Look up specific territorial units.
   - `GET /hierarchy/descendants` & `/hierarchy/ancestors`: Executes PostgreSQL `ltree` sub-tree queries (`<@` and `@>`).
   - `GET /hierarchy/tree`: Generates nested JSON hierarchy trees.
2. Administrative Mutators:
   - `POST /hierarchy/units`: Registers new sovereign administrative units.
   - `PATCH /hierarchy/units/{unit_id}`: Modifies metadata and active status.
   - `POST /hierarchy/officers`: Appoints administrative healthcare officers (e.g. CMO) and assigns jurisdictional ltree scopes.
   - `GET /hierarchy/officers`: Lists appointed officers.
   - `POST /hierarchy/verify-jurisdiction`: Verifies whether an officer's assigned path covers a target facility.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Sovereign Unit Creation & Mutation (`create_administrative_unit`)**:
   Lines 179-188 declare `create_administrative_unit`, and lines 196-207 declare `update_administrative_unit`. The docstring describes this as a "SuperAdmin endpoint to register a new sovereign territorial administrative unit." However, there is NO authentication dependency (`Depends(get_current_user)`)! Any anonymous caller can provision arbitrary administrative units or alter active statuses and pincode mappings across the national directory.
2. **Unauthenticated Administrative Officer Appointment (Critical Privilege Escalation)**:
   Lines 216-225 define `appoint_officer`. It takes `AdministrativeOfficerCreate` without authentication or superadmin verification. Any attacker can appoint themselves or arbitrary user IDs as Chief Medical Officers (CMO), District Magistrates, or State Health Secretaries, binding them to official jurisdiction paths (e.g. `india.27.492`).
3. **Hardcoded Verification Timestamp**:
   Line 265 in `verify_jurisdiction`:
   `"checked_at": "2026-11-01T00:00:00Z"`
   Returns a static hardcoded timestamp rather than dynamic UTC execution time.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-ADM-HIER-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/administrative_hierarchy.py:179,196` | `create_administrative_unit` and `update_administrative_unit` are unauthenticated, allowing anonymous callers to mutate sovereign territorial units. |
| `BE-ADM-HIER-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/administrative_hierarchy.py:216` | `appoint_officer` is completely unauthenticated, enabling arbitrary remote callers to appoint healthcare officers and grant administrative scopes (Privilege Escalation). |
| `BE-ADM-HIER-F03` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/administrative_hierarchy.py:265` | `verify_jurisdiction` returns a static hardcoded timestamp `"2026-11-01T00:00:00Z"`. |
| `BE-ADM-HIER-F04` | **S3** | `[PERF]` | `backend/app/api/v1/endpoints/administrative_hierarchy.py:158` | Hierarchy tree building lacks depth bounding guards against large tree queries. |
| `BE-ADM-HIER-F05` | **S4** | `[DOC]` | `backend/app/api/v1/endpoints/administrative_hierarchy.py:1` | Missing official LGD web portal specification reference documentation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-ADM-HIER-P01`: Restrict Administrative Provisioning to SuperAdmins

```diff
--- a/backend/app/api/v1/endpoints/administrative_hierarchy.py
+++ b/backend/app/api/v1/endpoints/administrative_hierarchy.py
@@ -3,4 +3,6 @@
 from typing import List, Optional
-from fastapi import APIRouter, HTTPException, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.schemas.administrative_hierarchy import (
@@ -179,3 +181,6 @@ async def get_territorial_tree(
-async def create_administrative_unit(payload: AdministrativeUnitCreate) -> AdministrativeUnitResponse:
+async def create_administrative_unit(
+    payload: AdministrativeUnitCreate,
+    current_user: User = Depends(get_current_user),
+) -> AdministrativeUnitResponse:
     """Create a new administrative unit."""
+    if not getattr(current_user, "is_superuser", False) and getattr(current_user, "role", "") != "ADMIN":
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SuperAdmin authorization required")
@@ -216,3 +221,6 @@ async def update_administrative_unit(
-async def appoint_officer(payload: AdministrativeOfficerCreate) -> AdministrativeOfficerResponse:
+async def appoint_officer(
+    payload: AdministrativeOfficerCreate,
+    current_user: User = Depends(get_current_user),
+) -> AdministrativeOfficerResponse:
     """Appoint an administrative officer."""
+    if not getattr(current_user, "is_superuser", False) and getattr(current_user, "role", "") != "ADMIN":
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SuperAdmin authorization required")
```
