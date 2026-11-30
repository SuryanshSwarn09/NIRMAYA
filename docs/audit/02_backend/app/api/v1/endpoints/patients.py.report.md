# Codebase Technical Audit Report: api/v1/endpoints/patients.py

**Target File**: `backend/app/api/v1/endpoints/patients.py`  
**Subsystem**: Backend API / Patient Longitudinal Vault & ABHA Profiles  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/patients.py` implements the primary Patient Vault CRUD and ABHA identity lifecycle API: profile onboarding (`POST /`), paginated clinical staff directory search (`GET /`), ABHA identifier lookup (`GET /by-abha/{identifier}`), HMAC-SHA256 ABHA QR verification (`POST /verify-abha-qr`), profile retrieval, digital ABHA ID Card generation (`GET /{patient_id}/abha-card`), updates, and deletions. All endpoints properly require `get_current_user`. However, `delete_patient` (`DELETE /{patient_id}`) allows permanent profile deletion (`delete_patient_profile`) even when historical clinical encounters, signed prescriptions, or diagnostic reports exist, threatening EHR retention compliance and relational integrity. Furthermore, `get_patient_by_abha_identifier` and `get_patients` grant overly broad platform-wide patient lookup privileges to all clinical staff without encounter or facility scoping, and `verify_abha_qr` lacks route-level throttling.

### Architectural Topology & Flow
```
                          [Patient / Doctor / Lab / Admin]
                                        │
                                        ▼
            FastAPI Router (`/patients/*`, Auth Required on All Routes)
                                        │
        ┌───────────────────────────────┼───────────────────────────────┐
        ▼                               ▼                               ▼
[Profile CRUD & Hard Delete]     [ABHA Lookup & Directory]      [ABHA Card & QR Crypto]
 - `POST /` (`create_patient`)    - `GET /` (`require_clinical_staff`) - `POST /verify-abha-qr`
 - `GET /{id}`, `PUT /{id}`       - `GET /by-abha/{identifier}`         - `GET /{id}/abha-card`
 - `DELETE /{id}` (Hard Delete!)    (Blanket DOCTOR/LAB Read)
        │                               │                               │
        └───────────────────────┬───────┴───────────────────────────────┘
                                ▼
                    AsyncSession (`get_db`)
                                │
             `patient_service` & `abha_card` Services
                                │
                    PostgreSQL (`patient_profiles`)
```

### Imports and Exports
- **External Imports**: `typing.Optional`, `fastapi.APIRouter`, `fastapi.Depends`, `fastapi.Query`, `fastapi.status`, `sqlalchemy.ext.asyncio.AsyncSession`.
- **Internal Imports**:
  - `app.core.dependencies.get_current_user`, `require_clinical_staff`, `verify_patient_access`, `verify_patient_modification_access`
  - `app.core.exceptions.EntityNotFoundException`, `PermissionDeniedException`
  - `app.db.session.get_db`
  - `app.models.enums.BloodGroup`, `UserRole`
  - `app.models.user.User`
  - `app.schemas.common.APIResponse`, `PaginatedResponse`, `PaginationMeta`
  - `app.schemas.patient.PatientProfileCreate`, `PatientProfileResponse`, `PatientProfileUpdate`
  - `app.schemas.abha_card.AbhaCardResponse`, `AbhaQrVerificationRequest`, `AbhaQrVerificationResponse`
  - `app.services.patient` (`patient_service`)
  - `app.services.abha_card.generate_abha_card_data`, `verify_abha_qr_payload`
- **Exposed Routes**:
  - `POST /` -> `create_patient`
  - `GET /` -> `get_patients`
  - `GET /by-abha/{identifier}` -> `get_patient_by_abha_identifier`
  - `POST /verify-abha-qr` -> `verify_abha_qr`
  - `GET /{patient_id}` -> `get_patient`
  - `GET /{patient_id}/abha-card` -> `get_patient_abha_card`
  - `PUT /{patient_id}` -> `update_patient`
  - `DELETE /{patient_id}` -> `delete_patient`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Profile Creation (`create_patient`, lines 33–60)**:
   - Defaults `target_user_id = current_user.id`; allows `UserRole.ADMIN` to override `profile_in.user_id` while blocking non-admins from registering profiles for other users.

2. **Directory & ABHA Resolution (`get_patients`, `get_patient_by_abha_identifier`, lines 63–129)**:
   - `get_patients`: Protected by `require_clinical_staff`; filters across name, email, ABHA, city, and blood group with pagination.
   - `get_patient_by_abha_identifier`: Resolves either 14-digit ABHA ID or `@abdm` PHR handle. Grants unconditional read access to `(ADMIN, DOCTOR, LAB)` and falls back to `patient.user_id == current_user.id`.

3. **ABHA Card & QR Cryptographic Operations (`verify_abha_qr`, `get_patient_abha_card`, lines 131–188)**:
   - `verify_abha_qr`: Accepts scanned QR payload and returns HMAC verification result via `verify_abha_qr_payload`.
   - `get_patient_abha_card`: Authorizes access via `verify_patient_access` and builds card claims and QR string via `generate_abha_card_data`.

4. **Updates & Profile Deletion (`update_patient`, `delete_patient`, lines 190–232)**:
   - Both rely on `verify_patient_modification_access` (allowing owners or admins). `delete_patient` invokes `patient_service.delete_patient_profile(db, patient_id)` directly without retention-hold or soft-delete archiving.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Electronic Health Record Retention & Cascade Protection
- **Requirement**: Under Indian EHR Guidelines (MoHFW) and ABDM standards, patient vault records tied to clinical encounters, diagnoses, lab results, and digitally signed prescriptions must undergo soft-deletion/archival anonymization rather than permanent SQL `DELETE`, and patients cannot arbitrarily purge medicolegal histories via self-service `DELETE`.
- **Implementation State**: `delete_patient` (lines 215–232) calls `verify_patient_modification_access` and invokes `patient_service.delete_patient_profile(db, patient_id)` directly, risking foreign-key integrity errors or catastrophic cascade deletion of clinical records.

### 2. Invariant: Need-to-Know Scoping for Directory & ABHA Lookups
- **Requirement**: Unconstrained national patient search (`GET /patients/`) and open ABHA lookup (`GET /by-abha/{identifier}`) enable insider mass data scraping by any clinical staff user; directory queries should enforce facility/encounter context or explicit patient check-in consent.
- **Implementation State**: Lines 75 and 120 permit any `DOCTOR` or `LAB` account to browse the entire platform directory or inspect demographics by ABHA number without encounter scoping.

### 3. Invariant: Verification Oracle Throttling
- **Requirement**: Endpoints verifying HMAC/cryptographic tokens (`verify_abha_qr`) should enforce route-level rate limiting to prevent offline brute-forcing or timing attacks.
- **Implementation State**: `verify_abha_qr` (lines 131–147) lacks a `RateLimiter` guard.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-PAT-EP-F01` | **S1** | `[SEC]` | `patients.py:215-232` | `delete_patient` permits permanent deletion of patient profiles (`delete_patient_profile`) even when owners invoke self-deletion or when historical encounters/prescriptions exist, violating EHR retention invariants. |
| `BE-PAT-EP-F02` | **S2** | `[SEC]` | `patients.py:104-129` | `get_patient_by_abha_identifier` grants unrestricted read access to any `ADMIN`, `DOCTOR`, or `LAB` account without verifying an active encounter, appointment, or ABDM consent artifact. |
| `BE-PAT-EP-F03` | **S2** | `[SEC]` | `patients.py:131-147` | `verify_abha_qr` lacks route-level rate limiting (`RateLimiter`), exposing an unthrottled HMAC-SHA256 verification oracle to authenticated users. |
| `BE-PAT-EP-F04` | **S3** | `[QUAL]` | `patients.py:63-102` | `get_patients` allows any user matching `require_clinical_staff` to enumerate the full global patient directory without facility/territorial scoping. |
| `BE-PAT-EP-F05` | **S4** | `[DOC]` | `patients.py:170-188` | Missing documentation clarifying internal HMAC-SHA256 QR signatures vs official NHA asymmetric public-key verification certificates. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Restrict Patient Profile Deletion to Admin Soft-Archival (`BE-PAT-EP-F01`)
```diff
--- a/backend/app/api/v1/endpoints/patients.py
+++ b/backend/app/api/v1/endpoints/patients.py
@@ -221,10 +221,15 @@ async def update_patient(
 async def delete_patient(
     patient_id: str,
     current_user: User = Depends(get_current_user),
     db: AsyncSession = Depends(get_db),
 ) -> APIResponse[dict]:
-    """Delete patient profile by ID enforcing owner or administrator authorization."""
-    await verify_patient_modification_access(patient_id=patient_id, current_user=current_user, db=db)
-    await patient_service.delete_patient_profile(db, patient_id)
+    """Archive/deactivate a patient profile (Admin only, preserving clinical history)."""
+    if current_user.role != UserRole.ADMIN:
+        raise PermissionDeniedException(
+            "Patient profile deletion requires compliance administrator approval under EHR retention mandates"
+        )
+    await verify_patient_modification_access(patient_id=patient_id, current_user=current_user, db=db)
+    await patient_service.deactivate_patient_profile(db, patient_id)
     return APIResponse(
         message="Patient profile deleted successfully",
```

### Patch 2: Add Rate Limiting on QR Verification Oracle (`BE-PAT-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/patients.py
+++ b/backend/app/api/v1/endpoints/patients.py
@@ -12,6 +12,7 @@ from app.core.dependencies import (
     verify_patient_modification_access,
 )
 from app.core.exceptions import EntityNotFoundException, PermissionDeniedException
+from app.core.rate_limit import RateLimiter
 from app.db.session import get_db
 from app.models.enums import BloodGroup, UserRole
@@ -134,6 +135,7 @@ async def get_patient_by_abha_identifier(
     response_model=APIResponse[AbhaQrVerificationResponse],
     summary="Cryptographically verify an ABDM ABHA QR code string",
     description="Validates HMAC-SHA256 signature, decodes claims, and verifies digital provenance.",
+    dependencies=[Depends(RateLimiter(times=30, seconds=60))],
 )
 async def verify_abha_qr(
```
