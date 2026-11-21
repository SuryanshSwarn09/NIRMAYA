# Codebase Technical Audit Report: api/v1/endpoints/edge_sync.py

**Target File**: `backend/app/api/v1/endpoints/edge_sync.py`  
**Subsystem**: Backend API / Dual-Mode Edge Node Appliance & Offline Synchronization  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/edge_sync.py` provides RESTful endpoints enabling dual-mode edge appliances in rural and low-connectivity clinics to synchronize clinical event streams with the central NIRMAYA server. It supports bi-directional synchronization: upstream pushing of offline clinical events (`/sync/push`) and downstream pulling of updated national formularies, LOINC panic ranges, and public health directives (`/sync/pull`), alongside operational telemetry and configuration auditing. However, **the entire router lacks edge appliance authentication, mTLS, or HMAC signing**. Unauthenticated remote callers can push fabricated clinical event batches into the central database, pull sensitive downstream health directives and patient updates, and inspect edge node storage depths and Merkle root hashes.

### Architectural Topology & Flow
```
                         [Rural Edge Appliance / Remote Attacker]
                                            │
                                            ▼
           FastAPI Router (`/sync/push`, `/sync/pull`, `/status`, `/config`, `/audit`)
                       (CRITICAL: ZERO AUTHENTICATION ON ALL ROUTES)
                                            │
         ┌──────────────────────────────────┼──────────────────────────────────┐
         ▼                                  ▼                                  ▼
[`/sync/push`]                        [`/sync/pull`]                   [`/status`, `/config`, `/audit`]
  - Unauthenticated Batch Push          - Unauthenticated Batch Pull     - Node Storage & Queue Telemetry
  - Replays Offline Clinical Events     - Downstream Updates Exfiltration - Edge Hardware Configuration
  - Bypasses Appliance Verification                                      - Compose File Security Audit
         │                                  │                                  │
         └──────────────────────────────────┼──────────────────────────────────┘
                                            ▼ (Per-handler security header loop)
                                `edge_sync_service`
                                            │
                             Central Sync Event Ledger
```

### Imports and Exports
- **External Imports**: `typing.Any`, `typing.Dict`, `fastapi.APIRouter`, `fastapi.Query`, `fastapi.Response`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.edge_sync.EdgeNodeConfig`, `EdgeNodeTelemetry`, `SyncBatchRequest`, `SyncBatchResponse`
  - `app.services.edge_sync_service.edge_sync_service`
- **Exposed Routes**:
  - `POST /sync/push` -> `push_sync_batch`
  - `POST /sync/pull` -> `pull_sync_batch`
  - `GET /status` -> `get_edge_status`
  - `GET /config` -> `get_edge_config`
  - `GET /audit` -> `audit_edge_compose`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Security Header Loop**:
   - Every route handler iterates over `get_container_security_headers().items()` to inject HTTP security headers manually into `response.headers`.

2. **Upstream Batch Ingestion (`push_sync_batch`)**:
   - Accepts a `SyncBatchRequest` containing an array of append-only events, node ID, and Merkle root hash.
   - Forwards directly to `edge_sync_service.process_sync_batch_push(request)`.
   - Lacks mutual TLS (mTLS), shared API keys, or HMAC signatures, allowing unauthorized clients to push arbitrary clinical events.

3. **Downstream Update Retrieval (`pull_sync_batch`)**:
   - Accepts `node_id` and `since_sequence` query parameters.
   - Forwards to `edge_sync_service.generate_sync_batch_pull(node_id, since_sequence)`.
   - Any external caller can specify a target `node_id` and download downstream updates.

4. **Telemetry and Static Auditing (`get_edge_status`, `get_edge_config`, `audit_edge_compose`)**:
   - `get_edge_status`: Returns queue depth, Merkle root hash, connection state, and local storage consumption.
   - `get_edge_config`: Discloses hardware specs, facility tier, and SQLite engine configuration.
   - `audit_edge_compose`: Statically parses `docker-compose.edge.yml` to verify memory limits (<512MB RAM) and volume configurations.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Edge Appliance Authentication & Store-and-Forward Provenance
- **Requirement**: Clinical synchronization endpoints must strictly enforce hardware-backed mutual TLS (mTLS) or cryptographic HMAC authentication to ensure that only authorized edge clinic hardware appliances can push or pull clinical event streams.
- **Implementation State**: `push_sync_batch` (lines 18–30) and `pull_sync_batch` (lines 32–48) are completely open to unauthenticated HTTP requests. An attacker can forge offline clinical consultations, medication dispenses, or vitals and inject them directly into the national event ledger.

### 2. Invariant: Edge Telemetry & Merkle Tree Privacy
- **Requirement**: Operational telemetry, Merkle tree roots, and synchronization sequence states must not be disclosed to unauthenticated public callers.
- **Implementation State**: `get_edge_status` (lines 50–61) and `get_edge_config` (lines 63–74) omit authentication.

### 3. Invariant: DRY Middleware Architecture
- **Requirement**: Security headers should be handled centrally in ASGI middleware.
- **Implementation State**: The repetitive per-handler injection loop is duplicated across all 5 routes.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-EDG-EP-F01` | **S1** | `[SEC]` | `edge_sync.py:18-30` | `push_sync_batch` is completely unauthenticated, allowing anonymous callers to inject unauthorized offline clinical event batches into the national sync log. |
| `BE-EDG-EP-F02` | **S1** | `[SEC]` | `edge_sync.py:32-48` | `pull_sync_batch` lacks edge appliance mTLS or HMAC authentication, allowing arbitrary callers to exfiltrate sync batches and national health directives. |
| `BE-EDG-EP-F03` | **S2** | `[SEC]` | `edge_sync.py:50-74` | Edge node telemetry, storage metrics, Merkle root hashes, and SQLite configuration are publicly exposed without authentication. |
| `BE-EDG-EP-F04` | **S3** | `[QUAL]` | `edge_sync.py:27,45,58,71,84` | Repetitive boilerplate container security header loop duplicated across all 5 endpoints instead of using FastAPI middleware. |
| `BE-EDG-EP-F05` | **S4** | `[DOC]` | `edge_sync.py:23` | Missing documentation on edge node hardware security modules (HSM) and certificate rotation protocols. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Appliance API Key / Certificate Authentication on Sync Operations (`BE-EDG-EP-F01`, `BE-EDG-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/edge_sync.py
+++ b/backend/app/api/v1/endpoints/edge_sync.py
@@ -1,7 +1,8 @@
 from typing import Any, Dict
-from fastapi import APIRouter, Query, Response, status
+from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
 
 from app.core.container_security import get_container_security_headers
+from app.core.dependencies import verify_edge_appliance_token
 from app.schemas.edge_sync import (
     EdgeNodeConfig,
     EdgeNodeTelemetry,
@@ -22,6 +23,10 @@ router = APIRouter()
     description="Ingests accumulated append-only events from an edge clinic appliance, verifying parent hash chains and payload integrity.",
 )
-async def push_sync_batch(request: SyncBatchRequest, response: Response) -> SyncBatchResponse:
+async def push_sync_batch(
+    request: SyncBatchRequest,
+    response: Response,
+    appliance_id: str = Depends(verify_edge_appliance_token),
+) -> SyncBatchResponse:
     """Ingest offline clinical events from edge node."""
     for header, value in get_container_security_headers().items():
```
