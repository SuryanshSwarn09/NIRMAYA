# Codebase Technical Audit Report: alembic/versions/2026_10_15_0010_medication_dispense_schema.py

**Target File**: `backend/alembic/versions/2026_10_15_0010_medication_dispense_schema.py`  
**Subsystem**: Backend Database / Pharmacy Medication Dispensation Schema (0010)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_15_0010_medication_dispense_schema.py` creates the `medication_dispense` table tracking pharmacy fulfillments, lot/batch numbers, expiration dates, preparation/handover timestamps, and generic substitutions linked to `medication_request`, `patient_profile`, `medication`, and `user`. Like `0008` and `0009`, `was_substituted` uses `sa.Boolean()` paired with `server_default=sa.text("0")`, triggering an **S0 PostgreSQL migration failure (`DatatypeMismatchError`)**. In addition, `patient_id` uses `ondelete="CASCADE"` (clashing with `RESTRICT` on `prescription_id`), and `dispense_number` duplicates two identical unique B-tree indexes (`UniqueConstraint` + `unique=True` index).

### Architectural Topology & Flow
```
  [medication_request] ──(RESTRICT)──▶ [medication_dispense] ◀──(CASCADE!)── [patient_profile]
                                             ▲      ▲
                        ┌────(RESTRICT)──────┘      └────(SET NULL)──── [user]
                   [medication]
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0010_medication_dispense_schema"`
  - `down_revision = "0009_medication_request_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`medication_dispense` Table Creation (lines 32–62)**:
   - Creates `medication_dispense` linking `prescription_id` (`RESTRICT`), `patient_id` (`CASCADE`), `medication_id` (`RESTRICT`), and `dispenser_id -> user.id` (`SET NULL`).
   - Declares `UniqueConstraint("dispense_number")` alongside `create_index("ix_medication_dispense_dispense_number", ..., unique=True)` (lines 61, 64), and sets `was_substituted` default to `sa.text("0")` (line 51).

2. **Index Management & Teardown (lines 64–81)**:
   - Creates 7 indexes and reverses all cleanly during `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: PostgreSQL Boolean Literal Portability (S0 Blocker)
- **Requirement**: Boolean defaults must evaluate cleanly on PostgreSQL (`sa.false()`).
- **Implementation State**: Line 51 sets `sa.Boolean()` with `server_default=sa.text("0")`, crashing PostgreSQL `alembic upgrade` with `DatatypeMismatchError`.

### 2. Invariant: Pharmacy Dispensation Traceability & Retention
- **Requirement**: Pharmaceutical lot/batch dispensations represent regulated CDSCO supply-chain and Schedule H/X compliance trails that cannot silently wipe on `patient_profile` purge (`ondelete="RESTRICT"`).
- **Implementation State**: Line 57 configures `ondelete="CASCADE"` on `patient_id`, even though line 56 enforces `RESTRICT` on `prescription_id` (and `0009` sets `CASCADE` on `patient_id`!).

### 3. Invariant: Unique Index Deduplication & Dispenser Provenance
- **Requirement**: Single `unique=True` index suffices instead of both `UniqueConstraint` and `unique=True` index on `dispense_number`, and `quantity_dispensed > 0` should be constrained at DB level.
- **Implementation State**: Lines 61 and 64 create duplicate B-tree unique indexes on `dispense_number`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0010-F01` | **S0** | `[QUAL]` | `0010_medication_dispense_schema.py:51` | `was_substituted` defines `sa.Boolean()` with SQLite integer default `sa.text("0")`, crashing `alembic upgrade` on PostgreSQL (`DatatypeMismatchError`). |
| `BE-MIG-0010-F02` | **S1** | `[SEC]` | `0010_medication_dispense_schema.py:57` | `patient_id` FK declares `ondelete="CASCADE"`, silently erasing pharmaceutical dispensation and lot traceability history upon patient profile deletion. |
| `BE-MIG-0010-F03` | **S2** | `[PERF]` | `0010_medication_dispense_schema.py:59,61,64` | Duplicate unique constraint/index on `dispense_number` (`UniqueConstraint` + `unique=True` index), and `dispenser_id` links to generic `user.id` without verifying pharmacist licensing attributes. |
| `BE-MIG-0010-F04` | **S3** | `[QUAL]` | `0010_medication_dispense_schema.py:35-36,44,49-50` | `created_at`/`updated_at` omit `server_default`, and `quantity_dispensed > 0` / `when_handed_over >= when_prepared` lack `CHECK` constraints. |
| `BE-MIG-0010-F05` | **S4** | `[DOC]` | `0010_medication_dispense_schema.py:14` | Missing guidance on composite lot-recall indexing (`(medication_id, lot_number, expiration_date)`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix PostgreSQL Boolean Default, Enforce `RESTRICT` on `patient_id`, and Deduplicate `dispense_number` Index (`BE-MIG-0010-F01`, `BE-MIG-0010-F02`, `BE-MIG-0010-F03`)
```diff
--- a/backend/alembic/versions/2026_10_15_0010_medication_dispense_schema.py
+++ b/backend/alembic/versions/2026_10_15_0010_medication_dispense_schema.py
@@ -48,17 +48,17 @@ def upgrade() -> None:
         sa.Column("expiration_date", sa.Date(), nullable=True),
         sa.Column("when_prepared", sa.DateTime(timezone=True), nullable=True),
         sa.Column("when_handed_over", sa.DateTime(timezone=True), nullable=True),
-        sa.Column("was_substituted", sa.Boolean(), nullable=False, server_default=sa.text("0")),
+        sa.Column("was_substituted", sa.Boolean(), nullable=False, server_default=sa.false()),
         sa.Column("substitution_type", sa.String(length=50), nullable=True),
         sa.Column("substitution_reason", sa.String(length=255), nullable=True),
         sa.Column("dosage_instruction", sa.String(length=500), nullable=True),
         sa.Column("pharmacist_notes", sa.Text(), nullable=True),
         sa.ForeignKeyConstraint(["prescription_id"], ["medication_request.id"], ondelete="RESTRICT"),
-        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
+        sa.ForeignKeyConstraint(["patient_id"], ["patient_profile.id"], ondelete="RESTRICT"),
         sa.ForeignKeyConstraint(["medication_id"], ["medication.id"], ondelete="RESTRICT"),
         sa.ForeignKeyConstraint(["dispenser_id"], ["user.id"], ondelete="SET NULL"),
         sa.PrimaryKeyConstraint("id"),
-        sa.UniqueConstraint("dispense_number"),
+        sa.CheckConstraint("quantity_dispensed > 0", name="ck_medication_dispense_positive_qty"),
     )
```
