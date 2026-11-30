# Codebase Technical Audit Report: api/v1/endpoints/security_scan.py

**Target File**: `backend/app/api/v1/endpoints/security_scan.py`  
**Subsystem**: Backend API / AST SAST Security Scanner & Dependency Auditor  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/security_scan.py` provides on-demand endpoints for running an internal Python AST Static Application Security Testing (SAST) scanner (`POST /scan/sast`), auditing installed or uploaded dependency lists against CVEs (`POST /scan/dependencies`), and inspecting SQLAlchemy PostgreSQL connection pool metrics (`GET /pool/status`). Critically, **none of these 3 endpoints enforce authentication or administrator privileges**. Worse, `run_sast_scan` accepts an arbitrary filesystem `target_path` directly into `os.path.isfile` and `os.path.isdir` without path canonicalization or workspace sandboxing, allowing unauthenticated external attackers to enumerate filesystem paths, scan arbitrary Python files on the host (Path Traversal), leak sensitive server source findings, or trigger recursive root directory scans (`/`) causing CPU/disk DoS, while `run_dependency_scan` reveals exact server package versions and CVE exposure.

### Architectural Topology & Flow
```
                        [CI Security Runner / Remote Attacker]
                                          │
                                          ▼
              FastAPI Router (`security_scan.py`, ZERO AUTHENTICATION)
                                          │
         ┌────────────────────────────────┼────────────────────────────────┐
         ▼                                ▼                                ▼
[`POST /scan/sast`]              [`POST /scan/dependencies`]        [`GET /pool/status`]
 - Arbitrary `target_path`        - Audits installed server libs     - SQLAlchemy Pool Counts
 - No Root Jail / Path Traversal  - Leaks Active Server CVEs           (Active, Idle, Overflow)
 - Unbounded Directory Traversal
         │                                │                                │
         └────────────────────────────────┼────────────────────────────────┘
                                          ▼
         `security_scanner_service`, `dependency_scanner_service`, `get_pool_metrics`
                                          │
                       Host Filesystem / Python Environment / DB Engine
```

### Imports and Exports
- **External Imports**: `os`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query` (unused), `fastapi.status`.
- **Internal Imports**:
  - `app.db.session.get_pool_metrics`
  - `app.schemas.security_scanner.DatabasePoolMetrics`, `DependencyScanRequest`, `SASTScanRequest`, `SecurityScanReport`
  - `app.services.dependency_scanner.dependency_scanner_service`
  - `app.services.security_scanner.security_scanner_service`
- **Exposed Routes**:
  - `POST /scan/sast` -> `run_sast_scan`
  - `POST /scan/dependencies` -> `run_dependency_scan`
  - `GET /pool/status` -> `get_database_pool_status`

---

## Layer B: Plain-Language Developer Walkthrough

1. **On-Demand AST SAST Scan (`run_sast_scan`, lines 21–57)**:
   - Synchronous `def` route. If `request.code_snippet` is present, scans the submitted Python snippet directly.
   - Otherwise, takes `request.target_path` verbatim (falling back to the backend app directory computed via nested `os.path.dirname` calls).
   - Passes any existing file or directory path directly into `security_scanner_service.scan_file` or `scan_directory` without resolving symlinks or checking workspace boundaries, returning `SecurityScanReport` findings or 404.

2. **Dependency CVE Scan (`run_dependency_scan`, lines 59–75)**:
   - Synchronous `def` route. Scans uploaded `requirements_text` or enumerates installed runtime packages (`scan_installed=request.installed_only`) against the CVE scanner without caller authentication.

3. **Database Connection Pool Telemetry (`get_database_pool_status`, lines 77–85)**:
   - Calls `get_pool_metrics()` and returns active, idle, overflow, and capacity connection pool statistics publicly.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Filesystem Sandboxing & Administrative Gating on Security Scanners
- **Requirement**: SAST and dependency introspection endpoints reveal source-level weaknesses and installed package versions and interact directly with server filesystems; they must require `UserRole.ADMIN` authentication, be disabled in production APIs, and strictly canonicalize `target_path` against a fixed project root allowlist (`Path.resolve().is_relative_to(...)`).
- **Implementation State**: Lines 21–75 contain zero authentication. `target_path` (lines 36–51) undergoes no path traversal or allowlist validation, allowing unauthenticated attackers to pass `/` or system directories for recursive AST parsing DoS, or probe arbitrary `.py` file existence and code snippets on the server.

### 2. Invariant: Infrastructure Pool Telemetry Privacy
- **Requirement**: Real-time SQLAlchemy pool saturation metrics help attackers calibrate connection-exhaustion timing attacks and must be gated behind admin authorization.
- **Implementation State**: `get_database_pool_status` (lines 77–85) is completely public.

### 3. Invariant: Async Execution & Import Hygiene
- **Requirement**: Heavy CPU/disk AST scanning should not run unauthenticated on server API threads, and unused imports must be pruned.
- **Implementation State**: `Query` (line 6) is unused, and all 3 handlers use synchronous `def` execution.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-SSCN-EP-F01` | **S1** | `[SEC]` | `security_scan.py:21-57` | `run_sast_scan` is completely unauthenticated and passes arbitrary client `target_path` directly into `os.path.isfile`/`os.path.isdir` without root confinement, allowing path traversal, filesystem probing, source leakage, and recursive AST DoS. |
| `BE-SSCN-EP-F02` | **S1** | `[SEC]` | `security_scan.py:59-75` | `run_dependency_scan` lacks authentication, enabling external attackers to enumerate installed runtime Python packages and live CVE exposures on the server. |
| `BE-SSCN-EP-F03` | **S2** | `[SEC]` | `security_scan.py:77-85` | `get_database_pool_status` exposes PostgreSQL active/overflow connection pool saturation telemetry publicly without authentication. |
| `BE-SSCN-EP-F04` | **S3** | `[PERF]` | `security_scan.py:6,27,65,83` | Retains unused `fastapi.Query` import and executes blocking filesystem I/O and AST traversal inside synchronous `def` handlers. |
| `BE-SSCN-EP-F05` | **S4** | `[DOC]` | `security_scan.py:1-3` | Missing operational boundary docstring warning against exposing SAST and package vulnerability scanners in internet-facing production deployments. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Administrator Authentication, Non-Prod Guard & Root Path Confinement (`BE-SSCN-EP-F01`, `BE-SSCN-EP-F02`, `BE-SSCN-EP-F03`, `BE-SSCN-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/security_scan.py
+++ b/backend/app/api/v1/endpoints/security_scan.py
@@ -3,9 +3,13 @@ automated dependency vulnerability auditing, and database connection pool teleme
 """
 
 import os
-from fastapi import APIRouter, HTTPException, Query, status
+from pathlib import Path
+from fastapi import APIRouter, Depends, HTTPException, status
 
+from app.core.dependencies import require_roles
+from app.models.enums import UserRole
 from app.db.session import get_pool_metrics
 from app.schemas.security_scanner import (
     DatabasePoolMetrics,
@@ -16,7 +20,10 @@ from app.schemas.security_scanner import (
 from app.services.dependency_scanner import dependency_scanner_service
 from app.services.security_scanner import security_scanner_service
 
-router = APIRouter()
+APP_ROOT = Path(__file__).resolve().parents[3]
+router = APIRouter(
+    dependencies=[Depends(require_roles([UserRole.ADMIN]))],
+)
 
 
 @router.post(
@@ -35,11 +42,15 @@ def run_sast_scan(request: SASTScanRequest) -> SecurityScanReport:
 
     target_path = request.target_path
     if not target_path:
-        # Default to backend app directory relative to project root
-        candidate = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
-        target_path = candidate if os.path.exists(candidate) else "."
+        resolved_target = APP_ROOT
+    else:
+        resolved_target = (APP_ROOT / target_path).resolve()
+        if not resolved_target.is_relative_to(APP_ROOT):
+            raise HTTPException(
+                status_code=status.HTTP_403_FORBIDDEN,
+                detail="Target path escapes authorized application root directory.",
+            )
+    target_path = str(resolved_target)
```
