# Codebase Technical Audit Report: alembic/versions/2026_09_28_0002_appointments_and_slots_schema.py

**Target File**: `backend/alembic/versions/2026_09_28_0002_appointments_and_slots_schema.py`  
**Subsystem**: Backend Database / Scheduling Slots & Clinical Appointments Schema (0002)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_09_28_0002_appointments_and_slots_schema.py` creates the `doctor_slot` and `appointment` tables linking `patient_profile` and `doctor_profile` for clinical consultation booking. It enforces unique `(doctor_id, start_time)` constraints on slots and nullable unique foreign-key linkage (`slot_id`) on appointments. However, the schema carries significant clinical data-retention and concurrency risks: `appointment` declares `ondelete="CASCADE"` for both `patient_id` and `doctor_id`, meaning deleting a doctor or patient wipes every historical clinical encounter (`appointment`) and orphans downstream conditions/observations/prescriptions; `appointment.slot_id` creates two redundant unique indexes (`uq_appointment_slot_id` plus `ix_appointment_slot_id`) while permanently blocking re-use of slots from cancelled appointments; and no `CHECK (end_time > start_time)` or overlap exclusion constraint stops inverted or overlapping appointment intervals.

### Architectural Topology & Flow
```
  [doctor_profile] ──(CASCADE)──▶ [doctor_slot] (uq_doctor_slot_start: doctor_id, start_time)
         │                               │ (SET NULL, 2x Unique Index!)
         └──(CASCADE)──▶ [appointment] ◀─┘
                             ▲
                             │ (CASCADE)
                     [patient_profile]
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0002_appointments_and_slots_schema"`
  - `down_revision = "0001_initial_core_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`doctor_slot` Table (lines 27–47)**:
   - Creates scheduling windows tied to `doctor_profile.id` (`ondelete="CASCADE"`), with `start_time`, `end_time`, `status` (default `"available"`), `is_teleconsult` (default `false`), and `uq_doctor_slot_start` unique constraint on `(doctor_id, start_time)`.

2. **`appointment` Table (lines 52–89)**:
   - Creates consultation encounter rows linking `patient_id` (`CASCADE`), `doctor_id` (`CASCADE`), and nullable `slot_id` (`SET NULL`), with `appointment_type`, `status` (`scheduled`), `scheduled_start`, `scheduled_end`, `reason`, `clinical_notes`, and `teleconsultation_url`.
   - Declares both `UniqueConstraint("slot_id", name="uq_appointment_slot_id")` (line 83) and `create_index("ix_appointment_slot_id", ["slot_id"], unique=True)` (line 87).

3. **Reverse Downgrade (lines 92–106)**:
   - Drops indexes and tables cleanly in reverse order (`appointment` -> `doctor_slot`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Encounter History Preservation Against Practitioner/Patient Deletion
- **Requirement**: Clinical encounters (`appointment`) are referenced via `encounter_id` across conditions, vitals observations, SOAP notes, diagnostic orders, and signed e-prescriptions. Deleting a `doctor_profile` or `patient_profile` must NEVER silently cascade-delete historical appointments (`ondelete="RESTRICT"` required).
- **Implementation State**: Lines 67–76 enforce `ondelete="CASCADE"` on both `patient_id` and `doctor_id`, destroying encounter histories if a doctor account is removed.

### 2. Invariant: Redundant Unique Indexing & Cancelled Slot Rebooking
- **Requirement**: Declaring both `UniqueConstraint("slot_id")` and `create_index(..., ["slot_id"], unique=True)` creates duplicate PostgreSQL B-tree indexes over the identical column. Moreover, a global unique constraint on `slot_id` permanently prevents a new active appointment from referencing a `doctor_slot` previously held by a `cancelled` or `no_show` appointment unless a partial unique index (`WHERE status NOT IN ('cancelled', 'no_show')`) is used.
- **Implementation State**: Lines 83 and 87 establish two overlapping unique indexes on `appointment.slot_id` without partial cancellation exclusion.

### 3. Invariant: Temporal Interval Validity
- **Requirement**: Scheduling schemas should forbid `end_time <= start_time` and `scheduled_end <= scheduled_start` via database `CHECK` constraints, and guard overlapping slots on the same `doctor_id`.
- **Implementation State**: No temporal `CHECK` or range exclusion constraint is defined (lines 33–34, 62–63).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0002-F01` | **S1** | `[SEC]` | `0002_appointments_and_slots_schema.py:67-76` | `appointment` defines `ondelete="CASCADE"` for both `patient_id` and `doctor_id`, causing permanent erasure of clinical encounter history if a practitioner or patient profile is deleted. |
| `BE-MIG-0002-F02` | **S2** | `[PERF]` | `0002_appointments_and_slots_schema.py:83,87` | Duplicate unique index on `appointment.slot_id` (`uq_appointment_slot_id` + `ix_appointment_slot_id` `unique=True`) wastes write amplification and blocks re-use of cancelled slot rows without a partial index. |
| `BE-MIG-0002-F03` | **S2** | `[QUAL]` | `0002_appointments_and_slots_schema.py:33-34,62-63` | Lacks `CHECK (end_time > start_time)` / `CHECK (scheduled_end > scheduled_start)` constraints and interval overlap guards on doctor availability windows. |
| `BE-MIG-0002-F04` | **S3** | `[QUAL]` | `0002_appointments_and_slots_schema.py:30-31,55-56` | Non-nullable `created_at` and `updated_at` columns omit `server_default=sa.func.now()`. |
| `BE-MIG-0002-F05` | **S4** | `[DOC]` | `0002_appointments_and_slots_schema.py:66` | Missing PII/token sensitivity classification on `teleconsultation_url` and documentation of audit timestamp conventions. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace Appointment `CASCADE` FKs with `RESTRICT`, Remove Duplicate Unique Index, and Enforce Time Ordering (`BE-MIG-0002-F01`, `BE-MIG-0002-F02`, `BE-MIG-0002-F03`)
```diff
--- a/backend/alembic/versions/2026_09_28_0002_appointments_and_slots_schema.py
+++ b/backend/alembic/versions/2026_09_28_0002_appointments_and_slots_schema.py
@@ -39,6 +39,7 @@ def upgrade() -> None:
             ondelete="CASCADE",
         ),
         sa.PrimaryKeyConstraint("id"),
+        sa.CheckConstraint("end_time > start_time", name="ck_doctor_slot_valid_window"),
         sa.UniqueConstraint("doctor_id", "start_time", name="uq_doctor_slot_start"),
     )
@@ -66,13 +67,13 @@ def upgrade() -> None:
         sa.Column("teleconsultation_url", sa.String(length=500), nullable=True),
         sa.ForeignKeyConstraint(
             ["patient_id"],
             ["patient_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
         sa.ForeignKeyConstraint(
             ["doctor_id"],
             ["doctor_profile.id"],
-            ondelete="CASCADE",
+            ondelete="RESTRICT",
         ),
         sa.ForeignKeyConstraint(
             ["slot_id"],
             ["doctor_slot.id"],
             ondelete="SET NULL",
         ),
         sa.PrimaryKeyConstraint("id"),
-        sa.UniqueConstraint("slot_id", name="uq_appointment_slot_id"),
+        sa.CheckConstraint("scheduled_end > scheduled_start", name="ck_appointment_valid_window"),
     )
     op.create_index(op.f("ix_appointment_patient_id"), "appointment", ["patient_id"], unique=False)
     op.create_index(op.f("ix_appointment_doctor_id"), "appointment", ["doctor_id"], unique=False)
-    op.create_index(op.f("ix_appointment_slot_id"), "appointment", ["slot_id"], unique=True)
+    op.create_index(
+        op.f("ix_appointment_slot_id"),
+        "appointment",
+        ["slot_id"],
+        unique=True,
+        postgresql_where=sa.text("status NOT IN ('cancelled', 'no_show')"),
+    )
```
