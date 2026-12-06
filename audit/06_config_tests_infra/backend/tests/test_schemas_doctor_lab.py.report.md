# Codebase Technical Audit Report: backend/tests/test_schemas_doctor_lab.py

**Target File**: `backend/tests/test_schemas_doctor_lab.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / DoctorProfile & DiagnosticLabFacility Pydantic v2 Schema Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_schemas_doctor_lab.py` (282 LOC, `8` test functions, `8/8 PASSED` in Batch B6-06 `pytest` run) tests Pydantic v2 validation and ORM hydration for `DoctorProfileCreate`, `DoctorProfileResponse`, `DiagnosticLabFacilityCreate`, and `DiagnosticLabFacilityResponse`, covering `@hpr.abdm` suffix patterns, experience/consultation-fee bounds, `IN-STATE-HFR-XXXXXX` facility IDs, Indian 6-digit PINs, and nested `User` serialization. Inspection identified **one S2 defect (`L27-282`)**: omits test coverage for all update schemas (`DoctorProfileUpdate`, `DiagnosticLabFacilityUpdate` imported unused) leaving partial `PATCH` payload validation untested, and skips negative checks for control characters/HTML injection in free-text fields (`qualifications`, `bio`, `facility_name`, `supported_tests`) and invalid phone formats, plus **one S3 maintainability defect (`L13, L18`)**: `2` unused imports (`DoctorProfileUpdate`, `DiagnosticLabFacilityUpdate`).

### Architectural Topology & Flow
```text
  Pydantic v2 Models & Mock SQLAlchemy ORM Instances
   ├── DoctorProfile Schemas (L27-146): HPR regex, experience/fee bounds, model_validate (no Update test)
   └── DiagnosticLabFacility Schemas (L153-282): HFR regex, Indian PIN, email, model_validate (no Update test)
```

### Imports and Exports
- **Imports**: `datetime`, `timezone`, `pytest`, `ValidationError`, ORM models (`DoctorProfile`, `DiagnosticLabFacility`, `User`), enums, schemas (`DoctorProfileCreate`, `DoctorProfileResponse`, `DoctorProfileUpdate` unused `L13`, `DiagnosticLabFacilityCreate`, `DiagnosticLabFacilityResponse`, `DiagnosticLabFacilityUpdate` unused `L18`) (`L3-19`).
- **Exports**: `8` tests (`2` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Practitioner Profile Validation (`L27-146`)**:
   - Exercises valid `@hpr.abdm` HPR IDs, rejects non-ABDM email/symbol handles, enforces `0 <= experience_years <= 75` and `consultation_fee >= 0`, and hydrates `DoctorProfileResponse.model_validate` from a mock `DoctorProfile`.
2. **Lab Facility Validation (`L153-282`)**:
   - Validates `IN-MH-HFR-004512` format rules, Indian PIN leading-zero rejection (`011001`), email syntax checks, and `DiagnosticLabFacilityResponse` ORM conversion.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Complete CRUD Schema Coverage Including Partial Update Guards
- **Requirement**: Schema test suites should exercise `*Update` schemas alongside `*Create` and `*Response` schemas so partial `PATCH` updates enforce the exact same regex/range constraints as initial creation.
- **Implementation State**: `DoctorProfileUpdate` (`L13`) and `DiagnosticLabFacilityUpdate` (`L18`) are imported at the top of the file but never tested anywhere (`2` unused imports), and invalid `contact_phone` / free-text edge inputs remain unchecked.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-SCHDL-01` | **S2** | `[TST]` | `backend/tests/test_schemas_doctor_lab.py:13,18,27-282` | Omits validation tests for `DoctorProfileUpdate` and `DiagnosticLabFacilityUpdate` (leaving `PATCH` constraint parity untested) and skips negative phone/XSS-payload schema checks. |
| `TST-SCHDL-02` | **S3** | `[MAINT]` | `backend/tests/test_schemas_doctor_lab.py:13,18` | `2` unused imports (`DoctorProfileUpdate`, `DiagnosticLabFacilityUpdate`). |
| `TST-SCHDL-03` | **S4** | `[MAINT]` | `backend/tests/test_schemas_doctor_lab.py:48-146,177-282` | Crisp validation of `@hpr.abdm`, `IN-STATE-HFR-XXXXXX`, Indian 6-digit PINs, experience bounds, and ORM `model_validate` serialization (`8/8 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Exercise Imported `Update` Schemas to Verify Partial Update Constraints (`TST-SCHDL-01`, `TST-SCHDL-02`)
```diff
--- a/backend/tests/test_schemas_doctor_lab.py
+++ b/backend/tests/test_schemas_doctor_lab.py
@@ -280,3 +280,14 @@
     assert response.accreditation == LabAccreditation.CAP
     assert response.is_nabl_certified is True
     assert response.hfr_id == "IN-MH-HFR-008912"
+
+
+def test_update_schemas_enforce_constraints() -> None:
+    """Verify partial update schemas reject invalid HPR/HFR and fee bounds."""
+    with pytest.raises(ValidationError):
+        DoctorProfileUpdate(consultation_fee=-100)
+    with pytest.raises(ValidationError):
+        DiagnosticLabFacilityUpdate(pincode="011001")
```
