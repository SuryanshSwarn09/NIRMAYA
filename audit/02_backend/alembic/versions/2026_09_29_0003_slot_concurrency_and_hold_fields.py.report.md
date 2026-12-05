# Codebase Technical Audit Report: alembic/versions/2026_09_29_0003_slot_concurrency_and_hold_fields.py

**Target File**: `backend/alembic/versions/2026_09_29_0003_slot_concurrency_and_hold_fields.py`  
**Subsystem**: Backend Database / Slot Concurrency & Hold Tracking Migration (0003)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_09_29_0003_slot_concurrency_and_hold_fields.py` alters `doctor_slot` using Alembic's `batch_alter_table` context to add `held_until` (`DateTime(timezone=True)`) and `held_by_patient_id` (`String(36)` FK to `patient_profile.id`, `ondelete="SET NULL"`), along with two single-column indexes to support temporary booking checkout holds. While properly nullable and rollback-capable, the schema defines two separate single-column indexes instead of the composite index `(status, held_until)` needed by expired-hold background sweepers, and lacks a `CHECK` constraint enforcing state consistency between `status == 'held'` and hold metadata (`held_until`, `held_by_patient_id`).

### Architectural Topology & Flow
```
  [patient_profile] ──(SET NULL)──▶ [doctor_slot]
                                     + held_until (DateTime TZ, ix_doctor_slot_held_until)
                                     + held_by_patient_id (FK, ix_doctor_slot_held_by_patient_id)
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0003_slot_concurrency_and_hold_fields"`
  - `down_revision = "0002_appointments_and_slots_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Batch Table Alteration (`upgrade`, lines 23–50)**:
   - Wraps column additions in `op.batch_alter_table("doctor_slot")`: adds `held_until` (`DateTime(timezone=True)`), `held_by_patient_id` (`String(36)`), separate indexes on each column, and named foreign key `fk_doctor_slot_held_by_patient` (`ondelete="SET NULL"`).

2. **Constraint & Column Rollback (`downgrade`, lines 53–62)**:
   - Uses `op.batch_alter_table("doctor_slot")` to drop `fk_doctor_slot_held_by_patient`, both indexes, and both added columns.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Expired-Hold Sweeper Query Efficiency & Table Lock Overhead
- **Requirement**: The slot hold sweeper queries `WHERE status = 'held' AND held_until < NOW()`. Indexing `(status, held_until)` (ideally a partial index `WHERE status = 'held'` on PostgreSQL) avoids scanning available/booked rows. Additionally, running `batch_alter_table` unconditionally triggers full SQLite table copy rebuilds, whereas simple `ADD COLUMN`/`CREATE INDEX` need batch mode only when altering constraints on SQLite.
- **Implementation State**: Lines 34–43 index `held_until` and `held_by_patient_id` separately rather than creating a composite `(status, held_until)` sweeper index.

### 2. Invariant: Slot Hold State Integrity
- **Requirement**: Database constraints should guarantee a slot cannot be marked `status = 'held'` without `held_until IS NOT NULL`, nor remain `available` with lingering `held_by_patient_id` / `held_until` values.
- **Implementation State**: Lines 28–50 add the hold fields without any `CheckConstraint` linking `status` to `held_until` and `held_by_patient_id`.

### 3. Invariant: Cross-Engine Constraint Name Determinism
- **Requirement**: Dropping named foreign keys in `downgrade()` (`drop_constraint("fk_doctor_slot_held_by_patient", type_="foreignkey")`) relies on naming-convention alignment in `Base.metadata` across PostgreSQL and SQLite migrations.
- **Implementation State**: Line 58 passes an explicit constraint name only on this single FK while earlier tables in `0001`/`0002` left FKs unnamed.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0003-F01` | **S2** | `[PERF]` | `0003_slot_concurrency_and_hold_fields.py:27-43` | Indexes `held_until` separately instead of creating a composite/partial sweeper index on `(status, held_until)`, forcing full status index scans during hold expiration sweeps. |
| `BE-MIG-0003-F02` | **S2** | `[QUAL]` | `0003_slot_concurrency_and_hold_fields.py:28-50` | Missing `CHECK` constraint enforcing state consistency between `status = 'held'` and non-null `held_until` / `held_by_patient_id`. |
| `BE-MIG-0003-F03` | **S3** | `[QUAL]` | `0003_slot_concurrency_and_hold_fields.py:57-58` | Explicit `drop_constraint("fk_doctor_slot_held_by_patient")` assumes dialect FK name retention without unified `naming_convention` across migrations. |
| `BE-MIG-0003-F04` | **S4** | `[DOC]` | `0003_slot_concurrency_and_hold_fields.py:7-10` | Docstring describes temporary hold semantics without noting row-locking (`SELECT FOR UPDATE`) or optimistic version counter requirements in `slot_engine`. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add Composite Hold Sweeper Index & Hold Invariant Check (`BE-MIG-0003-F01`, `BE-MIG-0003-F02`)
```diff
--- a/backend/alembic/versions/2026_09_29_0003_slot_concurrency_and_hold_fields.py
+++ b/backend/alembic/versions/2026_09_29_0003_slot_concurrency_and_hold_fields.py
@@ -32,9 +32,14 @@ def upgrade() -> None:
             sa.Column("held_by_patient_id", sa.String(length=36), nullable=True),
         )
         batch_op.create_index(
-            batch_op.f("ix_doctor_slot_held_until"),
-            ["held_until"],
+            "ix_doctor_slot_status_held_until",
+            ["status", "held_until"],
             unique=False,
         )
+        batch_op.create_check_constraint(
+            "ck_doctor_slot_hold_consistency",
+            "(status != 'held') OR (held_until IS NOT NULL AND held_by_patient_id IS NOT NULL)",
+        )
         batch_op.create_index(
             batch_op.f("ix_doctor_slot_held_by_patient_id"),
             ["held_by_patient_id"],
```
