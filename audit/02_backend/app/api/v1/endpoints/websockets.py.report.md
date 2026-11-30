# Codebase Technical Audit Report: api/v1/endpoints/websockets.py

**Target File**: `backend/app/api/v1/endpoints/websockets.py`  
**Subsystem**: Backend API / WebSocket Gateway & Real-Time Event Streaming  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/websockets.py` implements three authenticated WebSocket stream gateways (`/events`, `/facilities/{facility_id}/queue`, `/doctors/{doctor_id}/workspace`) backed by `ws_manager`, alongside REST endpoints for gateway telemetry (`GET /metrics`) and administrative broadcasting (`POST /broadcast`). While WebSocket connections perform JWT signature verification via `authenticate_websocket`, **two critical S1 authorization failures exist**: (1) `broadcast_event` (`POST /broadcast`) completely omits authentication (`Depends(get_current_user)` absent), enabling anonymous attackers on the internet to inject spoofed alerts and fake clinical events onto ANY WebSocket channel (`GLOBAL_EVENTS`, patient vaults, doctor workspaces); and (2) `facility_opd_queue_websocket` and `doctor_workspace_websocket` never verify that the authenticated JWT caller's role or `sub` matches the `{doctor_id}` or `{facility_id}` path parameter, permitting any authenticated patient to eavesdrop on private clinician consultations and hospital queues. Furthermore, `authenticate_websocket` permits JWT delivery in URL query strings (`?token=...`) and disables audience validation (`verify_aud=False`).

### Architectural Topology & Flow
```
                        [Doctor / Patient / Admin / Attacker]
                                          │
          ┌───────────────────────────────┴───────────────────────────────┐
          ▼                                                               ▼
[WebSocket Handshakes (JWT Checked, No Channel RBAC)]         [REST Management (ZERO AUTH!)]
 - `WS /events`                                                - `GET /metrics`
 - `WS /facilities/{id}/queue`  <-- Any JWT User Can Join!     - `POST /broadcast`
 - `WS /doctors/{id}/workspace` <-- Any JWT User Can Eavesdrop!   (Anyone Broadcasts to Any Channel!)
          │                                                               │
          └───────────────────────────────┬───────────────────────────────┘
                                          ▼
                            `ws_manager` (Pub/Sub Bus)
```

### Imports and Exports
- **External Imports**: `logging`, `typing.Any`, `typing.Dict`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends` (unused), `fastapi.Query` (unused), `fastapi.WebSocket`, `fastapi.WebSocketDisconnect`, `fastapi.status`, `fastapi.responses.JSONResponse` (unused).
- **Internal Imports**:
  - `app.core.config.settings`
  - `app.core.exceptions.AuthenticationException`
  - `app.core.security.decode_access_token`
  - `app.schemas.websocket_events.AdminBroadcastRequest`, `WebSocketBaseEvent` (unused), `WebSocketChannel`, `WebSocketEventType` (unused), `WebSocketMetricsResponse`
  - `app.services.websocket_manager.ws_manager`
- **Exposed Routes**:
  - `WS /events` -> `websocket_events_gateway`
  - `WS /facilities/{facility_id}/queue` -> `facility_opd_queue_websocket`
  - `WS /doctors/{doctor_id}/workspace` -> `doctor_workspace_websocket`
  - `GET /metrics` -> `get_websocket_metrics`
  - `POST /broadcast` -> `broadcast_event`

---

## Layer B: Plain-Language Developer Walkthrough

1. **WebSocket JWT Verification (`authenticate_websocket`, lines 37–70)**:
   - Reads bearer JWT either from URL query param `websocket.query_params.get(settings.WS_TOKEN_PARAM)` or `Sec-WebSocket-Protocol` headers (`bearer, <jwt>`).
   - Calls `decode_access_token(token, verify_aud=False)`; closes socket with RFC 6455 close code `1008` on missing/invalid tokens.

2. **WebSocket Channel Gateways (`websocket_events_gateway`, `facility_opd_queue_websocket`, `doctor_workspace_websocket`, lines 76–175)**:
   - `/events`: Extracts `sub` and `role`, auto-subscribing doctors to `doctor_workspace(user_id)` and patients to `patient_vault(user_id)` alongside `GLOBAL_EVENTS`.
   - `/facilities/{facility_id}/queue`: Verifies JWT authenticity, then unconditionally subscribes ANY caller to `facility_queue(facility_id)` without checking staff affiliation or role.
   - `/doctors/{doctor_id}/workspace`: Verifies JWT authenticity, then unconditionally subscribes ANY caller (even a patient!) to `doctor_workspace(doctor_id)` without verifying `claims["sub"] == doctor_id` or `role == "DOCTOR"`. Notice line 156 even defaults missing `role` claim to `"DOCTOR"`.

3. **REST Diagnostics & Broadcast API (`get_websocket_metrics`, `broadcast_event`, lines 181–211)**:
   - `get_websocket_metrics`: Exposes active connection metrics publicly.
   - `broadcast_event`: Accepts `AdminBroadcastRequest` and immediately broadcasts events onto any channel (`ws_manager.broadcast_event(...)`) with zero authentication.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Administrative Authorization on Event Broadcasts
- **Requirement**: Publishing system-wide or targeted clinician/patient events onto `ws_manager` via HTTP `POST /broadcast` must strictly require verified `UserRole.ADMIN` or authorized internal service credentials.
- **Implementation State**: `broadcast_event` (lines 192–211) lacks `Depends(require_roles([UserRole.ADMIN]))` completely (even though `Depends` is imported on line 13). Any anonymous external HTTP caller can broadcast arbitrary panic alerts or forged system notifications across all active WebSocket channels.

### 2. Invariant: Horizontal & Vertical WebSocket Channel Access Control
- **Requirement**: Before calling `ws_manager.connect(...)` on `/doctors/{doctor_id}/workspace` or `/facilities/{facility_id}/queue`, the handshake handler must validate that `role` and `sub` authorize access to that specific doctor workspace or hospital facility queue.
- **Implementation State**: Lines 115–175 authenticate the JWT signature only and subscribe any authenticated user to any requested `{doctor_id}` or `{facility_id}` stream. Additionally, `GLOBAL_EVENTS` is auto-subscribed on all sockets (lines 90, 133, 163), creating broadcast cross-leak risk if sensitive payloads touch the global channel.

### 3. Invariant: Bearer Token Exposure in Query Strings & Audience Verification
- **Requirement**: JWT bearer tokens should be passed via `Sec-WebSocket-Protocol` or short-lived single-use WebSocket handshake tickets rather than URL query strings logged verbatim in Caddy/Nginx access logs, and `decode_access_token` should verify token `aud` claims.
- **Implementation State**: Line 42 reads tokens from URL query parameters and line 60 explicitly passes `verify_aud=False`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-WS-EP-F01` | **S1** | `[SEC]` | `websockets.py:192-211` | `broadcast_event` (`POST /broadcast`) lacks user authentication (`get_current_user` / `ADMIN` role), enabling unauthenticated internet attackers to inject fake alerts and payloads into any active WebSocket channel. |
| `BE-WS-EP-F02` | **S1** | `[SEC]` | `websockets.py:114-175` | `facility_opd_queue_websocket` and `doctor_workspace_websocket` authenticate JWT existence without checking `role` or `sub` ownership against `{facility_id}` / `{doctor_id}`, allowing any patient account to eavesdrop on arbitrary doctors' clinical workspaces. |
| `BE-WS-EP-F03` | **S2** | `[SEC]` | `websockets.py:42,60,181-190` | `authenticate_websocket` accepts JWT tokens via query parameters (logging credentials in proxy URL logs) and disables audience checks (`verify_aud=False`), while `GET /metrics` exposes active socket counts unauthenticated. |
| `BE-WS-EP-F04` | **S3** | `[QUAL]` | `websockets.py:13,14,19,21,23,86-88,124-126,154-156` | Five unused imports (`Depends`, `Query`, `JSONResponse`, `WebSocketBaseEvent`, `WebSocketEventType`), duplicated claim extraction boilerplate across 3 handlers, and unsafe `"DOCTOR"` default fallback role on line 156. |
| `BE-WS-EP-F05` | **S4** | `[DOC]` | `websockets.py:1-8` | Missing documentation on WebSocket frame payload caps, single-use WS ticket exchange, and Redis Pub/Sub failover semantics. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Admin Auth on Broadcast & Metrics + Channel RBAC on WebSocket Handshakes (`BE-WS-EP-F01`, `BE-WS-EP-F02`, `BE-WS-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/websockets.py
+++ b/backend/app/api/v1/endpoints/websockets.py
@@ -11,14 +11,16 @@ Along with diagnostic metrics and administrative event broadcast APIs.
 import logging
 from typing import Any, Dict, Optional
 
-from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
-from fastapi.responses import JSONResponse
+from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
 
 from app.core.config import settings
+from app.core.dependencies import require_roles
 from app.core.exceptions import AuthenticationException
 from app.core.security import decode_access_token
+from app.models.enums import UserRole
+from app.models.user import User
 from app.schemas.websocket_events import (
     AdminBroadcastRequest,
-    WebSocketBaseEvent,
     WebSocketChannel,
-    WebSocketEventType,
     WebSocketMetricsResponse,
 )
@@ -122,9 +124,14 @@ async def facility_opd_queue_websocket(websocket: WebSocket, facility_id: str):
         return
 
     user_id = str(claims.get("sub", "staff-user"))
     user_metadata = claims.get("user_metadata", {})
     role = str(user_metadata.get("role", claims.get("role", "CLINICAL_STAFF"))).upper()
+    if role not in ("DOCTOR", "LAB", "ADMIN", "CLINICAL_STAFF"):
+        await websocket.close(code=1008, reason="Forbidden: clinical staff role required")
+        return
 
     facility_channel = WebSocketChannel.facility_queue(facility_id)
@@ -152,9 +159,14 @@ async def doctor_workspace_websocket(websocket: WebSocket, doctor_id: str):
         return
 
     user_id = str(claims.get("sub", doctor_id))
     user_metadata = claims.get("user_metadata", {})
-    role = str(user_metadata.get("role", claims.get("role", "DOCTOR"))).upper()
+    role = str(user_metadata.get("role", claims.get("role", "PATIENT"))).upper()
+    if role not in ("DOCTOR", "ADMIN") or (role == "DOCTOR" and user_id != doctor_id):
+        await websocket.close(code=1008, reason="Forbidden: unauthorized doctor workspace subscription")
+        return
 
     doc_channel = WebSocketChannel.doctor_workspace(doctor_id)
@@ -184,7 +196,9 @@ async def doctor_workspace_websocket(websocket: WebSocket, doctor_id: str):
     summary="Retrieve WebSocket gateway telemetry and Pub/Sub metrics",
 )
-async def get_websocket_metrics() -> WebSocketMetricsResponse:
+async def get_websocket_metrics(
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
+) -> WebSocketMetricsResponse:
     """Returns active sockets count, distinct users, channel subscribers, and message counters."""
     return ws_manager.get_metrics()
 
@@ -194,7 +208,10 @@ async def get_websocket_metrics() -> WebSocketMetricsResponse:
     summary="Publish clinical or administrative event to WebSocket channel",
 )
-async def broadcast_event(request: AdminBroadcastRequest):
+async def broadcast_event(
+    request: AdminBroadcastRequest,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
+):
     """Administrative or internal service trigger to broadcast an event onto a channel."""
```
