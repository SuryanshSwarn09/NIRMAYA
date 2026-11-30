# Codebase Technical Audit Report: api/v1/endpoints/opd_queue.py

**Target File**: `backend/app/api/v1/endpoints/opd_queue.py`  
**Subsystem**: Backend API / OPD Consultation Queue & Triage  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/opd_queue.py` provides 7 REST endpoints for outpatient department (OPD) reception check-in, clinical triage level updates, physician room summoning, lifecycle status transitions (`IN_CONSULTATION`, `COMPLETED`, `ABSENT`, `CANCELLED`), and operational throughput metrics. Even though `Depends` is imported from FastAPI, **zero endpoints enforce authentication (`get_current_user` is absent across all 7 routes)**. Unauthenticated remote callers can inject fake patient check-ins, alter emergency triage urgency levels, forge physician consulting room calls (`queue.called` WebSocket broadcasts), cancel/mark patients absent, and scrape active hospital facility patient queues.

### Architectural Topology & Flow
```
                    [OPD Desk / Triage Nurse / Clinician / Attacker]
                                            │
                                            ▼
                 FastAPI Router (`opd_queue.py`, ZERO AUTHENTICATION)
                                            │
         ┌──────────────────────────────────┼──────────────────────────────────┐
         ▼                                  ▼                                  ▼
[Queue State Mutations]            [Live Queue Scraping]             [Operational Metrics]
 - `POST /check-in`                 - `GET /facility/{id}`            - `GET /facility/{id}/stats`
 - `PUT /{id}/triage`               - `GET /entry/{queue_id}`
 - `POST /{id}/call`
 - `PUT /{id}/status`
         │                                  │                                  │
         └──────────────────────────────────┼──────────────────────────────────┘
                                            ▼
                                  `opd_queue_service`
                                            │
                         In-Memory Queue + WebSocket Broadcaster
```

### Imports and Exports
- **External Imports**: `logging`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends` (unused), `fastapi.Query`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.exceptions.EntityNotFoundException`
  - `app.schemas.opd_queue.OPDQueueEntry`, `OPDQueueResponse`, `QueueCallPatientRequest`, `QueueCheckInRequest`, `QueueStatsResponse`, `QueueStatus`, `QueueStatusUpdateRequest`, `QueueTriageUpdateRequest`
  - `app.services.opd_queue.opd_queue_service`
- **Exposed Routes**:
  - `POST /check-in` -> `check_in_patient`
  - `GET /facility/{facility_id}` -> `get_facility_queue`
  - `GET /entry/{queue_id}` -> `get_queue_entry`
  - `PUT /{queue_id}/triage` -> `update_patient_triage`
  - `POST /{queue_id}/call` -> `call_patient_to_room`
  - `PUT /{queue_id}/status` -> `update_queue_status`
  - `GET /facility/{facility_id}/stats` -> `get_facility_queue_stats`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Patient Check-In & Triage Updates (`check_in_patient`, `update_patient_triage`, lines 34–90)**:
   - `check_in_patient`: Accepts `QueueCheckInRequest` and asynchronously mints a sequential OPD token while emitting a `queue.update` event.
   - `update_patient_triage`: Accepts `QueueTriageUpdateRequest` to elevate or downgrade triage acuity unauthenticated.

2. **Clinician Summon & Status Progression (`call_patient_to_room`, `update_queue_status`, lines 92–118)**:
   - `call_patient_to_room`: Transitions status to `CALLED` and broadcasts room summon announcements via WebSocket.
   - `update_queue_status`: Moves entries through terminal states (`IN_CONSULTATION`, `COMPLETED`, `ABSENT`, `CANCELLED`).

3. **Queue Roster & Throughput Telemetry (`get_facility_queue`, `get_queue_entry`, `get_facility_queue_stats`, lines 45–76, 120–128)**:
   - Synchronous `def` handlers querying `opd_queue_service` for sorted clinic rosters, single queue entries, and wait-time stats across any `facility_id` or `doctor_id`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clinical Queue State Integrity & Staff Authorization
- **Requirement**: Triage classification changes, patient summoning, and status cancellations must be restricted strictly to authenticated facility reception/nursing staff, treating clinicians, or administrators (`UserRole.DOCTOR`, `UserRole.ADMIN`, or staff roles) scoped to their assigned facility.
- **Implementation State**: Lines 34–118 lack authentication completely, enabling any attacker to trigger spoofed WebSocket announcements, downgrade emergency patients in triage, or mark waiting patients as `CANCELLED`.

### 2. Invariant: Waiting-Room PHI/PII Confidentiality
- **Requirement**: Facility patient rosters and individual queue entries contain patient identifiers, triage statuses, and treating doctor mappings; unauthenticated HTTP clients must not be permitted to enumerate live hospital queues.
- **Implementation State**: `get_facility_queue` (lines 45–62) and `get_queue_entry` (lines 64–76) execute anonymously.

### 3. Invariant: Async Route Consistency & Unused Symbols
- **Requirement**: Mixed `async def` and synchronous `def` handlers on the same memory-backed router cause inconsistent threadpool scheduling, and unused imports (`Depends`, `logger`) should be removed or wired properly.
- **Implementation State**: Lines 14 and 29 import `Depends` and instantiate `logger` without using either anywhere in the module, while read routes (lines 51, 70, 126) are synchronous `def` beside `async def` mutation routes.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-OPDQ-EP-F01` | **S1** | `[SEC]` | `opd_queue.py:34-43,78-118` | `check_in_patient`, `update_patient_triage`, `call_patient_to_room`, and `update_queue_status` lack user authentication, allowing unauthenticated attackers to manipulate hospital triage priorities, forge room summons, and cancel patient visits. |
| `BE-OPDQ-EP-F02` | **S1** | `[SEC]` | `opd_queue.py:45-76` | `get_facility_queue` and `get_queue_entry` lack authentication, exposing active patient queues, triage severity levels, and physician assignments to anonymous scraping. |
| `BE-OPDQ-EP-F03` | **S2** | `[SEC]` | `opd_queue.py:120-128` | `get_facility_queue_stats` discloses hospital OPD throughput, queue lengths, and average wait-time telemetry without authentication. |
| `BE-OPDQ-EP-F04` | **S3** | `[QUAL]` | `opd_queue.py:14,29,51,70,126` | Retains unused `Depends` import and unreferenced `logger` instance, and mixes synchronous `def` threadpool handlers with `async def` coroutines. |
| `BE-OPDQ-EP-F05` | **S4** | `[DOC]` | `opd_queue.py:1-9` | Missing documentation on anonymized kiosk token display rules (withholding patient PII on public waiting-room screens). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Authentication & Clinical Staff RBAC Across OPD Queue Router (`BE-OPDQ-EP-F01`, `BE-OPDQ-EP-F02`, `BE-OPDQ-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/opd_queue.py
+++ b/backend/app/api/v1/endpoints/opd_queue.py
@@ -13,6 +13,9 @@ from typing import Optional
 
 from fastapi import APIRouter, Depends, Query, status
 
+from app.core.dependencies import get_current_user, require_roles
+from app.models.enums import UserRole
+from app.models.user import User
 from app.core.exceptions import EntityNotFoundException
 from app.schemas.opd_queue import (
     OPDQueueEntry,
@@ -28,7 +31,9 @@ from app.services.opd_queue import opd_queue_service
 
 logger = logging.getLogger("nirmaya.queue.api")
 
-router = APIRouter()
+router = APIRouter(
+    dependencies=[Depends(get_current_user)],
+)
 
 
 @router.post(
@@ -81,6 +86,7 @@ router = APIRouter()
 async def update_patient_triage(
     queue_id: str,
     request: QueueTriageUpdateRequest,
+    current_user: User = Depends(require_roles([UserRole.DOCTOR, UserRole.ADMIN])),
 ) -> OPDQueueEntry:
     """Updates triage level and broadcasts real-time queue.update event."""
@@ -95,6 +101,7 @@ async def update_patient_triage(
 async def call_patient_to_room(
     queue_id: str,
     request: QueueCallPatientRequest,
+    current_user: User = Depends(require_roles([UserRole.DOCTOR, UserRole.ADMIN])),
 ) -> OPDQueueEntry:
@@ -109,6 +116,7 @@ async def call_patient_to_room(
 async def update_queue_status(
     queue_id: str,
     request: QueueStatusUpdateRequest,
+    current_user: User = Depends(require_roles([UserRole.DOCTOR, UserRole.ADMIN])),
 ) -> OPDQueueEntry:
```
