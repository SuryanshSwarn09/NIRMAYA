# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/abdm_m3_hiu.py`
- **Subsystem**: ABDM Milestone 3 (M3) Health Information User (HIU) Data Consumer Engine
- **Component**: Outbound Data Request, Inbound Transfer Ingestion & Longitudinal Records API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
           [Treating Clinician / External HIU Client / Attacker]
                                    │
    ┌───────────────────────────────┼───────────────────────────────┐
    ▼ (POST /request)               ▼ (POST /transfer)              ▼ (GET /records/patient/{id})
[initiate_health_information_...] [inbound_encrypted_transfer...] [get_patient_longitudinal_records]
    │ (NO AUTH)                     │ (NO AUTH)                     │ (CRITICAL UNAUTH PHI LEAK)
    ▼                               ▼                               ▼
[AbdmHIUService.                [AbdmHIUService.                [AbdmHIUService.
 initiate_hi_request()]          process_inbound_transfer()]     aggregate_patient_records()]
    │                               │                               │
    ▼                               ▼                               ▼
[hiu_request_store (RAM)]       [AES-256-GCM Decryption]        [hiu_record_store (RAM)]
```

### Imports & Exports
- **Imports**: `datetime`, `logging`, `typing` (`Any`, `Dict`, `List`, `Optional`), `uuid`, `fastapi` (`APIRouter`, `BackgroundTasks`, `Header`, `HTTPException`, `Query`, `status`), `app.core.exceptions`, schemas from `app.schemas.abdm_m3_hiu` and `app.schemas.abdm_m3_transfer`, services from `app.services.abdm_hiu`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/abdm/m3/hiu` with tags `["ABDM M3 - HIU Data Consumer & Decryption"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/abdm_m3_hiu.py` implements the data consumer side of ABDM Milestone 3:
1. `POST /request`: Initiates an outbound health information request. Generates ephemeral Curve25519 keypair and nonce, stores the session in memory, and formulates the ABDM Gateway payload.
2. `POST /transfer`: Inbound push receiver. Receives encrypted FHIR bundles from a peer HIP, derives symmetric keys via Nonce XOR and ECDH, decrypts records using AES-256-GCM, verifies SHA-256 checksums, and ingests clinical records into the local HIU vault.
3. `GET /records/patient/{patient_id}`: Allows doctors to query all historical medical records (encounters, diagnostic reports, prescriptions, observations) aggregated across care facilities for a patient.
4. `GET /records/transaction/{transaction_id}`: Queries clinical records imported in a specific transaction.
5. `GET /sessions` & `GET /sessions/{transaction_id}`: Lists and inspects active HIU request sessions.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Longitudinal Medical Record Disclosure (Critical PHI Exfiltration)**:
   Lines 118-129 declare `get_patient_longitudinal_records`. It accepts `patient_id: str` from the URL path. Notice that there is ZERO authentication dependency (`current_user: User = Depends(get_current_user)`). Any anonymous user on the public internet can query `GET /api/v1/abdm/m3/hiu/records/patient/{patient_id}` and retrieve all imported longitudinal clinical encounters, diagnostic lab reports, doctor prescriptions, and vital signs of any citizen in the hospital.
2. **Unauthenticated Transaction Record Dump (`get_transaction_records`)**:
   Lines 137-150 expose all clinical bundles imported under a given `transaction_id` without authentication or authorization.
3. **Unauthenticated Outbound HI Request Initiation (`initiate_health_information_request`)**:
   Lines 50-75 accept `HIUDataRequestInitiate` and trigger keypair generation and gateway data pull without verifying that the caller is an authenticated doctor treating the patient.
4. **Session Introspection Exposure**:
   Lines 162-183 allow anonymous inspection of active HIU sessions, exposing patient IDs, consent IDs, public keys, and transaction IDs.
5. **Raw Exception Leakage in 500 Responses**:
   Line 74 leaks `str(e)` on unhandled exceptions during request formulation.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-M3-HIU-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:118` | `get_patient_longitudinal_records` is completely unauthenticated, enabling public exfiltration of decrypted clinical records for arbitrary patients (BOLA / PHI leak). |
| `BE-M3-HIU-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:137` | `get_transaction_records` is unauthenticated, allowing anonymous callers to inspect imported clinical bundles by transaction ID. |
| `BE-M3-HIU-F03` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:50` | `initiate_health_information_request` lacks authentication, allowing arbitrary external callers to trigger outbound clinical data requests. |
| `BE-M3-HIU-F04` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:162,173` | Unauthenticated session inspection endpoints expose active patient IDs, consent IDs, and transaction details. |
| `BE-M3-HIU-F05` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:74` | Raw exception string `str(e)` leaked in HTTP 500 response detail. |
| `BE-M3-HIU-F06` | **S3** | `[PERF]` | `backend/app/api/v1/endpoints/abdm_m3_hiu.py:45` | Missing route-level rate limiting on outbound HIU request formulation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-M3-HIU-P01`: Restrict HIU Endpoints to Authorized Doctors and Admins

```diff
--- a/backend/app/api/v1/endpoints/abdm_m3_hiu.py
+++ b/backend/app/api/v1/endpoints/abdm_m3_hiu.py
@@ -16,7 +16,9 @@ from typing import Any, Dict, List, Optional
 import uuid
 
-from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query, status
+from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.core.exceptions import ValidationException
@@ -52,3 +54,4 @@ async def initiate_health_information_request(
     req: HIUDataRequestInitiate,
+    current_user: User = Depends(get_current_user),
 ) -> Dict[str, Any]:
     """Initiates an outbound health information request for a consented patient."""
@@ -73,3 +76,3 @@ async def initiate_health_information_request(
         logger.error(f"[initiate_health_information_request] Failed: {e}")
-        raise HTTPException(status_code=500, detail=f"Request initiation failed: {str(e)}")
+        raise HTTPException(status_code=500, detail="Health information request initiation failed")
 
@@ -121,3 +124,4 @@ async def get_patient_longitudinal_records(
     patient_id: str,
     transaction_id: Optional[str] = Query(None, description="Optional transaction filter"),
     consent_id: Optional[str] = Query(None, description="Optional consent filter"),
+    current_user: User = Depends(get_current_user),
 ) -> HIUPatientRecordsResponse:
     """Retrieves all historical medical records decrypted and imported for a patient."""
+    if not (getattr(current_user, "is_superuser", False) or getattr(current_user, "role", "") in ("ADMIN", "DOCTOR") or str(getattr(current_user, "id", "")) == patient_id):
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access to patient records")
     return AbdmHIUService.aggregate_patient_records(
```
