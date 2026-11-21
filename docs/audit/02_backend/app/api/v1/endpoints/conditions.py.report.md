# Codebase Technical Audit Report: api/v1/endpoints/conditions.py

**Target File**: `backend/app/api/v1/endpoints/conditions.py`  
**Subsystem**: Backend API / Clinical Conditions & Problem Lists  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/conditions.py` provides the RESTful API surface for managing longitudinal patient condition problem lists, chronic disease tracking, and bidirectional HL7 FHIR Release 4 `Condition` resource serialization. It enforces role-based access control (RBAC) across patient self-reporting, doctor diagnostic recording, and administrator oversight. However, the module exhibits significant security vulnerabilities: `delete_condition_entry` executes a hard database deletion without maintaining a tombstone or retention audit trail (violating clinical data governance standards), patient self-reporting permits unvetted updates to clinical and verification statuses without clinician attestation, and read-access controls allow any authenticated doctor to query any patient's longitudinal problem list without an established clinical encounter or consent artifact.

### Architectural Topology & Flow
```
                           [Client / EMR / EHR / Citizen]
                                         │
                                         ▼
                     FastAPI Router (`/api/v1/conditions`, `/api/v1/patients/{id}/conditions`)
                                         │
                   ┌─────────────────────┴──────────────────────┐
                   │ Authenticated Session (`get_current_user`) │
                   └─────────────────────┬──────────────────────┘
                                         │
         ┌───────────────────────────────┼───────────────────────────────┐
         ▼                               ▼                               ▼
[_verify_condition_read_access] [_verify_condition_write_access]   [FHIR R4 Serialization]
   - Patient Self-Check            - Doctor User ID Lookup            - `to_fhir_condition`
   - Doctor / Admin Bypass         - Patient Self-Report Check        - SNOMED CT / ICD-10 Codings
         │                               │                               │
         └───────────────────────┬───────┴───────────────────────────────┘
                                 ▼
                     AsyncSession (`get_db`)
                                 │
                     Condition Service Layer
                                 │
                     PostgreSQL Database (`clinical_conditions`)
```

### Imports and Exports
- **External Imports**: `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`
  - `app.core.exceptions.EntityNotFoundException`, `PermissionDeniedException`
  - `app.db.session.get_db`
  - `app.fhir.FHIRCondition`, `to_fhir_condition`
  - `app.models.condition.ClinicalCondition`
  - `app.models.doctor.DoctorProfile`
  - `app.models.enums.ClinicalStatus`, `ConditionCategory`, `ConditionSeverity`, `UserRole`, `VerificationStatus`
  - `app.models.patient.PatientProfile`
  - `app.models.user.User`
  - `app.schemas.common.APIResponse`, `PaginatedResponse`, `PaginationMeta`
  - `app.schemas.condition.ConditionCreate`, `ConditionFilter`, `ConditionResponse`, `ConditionUpdate`
  - `app.services.condition` (`condition_service`), `doctor` (`doctor_service`), `patient` (`patient_service`)
- **Exposed Routes**:
  - `POST /patients/{patient_id}/conditions` -> `record_patient_condition`
  - `GET /patients/{patient_id}/conditions` -> `list_patient_problem_list`
  - `GET /conditions/{condition_id}` -> `get_condition`
  - `PATCH /conditions/{condition_id}` -> `update_condition_status`
  - `GET /conditions/{condition_id}/fhir` -> `get_condition_fhir`
  - `DELETE /conditions/{condition_id}` -> `delete_condition_entry`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Authorization Gatekeepers (`_verify_condition_read_access`, `_verify_condition_write_access`)**:
   - `_verify_condition_read_access`: Checks if `current_user.role` is `ADMIN` or `DOCTOR`. If so, access is granted unconditionally. Otherwise, it verifies if `patient.user_id == current_user.id`. If not matching, it raises `PermissionDeniedException`.
   - `_verify_condition_write_access`: Admin users bypass checks. If the user is a `DOCTOR`, it retrieves their `doctor_id` via `doctor_service.get_doctor_by_user_id`. If the user is the patient themselves (`patient.user_id == current_user.id`), it allows writing but returns `None` as the recording doctor ID. Any other role triggers `PermissionDeniedException`.

2. **Recording Clinical Conditions (`record_patient_condition`)**:
   - Accepts a `patient_id` path parameter and a `ConditionCreate` schema payload.
   - Verifies write access via `_verify_condition_write_access`, obtaining the optional `recorder_doctor_id`.
   - Invokes `condition_service.record_condition` to persist the record in the database.
   - Refetches the complete record with relationships eagerly loaded (`get_condition_by_id`) and returns a standard `APIResponse[ConditionResponse]`.

3. **Querying Problem Lists (`list_patient_problem_list`)**:
   - Accepts query filters: `clinical_status`, `verification_status`, `category`, `severity`, `encounter_id`, along with `page` and `limit`.
   - Verifies read access via `_verify_condition_read_access`.
   - Queries `condition_service.list_patient_conditions` with offset pagination (`skip = (page - 1) * limit`).
   - Packages the conditions into a standardized `PaginatedResponse[ConditionResponse]` with total count and calculated page metadata.

4. **Condition Retrieval & Status Updates (`get_condition`, `update_condition_status`)**:
   - `get_condition`: Fetches condition by UUID. Validates entity existence, verifies read access against `condition.patient_id`, and returns the validated schema.
   - `update_condition_status`: Validates existence, verifies write access against `condition.patient_id`, passes `ConditionUpdate` payload to `condition_service.update_condition`, refetches, and returns the updated model.

5. **FHIR R4 Resource Export (`get_condition_fhir`)**:
   - Looks up condition by UUID, verifies read access against patient ID, and invokes `to_fhir_condition(condition)` to transform the internal model into an HL7 FHIR Release 4 `Condition` resource.

6. **Condition Deletion (`delete_condition_entry`)**:
   - Validates existence. Enforces that only users with `ADMIN` or `DOCTOR` roles can execute deletions.
   - Calls `condition_service.delete_condition`, permanently removing the record from the database.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clinical History Immutability & Audit Retention
- **Requirement**: Clinical observations and diagnosed conditions in an EHR must never be permanently deleted from database storage without leaving an audit trail, retention marker, or soft-deleted tombstone (`entered_in_error`).
- **Implementation State**: `delete_condition_entry` (lines 263–283) performs a permanent SQL `DELETE` via `condition_service.delete_condition`. This permanently removes historical medical data, violating ISO 27799 and ABDM EHR data retention standards.

### 2. Invariant: Therapeutic Relationship Access Control
- **Requirement**: Clinicians should only access patient medical problem lists when a valid therapeutic relationship, active OPD encounter, or verified ABDM consent artifact exists.
- **Implementation State**: `_verify_condition_read_access` (lines 39–56) grants unconditional access if `current_user.role in (UserRole.ADMIN, UserRole.DOCTOR)`. Any registered doctor on the platform can enumerate and read the complete medical problem list of any patient in the country by guessing or querying their UUID.

### 3. Invariant: Verification Status Integrity (Self-Reporting vs Clinician Confirmation)
- **Requirement**: A patient self-reporting a condition should not be able to mark it as `CONFIRMED` or modify `verification_status` without a clinician's cryptographic sign-off.
- **Implementation State**: `update_condition_status` (lines 209–235) allows the patient (since `_verify_condition_write_access` passes for `patient.user_id == current_user.id`) to pass any `ConditionUpdate` payload, which can overwrite `verification_status` or `clinical_status` without review.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-CND-EP-F01` | **S1** | `[SEC]` | `conditions.py:263-283` | `delete_condition_entry` performs irreversible hard delete of clinical records without soft-delete tombstone, violating medical record retention and audit invariants. |
| `BE-CND-EP-F02` | **S2** | `[SEC]` | `conditions.py:96,209` | Patient self-reporting allows direct manipulation of clinical verification status (`CONFIRMED`, `REFUTED`) without clinician attestation. |
| `BE-CND-EP-F03` | **S2** | `[SEC]` | `conditions.py:39-56` | `_verify_condition_read_access` grants blanket access to all doctors for any patient's problem list without verifying active encounter or ABDM consent. |
| `BE-CND-EP-F04` | **S3** | `[PERF]` | `conditions.py:112,228` | Redundant secondary database fetch (`get_condition_by_id`) immediately following write/update service calls that already load the entity. |
| `BE-CND-EP-F05` | **S4** | `[DOC]` | `conditions.py:258-262` | Docstring describes permanent removal as expected behavior rather than warning about clinical audit compliance risks. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Soft-Deletion & Tombstone Audit Trail (`BE-CND-EP-F01`)
```diff
--- a/backend/app/api/v1/endpoints/conditions.py
+++ b/backend/app/api/v1/endpoints/conditions.py
@@ -274,7 +274,12 @@ async def delete_condition_entry(
             message="Only doctors and administrators may delete condition records"
         )
 
-    await condition_service.delete_condition(db, condition_id)
+    # Soft-delete condition by transitioning verification status to entered-in-error
+    await condition_service.soft_delete_condition(
+        db=db,
+        condition_id=condition_id,
+        revoked_by_user_id=current_user.id,
+    )
 
     return APIResponse(
         success=True,
```

### Patch 2: Restrict Patient Privilege on Verification Status Updates (`BE-CND-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/conditions.py
+++ b/backend/app/api/v1/endpoints/conditions.py
@@ -218,6 +218,12 @@ async def update_condition_status(
         raise EntityNotFoundException("Condition", condition_id)
 
     # Verify authorization
-    await _verify_condition_write_access(db, condition.patient_id, current_user)
+    recorder_doc_id = await _verify_condition_write_access(db, condition.patient_id, current_user)
+    if recorder_doc_id is None and current_user.role != UserRole.ADMIN:
+        # Patient self-updating: disallow clinical verification override
+        if payload.verification_status is not None:
+            raise PermissionDeniedException(
+                message="Patients are not permitted to modify clinical verification status"
+            )
 
     updated = await condition_service.update_condition(
```
