# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/audit.py`
- **Subsystem**: Pre-Release System Audit & License Compliance
- **Component**: SBOM Manifest, License Scorecard & System Integrity Checks API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Security Auditor / Remote Client / Reconnaissance Scanner]
                               │
  ┌────────────────────────────┼────────────────────────────┐
  ▼ (GET /sbom/cyclonedx)      ▼ (GET /system-integrity)    ▼ (GET /report)
[get_cyclonedx_sbom]         [get_system_integrity_...]   [get_pre_release_report]
  │ (NO AUTH SBOM DUMP)        │ (NO AUTH SCORECARD)        │ (NO AUTH QUALITY GATE)
  └────────────────────────────┼────────────────────────────┘
                               ▼
               [license_audit_service Service]
                               │
         [16-Point Invariants, CycloneDX 1.5 Manifest]
```

### Imports & Exports
- **Imports**: `typing`, `fastapi` (`APIRouter`, `Query`, `Response`, `status`), `get_container_security_headers` from `app.core.container_security`, schemas from `app.schemas.license_audit`, `license_audit_service` from `app.services.license_audit_service`.
- **Exports**: `router: APIRouter(prefix="/audit")`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at root with tags `["Pre-Release System Audit & License Compliance"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/audit.py` provides endpoints for pre-release software verification:
1. `GET /audit/licenses/summary`: Returns the distribution of open-source licenses and commercial permissiveness scores.
2. `GET /audit/licenses/dependencies`: Lists third-party dependencies filtered by ecosystem (PyPI or npm) and license type.
3. `GET /audit/sbom/cyclonedx`: Emits a machine-readable Software Bill of Materials (SBOM) conforming to CycloneDX 1.5 JSON.
4. `GET /audit/system-integrity`: Returns an evaluation of 16 core architectural invariants, SLAs, and security controls.
5. `GET /audit/report`: Compiles a consolidated pre-release audit scorecard.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated System Reconnaissance & SBOM Disclosure**:
   Lines 50-86 expose full CycloneDX 1.5 SBOM manifests, dependency listings, and 16-point architectural evaluations without any authentication (`Depends(get_current_user)`). Threat actors can query these endpoints to enumerate every installed library version and inspect internal system integrity states.
2. **Redundant Security Header Mutation Loop**:
   Across every route function (lines 27-28, 44-45, 57-58, 71-72, 84-85), the code imperatively loops through `get_container_security_headers().items()` to mutate `response.headers`. This pattern is error-prone and should be handled globally via FastAPI response middleware.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-AUD-LIC-F01` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/audit.py:50,64,77` | SBOM export, system integrity checks, and pre-release audit reports are unauthenticated, enabling threat reconnaissance. |
| `BE-AUD-LIC-F02` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/audit.py:27` | Redundant manual loop injecting container security headers on every route instead of using middleware. |
| `BE-AUD-LIC-F03` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/audit.py:38` | `list_dependencies` lacks pagination parameters (`limit`, `offset`), returning entire inventory in a single response. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-AUD-LIC-P01`: Restrict SBOM and Integrity Audits to Authenticated Users

```diff
--- a/backend/app/api/v1/endpoints/audit.py
+++ b/backend/app/api/v1/endpoints/audit.py
@@ -1,4 +1,6 @@
 from typing import Any, Dict, List, Optional
-from fastapi import APIRouter, Query, Response, status
+from fastapi import APIRouter, Depends, Query, Response, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.core.container_security import get_container_security_headers
@@ -54,3 +56,6 @@ async def list_dependencies(
-async def get_cyclonedx_sbom(response: Response) -> CycloneDXManifest:
+async def get_cyclonedx_sbom(
+    response: Response,
+    current_user: User = Depends(get_current_user),
+) -> CycloneDXManifest:
     """Export standard CycloneDX 1.5 JSON SBOM manifest."""
```
