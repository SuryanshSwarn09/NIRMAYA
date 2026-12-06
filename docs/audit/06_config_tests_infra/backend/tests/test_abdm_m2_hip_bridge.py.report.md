# Codebase Technical Audit Report: backend/tests/test_abdm_m2_hip_bridge.py

**Target File**: `backend/tests/test_abdm_m2_hip_bridge.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM M2 HIP Bridge Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_m2_hip_bridge.py` (207 LOC, `8` test functions, `8/8 PASSED` in Batch B6-02 `pytest` run) tests ABDM v0.5 inbound HIP auth initialization, gateway timestamp drift anti-replay protection, async callback correlation, and webhook telemetry endpoints. Inspection revealed **one S2 defect (`L19-23, L52, L84, L163, L183, L199`)**: the file never clears `webhook_audit_store` in a test fixture (so `test_webhook_events_endpoint` `L199-207` depends on side-effect state accumulated across prior tests), asserts hardcoded phone hint `"+91 ******4821"` (`L163`), and exercises unauthenticated `/api/v1/abdm/bridge/*` and webhook routes without auth negative checks or `get_db` isolation.

### Architectural Topology & Flow
```text
  async_client (L19-23: AsyncClient(ASGITransport), NO get_db or webhook_audit_store.clear())
   ├── Webhook Anti-Replay (L26-140): /v0.5/users/auth/init, >300s timestamp drift, invalid REQUEST-ID
   └── Bridge Control & Telemetry (L143-207): /bridge/status, /bridge/test-ping (unauth), /bridge/events (unauth)
```

### Imports and Exports
- **Imports**: `uuid`, `datetime`, `timezone`, `timedelta`, `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `app`, `validate_gateway_headers` *(unused `L10`)*, `webhook_audit_store` (`L1-16`).
- **Exports**: `async_client` fixture (`L19`) and 8 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Inbound Auth Init & Anti-Replay Tests (`L26-140`)**:
   - Sends `/v0.5/users/auth/init` expecting HTTP `202`, tests stale UTC timestamp drift (`-10m`, `422`), rejects malformed `REQUEST-ID` (`422`), and verifies `on-init` callback correlation after an `await asyncio.sleep(0.25)` wait (`L115-140`).
2. **Bridge Status & Webhook Log Tests (`L143-207`)**:
   - Calls unauthenticated `/api/v1/abdm/bridge/auth/init` (`L84`), checks `"+91 ******4821"` hint, triggers unauthenticated `/test-ping` (`L183`), and reads `/events` (`L199`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Hermetic Global Store Reset & Deterministic Callback Sync
- **Requirement**: Tests inspecting `webhook_audit_store` must reset it in an `autouse` fixture before each test, avoid fragile fixed `asyncio.sleep(...)` waits (`L129`) where possible, and drop unused imports (`L10`).
- **Implementation State**: `webhook_audit_store` is appended to across multiple tests without an `autouse` reset fixture, causing `test_webhook_events_endpoint` (`L199-207`) to rely on residual event history from prior tests.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-M2B-01` | **S2** | `[TST]` | `backend/tests/test_abdm_m2_hip_bridge.py:19-23,84,129,163,183,199` | Missing `autouse` reset for shared `webhook_audit_store` leaks events across tests (`L199-207`); asserts static `"+91 ******4821"` hint (`L163`), relies on timing-sensitive `sleep(0.25)` (`L129`), and hits `/test-ping`/`/events` unauthenticated. |
| `TST-ABDM-M2B-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_m2_hip_bridge.py:10,19-23` | Unused import `validate_gateway_headers` (`L10`) and redundant `async_client` fixture duplicating `conftest.py:client`. |
| `TST-ABDM-M2B-03` | **S4** | `[SEC]` | `backend/tests/test_abdm_m2_hip_bridge.py:86-140` | Effectively validates 300s gateway replay drift window and UUID v4 `REQUEST-ID` header enforcement (`8/8 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Drop Unused Import & Add `autouse` `webhook_audit_store` Reset (`TST-ABDM-M2B-01`)
```diff
--- a/backend/tests/test_abdm_m2_hip_bridge.py
+++ b/backend/tests/test_abdm_m2_hip_bridge.py
@@ -7,13 +7,19 @@
 import pytest
 import pytest_asyncio
 from httpx import AsyncClient, ASGITransport
 
 from app.main import app
-from app.services.abdm_hip_bridge import (
-    validate_gateway_headers,
-    webhook_audit_store,
-)
+from app.services.abdm_hip_bridge import webhook_audit_store
 
 
+@pytest.fixture(autouse=True)
+def clean_webhook_audit_store():
+    """Reset webhook audit store before and after each test."""
+    webhook_audit_store.clear()
+    yield
+    webhook_audit_store.clear()
+
+
 @pytest_asyncio.fixture
 async def async_client():
     transport = ASGITransport(app=app)
```
