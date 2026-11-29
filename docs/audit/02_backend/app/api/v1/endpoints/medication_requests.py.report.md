# Codebase Technical Audit Report: api/v1/endpoints/medication_requests.py

**Target File**: `backend/app/api/v1/endpoints/medication_requests.py`  
**Subsystem**: Backend API / Electronic Prescriptions & FHIR MedicationRequest  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/medication_requests.py` provides the REST API surface for drafting electronic prescriptions, querying longitudinal prescription histories, modifying draft orders, applying SHA-256 digital signatures, discontinuing active orders, evaluating Clinical Decision Support (CDS) drug safety checks, and exporting canonical HL7 FHIR Release 4 `MedicationRequest` payloads. While caller authentication (`get_current_user`) is required on every route, a **high-risk Cross-Clinician BOLA/Authorization defect** exists on mutation endpoints: `update_prescription_endpoint`, `sign_prescription_endpoint`, and `cancel_prescription_endpoint` verify only that the caller holds `UserRole.DOCTOR` via `_verify_doctor_write_access` without checking authorship against `prescription.doctor_id`. Any registered doctor on the platform can edit another physician's draft prescription, steal/overwrite `doctor_id` by signing another physician's draft (`sign_prescription`), or maliciously cancel any active patient prescription nationwide. Additionally, `sign_prescription_endpoint` does not enforce a mandatory pre-signing CDS safety check gate, and `_verify_prescription_read_access` grants any doctor unrestricted read access to any patient's prescription records.

### Architectural Topology & Flow
```
                        [Prescriber Doctor / Patient / Admin]
                                         │
                                         ▼
           FastAPI Router (`/patients/{id}/prescriptions*`, `/prescriptions*`)
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 │ Authenticated Session (`get_current_user`)    │
                 └───────────────────────┬───────────────────────┘
                                         │
         ┌───────────────────────────────┼───────────────────────────────┐
         ▼                               ▼                               ▼
[_verify_doctor_write_access]   [_verify_prescription_read_access]   [CDS & FHIR R4]
 - `POST /patients/{id}/...`     - `DOCTOR` / `ADMIN` Blanket Pass    - `POST /safety-check`
 - `PATCH /prescriptions/{id}`   - Patient Self-Ownership Check       - `GET /.../fhir`
 - `POST /prescriptions/{id}/sign`                                      -> Raw `FHIRMedicationRequest`
 - `POST /prescriptions/{id}/cancel` (CRITICAL: No `doctor_id` Ownership Check!)
         │                               │                               │
         └───────────────────────┬───────┴───────────────────────────────┘
                                 ▼
                     AsyncSession (`get_db`)
                                 │
              `app.services.medication_request` & Patient/Doctor Services
                                 │
                     PostgreSQL (`medication_requests`)
```

### Imports and Exports
- **External Imports**: `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`
  - `app.core.exceptions.EntityNotFoundException`, `PermissionDeniedException`
  - `app.db.session.get_db`
  - `app.fhir.to_fhir_medication_request`
  - `app.fhir.schemas.FHIRMedicationRequest`
  - `app.models.enums.MedicationRequestStatus`, `UserRole`
  - `app.models.user.User`
  - `app.schemas.common.APIResponse`, `PaginatedResponse`, `PaginationMeta`
  - `app.schemas.medication_request.MedicationRequestCancelRequest`, `MedicationRequestCreate`, `MedicationRequestFilter`, `MedicationRequestResponse`, `MedicationRequestSignRequest`, `MedicationRequestUpdate`
  - `app.schemas.cds.SafetyCheckRequest`, `SafetyCheckResponse`
  - `app.services.cancel_prescription`, `create_prescription`, `evaluate_prescription_safety`, `get_prescription_by_id`, `list_prescriptions`, `sign_prescription`, `update_prescription`
  - `app.services.doctor`, `app.services.patient`
- **Exposed Routes**:
  - `POST /patients/{patient_id}/prescriptions` -> `create_prescription_endpoint`
  - `GET /patients/{patient_id}/prescriptions` -> `list_patient_prescriptions_endpoint`
  - `GET /prescriptions/{prescription_id}` -> `get_prescription_endpoint`
  - `PATCH /prescriptions/{prescription_id}` -> `update_prescription_endpoint`
  - `POST /prescriptions/{prescription_id}/sign` -> `sign_prescription_endpoint`
  - `POST /prescriptions/{prescription_id}/cancel` -> `cancel_prescription_endpoint`
  - `GET /prescriptions/{prescription_id}/fhir` -> `export_prescription_fhir_endpoint`
  - `POST /patients/{patient_id}/prescriptions/safety-check` -> `evaluate_prescription_safety_endpoint`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Access Control Verifiers (`_verify_prescription_read_access`, `_verify_doctor_write_access`, lines 47–83)**:
   - `_verify_prescription_read_access`: Allows `ADMIN` or `DOCTOR` unconditionally; for other users, fetches the `PatientProfile` and raises `PermissionDeniedException` if `patient.user_id != current_user.id`.
   - `_verify_doctor_write_access`: Returns `None` for `ADMIN`, rejects non-`DOCTOR` callers, and resolves `DoctorProfile.id` for `DOCTOR` callers.

2. **Drafting & Updating (`create_prescription_endpoint`, `update_prescription_endpoint`)**:
   - `create_prescription_endpoint` (lines 85–109): Resolves `author_doctor_id` and creates a draft prescription for `patient_id`.
   - `update_prescription_endpoint` (lines 184–203): Calls `_verify_doctor_write_access` (ignoring the returned `doctor_id`!) and updates `prescription_id` without checking whether the caller authored that prescription.

3. **Signing & Cancellation (`sign_prescription_endpoint`, `cancel_prescription_endpoint`)**:
   - `sign_prescription_endpoint` (lines 206–232): Calls `_verify_doctor_write_access` to get `doctor_id`, then invokes `sign_prescription(..., signing_doctor_id=doctor_id)`. Cross-referencing `services/medication_request.py:183-187` confirms `sign_prescription` overwrites `prescription.doctor_id = signing_doctor_id` without checking original authorship!
   - `cancel_prescription_endpoint` (lines 235–258): Calls `_verify_doctor_write_access` (discarding the returned `doctor_id`) and invokes `cancel_prescription`, allowing any physician to cancel any other physician's active prescription.

4. **Retrieval, FHIR Export & Safety Screening (`list_patient_prescriptions_endpoint`, `get_prescription_endpoint`, `export_prescription_fhir_endpoint`, `evaluate_prescription_safety_endpoint`)**:
   - `get_prescription_endpoint` (lines 163–181) and `export_prescription_fhir_endpoint` (lines 261–275): Fetch prescription (which raises `EntityNotFoundException` inside service if missing), verify read access against `prescription.patient_id`, and return `APIResponse[MedicationRequestResponse]` or raw `FHIRMedicationRequest` respectively.
   - `evaluate_prescription_safety_endpoint` (lines 278–302): Runs DDI/allergy safety checks asynchronously on request.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Prescriber Authorship Ownership on Prescription Mutation
- **Requirement**: Draft edits (`PATCH`), cryptographic authorization/signing (`POST /sign`), and discontinuation (`POST /cancel`) must enforce strict prescriber ownership (`prescription.doctor_id == caller_doctor_id` or `UserRole.ADMIN`), preventing horizontal privilege abuse across clinicians.
- **Implementation State**: Lines 196, 218, and 247 call `_verify_doctor_write_access(db, current_user)` without inspecting `prescription.doctor_id`. Worse, `sign_prescription` in the service layer overwrites `prescription.doctor_id = signing_doctor_id`, allowing Doctor B to hijack and sign Doctor A's draft prescription, or cancel Doctor A's live patient orders.

### 2. Invariant: Pre-Signing Clinical Decision Support (CDS) Enforcement
- **Requirement**: Digitally signing an e-prescription should enforce or attest prior execution of `evaluate_prescription_safety` (or require explicit clinician override acknowledgment) to guard against fatal drug-drug interactions or allergies.
- **Implementation State**: `evaluate_prescription_safety_endpoint` (line 284) and `sign_prescription_endpoint` (line 212) are completely decoupled endpoints with no enforced pre-sign safety check gate in the signing flow.

### 3. Invariant: Encounter-Scoped Clinician Read Privacy
- **Requirement**: Physicians should inspect prescriptions only for patients under their care, scheduled consultations, or with an active ABDM consent artifact.
- **Implementation State**: `_verify_prescription_read_access` (lines 53–54) unconditionally returns for every `UserRole.DOCTOR`, permitting platform-wide patient prescription enumeration.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MREQ-EP-F01` | **S1** | `[SEC]` | `medication_requests.py:190-258` | `update_prescription_endpoint`, `sign_prescription_endpoint`, and `cancel_prescription_endpoint` verify only `UserRole.DOCTOR` without checking `prescription.doctor_id`, enabling any doctor to hijack/sign, modify, or cancel any other physician's prescriptions (Cross-Clinician BOLA). |
| `BE-MREQ-EP-F02` | **S2** | `[SEC]` | `medication_requests.py:47-64,129,175,273,290` | `_verify_prescription_read_access` grants unconditional read access to all `DOCTOR` users across every patient's prescriptions and safety checks without checking active clinical encounters or consent artifacts. |
| `BE-MREQ-EP-F03` | **S2** | `[QUAL]` | `medication_requests.py:212-232` | `sign_prescription_endpoint` digitally signs and activates prescriptions without verifying or invoking a mandatory pre-signing CDS safety evaluation (`evaluate_prescription_safety`). |
| `BE-MREQ-EP-F04` | **S3** | `[QUAL]` | `medication_requests.py:92-109,267-275` | `create_prescription_endpoint` does not explicitly guard caller-patient clinical relationship prior to DB persistence, and raw `FHIRMedicationRequest` response format diverges from sibling wrapper conventions in `medications.py`. |
| `BE-MREQ-EP-F05` | **S4** | `[DOC]` | `medication_requests.py:207-211` | Docstring labels server-computed SHA-256 digest as digital signing without noting asymmetric PKI / Aadhaar eSign requirements under the Information Technology Act 2000. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Prescriber Authorship Ownership on Update, Sign & Cancel (`BE-MREQ-EP-F01`)
```diff
--- a/backend/app/api/v1/endpoints/medication_requests.py
+++ b/backend/app/api/v1/endpoints/medication_requests.py
@@ -193,7 +193,14 @@ async def update_prescription_endpoint(
     db: AsyncSession = Depends(get_db),
     current_user: User = Depends(get_current_user),
 ):
-    await _verify_doctor_write_access(db, current_user)
+    doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_prescription_by_id(db, prescription_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException(
+            message="Only the authoring prescriber or an administrator can modify this prescription."
+        )
     updated = await update_prescription(db, prescription_id, payload)
 
     return APIResponse(
@@ -216,6 +223,11 @@ async def sign_prescription_endpoint(
     current_user: User = Depends(get_current_user),
 ):
     doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_prescription_by_id(db, prescription_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException(
+            message="Only the authoring prescriber may digitally sign this prescription."
+        )
     notes = payload.signature_notes if payload else None
 
     signed = await sign_prescription(
@@ -244,7 +256,14 @@ async def cancel_prescription_endpoint(
     db: AsyncSession = Depends(get_db),
     current_user: User = Depends(get_current_user),
 ):
-    await _verify_doctor_write_access(db, current_user)
+    doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_prescription_by_id(db, prescription_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException(
+            message="Only the authoring prescriber or an administrator may cancel this prescription."
+        )
     cancelled = await cancel_prescription(
         db=db,
         prescription_id=prescription_id,
```

### Patch 2: Enforce Pre-Signing Safety Evaluation Check (`BE-MREQ-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/medication_requests.py
+++ b/backend/app/api/v1/endpoints/medication_requests.py
@@ -228,6 +228,15 @@ async def sign_prescription_endpoint(
         raise PermissionDeniedException(
             message="Only the authoring prescriber may digitally sign this prescription."
         )
+    safety_report = await evaluate_prescription_safety(
+        db=db,
+        patient_id=existing.patient_id,
+        medication_id=existing.medication_id,
+    )
+    if not safety_report.is_safe and not (payload and payload.signature_notes):
+        raise PermissionDeniedException(
+            message="Critical CDS safety contraindication detected; clinical override justification is required in signature_notes."
+        )
     notes = payload.signature_notes if payload else None
```
