# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/citizen_portal.py`
- **Subsystem**: Strict 3-Tile Citizen Portal Subsystem
- **Component**: Aggregated Health ID, Active Medicines & Doctor Visits Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
           [Citizen / Mobile Client / Attacker]
                             │
    ┌────────────────────────┼────────────────────────┐
    ▼ (GET /tiles)           ▼ (GET /medicines)       ▼ (GET /visits)
[get_citizen_three_tiles]  [get_active_medicines]   [get_past_visits]
    │ (CRITICAL UNAUTH       │ (CRITICAL UNAUTH       │ (CRITICAL UNAUTH
    │  BOLA / PHI EXFIL)     │  MEDICATION DUMP)      │  CONSULTATION DUMP)
    ▼                        ▼                        ▼
[citizen_portal_service  [citizen_portal_service  [citizen_portal_service
 .get_citizen_tiles()]    .get_active_meds()]      .get_past_visits()]
```

### Imports & Exports
- **Imports**: `List`, `Optional`, `fastapi` (`APIRouter`, `Query`, `status`), schemas from `app.schemas.common` and `app.schemas.citizen_portal`, `citizen_portal_service` from `app.services.citizen_portal_service`.
- **Exports**: `router: APIRouter(prefix="/patient/citizen-portal")`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at root with tags `["Strict 3-Tile Citizen Portal"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/citizen_portal.py` provides the API backing NIRMAYA's CoWIN/DigiLocker-inspired 3-tile citizen mobile view:
1. `GET /tiles`: Aggregates Tile 1 (Health ID), Tile 2 (Active Medicines), and Tile 3 (Doctor Visits & Lab Reports).
2. `GET /qr-token`: Generates a high-contrast OPD counter check-in QR token.
3. `GET /medicines`: Retrieves plain-language active medication instructions.
4. `GET /visits`: Returns chronological doctor consultations, diagnoses, and discharge reports.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Public PHI Exfiltration (Critical BOLA / IDOR)**:
   All four endpoints (`/tiles`, `/qr-token`, `/medicines`, `/visits`) accept `patient_id: str = Query(default="pat-arun-kumar-01", ...)` without ANY authentication dependency (`Depends(get_current_user)`). Any anonymous entity on the internet can supply any citizen's `patient_id` and download their complete clinical profile, active prescriptions, doctor consultation notes, and diagnostic records.
2. **Predictable Default Patient ID**:
   Using `pat-arun-kumar-01` as a default parameter means any script probing the endpoint without arguments immediately receives live sensitive mock or production citizen data.
3. **Unauthenticated OPD Check-In QR Generation**:
   `GET /qr-token` allows unauthenticated clients to generate valid OPD registration QR codes for any patient ID.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-CIT-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/citizen_portal.py:33` | `get_citizen_three_tiles` is unauthenticated, allowing public exfiltration of complete patient clinical and identity profiles via query parameter (Critical BOLA / IDOR). |
| `BE-CIT-EP-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/citizen_portal.py:83` | `get_active_medicines` allows unauthenticated callers to dump active medication schedules for arbitrary patients. |
| `BE-CIT-EP-F03` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/citizen_portal.py:104` | `get_past_visits` allows unauthenticated callers to dump clinical consultation histories and diagnostic reports. |
| `BE-CIT-EP-F04` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/citizen_portal.py:54` | `get_hospital_checkin_qr` allows unauthenticated generation of OPD counter check-in tokens. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-CIT-EP-P01`: Restrict Citizen Portal Access to Profile Owners

```diff
--- a/backend/app/api/v1/endpoints/citizen_portal.py
+++ b/backend/app/api/v1/endpoints/citizen_portal.py
@@ -10,3 +10,5 @@ from typing import List, Optional
-from fastapi import APIRouter, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
@@ -34,4 +36,5 @@ router = APIRouter(prefix="/patient/citizen-portal", tags=["Strict 3-Tile Citize
-async def get_citizen_three_tiles(
-    patient_id: str = Query(
-        default="pat-arun-kumar-01",
-        description="Patient Profile UUID or dependent context identifier",
-    ),
+async def get_citizen_three_tiles(
+    patient_id: str = Query(description="Patient Profile UUID or dependent context identifier"),
+    current_user: User = Depends(get_current_user),
 ) -> APIResponse[CitizenThreeTileResponse]:
     """Retrieve full 3-tile payload for primary adult or dependent profile."""
+    if str(getattr(current_user, "id", "")) != patient_id and not getattr(current_user, "is_superuser", False) and getattr(current_user, "role", "") != "ADMIN":
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized access to patient portal")
```
