# Codebase Technical Audit Report: backend/tests/test_edge_node_sync.py

**Target File**: `backend/tests/test_edge_node_sync.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Dual-Mode Edge Appliance & Offline Sync Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_edge_node_sync.py` (252 LOC, `16` test functions, `16/16 PASSED` in Batch B6-04 `pytest` run) tests rural edge node configuration, SHA-256 clinical event hashing, hash-chain payload/sequence tamper detection, Merkle root derivation, sync batch push/pull, `docker-compose.edge.yml` & `.env.edge.example` structure, and `/api/v1/edge/*` endpoints. Inspection flagged **one S2 defect (`L58, L78-140, L203-251`)**: mutates live `edge_sync_service` singleton (`L58`, `L243`) without an `autouse` reset fixture, reaches into private `_event_ledger` directly (`6x`), asserts `SQLITE_ENCRYPTED` spec telemetry despite unencrypted event logs, and tests all `/api/v1/edge/{status,config,audit,sync/push,sync/pull}` routes completely unauthenticated (`L205-248`).

### Architectural Topology & Flow
```text
  client (L34-37: context-managed TestClient) + unreset edge_sync_service singleton
   ├── Event Hash-Chain & Merkle Tests (L45-158): payload SHA-256, tamper/seq detect, batch push/pull
   ├── Static Infra Audits (L166-196): docker-compose.edge.yml & .env.edge.example keys
   └── Unauthenticated API Sync Probes (L203-251): /edge/status, /config, /audit, /sync/push, /sync/pull
```

### Imports and Exports
- **Imports**: `copy`, `hashlib`, `json`, `os`, `Generator`, `pytest`, `TestClient`, `app`, `ClinicalEventLogEntry`, `ClinicalEventType`, `EdgeNodeConfig`, `EdgeNodeTelemetry` *(unused `L21`)*, `SyncBatchRequest`, `SyncBatchResponse`, `SyncStateEnum`, `edge_sync_service` (`L12-30`).
- **Exports**: `client` (`L34`) and `16` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Event Ledger & Merkle Proofs (`L45-158`)**:
   - Asserts `TIER_3_RURAL_CLINIC` defaults, records BP observation with SHA-256 digest verification, catches forged payloads and sequence jumps (`Integrity violation`, `Sequence break`), calculates 64-char Merkle root, and rejects tampered sync batches (`rejected_count == len(events)`).
2. **Compose Validation & Edge Sync APIs (`L166-251`)**:
   - Inspects `docker-compose.edge.yml` & `.env.edge.example`, then exercises `/api/v1/edge/{status,config,audit,sync/push,sync/pull}` unauthenticated.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Isolated Singleton Ledger & Authenticated Edge Uplink Synchronization
- **Requirement**: Tests recording events to `edge_sync_service` must restore `_event_ledger` via an `autouse` fixture, avoid direct private `_event_ledger` coupling in favor of public queries, verify authentication on `/api/v1/edge/sync/*` endpoints, and remove unused imports (`EdgeNodeTelemetry` `L21`).
- **Implementation State**: `L58` & `L243` permanently mutate `edge_sync_service._event_ledger`; `L205-248` expects anonymous HTTP `200` on sync event push; `EdgeNodeTelemetry` (`L21`) is unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-EDGE-01` | **S2** | `[TST]` | `backend/tests/test_edge_node_sync.py:58,78-140,203-251` | Permanently mutates live `edge_sync_service` ledger without `autouse` reset fixture, couples directly to private `_event_ledger` (`6x`), asserts `SQLITE_ENCRYPTED` without DB encryption checks, and tests `/api/v1/edge/*` sync push/pull unauthenticated. |
| `TST-EDGE-02` | **S3** | `[MAINT]` | `backend/tests/test_edge_node_sync.py:21` | Unused import `EdgeNodeTelemetry` (`L21`) plus Starlette `httpx2` warning. |
| `TST-EDGE-03` | **S4** | `[SEC]` | `backend/tests/test_edge_node_sync.py:56-196` | Rigorously verifies SHA-256 chain tamper & sequence break rejection, Merkle root length, context-managed `TestClient`, and `__file__`-anchored `.env.edge.example` checks (`16/16 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused `EdgeNodeTelemetry` Import & Restore Singleton Ledger State (`TST-EDGE-01`, `TST-EDGE-02`)
```diff
--- a/backend/tests/test_edge_node_sync.py
+++ b/backend/tests/test_edge_node_sync.py
@@ -21,15 +21,23 @@
 from app.schemas.edge_sync import (
     ClinicalEventLogEntry,
     ClinicalEventType,
     EdgeNodeConfig,
-    EdgeNodeTelemetry,
     SyncBatchRequest,
     SyncBatchResponse,
     SyncStateEnum,
 )
 from app.services.edge_sync_service import edge_sync_service
 
 
+@pytest.fixture(autouse=True)
+def restore_edge_ledger():
+    """Snapshot and restore edge_sync_service ledger around each test."""
+    saved = copy.deepcopy(edge_sync_service._event_ledger)
+    yield
+    edge_sync_service._event_ledger[:] = saved
+
+
 @pytest.fixture
 def client() -> Generator[TestClient, None, None]:
```
