# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/abdm_m3_transfer.py`
- **Subsystem**: ABDM Milestone 3 (M3) Encrypted Health Data Transfer Pipeline
- **Component**: Data Packaging, AES-256-GCM Encryption & Dispatch Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
           [ABDM Gateway / Third-Party HIU / Attacker]
                                │
    ┌───────────────────────────┼───────────────────────────┐
    ▼ (POST /push)              ▼ (POST /encrypt & /decrypt)▼ (GET /history)
[trigger_encrypted_data_...]  [direct_encrypt / decrypt]  [get_transfer_history]
    │ (UNAUTHENTICATED)         │ (UNAUTH CRYPTO ORACLE)    │ (UNAUTH AUDIT DUMP)
    ▼                           ▼                           ▼
[AbdmTransferService.         [AbdmTransferService.       [transfer_audit_store.
 execute_data_transfer()]      encrypt/decrypt_payload()]  get_records()]
                                │
               ┌────────────────┴────────────────┐
               ▼ (Orphaned / Unmounted)          ▼ (Mounted in router.py)
      [gateway_router (DEAD CODE)]      [router: /api/v1/abdm/m3/transfer]
      (/health-information/transfer)   (/push, /encrypt, /decrypt, /history)
```

### Imports & Exports
- **Imports**: `datetime`, `logging`, `typing` (`Any`, `Dict`, `List`, `Optional`), `uuid`, `fastapi` (`APIRouter`, `BackgroundTasks`, `Header`, `HTTPException`, `Query`, `status`), `app.core.exceptions`, schemas from `app.schemas.abdm_m3_transfer`, services from `app.services.abdm_transfer` and `app.services.abdm_hiu`.
- **Exports**: `router: APIRouter()`, `gateway_router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounts `router` at `/abdm/m3/transfer`; fails to mount `gateway_router`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/abdm_m3_transfer.py` coordinates the transport pipeline for encrypted clinical records:
1. `gateway_router`: Defines endpoints for inbound transfers (`/health-information/transfer`) and transfer status notifications (`/health-information/notify`).
2. `router`: Exposes internal management endpoints:
   - `POST /push`: Takes a `transactionId`, packages active clinical encounter records into FHIR R4 document bundles, encrypts them using the session's AES-256-GCM derived key, and pushes them to the HIU's callback URL.
   - `POST /encrypt` & `POST /decrypt`: Direct debugging/testing utilities for AES-256-GCM authenticated encryption/decryption.
   - `GET /history`: Queries circular audit history of recent transfers.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unmounted Gateway Router (Architectural Dead Code)**:
   Like `abdm_m3_crypto.py`, this module instantiates `gateway_router = APIRouter()` at line 44 with webhook routes `/health-information/transfer` and `/health-information/notify`. However, `app/api/v1/router.py` (lines 24 and 73) only mounts `abdm_m3_transfer.router`. `gateway_router` is NEVER registered with FastAPI! As a result, the official ABDM Gateway cannot push inbound data transfers or transfer acknowledgments to this server when operating in HIU mode.
2. **Unauthenticated Data Transfer Dispatch Trigger (`trigger_encrypted_data_transfer`)**:
   Lines 139-155 expose `POST /push` without authentication. Any caller who supplies an active `transactionId` can prematurely trigger data extraction, encryption, and network dispatch.
3. **Unauthenticated Symmetric Encryption/Decryption Oracles**:
   Lines 158-212 provide direct encryption and decryption endpoints without requiring a valid session or authentication token. Additionally, lines 183 and 211 leak internal exception strings (`str(e)`).
4. **Unauthenticated Audit Log Disclosure (`get_transfer_history`)**:
   Lines 215-223 expose transfer records, consent IDs, transaction IDs, and counts of transferred records to unauthenticated clients.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-M3-TRF-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_transfer.py:139` | `trigger_encrypted_data_transfer` is unauthenticated, allowing remote attackers to trigger PHI packaging and external dispatch. |
| `BE-M3-TRF-F02` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/abdm_m3_transfer.py:44,52-126` | `gateway_router` is defined but unmounted in `router.py`, leaving NHA inbound data transfer and notification endpoints dead code. |
| `BE-M3-TRF-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_transfer.py:158-212` | Public AES-256-GCM encryption/decryption utilities act as unauthenticated cryptographic oracles and leak raw exception strings. |
| `BE-M3-TRF-F04` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_transfer.py:215-222` | `get_transfer_history` exposes transfer transaction records and consent IDs without authentication. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-M3-TRF-P01`: Restrict Transfer Push & History Endpoints

```diff
--- a/backend/app/api/v1/endpoints/abdm_m3_transfer.py
+++ b/backend/app/api/v1/endpoints/abdm_m3_transfer.py
@@ -18,7 +18,9 @@ from typing import Any, Dict, List, Optional
 import uuid
 
-from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query, status
+from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.core.exceptions import ValidationException
@@ -141,4 +143,5 @@ async def trigger_encrypted_data_transfer(
     req: TransferTriggerRequest,
     background_tasks: BackgroundTasks,
+    current_user: User = Depends(get_current_user),
 ) -> DataTransferPushResponse:
     """Manually triggers health data packaging, encryption, and dispatch."""
@@ -219,3 +222,5 @@ async def direct_decrypt_utility(
-async def get_transfer_history() -> List[TransferAuditRecord]:
+async def get_transfer_history(
+    current_user: User = Depends(get_current_user),
+) -> List[TransferAuditRecord]:
     """Retrieves circular audit records of recent data transfers."""
```
