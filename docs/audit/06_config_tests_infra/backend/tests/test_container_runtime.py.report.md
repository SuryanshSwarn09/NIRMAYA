# Codebase Technical Audit Report: backend/tests/test_container_runtime.py

**Target File**: `backend/tests/test_container_runtime.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Dockerfile & Container Runtime Telemetry Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_container_runtime.py` (258 LOC, `14` test functions; **runtime `pytest` from `backend/` recorded `12 passed, 2 FAILED`**) inspects Dockerfile multi-stage structure, `.dockerignore`, `docker-entrypoint.sh`, container UID/cgroup telemetry, environment conformance, and `/api/v1/admin/container/*` endpoints. Inspection identified **one S1 suite-breakage defect (`L73-92`)** where hardcoded CWD-relative paths (`Path("backend/.dockerignore")` and `Path("backend/docker-entrypoint.sh")`) cause `test_dockerignore_configuration` (`L77`) and `test_docker_entrypoint_script_structure` (`L86`) to **FAIL** when `pytest` runs from the configured `backend/` rootdir (`backend/pytest.ini`), alongside **one S2 defect (`L111, L181, L211-258`)** for unclosed `TestClient(app)` teardown and unauthenticated `/api/v1/admin/container/*` assertions.

### Architectural Topology & Flow
```text
  pytest rootdir=e:\nirmaya-side\backend
   ├── FAIL: test_dockerignore_configuration (L73-80) -> Path("backend/.dockerignore").exists() == False
   ├── FAIL: test_docker_entrypoint_script_structure (L83-92) -> Path("backend/docker-entrypoint.sh").exists() == False
   ├── PASS (12/12): Dockerfile (fallback L40-42), container_service UID/cgroup/env checks, unauth REST routes
```

### Imports and Exports
- **Imports**: `os` *(unused `L13`)*, `Path`, `pytest`, `TestClient`, `settings` *(unused `L18`)*, `OFFICIAL_NON_ROOT_UID`, `enforce_container_security_guard`, `get_container_process_identity` *(unused `L19`)*, `get_container_security_headers`, `is_running_as_root` *(unused `L19`)*, `app`, `ContainerExecutionMode`, `SecurityComplianceLevel`, `container_service` (`L13-31`).
- **Exports**: `client` (`L212`) and `14` tests (`2 failed, 12 passed`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Docker File Architecture Checks (`L38-92`)**:
   - Inspects multi-stage `python:3.12-alpine` Dockerfile layers, UID/GID `10001` non-root creation, `HEALTHCHECK`, `.dockerignore`, and `docker-entrypoint.sh`. While `test_dockerfile_multi_stage_syntax_and_layers` falls back to `Path("Dockerfile")` (`L41-42`), `.dockerignore` (`L75`) and `docker-entrypoint.sh` (`L85`) assume `os.getcwd()` is repository root and fail when run inside `backend/`.
2. **CIS Runtime Audit & REST Probes (`L99-258`)**:
   - Exercises `NIRMAYA_PROCESS_UID` monkeypatching (`10001` vs `0`), secret masking, hardcoded `"v0.4.0"` manifest assertions, and unauthenticated `GET`/`POST /api/v1/admin/container/*` (`L217-258`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CWD-Independent Path Anchoring & Fixture Lifecycle
- **Requirement**: Repository/infrastructure file assertions must anchor to `Path(__file__).resolve().parents[2]` (`REPO_ROOT`) so `pytest` produces identical results whether invoked from `e:\nirmaya-side` or `e:\nirmaya-side\backend`, `TestClient` must exit inside a context manager, and admin container telemetry tests must assert auth enforcement.
- **Implementation State**: Directly verified failing inside sandbox (`backend/.venv/Scripts/python.exe -m pytest`): `test_dockerignore_configuration` fails at `L77` and `test_docker_entrypoint_script_structure` fails at `L86`. In addition, `Path(".dockerignore")` at `L75` silently reads `backend/.dockerignore` instead of root `.dockerignore` when run from `backend/`, `client` (`L212`) returns an unclosed `TestClient(app)`, `L111` asserts tautological `uptime_seconds >= 0.0`, `L181` locks to stale `"v0.4.0"`, and `4` imports (`L13, L18, L19`) are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CONT-01` | **S1** | `[TST]` | `backend/tests/test_container_runtime.py:73-92` | `test_dockerignore_configuration` (`L77`) and `test_docker_entrypoint_script_structure` (`L86`) **FAIL** when run from `backend/` (`pytest.ini` rootdir) due to unanchored relative paths (`Path("backend/.dockerignore")`, `Path("backend/docker-entrypoint.sh")`). |
| `TST-CONT-02` | **S2** | `[TST]` | `backend/tests/test_container_runtime.py:111,181,211-258` | Unclosed `TestClient(app)` fixture (`L212-214`), unauthenticated `/api/v1/admin/container/*` endpoint assertions (`L219-257`), tautological `uptime_seconds >= 0.0` (`L111`), and hardcoded stale `"v0.4.0"` manifest tag (`L181`). |
| `TST-CONT-03` | **S3** | `[MAINT]` | `backend/tests/test_container_runtime.py:13,18,19` | 4 unused imports (`os`, `settings`, `get_container_process_identity`, `is_running_as_root`). |
| `TST-CONT-04` | **S4** | `[SEC]` | `backend/tests/test_container_runtime.py:38-70,126-205` | Clean validation of CIS Benchmark 4.1 non-root UID `10001` checks, UID `0` root warning detection, sensitive `SECRET_KEY` masking, and security response headers (`12/14` passing assertions). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Anchor Infra Paths to `REPO_ROOT`, Drop Unused Imports, & Context-Manage `TestClient` (`TST-CONT-01`, `TST-CONT-02`, `TST-CONT-03`)
```diff
--- a/backend/tests/test_container_runtime.py
+++ b/backend/tests/test_container_runtime.py
@@ -10,19 +10,16 @@
 - FastAPI REST endpoints under /api/v1/admin/container/* with container security headers
 """
 
-import os
 from pathlib import Path
 import pytest
 from fastapi.testclient import TestClient
 
-from app.core.config import settings
 from app.core.container_security import (
     OFFICIAL_NON_ROOT_UID,
     enforce_container_security_guard,
-    get_container_process_identity,
     get_container_security_headers,
-    is_running_as_root,
 )
 from app.main import app
+
+REPO_ROOT = Path(__file__).resolve().parents[2]
@@ -37,10 +34,7 @@
 
 def test_dockerfile_multi_stage_syntax_and_layers():
     """Verify that backend/Dockerfile implements hardened 2-stage minimal Alpine build."""
-    dockerfile_path = Path("backend/Dockerfile")
-    if not dockerfile_path.exists():
-        dockerfile_path = Path("Dockerfile")
+    dockerfile_path = REPO_ROOT / "backend" / "Dockerfile"
     assert dockerfile_path.exists(), "backend/Dockerfile must exist"
@@ -72,18 +66,18 @@
 def test_dockerignore_configuration():
     """Verify context exclusions in both root and backend .dockerignore files."""
-    for path_str in (".dockerignore", "backend/.dockerignore"):
-        p = Path(path_str)
-        assert p.exists(), f"{path_str} must exist"
+    for p in (REPO_ROOT / ".dockerignore", REPO_ROOT / "backend" / ".dockerignore"):
+        assert p.exists(), f"{p} must exist"
         content = p.read_text(encoding="utf-8")
         assert ".venv" in content
         assert "__pycache__" in content
 
 
 def test_docker_entrypoint_script_structure():
     """Verify that docker-entrypoint.sh has correct shebang, migration hooks, and exec."""
-    entrypoint_path = Path("backend/docker-entrypoint.sh")
+    entrypoint_path = REPO_ROOT / "backend" / "docker-entrypoint.sh"
     assert entrypoint_path.exists(), "backend/docker-entrypoint.sh must exist"
@@ -208,10 +202,11 @@
 
 @pytest.fixture
 def client():
     """Synchronous test client for container REST endpoints."""
-    return TestClient(app)
+    with TestClient(app) as tc:
+        yield tc
```
