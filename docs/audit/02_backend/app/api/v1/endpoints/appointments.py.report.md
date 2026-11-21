# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/appointments.py`
- **Subsystem**: Clinical Appointment & Encounter Lifecycle Management
- **Component**: Appointment Booking, FHIR Export & ABDM Consent Linkage API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
           [Patient / Treating Doctor / Administrator]
                               │
    ┌──────────────────────────┼──────────────────────────┐
    ▼ (POST /)                 ▼ (GET /{id}/fhir-bundle)  ▼ (POST /{id}/abdm/link-consent)
[create_appointment]         [get_encounter_bundle_...] [link_abdm_consent]
    │                          │                          │
    ▼                          ▼                          ▼
[appointment_service.        [to_fhir_encounter_bundle()] [to_abdm_health_information_
 book_appointment()]                                       artifact()]
    │                          │                          │
    └──────────────────────────┼──────────────────────────┘
                               ▼
                   [PostgreSQL DB (AsyncSession)]
```

### Imports & Exports
- **Imports**: `datetime`, `List`, `Optional`, `fastapi` (`APIRouter`, `Body`, `Depends`, `Query`, `status`), `sqlalchemy.ext.asyncio` (`AsyncSession`), `app.core.dependencies` (`get_current_user`), `app.core.exceptions`, `app.fhir` transformers and schemas, models from `app.models`, schemas from `app.schemas.appointment` and `app.schemas.common`, services from `app.services`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/appointments` with tags `["Clinical Appointments"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/appointments.py` manages clinical consultations:
1. Lifecycle Management:
   - `POST /`: Books consultation appointments, verifying active `PatientProfile`.
   - `GET /`: Lists paginated appointments filtered by user role (`PATIENT` vs `DOCTOR` vs `ADMIN`).
   - `GET /{appointment_id}`: Retrieves appointment details enforcing participant authorization via `_verify_appointment_access`.
   - `PATCH /{appointment_id}/status`: Transitions appointment lifecycle status (scheduled, confirmed, completed, cancelled), restricting patient transitions to cancellations only.
2. HL7 FHIR Release 4 & ABDM Interoperability:
   - `GET /{appointment_id}/fhir`: Serializes appointment into FHIR R4 `Appointment`.
   - `GET /{appointment_id}/encounter`: Serializes into FHIR R4 `Encounter`.
   - `GET /{appointment_id}/fhir-bundle`: Serializes into a FHIR R4 Collection `Bundle`.
   - `POST /{appointment_id}/abdm/link-consent`: Links ABDM CareContext and generates a signed Health Information artifact.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Relational Corruption in Admin Appointment Booking (`create_appointment`)**:
   Lines 68-76 contain a serious relational integrity flaw:
   ```python
   patient = await patient_service.get_patient_by_user_id(db, current_user.id)
   if not patient and current_user.role != UserRole.ADMIN:
       raise AppException(...)
   patient_id = patient.id if patient else payload.doctor_id  # Fallback if admin
   ```
   If an administrator books an appointment on behalf of the hospital and does not possess a patient vault profile, the code sets `patient_id = payload.doctor_id`! It assigns the treating doctor's profile ID as the patient ID in the appointment record. The doctor is thus recorded as treating themselves, corrupting historical patient rosters and billing records.
2. **Hardcoded Fallback Facility Identifier in Consent Linkage**:
   Line 342: `hip_id = payload.hip_id if payload else "IN010000001"`. Using a static fallback string bypasses institutional registry configuration and breaks multi-hospital deployments.
3. **Missing State Machine Validation on Status Transition**:
   In `update_status` (lines 209-245), although role checks exist, there is no validation of the status transition graph (e.g. allowing transitions from `CANCELLED` directly to `COMPLETED`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-APPT-EP-F01` | **S1** | `[QUAL]` | `backend/app/api/v1/endpoints/appointments.py:76` | `create_appointment` assigns `payload.doctor_id` as `patient_id` fallback when booked by an administrator without a patient profile, corrupting relational integrity. |
| `BE-APPT-EP-F02` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/appointments.py:342` | `link_abdm_consent` falls back to hardcoded HIP ID `"IN010000001"`, breaking multi-facility dynamic resolution. |
| `BE-APPT-EP-F03` | **S2** | `[QUAL]` | `backend/app/api/v1/endpoints/appointments.py:209-245` | `update_status` lacks state transition validation, allowing invalid lifecycle jumps. |
| `BE-APPT-EP-F04` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/appointments.py:41-50` | `_verify_appointment_access` potential `NoneType` attribute access if appointment relationships are unpopulated. |
| `BE-APPT-EP-F05` | **S4** | `[DOC]` | `backend/app/api/v1/endpoints/appointments.py:1` | Missing NRCeS India extension and HL7 FHIR encounter profile documentation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-APPT-EP-P01`: Eliminate Doctor ID Fallback and Enforce Patient ID Requirement

```diff
--- a/backend/app/api/v1/endpoints/appointments.py
+++ b/backend/app/api/v1/endpoints/appointments.py
@@ -68,9 +68,10 @@ async def create_appointment(
     patient = await patient_service.get_patient_by_user_id(db, current_user.id)
-    if not patient and current_user.role != UserRole.ADMIN:
+    if not patient:
         raise AppException(
-            message="Authenticated user does not have an active patient vault profile",
+            message="Appointment booking requires an active patient vault profile",
             error_code="PATIENT_PROFILE_REQUIRED",
             status_code=400,
         )
 
-    patient_id = patient.id if patient else payload.doctor_id  # Fallback if admin
+    patient_id = patient.id
     appt = await appointment_service.book_appointment(
```
