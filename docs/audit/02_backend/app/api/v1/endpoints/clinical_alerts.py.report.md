# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/clinical_alerts.py`
- **Subsystem**: Real-Time Clinical Alerts & Lab Panic Values
- **Component**: Diagnostic Observation Evaluation, Alert Publishing & Acknowledgment Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Diagnostic Lab / Clinician / Attacker]
                     │
  ┌──────────────────┼──────────────────┐
  ▼ (POST /publish)  ▼ (POST /evaluate) ▼ (POST /{id}/acknowledge)
[publish_clinical_  [evaluate_lab_     [acknowledge_alert]
 alert]              observation]       │ (UNAUTH ALERT SILENCING)
  │ (UNAUTH ALARM    │                  ▼
  │  POISONING)      ▼                 [clinical_alerts_service.
  ▼                 [clinical_alerts_   acknowledge_alert()]
[clinical_alerts_    service.evaluate]
 service.create()]
```

### Imports & Exports
- **Imports**: `List`, `Optional`, `fastapi` (`APIRouter`, `HTTPException`, `Query`, `status`), `app.core.exceptions`, schemas from `app.schemas.clinical_alerts`, `clinical_alerts_service` from `app.services.clinical_alerts`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/alerts` with tags `["Clinical Alerts & Lab Panic Values"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/clinical_alerts.py` manages real-time emergency clinical alerts and lab panic thresholds:
1. `GET /rules/panic`: Retrieves registered physiological thresholds (e.g. Potassium <2.5 or >6.5 mEq/L, Blood Glucose <40 mg/dL).
2. `POST /evaluate-lab`: Tests an observation against panic boundaries and triggers WebSocket events.
3. `POST /publish`: Publishes critical clinical notifications and panic alerts to clinician workspace channels.
4. `GET /doctor/{doctor_id}` & `/doctor/{doctor_id}/stats`: Feeds descending chronological alerts and unread tallies to the doctor UI.
5. `POST /{alert_id}/acknowledge`: Documents clinical acknowledgement and intervention steps.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Alert Publishing (Emergency Workspace Poisoning)**:
   Lines 57-62 declare `POST /publish`. It lacks any authentication check (`Depends(get_current_user)`). Any external attacker can broadcast fabricated panic values, critical cardiac alarms, and bogus clinical directives to all connected physician dashboards.
2. **Unauthenticated Critical Alert Silencing / Acknowledgment**:
   Lines 129-140 declare `POST /{alert_id}/acknowledge`. It does NOT verify user identity. An unauthorized third party can falsely acknowledge active life-threatening lab panic alerts, clearing alarms from doctor screens before medical personnel intervene (Direct patient safety hazard).
3. **Unauthenticated Clinician Alerts Disclosure**:
   `GET /doctor/{doctor_id}` (lines 69-82) allows anyone knowing a `doctor_id` to read all active and acknowledged alerts, exposing patient names, medical conditions, and critical lab values.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-ALT-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/clinical_alerts.py:57` | `publish_clinical_alert` is unauthenticated, allowing arbitrary external callers to broadcast fake panic alerts to clinician workspaces. |
| `BE-ALT-EP-F02` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/clinical_alerts.py:129` | `acknowledge_alert` lacks authentication, enabling unauthorized parties to dismiss critical lab panic alarms and record fake interventions. |
| `BE-ALT-EP-F03` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/clinical_alerts.py:69` | `get_doctor_alerts` allows unauthenticated inspection of clinician alerts containing patient clinical telemetry. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-ALT-EP-P01`: Require Doctor/Staff Authentication for Alerts

```diff
--- a/backend/app/api/v1/endpoints/clinical_alerts.py
+++ b/backend/app/api/v1/endpoints/clinical_alerts.py
@@ -7,4 +7,6 @@ Provides diagnostic lab panic evaluation, manual/automated alert dispatching,
 from typing import List, Optional
-from fastapi import APIRouter, HTTPException, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.core.exceptions import EntityNotFoundException
@@ -58,2 +60,3 @@ async def publish_clinical_alert(
     request: AlertCreateRequest,
+    current_user: User = Depends(get_current_user),
 ) -> ClinicalAlertResponse:
@@ -131,2 +134,3 @@ async def acknowledge_alert(
     request: AlertAcknowledgeRequest,
+    current_user: User = Depends(get_current_user),
 ) -> ClinicalAlertResponse:
```
