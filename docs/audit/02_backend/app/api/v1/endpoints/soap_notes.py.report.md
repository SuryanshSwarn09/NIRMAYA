# Codebase Technical Audit Report: api/v1/endpoints/soap_notes.py

**Target File**: `backend/app/api/v1/endpoints/soap_notes.py`  
**Subsystem**: Backend API / Structured SOAP Clinical Notes & FHIR Composition  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/soap_notes.py` exposes REST endpoints for authoring structured SOAP (Subjective, Objective, Assessment, Plan) encounter notes, querying longitudinal patient clinical documentation, updating drafts, cryptographically sealing/signing finalized notes, exporting HL7 FHIR Release 4 `Composition` resources, and deleting/voiding notes. All endpoints require `Depends(get_current_user)`. However, a **high-risk Cross-Clinician BOLA defect** affects every mutation endpoint: `update_soap_note_endpoint`, `sign_soap_note_endpoint`, and `delete_soap_note_endpoint` validate only that the caller holds `UserRole.DOCTOR` via `_verify_doctor_write_access` without verifying note ownership against `note.doctor_id`. Any doctor on the platform can edit another doctor's draft encounter notes, sign/finalize another doctor's notes, or purge/mark them entered-in-error. Additionally, `_verify_note_read_access` grants blanket cross-patient note read access to all `DOCTOR` users without verifying an encounter or ABDM consent.

### Architectural Topology & Flow
```
                        [Attending Doctor / Patient / Admin]
                                         │
                                         ▼
           FastAPI Router (`/patients/{id}/soap-notes*`, `/soap-notes*`)
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 │ Authenticated Session (`get_current_user`)    │
                 └───────────────────────┬───────────────────────┘
                                         │
         ┌───────────────────────────────┼───────────────────────────────┐
         ▼                               ▼                               ▼
[_verify_doctor_write_access]     [_verify_note_read_access]        [FHIR R4 Export]
 - `POST /patients/{id}/soap-notes` - `DOCTOR`/`ADMIN` Blanket Read   - `GET /soap-notes/{id}/fhir`
 - `PATCH /soap-notes/{id}`         - Patient Self-Ownership Check    -> `to_fhir_composition`
 - `POST /soap-notes/{id}/sign`
 - `DELETE /soap-notes/{id}` (CRITICAL: No `note.doctor_id` Ownership Check!)
         │                               │                               │
         └───────────────────────┬───────┴───────────────────────────────┘
                                 ▼
                     AsyncSession (`get_db`)
                                 │
              `app.services.soap_note`, `doctor_service`, `patient_service`
                                 │
                     PostgreSQL (`soap_notes`)
```

### Imports and Exports
- **External Imports**: `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`
  - `app.core.exceptions.EntityNotFoundException`, `PermissionDeniedException`
  - `app.db.session.get_db`
  - `app.fhir.FHIRComposition`, `to_fhir_composition`
  - `app.models.enums.ClinicalNoteStatus`, `ClinicalNoteType`, `UserRole`
  - `app.models.user.User`
  - `app.schemas.common.APIResponse`, `PaginatedResponse`, `PaginationMeta`
  - `app.schemas.soap_note.SoapNoteCreate`, `SoapNoteFilter`, `SoapNoteResponse`, `SoapNoteSignRequest`, `SoapNoteUpdate`
  - `app.services.create_soap_note`, `delete_soap_note`, `get_soap_note_by_id`, `list_patient_soap_notes`, `sign_soap_note`, `update_soap_note`
  - `app.services.doctor`, `app.services.patient`
- **Exposed Routes**:
  - `POST /patients/{patient_id}/soap-notes` -> `create_patient_soap_note_endpoint`
  - `GET /patients/{patient_id}/soap-notes` -> `list_patient_soap_notes_endpoint`
  - `GET /soap-notes/{note_id}` -> `get_soap_note_endpoint`
  - `PATCH /soap-notes/{note_id}` -> `update_soap_note_endpoint`
  - `POST /soap-notes/{note_id}/sign` -> `sign_soap_note_endpoint`
  - `GET /soap-notes/{note_id}/fhir` -> `export_soap_note_fhir_endpoint`
  - `DELETE /soap-notes/{note_id}` -> `delete_soap_note_endpoint`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Access Helpers (`_verify_note_read_access`, `_verify_doctor_write_access`, lines 39–75)**:
   - `_verify_note_read_access`: Allows `ADMIN` or `DOCTOR` unconditionally; enforces `patient.user_id == current_user.id` for non-staff callers.
   - `_verify_doctor_write_access`: Rejects non-doctor/non-admin callers and resolves `DoctorProfile.id`.

2. **Authoring, Listing & Retrieving SOAP Notes (lines 77–169, 229–243)**:
   - `create_patient_soap_note_endpoint`: Authors a clinical encounter note recording `author_doctor_id=doctor_id`.
   - `list_patient_soap_notes_endpoint`: Queries notes with filters and calculates pagination using `total_pages = (total + limit - 1) // limit if total > 0 else 1` (line 136).
   - `get_soap_note_endpoint` & `export_soap_note_fhir_endpoint`: Fetch note via `get_soap_note_by_id`, validate read access against `note.patient_id`, and return either DTO or raw `FHIRComposition`.

3. **Unchecked Cross-Clinician Mutations (`update_soap_note_endpoint`, `sign_soap_note_endpoint`, `delete_soap_note_endpoint`, lines 171–227, 245–257)**:
   - All three endpoints invoke `_verify_doctor_write_access(db, current_user)` without comparing the resolved `doctor_id` against `note.doctor_id` on the persisted `SoapNote` row.
   - Verified in `services/soap_note.py:212-217`, `delete_soap_note` permanently deletes unsigned draft notes via `db.delete(note)` or transitions signed notes to `ENTERED_IN_ERROR`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Author Clinician Ownership on Note Mutation, Signing & Deletion
- **Requirement**: Modifying draft SOAP notes, cryptographically locking/finalizing clinical progress notes (`POST /sign`), and purging drafts or voiding finalized notes (`DELETE`) must verify that `note.doctor_id == caller_doctor_id` (or `current_user.role == UserRole.ADMIN`) to prevent unauthorized modification or deletion of colleagues' medicolegal documentation.
- **Implementation State**: Lines 182, 209, and 255 check only that the caller holds a `DoctorProfile`, allowing any registered doctor to alter, sign, or void/purge any other clinician's notes.

### 2. Invariant: Encounter-Scoped Clinician Read Control
- **Requirement**: Physicians must only access patient encounter notes when an established clinical encounter or verified ABDM consent artifact exists.
- **Implementation State**: `_verify_note_read_access` (lines 45–46) returns immediately for any `UserRole.DOCTOR`.

### 3. Invariant: Consistent Pagination Metadata & Error Normalization
- **Requirement**: Empty paginated result sets should return `total_pages=0` consistently with sibling endpoints (`patients.py`, `medications.py`), and `ValueError` messages should use structured domain exceptions rather than raw `str(e)` details.
- **Implementation State**: Line 136 returns `total_pages=1` when `total == 0`, and lines 188, 220 forward `str(e)`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-SOAP-EP-F01` | **S1** | `[SEC]` | `soap_notes.py:171-227,245-257` | `update_soap_note_endpoint`, `sign_soap_note_endpoint`, and `delete_soap_note_endpoint` check only `UserRole.DOCTOR` without verifying authorship against `note.doctor_id`, permitting any doctor to edit, finalize/sign, or purge/void another clinician's SOAP notes (Cross-Clinician BOLA). |
| `BE-SOAP-EP-F02` | **S2** | `[SEC]` | `soap_notes.py:39-56,121,163,241` | `_verify_note_read_access` grants blanket unconditional read access to all `DOCTOR` users across every patient's encounter notes without verifying an active consultation or consent artifact. |
| `BE-SOAP-EP-F03` | **S2** | `[QUAL]` | `soap_notes.py:136,185-189,217-221` | Empty search results report `total_pages=1` instead of `0` (inconsistent with sibling endpoints), and `ValueError` handlers surface raw `str(e)` HTTP 400 strings. |
| `BE-SOAP-EP-F04` | **S3** | `[QUAL]` | `soap_notes.py:84-97,246-257` | `create_patient_soap_note_endpoint` omits patient/encounter existence and therapeutic verification prior to insert, and `delete_soap_note` executes permanent deletion on draft notes without soft-delete retention. |
| `BE-SOAP-EP-F05` | **S4** | `[DOC]` | `soap_notes.py:198-202` | Signing docstring refers to SHA-256 tamper-evident locking without noting legal digital signature requirements (IT Act 2000 DSC / Aadhaar eSign) for medicolegal records. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Author Doctor Ownership on Update, Sign & Delete (`BE-SOAP-EP-F01`, `BE-SOAP-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/soap_notes.py
+++ b/backend/app/api/v1/endpoints/soap_notes.py
@@ -133,7 +133,7 @@ async def list_patient_soap_notes_endpoint(
         limit=limit,
         offset=offset,
     )
-    total_pages = (total + limit - 1) // limit if total > 0 else 1
+    total_pages = (total + limit - 1) // limit if total > 0 else 0
 
     return PaginatedResponse(
@@ -179,7 +179,11 @@ async def update_soap_note_endpoint(
     db: AsyncSession = Depends(get_db),
     current_user: User = Depends(get_current_user),
 ):
-    await _verify_doctor_write_access(db, current_user)
+    doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_soap_note_by_id(db, note_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException("Only the authoring physician or an administrator may edit this SOAP note.")
+
     try:
         updated_note = await update_soap_note(db, note_id, payload)
@@ -207,6 +211,11 @@ async def sign_soap_note_endpoint(
     current_user: User = Depends(get_current_user),
 ):
     doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_soap_note_by_id(db, note_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException("Only the authoring physician may digitally sign this SOAP note.")
+
     try:
         signed = await sign_soap_note(
@@ -252,6 +261,11 @@ async def delete_soap_note_endpoint(
     db: AsyncSession = Depends(get_db),
     current_user: User = Depends(get_current_user),
 ):
-    await _verify_doctor_write_access(db, current_user)
+    doctor_id = await _verify_doctor_write_access(db, current_user)
+    existing = await get_soap_note_by_id(db, note_id)
+    if current_user.role != UserRole.ADMIN and existing.doctor_id != doctor_id:
+        raise PermissionDeniedException("Only the authoring physician or an administrator may void/delete this SOAP note.")
+
     await delete_soap_note(db, note_id)
     return None
```
