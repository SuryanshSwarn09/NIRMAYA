# Codebase Technical Audit Report: backend/tests/test_clinical_alerts_sync.py

**Target File**: `backend/tests/test_clinical_alerts_sync.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Lab Panic Alerts & WebSocket Sync Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_clinical_alerts_sync.py` (275 LOC, `11` test methods across 2 classes, `11/11 PASSED` in Batch B6-03 `pytest` run) tests LOINC lab panic threshold evaluation (Potassium, Glucose, Troponin I), analyte name fallback matching, clinician feed filtering, alert acknowledgment, and real-time WebSocket `CRITICAL_ALERT` delivery. Inspection uncovered **one S2 defect (`L27, L42-239, L249, L264`)**: instantiates an unclosed module-level `client = TestClient(app)` (`L27`), omits an `autouse` reset fixture for the global clinical alerts store across test methods, invokes ALL `/api/v1/alerts/*` routes unauthenticated (`L42-235, L264`), and passes WebSocket JWT in query string (`?token={token}` at `L249`).

### Architectural Topology & Flow
```text
  client = TestClient(app) (L27, unclosed; NO alert store reset fixture)
   ├── TestClinicalAlertsAndPanicEvaluation (L37-239): unauth GET /rules/panic, POST /evaluate-lab, /publish, /acknowledge
   └── TestClinicalAlertsWebSocketSynchronization (L241-275): /ws/doctors/{id}/workspace?token= + Troponin PANIC push
```

### Imports and Exports
- **Imports**: `datetime` *(unused `L17`)*, `timezone` *(unused `L17`)*, `pytest` *(unused `L18`)*, `TestClient`, `settings` *(unused `L21`)*, `create_access_token`, `app`, `AlertCategory` *(unused `L24`)*, `AlertSeverity`, `AlertStatus` *(unused `L24`)*, `WebSocketChannel` *(unused `L25`)*, `WebSocketEventType` (`L17-25`).
- **Exports**: `client` (`L27`), `_generate_test_token` (`L30`), and 2 test classes (`11` tests).

---

## Layer B: Plain-Language Developer Walkthrough

1. **LOINC Panic Rules & Alert Workflow (`L37-239`)**:
   - Exercises panic limits for `K+` (`6.8`, `2.4`), `Glucose` (`38.0`), normal `K+` (`4.2`), analyte alias fallback, manual alert publication (`POST /publish`), seeded clinician feed queries (`doc-ananya-sharma`), single alert lookup + `404`, acknowledgment (`POST /{id}/acknowledge`), and summary metrics.
2. **Real-Time WebSocket Broadcast (`L241-275`)**:
   - Connects to `/ws/doctors/{id}/workspace?token=...`, posts elevated cardiac Troponin I (`0.85 ng/mL`) to `/evaluate-lab`, and verifies immediate delivery of a `PANIC` `CRITICAL_ALERT` WebSocket JSON event.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Closed Client Lifecycle, Store Reset & Protected Alert Endpoints
- **Requirement**: `TestClient` must live in a closing fixture (`with TestClient(app) as tc:`), clinician panic-alert feeds and acknowledgment routes must validate caller auth (`401`/`403`) rather than anonymous `200`, and `7` dead imports must be removed.
- **Implementation State**: `L27` opens `TestClient(app)` unclosed, no singleton cleanup fixture exists, `L42-235` & `L264` send zero auth headers, `L249` puts JWT in query param `?token=`, and `L17, L18, L21, L24, L25` hold `7` unused imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ALERTS-01` | **S2** | `[TST]` | `backend/tests/test_clinical_alerts_sync.py:27,42-239,249,264` | Unclosed module-level `TestClient(app)` (`L27`), omitted alert store cleanup across tests, unauthenticated assertions on `/api/v1/alerts/*` (`L42-235, L264`), and JWT in WebSocket query param (`L249`). |
| `TST-ALERTS-02` | **S3** | `[MAINT]` | `backend/tests/test_clinical_alerts_sync.py:17-25` | 7 unused imports (`datetime`, `timezone`, `pytest`, `settings`, `AlertCategory`, `AlertStatus`, `WebSocketChannel`) plus Starlette `httpx2` warning. |
| `TST-ALERTS-03` | **S4** | `[SEC]` | `backend/tests/test_clinical_alerts_sync.py:53-141,244-275` | Validates critical LOINC panic detection, analyte alias fallback (`Serum Potassium -> 2823-3`), and real-time `CRITICAL_ALERT` WebSocket dispatch (`11/11 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 7 Unused Imports & Scope `TestClient` in Fixture (`TST-ALERTS-01`, `TST-ALERTS-02`)
```diff
--- a/backend/tests/test_clinical_alerts_sync.py
+++ b/backend/tests/test_clinical_alerts_sync.py
@@ -14,19 +14,19 @@
 11. End-to-end WebSocket real-time broadcast delivery to doctor workspace channel.
 """
 
-from datetime import datetime, timezone
 import pytest
 from fastapi.testclient import TestClient
 
-from app.core.config import settings
 from app.core.security import create_access_token
 from app.main import app
-from app.schemas.clinical_alerts import AlertCategory, AlertSeverity, AlertStatus
-from app.schemas.websocket_events import WebSocketChannel, WebSocketEventType
+from app.schemas.clinical_alerts import AlertSeverity
+from app.schemas.websocket_events import WebSocketEventType
 
-client = TestClient(app)
+
+@pytest.fixture
+def client():
+    with TestClient(app) as tc:
+        yield tc
```
*(Pass `client: TestClient` fixture parameter into the `11` test methods in `TestClinicalAlertsAndPanicEvaluation` and `TestClinicalAlertsWebSocketSynchronization`.)*
