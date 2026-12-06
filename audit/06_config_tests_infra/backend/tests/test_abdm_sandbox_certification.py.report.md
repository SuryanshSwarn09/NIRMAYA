# Codebase Technical Audit Report: backend/tests/test_abdm_sandbox_certification.py

**Target File**: `backend/tests/test_abdm_sandbox_certification.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM Sandbox E2E Certification Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_sandbox_certification.py` (191 LOC, `10` test methods across 2 classes; `10/10 PASSED` in Batch B6-02 `pytest` run and `test_api_get_latest_report` confirmed passing even in isolated execution) validates all 15 official M1–M3 certification vectors and `/api/v1/abdm/certification/*` routes. Inspection revealed **one S2 defect (`L27, L73, L149-185`)**: instantiates an unclosed module-level `client = TestClient(app)` outside a fixture, asserts tautological `vec.durationMs >= 0.0` (`L73`), and calls state-mutating `/certification/run`, `/report`, and `/vectors` routes unauthenticated.

### Architectural Topology & Flow
```text
  module client = TestClient(app) (L27, unclosed)
   ├── TestAbdmSandboxCertificationEngine (L34-134): 15 M1-M3 vectors, 64-hex SHA-256 proof, metadata catalog
   └── TestAbdmSandboxCertificationAPI (L140-191): POST /run, GET /report (auto-initializes if uncached), GET /vectors
```

### Imports and Exports
- **Imports**: `pytest` *(unused `L13`)*, `TestClient`, `app`, `CertificationVectorStatus`, `RunCertificationRequest` *(unused `L17`)*, `SandboxMilestoneType`, `OFFICIAL_VECTOR_CATALOG` *(unused `L22`)*, `abdm_sandbox_certifier` (`L1-25`).
- **Exports**: `client` (`L27`), `TestAbdmSandboxCertificationEngine` (`L34`), `TestAbdmSandboxCertificationAPI` (`L140`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Certification Engine Tests (`L34-134`)**:
   - Executes all 15 M1–M3 vectors (`V-M1-01..05`, `V-M2-01..05`, `V-M3-01..05`), checks 100% pass rates, selective milestone filters, report caching (`L118-124`), and `OFFICIAL_VECTOR_CATALOG` metadata (`L126-133`).
2. **REST Certification API Tests (`L140-191`)**:
   - Exercises `POST /api/v1/abdm/certification/run` (full & selective), `GET /report`, and `GET /vectors` unauthenticated via module-level `TestClient(app)`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fixture-Scoped Client Lifecycle, Meaningful Assertions & Auth Enforcement
- **Requirement**: `TestClient` instances must be managed via `with TestClient(app) as c:` fixtures, vector checks should assert bounded positive timings or meaningful execution rather than `>= 0.0`, and unused imports must be pruned.
- **Implementation State**: `L27` binds an unclosed module-level `TestClient(app)` (emitting Starlette's `httpx2` warning), `L73` asserts `vec.durationMs >= 0.0`, `L149-185` sends zero auth headers, and `L13, L17, L22` import 3 unused symbols.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CERT-01` | **S2** | `[TST]` | `backend/tests/test_abdm_sandbox_certification.py:27,73,149-185` | Unclosed module-level `TestClient(app)` (`L27`), tautological `durationMs >= 0.0` check (`L73`), and unauthenticated `/certification/run`, `/report`, & `/vectors` integration calls (`L149-185`). |
| `TST-CERT-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_sandbox_certification.py:13,17,22` | 3 unused imports (`pytest`, `RunCertificationRequest`, `OFFICIAL_VECTOR_CATALOG`) plus Starlette `httpx2` deprecation warning on `TestClient`. |
| `TST-CERT-03` | **S4** | `[ARCH]` | `backend/tests/test_abdm_sandbox_certification.py:37-191` | Cleanly covers 15 M1–M3 NHA vectors, 64-char SHA-256 certificate digest format, and passes even under isolated `-k test_api_get_latest_report` execution (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Scope `TestClient` Inside a Pytest Fixture (`TST-CERT-01`, `TST-CERT-02`)
```diff
--- a/backend/tests/test_abdm_sandbox_certification.py
+++ b/backend/tests/test_abdm_sandbox_certification.py
@@ -10,22 +10,23 @@
 - REST API routes: POST /api/v1/abdm/certification/run, GET /api/v1/abdm/certification/report, GET /api/v1/abdm/certification/vectors
 """
 
+import pytest
 from fastapi.testclient import TestClient
 
 from app.main import app
 from app.schemas.abdm_certification import (
     CertificationVectorStatus,
-    RunCertificationRequest,
     SandboxMilestoneType,
 )
-from app.services.abdm_certification import (
-    OFFICIAL_VECTOR_CATALOG,
-    abdm_sandbox_certifier,
-)
+from app.services.abdm_certification import abdm_sandbox_certifier
 
-client = TestClient(app)
+
+@pytest.fixture
+def client():
+    with TestClient(app) as tc:
+        yield tc
 
 
 # ---------------------------------------------------------------------------
@@ -140,14 +141,14 @@
 class TestAbdmSandboxCertificationAPI:
     """Tests the REST API routes for executing and reporting sandbox certification."""
 
-    def test_api_run_full_certification(self):
+    def test_api_run_full_certification(self, client: TestClient):
         payload = {
             "facilityId": "IN0410000123",
             "mockNetworkDelay": False,
         }
@@ -156,7 +157,7 @@
         assert data["failedVectors"] == 0
         assert len(data["certificateProof"]) == 64
 
-    def test_api_run_selective_milestones(self):
+    def test_api_run_selective_milestones(self, client: TestClient):
         payload = {
             "milestones": [SandboxMilestoneType.M1_ABHA.value, SandboxMilestoneType.M3_CONSENT_DATA_TRANSFER.value],
             "facilityId": "IN0410000123",
@@ -171,15 +172,15 @@
         assert data["overallPassRate"] == 100.0
         assert len(data["milestoneSummaries"]) == 2
 
-    def test_api_get_latest_report(self):
+    def test_api_get_latest_report(self, client: TestClient):
         response = client.get("/api/v1/abdm/certification/report")
         assert response.status_code == 200
         data = response.json()
         assert data["certificationStatus"] == "CERTIFIED_CONFORMING"
         assert data["facilityId"] == "IN0410000123"
         assert "certificateProof" in data
 
-    def test_api_get_vector_catalog(self):
+    def test_api_get_vector_catalog(self, client: TestClient):
         response = client.get("/api/v1/abdm/certification/vectors")
         assert response.status_code == 200
```
