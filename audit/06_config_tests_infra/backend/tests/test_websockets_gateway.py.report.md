# Codebase Technical Audit Report: backend/tests/test_websockets_gateway.py

**Target File**: `backend/tests/test_websockets_gateway.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / WebSocket Auth, Channel Fanout & Admin Broadcast Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_websockets_gateway.py` (265 LOC, `10` test functions across `3` classes, `10/10 PASSED` in Batch B6-07 `pytest` run) tests `/ws/events` missing/invalid JWT rejection (close code `1008`), `ConnectionAck`, ping/pong heartbeats, dynamic channel subscribe/unsubscribe, `/ws/facilities/{id}/queue` and `/ws/doctors/{id}/workspace` fanout, multi-client broadcast delivery, and `/api/v1/websockets/{metrics,broadcast}` REST routes. Inspection identified **one S2 defect (`L34, L100-115, L141-265`)**: uses an unclosed module-level `client = TestClient(app)` (`L34`), tests completely unauthenticated access to `/api/v1/websockets/broadcast` event injection (`L141-149, L181-189, L210-218, L258-265`) and `/api/v1/websockets/metrics` disclosure (`L231-244`), omits `1008`/authorization tests verifying a user cannot subscribe to another doctor's `/ws/doctors/{id}/workspace`, relies on synchronous `time.sleep(0.05)` polling (`L100-114`), and lacks `ws_manager` cleanup between tests, plus **one S3 maintainability defect (`L26`)**: `1` unused import (`HoldStatus`).

### Architectural Topology & Flow
```text
  Unclosed module-level TestClient(app) (L34) + ws_manager (no autouse cleanup)
   ├── Auth & Heartbeat (L44-115): 1008 on bad/missing ?token=, Ack, ping/pong, time.sleep polling
   ├── Clinical Broadcasts (L117-226): Unauth POST /broadcast fanout to queue & panic doctor channels
   └── Diagnostics & Injection (L228-265): Unauth GET /metrics & POST /broadcast on global:events
```

### Imports and Exports
- **Imports**: `json`, `time`, `pytest`, `TestClient`, `WebSocketDisconnect`, `create_access_token`, `app`, `websocket_events` (`HoldStatus` unused `L26`), `ws_manager` (`L15-32`).
- **Exports**: `10` tests (`1` unused import).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Handshake & Subscription Lifecycle (`L44-115`)**:
   - Confirms `1008` disconnects on absent or forged `?token=` query strings, validates `ConnectionAck` subscriptions and `heartbeat_pong`, and polls `ws_manager.get_metrics()` with `time.sleep(0.05)` during subscribe/unsubscribe.
2. **Broadcasts & Management Endpoints (`L117-265`)**:
   - Triggers live channel broadcasts via unauthenticated `POST /api/v1/websockets/broadcast` (`202`), verifies delivery to 1–2 WebSocket receivers, and queries unauthenticated `GET /api/v1/websockets/metrics`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated WebSocket Admin Plane, Tenant Isolation & Safe Teardown
- **Requirement**: `TestClient(app)` must execute inside a context manager fixture; `/api/v1/websockets/broadcast` and `/metrics` must enforce Admin authentication (`401` on anonymous POST/GET); workspace stream handshakes must verify cross-clinician denial when `doc_B` connects to `/ws/doctors/{doc_A}/workspace`.
- **Implementation State**: `L34` creates an unclosed module-level `TestClient`, `L141-265` accepts anonymous `202`/`200` on broadcast/metrics endpoints, cross-doctor WS ownership is untested, and `L26` leaves `HoldStatus` unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-WS-01` | **S2** | `[TST]` | `backend/tests/test_websockets_gateway.py:34,100-115,141-265` | Unclosed global `TestClient(app)` (`L34`); validates unauthenticated `/api/v1/websockets/broadcast` injection & `/metrics` disclosure (`L141-265`); omits cross-clinician WS workspace authorization tests and `time.sleep(0.05)` polling (`L104, L113`). |
| `TST-WS-02` | **S3** | `[MAINT]` | `backend/tests/test_websockets_gateway.py:26` | Unused import `HoldStatus`. |
| `TST-WS-03` | **S4** | `[SEC]` | `backend/tests/test_websockets_gateway.py:47-88,198-226` | Clean verification of close code `1008` on missing/forged tokens, heartbeat pong frames, and multi-client fanout consistency (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused `HoldStatus` & Wrap `TestClient` in Context Fixture (`TST-WS-01`, `TST-WS-02`)
```diff
--- a/backend/tests/test_websockets_gateway.py
+++ b/backend/tests/test_websockets_gateway.py
@@ -23,7 +23,6 @@
 from app.schemas.websocket_events import (
     AlertSeverity,
     CriticalAlertPayload,
-    HoldStatus,
     QueueUpdatePayload,
     TriageLevel,
     WebSocketChannel,
@@ -31,7 +30,10 @@
 )
 from app.services.websocket_manager import ws_manager
 
-client = TestClient(app)
+
+@pytest.fixture
+def client():
+    with TestClient(app) as tc:
+        yield tc
```
