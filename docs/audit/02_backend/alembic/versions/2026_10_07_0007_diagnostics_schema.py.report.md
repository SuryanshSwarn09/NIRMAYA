# Codebase Technical Audit Report: alembic/versions/2026_10_07_0007_diagnostics_schema.py

**Target File**: `backend/alembic/versions/2026_10_07_0007_diagnostics_schema.py`  
**Subsystem**: Backend Database / Diagnostic Orders & Laboratory Reports Schema (0007)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_07_0007_diagnostics_schema.py` creates `diagnostic_order` (FHIR `ServiceRequest`), `diagnostic_report` (FHIR `DiagnosticReport`), and extends `clinical_observation` with a nullable `report_id` foreign key via `batch_alter_table`. Three critical schema flaws are identified: (1) both `diagnostic_order.patient_id` and `diagnostic_report.patient_id` specify `ondelete="CASCADE"`, permanently wiping diagnostic requisitions and pathologist-verified lab reports on patient profile deletion; (2) `diagnostic_report.performer_name` hardcodes `server_default="Metropolis Diagnostics & Pathology Lab"`, creating a severe medicolegal misattribution bug whenever SQL inserts omit `performer_name`; and (3) duplicate PK indexes (`ix_diagnostic_order_id`, `ix_diagnostic_report_id`) and unindexed plain `sa.JSON()` (`report_data`) degrade database write and query efficiency.

### Architectural Topology & Flow
```
  [patient_profile] ──(CASCADE!)──▶ [diagnostic_order] ◀──(SET NULL)── [doctor_profile]
         │                                 ▲                                  ▲
         │ (CASCADE!)                      │ (SET NULL)                       │ (SET NULL)
         └────────────────────────▶ [diagnostic_report] ──────────────────────┘
                                           ▲      (performer_name default="Metropolis...")
                                           │ (SET NULL)
                                [clinical_observation] (+report_id)
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0007_diagnostics_schema"`
  - `down_revision = "0006_soap_notes_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`diagnostic_order` Table (lines 29–73)**:
   - Creates `diagnostic_order` linked to `patient_profile` (`CASCADE`), `doctor_profile` (`SET NULL`), and `appointment` (`SET NULL`), storing LOINC test codes, specimen type, priority, and 9 indexes (including `ix_diagnostic_order_id`).

2. **`diagnostic_report` Table (lines 78–130)**:
   - Creates `diagnostic_report` linked to `patient_profile` (`CASCADE`), `diagnostic_order` (`SET NULL`), `appointment` (`SET NULL`), and `doctor_profile` (`performer_id`, `SET NULL`), with `performer_name` defaulting to `"Metropolis Diagnostics & Pathology Lab"`, `report_data` (`sa.JSON()`), abnormal flag, and 10 single-column indexes.

3. **`clinical_observation` Linkage & Downgrade (lines 135–183)**:
   - Uses `op.batch_alter_table("clinical_observation")` to add `report_id`, index it, and create FK `fk_clinical_observation_report_id`. Reverses cleanly in `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Neutrality & Accurate Attribution in Diagnostic Performer Metadata
- **Requirement**: Database DDL `server_default` constraints must never hardcode third-party private commercial laboratory brands (`"Metropolis Diagnostics & Pathology Lab"`). Omitting `performer_name` during public hospital inserts must yield `NULL` or a neutral placeholder rather than falsely attributing clinical test liability to an external commercial vendor.
- **Implementation State**: Line 87 sets `server_default="Metropolis Diagnostics & Pathology Lab"` directly on `diagnostic_report.performer_name`, and line 116 links `performer_id` exclusively to `doctor_profile.id` rather than `diagnostic_lab_facility.id`.

### 2. Invariant: Diagnostic Record Retention & Non-Cascading Foreign Keys
- **Requirement**: Requisitioned laboratory tests and finalized pathology reports cannot vanish on `patient_profile` deletion (`ondelete="RESTRICT"` required).
- **Implementation State**: Lines 48–52 and 99–103 declare `ondelete="CASCADE"` on both patient foreign keys.

### 3. Invariant: Redundant PK Indexes & Structured JSON Storage
- **Requirement**: Drop explicit PK duplicate B-tree indexes, store `report_data` as Postgres `JSONB`, and index `(patient_id, is_abnormal, issued_date_time)` for fast abnormal result retrieval.
- **Implementation State**: Lines 65 and 121 duplicate PK indexes; line 98 uses unindexed `sa.JSON()`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0007-F01` | **S1** | `[SEC]` | `0007_diagnostics_schema.py:48-52,99-103` | `diagnostic_order.patient_id` and `diagnostic_report.patient_id` both use `ondelete="CASCADE"`, silently erasing clinical requisitions and pathology reports on patient profile purge. |
| `BE-MIG-0007-F02` | **S2** | `[QUAL]` | `0007_diagnostics_schema.py:87` | `diagnostic_report.performer_name` hardcodes private commercial entity `"Metropolis Diagnostics & Pathology Lab"` as DDL `server_default`, risking medicolegal misattribution across public facilities. |
| `BE-MIG-0007-F03` | **S2** | `[PERF]` | `0007_diagnostics_schema.py:65,98,121` | Creates duplicate PK B-tree indexes (`ix_diagnostic_order_id`, `ix_diagnostic_report_id`), uses plain `sa.JSON()` for `report_data`, and omits composite `(patient_id, status, created_at)` indexes. |
| `BE-MIG-0007-F04` | **S3** | `[QUAL]` | `0007_diagnostics_schema.py:32-33,81-82,86,115-118` | `performer_id` links only to `doctor_profile.id` rather than `diagnostic_lab_facility.id` for lab accreditation attribution, and non-nullable timestamps omit `server_default`. |
| `BE-MIG-0007-F05` | **S4** | `[DOC]` | `0007_diagnostics_schema.py:8-11` | Missing NABL diagnostic report amendment chaining (`replaces_report_id`) documentation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Commercial Vendor Default, Enforce `RESTRICT` on Patient FKs & Use `JSONB` (`BE-MIG-0007-F01`, `BE-MIG-0007-F02`, `BE-MIG-0007-F03`)
```diff
--- a/backend/alembic/versions/2026_10_07_0007_diagnostics_schema.py
+++ b/backend/alembic/versions/2026_10_07_0007_diagnostics_schema.py
@@ -14,6 +14,7 @@
 from typing import Sequence, Union
 from alembic import op
 import sqlalchemy as sa
+from sqlalchemy.dialects import postgresql
 
 # revision identifiers, used by Alembic.
 revision: str = "0007_diagnostics_schema"
@@ -48,7 +49,7 @@ def upgrade() -> None:
         sa.ForeignKeyConstraint(
             ["patient_id"],
             ["patient_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
         sa.ForeignKeyConstraint(
             ["doctor_id"],
@@ -84,7 +85,7 @@ def upgrade() -> None:
         sa.Column("order_id", sa.String(length=36), nullable=True),
         sa.Column("encounter_id", sa.String(length=36), nullable=True),
         sa.Column("performer_id", sa.String(length=36), nullable=True),
-        sa.Column("performer_name", sa.String(length=255), nullable=True, server_default="Metropolis Diagnostics & Pathology Lab"),
+        sa.Column("performer_name", sa.String(length=255), nullable=True),
         sa.Column("status", sa.String(length=50), nullable=False, server_default="final"),
         sa.Column("category", sa.String(length=100), nullable=False, server_default="LAB"),
         sa.Column("code_coding_system", sa.String(length=100), nullable=False, server_default="http://loinc.org"),
@@ -95,12 +96,12 @@ def upgrade() -> None:
         sa.Column("conclusion", sa.Text(), nullable=True),
         sa.Column("conclusion_code", sa.String(length=50), nullable=True),
         sa.Column("is_abnormal", sa.Boolean(), nullable=False, server_default=sa.false()),
-        sa.Column("report_data", sa.JSON(), nullable=True),
+        sa.Column("report_data", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
         sa.ForeignKeyConstraint(
             ["patient_id"],
             ["patient_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
```
