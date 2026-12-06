# Codebase Technical Audit Report: backend/tests/test_opd_queue_sync.py

**Target File**: `backend/tests/test_opd_queue_sync.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / OPD Queue REST & WebSocket Real-Time Sync Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_opd_queue_sync.py` (240 LOC, `10` test functions across `2` test classes, `10/10 PASSED` with `StarletteDeprecationWarning` in Batch B6-06 `pytest` run) tests OPD queue check-in, facility queue retrieval, triage upgrades, room call transitions, consultation completion, throughput metrics, and live WebSocket `queue.update`/`queue.called` event delivery. Inspection identified **one S2 defect (`L30, L43-240`)**: creates an unclosed module-level `TestClient(app)` (`L30`) missing context-managed lifespan cleanup, omits an `autouse` fixture to reset mutable `opd_queue_service` state between tests, verifies completely unauthenticated access on all queue check-in/triage/call/status REST mutations and PHI queue dumps (`L58-165`), and authenticates WebSockets via `?token={token}` query parameters (`L175, L203`) with zero `401`/unauthorized rejection tests, plus **one S3 maintainability defect (`L13-28`)**: `11` unused imports (`json`, `pytest`, 6 `opd_queue` schemas, `TriageLevel`, `WebSocketChannel`, `opd_queue_service`).

### Architectural Topology & Flow
```text
  Unclosed module-level TestClient(app) (L30) + shared opd_queue_service (no reset fixture)
   ├── TestOpdQueueLifecycleAndManagement (L40-165): Unauthenticated check-in, triage, call, status, stats
   └── TestOpdQueueWebSocketSynchronization (L167-240): WS ?token=... frames from unauthenticated REST calls
```

### Imports and Exports
- **Imports**: `json` (unused), `pytest` (unused), `TestClient`, `create_access_token`, `app`, `opd_queue` schemas (`6` unused), `websocket_events` (`2` unused), `WebSocketEventType`, `opd_queue_service` (unused) (`L13-28`).
- **Exports**: `10` tests (`11` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Queue Lifecycle API (`L40-165`)**:
   - Sends unauthenticated REST requests (`check-in`, `GET /facility/...`, `GET /entry/...`, `PUT /triage`, `POST /call`, `PUT /status`, `/stats`) against seeded `queue-seed-01`/`queue-seed-02` records.
2. **WebSocket Fanout Integration (`L167-240`)**:
   - Opens WebSocket connections on `/ws/facilities/{id}/queue?token=...`, triggers unauthenticated `POST /check-in` and `POST /call`, and verifies `QUEUE_UPDATE` and `QUEUE_CALLED` JSON frames arrive cleanly.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Queue Mutations, Fixture Isolation & Client Teardown
- **Requirement**: `TestClient(app)` must run inside a generator `with TestClient(app) as tc: yield tc` fixture; mutable `opd_queue_service` singletons need `autouse` per-test reset fixtures; clinical queue check-in/triage/call endpoints must enforce authentication/RBAC instead of permitting anonymous `POST`/`PUT` mutations.
- **Implementation State**: `L30` leaks an unclosed `TestClient(app)`, `L28` imports `opd_queue_service` unused instead of resetting it, all 8 REST tests omit `Authorization` headers (`L43-165`), WS passes tokens in query strings without `401` checks (`L175, L203`), and `11` imports are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-OPDQ-01` | **S2** | `[TST]` | `backend/tests/test_opd_queue_sync.py:30,43-240` | Unclosed module-level `TestClient(app)` (`L30`); lacks `autouse` `opd_queue_service` state reset; exercises unauthenticated queue check-in/triage/call/PHI endpoints (`L58-165`) and query-string `?token=` WS auth with no `401` negative tests. |
| `TST-OPDQ-02` | **S3** | `[MAINT]` | `backend/tests/test_opd_queue_sync.py:13-28` | `11` unused imports (`json`, `pytest`, `OPDQueueEntry`, `QueueCallPatientRequest`, `QueueCheckInRequest`, `QueueStatus`, `QueueStatusUpdateRequest`, `QueueTriageUpdateRequest`, `TriageLevel`, `WebSocketChannel`, `opd_queue_service`). |
| `TST-OPDQ-03` | **S4** | `[COMP]` | `backend/tests/test_opd_queue_sync.py:167-240` | Clean synchronous validation of real-time REST-to-WebSocket `queue.update` and `queue.called` event propagation (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports, Context-Manage `TestClient`, & Reset Singleton State (`TST-OPDQ-01`, `TST-OPDQ-02`)
```diff
--- a/backend/tests/test_opd_queue_sync.py
+++ b/backend/tests/test_opd_queue_sync.py
@@ -10,27 +10,23 @@
 - Robust 404 handling on nonexistent queue entries
 """
 
-import json
 import pytest
 from starlette.testclient import TestClient
 
 from app.core.security import create_access_token
 from app.main import app
-from app.schemas.opd_queue import (
-    OPDQueueEntry,
-    QueueCallPatientRequest,
-    QueueCheckInRequest,
-    QueueStatus,
-    QueueStatusUpdateRequest,
-    QueueTriageUpdateRequest,
-)
-from app.schemas.websocket_events import TriageLevel, WebSocketChannel, WebSocketEventType
-from app.services.opd_queue import opd_queue_service
+from app.schemas.websocket_events import WebSocketEventType
 
-client = TestClient(app)
+
+@pytest.fixture
+def client():
+    with TestClient(app) as tc:
+        yield tc
```
