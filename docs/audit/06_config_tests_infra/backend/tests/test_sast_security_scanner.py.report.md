# Codebase Technical Audit Report: backend/tests/test_sast_security_scanner.py

**Target File**: `backend/tests/test_sast_security_scanner.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / AST SAST Rules, CVE Scanner & Tenant Pool Telemetry Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_sast_security_scanner.py` (276 LOC, `13` test functions, `13/13 PASSED` in Batch B6-06 `pytest` run) tests AST security rules `NIRMAYA-SEC-001` through `NIRMAYA-SEC-005`, dependency CVE scanning (`cryptography`, `pydantic`, `rsa`), database connection pool metrics, tenant `ContextVar` state storage, and `/api/v1/security/*` REST endpoints. Inspection identified **one S2 defect (`L24-27, L217-276`)**: `test_client` (`L24-27`) creates an unclosed `TestClient(app)` without a context manager (`with TestClient(app) as tc: yield tc`), asserts tautological `metrics.utilization_rate_percent >= 0.0` (`L222`), and validates unauthenticated exposure of `/api/v1/security/pool/status`, `/scan/sast`, and `/scan/dependencies` (`L244-276`) without negative auth or path-traversal scanning checks, plus **one S3 maintainability defect (`L9`)**: `1` unused import (`apply_tenant_context_to_session`).

### Architectural Topology & Flow
```text
  Unclosed test_client fixture (L24-27) + security_scanner_service + dependency_scanner_service
   ├── AST Rules 001-005 (L30-179): Clean pass, MD5/SHA1, SQLi (f-string/%/format), eval/exec/shell, pickle, secrets
   ├── Dependency CVE & Tenant Pool (L181-242): CVEs & utilization_rate_percent >= 0.0 (L222)
   └── Unauthenticated REST Routes (L244-276): /security/pool/status, /scan/sast, /scan/dependencies
```

### Imports and Exports
- **Imports**: `pytest`, `TestClient`, `get_pool_metrics`, `tenant_context` (`apply_tenant_context_to_session` unused `L9`, getters/setters), `app`, `SecurityCategoryEnum`, `SecuritySeverityEnum`, `TenantContextParams`, `dependency_scanner_service`, `security_scanner_service` (`L5-21`).
- **Exports**: `13` tests (`1` unused import).

---

## Layer B: Plain-Language Developer Walkthrough

1. **SAST & Dependency Rules (`L30-215`)**:
   - Feeds miniature Python snippets into `security_scanner_service.scan_snippet()` and dependency text into `generate_dependency_report()`, asserting rule IDs `NIRMAYA-SEC-001..005` and CVSS/CVE mappings.
2. **Tenant Context, Pool Metrics & API (`L217-276`)**:
   - Reads `get_pool_metrics()`, verifies `TenantContextParams` ContextVar set/reset isolation, and queries unauthenticated `/api/v1/security/{pool/status,scan/sast,scan/dependencies}` endpoints via unclosed `TestClient(app)`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Resource-Safe Client Lifespan & Admin Security Endpoint Auth
- **Requirement**: `TestClient(app)` fixtures must yield within `with TestClient(app) as c:`; DevSecOps scanning and pool telemetry routes should require Admin/DevSecOps RBAC (`401` when anonymous); security scanner tests should validate directory/path traversal safeguards.
- **Implementation State**: `L24-27` returns a bare unclosed `TestClient(app)`, `L244-276` verifies anonymous `200 OK` responses on all 3 security endpoints, `L222` checks `>= 0.0`, and `L9` leaves `apply_tenant_context_to_session` unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-SAST-01` | **S2** | `[TST]` | `backend/tests/test_sast_security_scanner.py:24-27,217-276` | Unclosed `TestClient(app)` fixture (`L24-27`); validates unauthenticated `/api/v1/security/*` telemetry and scanning routes (`L244-276`) and tautological `utilization_rate_percent >= 0.0` (`L222`). |
| `TST-SAST-02` | **S3** | `[MAINT]` | `backend/tests/test_sast_security_scanner.py:9` | Unused import `apply_tenant_context_to_session`. |
| `TST-SAST-03` | **S4** | `[SEC]` | `backend/tests/test_sast_security_scanner.py:30-215` | Clean positive & negative rule coverage across AST rules `NIRMAYA-SEC-001..005`, benign secret placeholder suppression, and CVE detection (`13/13 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Import & Context-Manage `TestClient` Teardown (`TST-SAST-01`, `TST-SAST-02`)
```diff
--- a/backend/tests/test_sast_security_scanner.py
+++ b/backend/tests/test_sast_security_scanner.py
@@ -6,7 +6,6 @@
 from fastapi.testclient import TestClient
 
 from app.db.session import get_pool_metrics
 from app.db.tenant_context import (
-    apply_tenant_context_to_session,
     get_current_tenant_context,
     set_current_tenant_context,
 )
@@ -22,7 +21,8 @@
 
 @pytest.fixture
 def test_client() -> TestClient:
     """FastAPI TestClient fixture."""
-    return TestClient(app)
+    with TestClient(app) as client:
+        yield client
```
