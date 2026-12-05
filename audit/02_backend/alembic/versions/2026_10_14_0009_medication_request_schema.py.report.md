# Codebase Technical Audit Report: alembic/versions/2026_10_14_0009_medication_request_schema.py

**Target File**: `backend/alembic/versions/2026_10_14_0009_medication_request_schema.py`  
**Subsystem**: Backend Database / Electronic Prescription & MedicationRequest Schema (0009)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_14_0009_medication_request_schema.py` creates the `medication_request` table linking patients, prescribers, encounters, medications, and diagnosis references with structured dosing instructions, refill quotas, and SHA-256 signature digests. Two major defects appear: (1) an **S0 PostgreSQL migration crash** caused by setting SQLite integer literals (`sa.text("0")` / `sa.text("1")`) as `server_default` on three `sa.Boolean()` columns (`as_needed`, `allow_generic_substitution`, `is_signed`), failing with `DatatypeMismatchError` on PostgreSQL; and (2) `patient_id` uses `ondelete="CASCADE"`, risking erasure of patient e-prescriptions while `medication_dispense` (`0010`) sets `RESTRICT` on `prescription_id`.

### Architectural Topology & Flow
```
  [patient_profile] ──(CASCADE!)──▶ [medication_request] ◀──(RESTRICT)── [medication]
                                          ▲    ▲   ▲
                  ┌────────(SET NULL)─────┘    │   └────(SET NULL)──── [doctor_profile]
             [appointment]              [clinical_condition]
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0009_medication_request_schema"`
  - `down_revision = "0008_medication_catalog_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`medication_request` Table Definition (lines 29–73)**:
   - Defines relational foreign keys to `patient_profile` (`CASCADE`), `doctor_profile` (`SET NULL`), `appointment` (`SET NULL`), `medication` (`RESTRICT`), and `clinical_condition` (`SET NULL`).
   - Adds structured dosing columns (`dose_quantity`, `frequency`, `period`, `as_needed`), dispense constraints (`expected_supply_duration_days`, `number_of_repeats_allowed`, `allow_generic_substitution`), and signing state (`authored_on`, `is_signed`, `signed_at`, `signature_hash`).
   - Assigns `server_default=sa.text("0")` / `sa.text("1")` on boolean columns (`lines 48, 57, 63`).

2. **Index Creation & Teardown (lines 75–94)**:
   - Creates 8 single-column indexes and drops them in `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Cross-Engine Boolean Server Defaults (S0 Blocker)
- **Requirement**: `sa.Boolean()` columns must specify `sa.true()` / `sa.false()` defaults rather than SQLite integer literals (`"0"`, `"1"`).
- **Implementation State**: Lines 48, 57, and 63 declare `sa.Boolean()` with `sa.text("0")` / `sa.text("1")`, causing `alembic upgrade` to crash on PostgreSQL.

### 2. Invariant: Electronic Prescription Retention & FK Consistency
- **Requirement**: Signed e-prescriptions are legal clinical records referenced by pharmacy dispensations (`medication_dispense` with `ondelete="RESTRICT"`). Declaring `ondelete="CASCADE"` on `medication_request.patient_id` contradicts downstream `RESTRICT` policies and destroys medicolegal archives.
- **Implementation State**: Line 67 declares `ondelete="CASCADE"` on `patient_id`.

### 3. Invariant: Signature Completeness & Chronological Indexing
- **Requirement**: Finalized rows (`is_signed = true`) require non-null `signed_at` and `signature_hash` via `CHECK`, and list queries benefit from a composite `(patient_id, status, authored_on)` index.
- **Implementation State**: Lines 75–82 omit `authored_on` and composite indexing; lines 63–65 omit a signing `CHECK`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0009-F01` | **S0** | `[QUAL]` | `0009_medication_request_schema.py:48,57,63` | `as_needed`, `allow_generic_substitution`, and `is_signed` declare `sa.Boolean()` with integer literals `sa.text("0")` / `sa.text("1")`, crashing `alembic upgrade` on PostgreSQL with `DatatypeMismatchError`. |
| `BE-MIG-0009-F02` | **S1** | `[SEC]` | `0009_medication_request_schema.py:67` | `patient_id` FK specifies `ondelete="CASCADE"`, risking deletion of electronic prescriptions and clashing with `RESTRICT` FKs in downstream pharmacy dispenses (`0010`). |
| `BE-MIG-0009-F03` | **S2** | `[PERF]` | `0009_medication_request_schema.py:62-65,75-82` | Omits composite `(patient_id, status, authored_on)` index for paginated patient prescription views and omits `CHECK` validating non-null `signed_at`/`signature_hash` when `is_signed = true`. |
| `BE-MIG-0009-F04` | **S3** | `[QUAL]` | `0009_medication_request_schema.py:32-33,54-56` | `created_at`/`updated_at` omit `server_default`, and `number_of_repeats_allowed >= 0` / `validity_period_end >= validity_period_start` lack DB `CHECK` constraints. |
| `BE-MIG-0009-F05` | **S4** | `[DOC]` | `0009_medication_request_schema.py:14` | References SHA-256 signature digest without documenting future certificate thumbprint / asymmetric eSign metadata storage. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix PostgreSQL Boolean Defaults, Change `patient_id` FK to `RESTRICT`, Add Composite Index (`BE-MIG-0009-F01`, `BE-MIG-0009-F02`, `BE-MIG-0009-F03`)
```diff
--- a/backend/alembic/versions/2026_10_14_0009_medication_request_schema.py
+++ b/backend/alembic/versions/2026_10_14_0009_medication_request_schema.py
@@ -45,7 +45,7 @@ def upgrade() -> None:
         sa.Column("frequency", sa.Integer(), nullable=True),
         sa.Column("period", sa.Float(), nullable=True),
         sa.Column("period_unit", sa.String(length=20), nullable=True, server_default="d"),
-        sa.Column("as_needed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
+        sa.Column("as_needed", sa.Boolean(), nullable=False, server_default=sa.false()),
         sa.Column("as_needed_reason", sa.String(length=255), nullable=True),
         sa.Column("additional_instructions", sa.Text(), nullable=True),
         sa.Column("dispense_quantity", sa.Float(), nullable=True),
@@ -54,24 +54,28 @@ def upgrade() -> None:
         sa.Column("number_of_repeats_allowed", sa.Integer(), nullable=False, server_default=sa.text("0")),
         sa.Column("validity_period_start", sa.DateTime(timezone=True), nullable=True),
         sa.Column("validity_period_end", sa.DateTime(timezone=True), nullable=True),
-        sa.Column("allow_generic_substitution", sa.Boolean(), nullable=False, server_default=sa.text("1")),
+        sa.Column("allow_generic_substitution", sa.Boolean(), nullable=False, server_default=sa.true()),
         sa.Column("substitution_reason", sa.String(length=255), nullable=True),
         sa.Column("reason_code", sa.String(length=50), nullable=True),
         sa.Column("reason_reference_id", sa.String(length=36), nullable=True),
         sa.Column("note", sa.Text(), nullable=True),
         sa.Column("authored_on", sa.DateTime(timezone=True), nullable=False),
-        sa.Column("is_signed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
+        sa.Column("is_signed", sa.Boolean(), nullable=False, server_default=sa.false()),
         sa.Column("signed_at", sa.DateTime(timezone=True), nullable=True),
         sa.Column("signature_hash", sa.String(length=128), nullable=True),
         sa.Column("cancellation_reason", sa.String(length=255), nullable=True),
-        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
+        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="RESTRICT"),
         sa.ForeignKeyConstraint(["doctor_id"], ["doctor_profile.id"], ondelete="SET NULL"),
         sa.ForeignKeyConstraint(["encounter_id"], ["appointment.id"], ondelete="SET NULL"),
         sa.ForeignKeyConstraint(["medication_id"], ["medication.id"], ondelete="RESTRICT"),
         sa.ForeignKeyConstraint(["reason_reference_id"], ["clinical_condition.id"], ondelete="SET NULL"),
         sa.PrimaryKeyConstraint("id"),
+        sa.CheckConstraint(
+            "(NOT is_signed) OR (signed_at IS NOT NULL AND signature_hash IS NOT NULL)",
+            name="ck_medication_request_signed_seal",
+        ),
     )
```
