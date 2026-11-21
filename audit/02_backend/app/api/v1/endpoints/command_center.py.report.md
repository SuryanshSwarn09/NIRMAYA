# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/command_center.py`
- **Subsystem**: District & State Public Health Command Center and Disease Surveillance
- **Component**: Outbreak Surveillance, ICU Bed Census & Public Health Directives API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Public Health Official / Epidemiologist / TRBAC Gateway]
                              │
    ┌─────────────────────────┼─────────────────────────┐
    ▼ (GET /overview)         ▼ (GET /outbreaks/{id})   ▼ (POST /directives)
[get_command_center_...]    [get_outbreak_by_id]      [issue_health_directive]
    │ (require_territory)     │ (MISSING TRBAC CHECK!)  │ (require_territory)
    ▼                         ▼                         ▼
[command_center_service.    [command_center_service.  [command_center_service.
 get_overview_metrics()]     get_outbreak_by_id()]     issue_health_directive()]
```

### Imports & Exports
- **Imports**: `List`, `Optional`, `fastapi` (`APIRouter`, `Depends`, `HTTPException`, `Query`, `status`), `require_territory` from `app.core.territorial_rbac`, schemas from `app.schemas.command_center`, `command_center_service` from `app.services.command_center_service`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/admin/command-center` with tags `["Public Health Command Center & Disease Surveillance"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/command_center.py` provides the operational console for district and state health surveillance:
1. `GET /overview`: Rolls up active cases, ICU capacity, available ventilators, and critical outbreak alerts.
2. `GET /outbreaks` & `/outbreaks/{cluster_id}`: Queries active disease clusters by pathogen category and severity.
3. `GET /icu-beds`: Evaluates facility-by-facility ICU/ventilator capacity and hospital admission diversion alerts.
4. `GET /workforce`: Healthcare workforce deployment rosters and intensivist ratios.
5. `POST /directives` & `GET /directives`: Issues and lists sovereign containment orders and public health directives.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **TRBAC Bypass on Single Outbreak Cluster Query (`get_outbreak_by_id`)**:
   Lines 62-70 define `get_outbreak_by_id(cluster_id: str)`. Unlike all other endpoints in this file, which enforce `_authorized_scope: str = Depends(require_territory("jurisdiction_path"))`, this route has NO territorial access control dependency and NO authentication! Any anonymous caller can query detailed epidemiological outbreak reports.
2. **Missing `jurisdiction_path` Parameter in `issue_health_directive`**:
   Lines 112-118 define `issue_health_directive(payload: PublicHealthDirectiveCreate, _authorized_scope: str = Depends(require_territory("jurisdiction_path")))`. The route function does not declare a `jurisdiction_path` query or path parameter! `require_territory` expects `jurisdiction_path` in request params. If the client does not send it as a query parameter alongside the JSON body, the authorization check fails or behaves inconsistently.
3. **Public Exposure of Critical Care Telemetry**:
   `get_icu_bed_census` exposes hospital diversion status and ventilator supplies.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-CMD-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/command_center.py:62` | `get_outbreak_by_id` omits territorial RBAC checks, allowing unauthenticated callers to inspect sensitive epidemiological clusters. |
| `BE-CMD-EP-F02` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/command_center.py:112-115` | `issue_health_directive` binds `require_territory("jurisdiction_path")` but lacks an explicit `jurisdiction_path` argument in the endpoint signature. |
| `BE-CMD-EP-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/command_center.py:79,97` | Critical hospital ICU census and physician workforce rosters exposed without fine-grained role checks. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-CMD-EP-P01`: Enforce TRBAC on Single Outbreak Query

```diff
--- a/backend/app/api/v1/endpoints/command_center.py
+++ b/backend/app/api/v1/endpoints/command_center.py
@@ -62,3 +62,6 @@ async def get_outbreak_clusters(
-async def get_outbreak_by_id(cluster_id: str) -> DiseaseClusterReport:
+async def get_outbreak_by_id(
+    cluster_id: str,
+    _authorized_scope: str = Depends(require_territory("jurisdiction_path")),
+) -> DiseaseClusterReport:
     """Fetch disease cluster by ID."""
```
