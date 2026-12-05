# Codebase Technical Audit Report: alembic/versions/2026_10_05_0004_conditions_schema.py

**Target File**: `backend/alembic/versions/2026_10_05_0004_conditions_schema.py`  
**Subsystem**: Backend Database / Clinical Conditions & Problem List Schema (0004)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_05_0004_conditions_schema.py` creates the `clinical_condition` table tracking longitudinal patient diagnoses, chronic conditions, SNOMED-CT/ICD-10 coding systems, severity, clinical/verification statuses, onset/abatement timelines, and encounter provenance. While encounter and clinician FKs properly specify `ondelete="SET NULL"`, `patient_id` uses `ondelete="CASCADE"`, creating a severe medical-record retention hazard where removing a patient profile permanently destroys all clinical diagnoses. In addition, the migration generates 10 separate single-column indexes—including a duplicate index on primary key `id` (`ix_clinical_condition_id`)—while omitting the composite `(patient_id, clinical_status, recorded_date)` index actually used by problem list queries.

### Architectural Topology & Flow
```
  [patient_profile] ──(CASCADE!)──▶ [clinical_condition] ◀──(SET NULL)── [appointment]
                                           ▲
                                           │ (SET NULL)
                                    [doctor_profile]
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0004_conditions_schema"`
  - `down_revision = "0003_slot_concurrency_and_hold_fields"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`clinical_condition` Table Definition (lines 39–75)**:
   - Creates `clinical_condition` with UUID PK `id`, `patient_id` (`CASCADE`), nullable `encounter_id` and `recorded_by_doctor_id` (`SET NULL`), status/category/severity string columns, SNOMED/ICD coding attributes, onset/abatement/recorded UTC timestamps, and `note` text.

2. **Index Creation & Teardown (lines 76–99)**:
   - Creates 10 individual single-column indexes (including `ix_clinical_condition_id` on PK `id`) in `upgrade()`, and drops all 10 indexes and the table in `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Longitudinal Diagnosis Retention
- **Requirement**: Patient chronic conditions and problem lists constitute legally protected longitudinal EHR artifacts; `patient_id` foreign keys must use `ondelete="RESTRICT"` rather than `CASCADE` so diagnosis histories are never silently erased.
- **Implementation State**: Lines 59–63 attach `ondelete="CASCADE"` to `patient_id -> patient_profile.id`.

### 2. Invariant: Composite Query Indexing vs Write-Amplifying PK Index Redundancy
- **Requirement**: Problem list endpoints filter by `patient_id` paired with `clinical_status`, `verification_status`, or `category` sorted by recency. An explicit index on the Primary Key `id` (`ix_clinical_condition_id`) duplicates PostgreSQL's implicit PK unique index, and 10 single-column B-tree indexes degrade write throughput without helping composite `(patient_id, clinical_status, created_at)` scans.
- **Implementation State**: Line 76 explicitly indexes Primary Key `id`, lines 77–85 index 9 other columns individually, and zero composite indexes exist.

### 3. Invariant: Temporal & Default Constraints
- **Requirement**: `created_at` and `updated_at` require `server_default`, and `abatement_date_time` should not precede `onset_date_time`.
- **Implementation State**: Lines 42–43 omit `server_default`, and lines 55–56 lack `CHECK (abatement_date_time IS NULL OR onset_date_time IS NULL OR abatement_date_time >= onset_date_time)`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0004-F01` | **S1** | `[SEC]` | `0004_conditions_schema.py:59-63` | `patient_id` FK uses `ondelete="CASCADE"`, permanently deleting a patient's entire longitudinal clinical diagnosis history if the patient profile row is deleted. |
| `BE-MIG-0004-F02` | **S2** | `[PERF]` | `0004_conditions_schema.py:76-85` | Creates duplicate index `ix_clinical_condition_id` over primary key `id` plus 9 scattered single-column indexes while omitting composite `(patient_id, clinical_status, created_at)` index for problem-list queries. |
| `BE-MIG-0004-F03` | **S3** | `[QUAL]` | `0004_conditions_schema.py:42-43,55-56` | Non-nullable `created_at`/`updated_at` omit `server_default=sa.func.now()`, and `abatement_date_time` vs `onset_date_time` ordering lacks a DB `CHECK` constraint. |
| `BE-MIG-0004-F04` | **S4** | `[DOC]` | `0004_conditions_schema.py:12-16` | Docstring lists clinical statuses cleanly without referencing NRCeS FHIR R4 `Condition` extension bindings (`http://hl7.org/fhir/R4`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce `RESTRICT` Retention on `patient_id`, Replace Redundant PK Index with Composite Index (`BE-MIG-0004-F01`, `BE-MIG-0004-F02`)
```diff
--- a/backend/alembic/versions/2026_10_05_0004_conditions_schema.py
+++ b/backend/alembic/versions/2026_10_05_0004_conditions_schema.py
@@ -59,7 +59,7 @@ def upgrade() -> None:
         sa.ForeignKeyConstraint(
             ["patient_id"],
             ["patient_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
         sa.ForeignKeyConstraint(
             ["encounter_id"],
@@ -73,10 +73,14 @@ def upgrade() -> None:
         sa.PrimaryKeyConstraint("id"),
     )
-    op.create_index(op.f("ix_clinical_condition_id"), "clinical_condition", ["id"], unique=False)
-    op.create_index(op.f("ix_clinical_condition_patient_id"), "clinical_condition", ["patient_id"], unique=False)
+    op.create_index(
+        "ix_clinical_condition_patient_status_created",
+        "clinical_condition",
+        ["patient_id", "clinical_status", "created_at"],
+        unique=False,
+    )
```
