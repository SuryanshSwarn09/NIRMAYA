# Codebase Technical Audit Report: alembic/versions/2026_10_06_0006_soap_notes_schema.py

**Target File**: `backend/alembic/versions/2026_10_06_0006_soap_notes_schema.py`  
**Subsystem**: Backend Database / Structured SOAP Clinical Notes Schema (0006)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_06_0006_soap_notes_schema.py` creates the `soap_note` relational table storing structured encounter documentation (`subjective`, `objective`, `assessment`, `plan`), primary ICD-10/SNOMED diagnosis metadata, follow-up instructions, and tamper-evident signing attributes (`is_signed`, `signed_at`, `signature_hash`). While `doctor_id` and `encounter_id` FKs safely specify `ondelete="SET NULL"`, `patient_id` declares `ondelete="CASCADE"`, enabling permanent silent erasure of signed medicolegal consultation records when a patient profile row is deleted. Furthermore, `ix_soap_note_id` duplicates PostgreSQL's primary-key B-tree index alongside 8 single-column indexes lacking composite `(patient_id, status, created_at)` indexing.

### Architectural Topology & Flow
```
  [patient_profile] ──(CASCADE!)──▶ [soap_note] ◀──(SET NULL)── [doctor_profile]
                                         ▲
                                         │ (SET NULL)
                                   [appointment]
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0006_soap_notes_schema"`
  - `down_revision = "0005_observations_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`soap_note` Table Creation (lines 40–78)**:
   - Creates `soap_note` with UUID PK `id`, `patient_id` (`CASCADE`), nullable `doctor_id` and `encounter_id` (`SET NULL`), note metadata (`note_type`, `status`, `title`), structured SOAP prose fields (`chief_complaint`, `subjective`, `objective`, `assessment`, `plan`), primary diagnosis coding, and digital sealing columns (`is_signed`, `signed_at`, `signature_hash`).

2. **Index Management & Teardown (lines 79–100)**:
   - Generates 9 separate single-column indexes (including `ix_soap_note_id` on primary key `id`) in `upgrade()`, and reverses every index plus table in `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Medicolegal Encounter Documentation Retention
- **Requirement**: Finalized and digitally signed SOAP clinical progress notes serve as primary medicolegal artifacts; `patient_id` FKs must use `ondelete="RESTRICT"` rather than `CASCADE` to prohibit silent erasure of historical medical notes.
- **Implementation State**: Lines 62–66 enforce `ondelete="CASCADE"` on `patient_id -> patient_profile.id`.

### 2. Invariant: Composite Query Indexing & Signature State Consistency
- **Requirement**: Listing longitudinal patient SOAP notes filters by `(patient_id, status, created_at DESC)` and `(patient_id, is_signed)`. Indexing `id` (`ix_soap_note_id`) duplicates the Primary Key index unnecessarily, and finalized rows (`is_signed = true`) should require non-null `signed_at` and `signature_hash` at DB constraint level.
- **Implementation State**: Line 79 adds a redundant PK index without composite indexes, and lines 59–61 omit a signature completeness `CHECK` constraint.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0006-F01` | **S1** | `[SEC]` | `0006_soap_notes_schema.py:62-66` | `patient_id` FK uses `ondelete="CASCADE"`, permanently destroying finalized clinical SOAP notes and encounter documentation if a patient profile row is deleted. |
| `BE-MIG-0006-F02` | **S2** | `[PERF]` | `0006_soap_notes_schema.py:79-87` | Creates redundant B-tree index `ix_soap_note_id` on primary key `id` and scatters 8 single-column indexes while omitting composite `(patient_id, status, created_at)` indexing. |
| `BE-MIG-0006-F03` | **S3** | `[QUAL]` | `0006_soap_notes_schema.py:43-44,59-61` | Non-nullable `created_at`/`updated_at` omit `server_default=sa.func.now()`, and `is_signed = true` lacks a `CHECK` enforcing non-null `signed_at` and `signature_hash`. |
| `BE-MIG-0006-F04` | **S4** | `[DOC]` | `0006_soap_notes_schema.py:16-22` | Docstring maps LOINC SOAP sections accurately without documenting asymmetric PKI/eSign archival compliance for finalized medical summaries. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce `RESTRICT` on `patient_id`, Replace Duplicate PK Index with Composite Index (`BE-MIG-0006-F01`, `BE-MIG-0006-F02`)
```diff
--- a/backend/alembic/versions/2026_10_06_0006_soap_notes_schema.py
+++ b/backend/alembic/versions/2026_10_06_0006_soap_notes_schema.py
@@ -62,7 +62,7 @@ def upgrade() -> None:
         sa.ForeignKeyConstraint(
             ["patient_id"],
             ["patient_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
         sa.ForeignKeyConstraint(
             ["doctor_id"],
@@ -76,9 +76,12 @@ def upgrade() -> None:
         sa.PrimaryKeyConstraint("id"),
     )
-    op.create_index(op.f("ix_soap_note_id"), "soap_note", ["id"], unique=False)
-    op.create_index(op.f("ix_soap_note_patient_id"), "soap_note", ["patient_id"], unique=False)
+    op.create_index(
+        "ix_soap_note_patient_status_created",
+        "soap_note",
+        ["patient_id", "status", "created_at"],
+        unique=False,
+    )
```
