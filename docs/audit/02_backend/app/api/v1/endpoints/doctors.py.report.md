# Codebase Technical Audit Report: api/v1/endpoints/doctors.py

**Target File**: `backend/app/api/v1/endpoints/doctors.py`  
**Subsystem**: Backend API / Doctor Directory, Credentialing & Consultation Slots  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/doctors.py` implements the clinician directory, credentialing profile management, ABDM Healthcare Professional Registry (HPR) resolution, medical registration lookup, and consultation slot engine management (generation, holding, and releasing). It provides rich practitioner features and enforces role verification across registration and update workflows. However, critical vulnerabilities exist: `delete_doctor` executes a permanent hard deletion of the clinician profile, corrupting relational integrity with past encounters, appointments, and signed prescriptions; `get_slots` lacks authentication, enabling arbitrary scraping of clinician schedules; and in `hold_doctor_slot`, an administrator reserve action falls back to `current_user.id` (an admin UUID) rather than an active patient profile UUID, causing foreign key errors during checkout.

### Architectural Topology & Flow
```
                         [Practitioner / Patient / Admin]
                                        │
                                        ▼
             FastAPI Router (`/doctors` / `/{doctor_id}/slots`)
                                        │
        ┌───────────────────────────────┴───────────────────────────────┐
        ▼                               ▼                               ▼
[Doctor Directory & CRUD]      [Specialized Identifiers]      [Slot Engine Operations]
  - Create (`POST /`)            - ABDM HPR (`/by-hpr/{id}`)    - Query Slots (`GET /slots`)
  - List & Filter (`GET /`)      - Medical Council Registration - Generate (`POST /generate`)
  - Update (`PUT /{id}`)           (`/by-reg/{reg_no}`)         - Hold Slot (`POST /hold`)
  - Hard Delete (`DELETE /{id}`)                                - Release Slot (`POST /release`)
        │                               │                               │
        └───────────────────────┬───────┴───────────────────────────────┘
                                ▼
                    AsyncSession (`get_db`)
                                │
             `doctor_service` & `slot_engine` Services
                                │
                    PostgreSQL (`doctor_profiles`, `consultation_slots`)
```

### Imports and Exports
- **External Imports**: `datetime.date`, `datetime.datetime`, `datetime.timezone`, `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.Body`, `fastapi.Depends`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`, `verify_doctor_modification_access`
  - `app.core.exceptions.AppException`, `EntityNotFoundException`, `PermissionDeniedException`
  - `app.db.session.get_db`
  - `app.models.enums.MedicalSpecialty`, `SlotStatus`, `UserRole`
  - `app.models.user.User`
  - `app.schemas.appointment.DoctorSlotResponse`, `SlotGenerateRequest`, `SlotGenerateResult`, `SlotHoldRequest`, `SlotHoldResponse`, `SlotReleaseResponse`
  - `app.schemas.common.APIResponse`, `PaginatedResponse`, `PaginationMeta`
  - `app.schemas.doctor.DoctorProfileCreate`, `DoctorProfileResponse`, `DoctorProfileUpdate`
  - `app.services.doctor`, `app.services.patient`, `app.services.slot_engine`
- **Exposed Routes**:
  - `POST /` -> `create_doctor`
  - `GET /` -> `get_doctors`
  - `GET /by-hpr/{hpr_id}` -> `get_doctor_by_hpr_identifier`
  - `GET /by-reg/{registration_number}` -> `get_doctor_by_reg_number`
  - `GET /{doctor_id}` -> `get_doctor`
  - `PUT /{doctor_id}` -> `update_doctor`
  - `DELETE /{doctor_id}` -> `delete_doctor`
  - `GET /{doctor_id}/slots` -> `get_slots`
  - `POST /{doctor_id}/slots/generate` -> `generate_slots`
  - `POST /{doctor_id}/slots/{slot_id}/hold` -> `hold_doctor_slot`
  - `POST /{doctor_id}/slots/{slot_id}/release` -> `release_doctor_slot_hold`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Doctor Profile Management (`create_doctor`, `get_doctors`, `update_doctor`, `delete_doctor`)**:
   - `create_doctor`: Validates that `current_user.role in (DOCTOR, ADMIN)`. Prevents non-admins from creating profiles for other user IDs. Invokes `doctor_service.create_doctor_profile`.
   - `get_doctors`: Requires authenticated user. Supports complex searching and filtering across specialty, teleconsultation availability, fee range, and keyword queries with pagination.
   - `update_doctor`: Invokes `verify_doctor_modification_access` to ensure only the profile owner or an administrator can update credentials or consultation fees.
   - `delete_doctor`: Authenticated via `verify_doctor_modification_access`. Directly calls `doctor_service.delete_doctor_profile(db, doctor_id)` which deletes the record from the database.

2. **Practitioner Identifier Resolution (`get_doctor_by_hpr_identifier`, `get_doctor_by_reg_number`)**:
   - Allows lookups by ABDM `@hpr.abdm` handle or State/National Medical Council registration number.

3. **Consultation Slot Lifecycle (`get_slots`, `generate_slots`, `hold_doctor_slot`, `release_doctor_slot_hold`)**:
   - `get_slots`: Takes date bounds and slot status. Calls `slot_engine.get_doctor_slots`. Lacks `Depends(get_current_user)`, leaving it publicly scrapeable.
   - `generate_slots`: Verified by `verify_doctor_modification_access`. Invokes `slot_engine.generate_slots_for_doctor` to create discrete slots.
   - `hold_doctor_slot`: Verifies that the caller has an active patient profile (unless admin). Places a temporary hold lock (default 10 mins) on a slot.
   - `release_doctor_slot_hold`: Releases the temporary hold lock and transitions slot status back to available.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clinical Practitioner Immutability & Audit Integrity
- **Requirement**: In accordance with medical record retention regulations, doctor profiles associated with historical clinical consultations, diagnoses, and signed prescriptions must never be permanently deleted from database storage.
- **Implementation State**: `delete_doctor` (lines 220–232) executes `await doctor_service.delete_doctor_profile(db, doctor_id)`. A permanent SQL `DELETE` violates referential integrity or triggers foreign key cascading deletions on clinical encounters and diagnostic reports.

### 2. Invariant: Availability Schedule Scraping Protection
- **Requirement**: Clinician availability rosters, consultation pricing, and teleconsultation readiness should be protected by authentication or aggressive rate-limiting to prevent scraping and competitor surveillance.
- **Implementation State**: `get_slots` (lines 240–268) completely omits `Depends(get_current_user)`.

### 3. Invariant: Patient Identification Symmetry in Slot Reservation
- **Requirement**: The `held_by_patient_id` foreign key must strictly reference a valid `PatientProfile.id`.
- **Implementation State**: In `hold_doctor_slot` (line 315), `patient_id = patient.id if patient else current_user.id`. When an admin user tests or holds a slot without having a corresponding `patient_profile`, `current_user.id` is passed, which points to the `users` table rather than `patient_profiles`, resulting in database integrity errors.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-DOC-EP-F01` | **S1** | `[SEC]` | `doctors.py:214-232` | `delete_doctor` hard deletes doctor profiles from the database, corrupting relational integrity with past encounters, appointments, and signed prescriptions. |
| `BE-DOC-EP-F02` | **S2** | `[SEC]` | `doctors.py:240-268` | `get_slots` lacks authentication, allowing anonymous callers to scrape doctor availability rosters and teleconsultation schedules. |
| `BE-DOC-EP-F03` | **S2** | `[QUAL]` | `doctors.py:307-315` | In `hold_doctor_slot`, if admin holds a slot, `patient_id` falls back to `current_user.id` which is not a valid `PatientProfile` UUID, causing foreign key failures in downstream booking. |
| `BE-DOC-EP-F04` | **S3** | `[PERF]` | `doctors.py:83-118` | `get_doctors` performs multi-column `ilike` substring searches without trigram indexing on large physician directories. |
| `BE-DOC-EP-F05` | **S4** | `[DOC]` | `doctors.py:45` | Docstring references ABDM HPR identifier without documenting NMC National Medical Register (NMR) migration guidelines. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Soft-Deletion & Deactivation for Doctor Profiles (`BE-DOC-EP-F01`)
```diff
--- a/backend/app/api/v1/endpoints/doctors.py
+++ b/backend/app/api/v1/endpoints/doctors.py
@@ -224,7 +224,11 @@ async def delete_doctor(
     db: AsyncSession = Depends(get_db),
 ) -> APIResponse[dict]:
     """Delete doctor profile by ID enforcing owner or administrator authorization."""
     await verify_doctor_modification_access(doctor_id=doctor_id, current_user=current_user, db=db)
-    await doctor_service.delete_doctor_profile(db, doctor_id)
+    # Soft-delete: mark inactive to preserve historical consultation links
+    await doctor_service.deactivate_doctor_profile(
+        db=db,
+        doctor_id=doctor_id,
+    )
     return APIResponse(
         message="Doctor profile deleted successfully",
```

### Patch 2: Enforce Authentication on Slot Discovery (`BE-DOC-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/doctors.py
+++ b/backend/app/api/v1/endpoints/doctors.py
@@ -252,6 +252,7 @@ async def get_slots(
     slot_status: Optional[SlotStatus] = Query(None, description="Filter by slot status (e.g. available, booked)"),
     is_teleconsult: Optional[bool] = Query(None, description="Filter by teleconsultation readiness"),
     db: AsyncSession = Depends(get_db),
+    current_user: User = Depends(get_current_user),
 ) -> APIResponse[List[DoctorSlotResponse]]:
     """Retrieve consultation slots for a doctor with optional status and temporal filtering."""
     slots = await slot_engine.get_doctor_slots(
```
