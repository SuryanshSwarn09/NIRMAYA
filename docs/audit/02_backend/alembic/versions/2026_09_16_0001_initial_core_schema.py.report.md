# Codebase Technical Audit Report: alembic/versions/2026_09_16_0001_initial_core_schema.py

**Target File**: `backend/alembic/versions/2026_09_16_0001_initial_core_schema.py`  
**Subsystem**: Backend Database / Initial Core Identity Schema Migration (0001)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_09_16_0001_initial_core_schema.py` establishes the root Alembic revision (`0001_initial_core_schema`), creating the four primary identity tables: `user`, `patient_profile`, `doctor_profile`, and `diagnostic_lab_facility`. All tables use `String(36)` UUID keys, timezone-aware `DateTime(timezone=True)` timestamps, and indexed identity columns (`email`, `supabase_uid`, `abha_number`, `abha_address`, `registration_number`, `hpr_id`, `hfr_id`). However, the migration defines `ondelete="CASCADE"` on all foreign keys referencing `user.id`, creating a critical clinical data-loss vector where deleting a user account automatically cascades and destroys linked patient vaults, clinician licensing identities, and lab accreditation records. Additionally, `created_at`/`updated_at` omit `server_default` expressions, and enum-backed string columns omit DB `CHECK` constraints.

### Architectural Topology & Flow
```
                                   [user]
                 ┌────────────────────┼────────────────────┐
                 │ CASCADE            │ CASCADE            │ CASCADE
                 ▼                    ▼                    ▼
         [patient_profile]     [doctor_profile]   [diagnostic_lab_facility]
          - `abha_number`       - `registration_no` - `license_number`
          - `abha_address`      - `hpr_id`          - `hfr_id`
          - `emergency_*`       - `specialty`       - `is_nabl_certified`
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0001_initial_core_schema"`
  - `down_revision = None`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`user` Table Creation (lines 29–46)**:
   - Creates `user` with `id` (PK `String(36)`), `created_at`/`updated_at`, unique `email`, `full_name`, `phone_number`, `role`, unique `supabase_uid`, `is_active` (default `true`), and `is_verified` (default `false`), plus 4 indexes.

2. **`patient_profile` Table Creation (lines 51–75)**:
   - Creates `patient_profile` linked via 1:1 unique FK `user_id -> user.id (ondelete="CASCADE")`, containing DOB, `gender`, `blood_group`, residential address, emergency contact fields, and unique `abha_number` (`String(17)`) and `abha_address` (`String(100)`).

3. **`doctor_profile` & `diagnostic_lab_facility` Tables (lines 80–134)**:
   - Creates `doctor_profile` with `registration_number` (unique), `medical_council`, `specialty`, `consultation_fee`, and `hpr_id` (unique), plus `diagnostic_lab_facility` with `license_number`, `accreditation`, `is_nabl_certified`, and `hfr_id` (unique), both linked to `user.id` with `ondelete="CASCADE"`.

4. **Symmetric Downgrade (lines 137–165)**:
   - Drops all indexes and tables in exact reverse dependency order (`diagnostic_lab_facility` -> `doctor_profile` -> `patient_profile` -> `user`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clinical Profile Retention Against User Deletion Cascades
- **Requirement**: Under MoHFW EHR Standards and ABDM medico-legal audit rules, deactivating or deleting an authentication `user` record must never trigger an automatic `ON DELETE CASCADE` wipe of linked `patient_profile`, `doctor_profile`, or `diagnostic_lab_facility` tables (which subsequently cascade across consultations, conditions, and prescriptions). Foreign keys referencing `user.id` must enforce `RESTRICT` or `NO ACTION` alongside soft-delete (`is_active = false`).
- **Implementation State**: Lines 69, 96, and 127 all hardcode `ondelete="CASCADE"`, turning any direct delete on `user` into a multi-table clinical wipeout.

### 2. Invariant: Storage-Level Timestamp Defaults
- **Requirement**: Required audit timestamps (`created_at`, `updated_at`) marked `nullable=False` should specify `server_default=sa.text("CURRENT_TIMESTAMP")` (or `sa.func.now()`) so raw SQL seeders or migrations work safely without manual timestamp supply.
- **Implementation State**: Lines 32–33, 54–55, 83–84, and 110–111 set `nullable=False` with no `server_default`.

### 3. Invariant: Enum Domain Enforcement at Database Boundary
- **Requirement**: Columns storing discrete enums (`user.role`, `patient_profile.gender`, `patient_profile.blood_group`, `doctor_profile.specialty`) should include DB `CHECK` constraints or PostgreSQL `ENUM` types to block malformed writes bypassing SQLAlchemy/Pydantic.
- **Implementation State**: Lines 37, 58–59, 88, and 115 store unconstrained `sa.String` types.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0001-F01` | **S1** | `[SEC]` | `0001_initial_core_schema.py:69,96,127` | All three clinical profile FKs referencing `user.id` (`patient_profile`, `doctor_profile`, `diagnostic_lab_facility`) specify `ondelete="CASCADE"`, causing silent permanent deletion of medical vaults and practitioner credentials if a user row is purged. |
| `BE-MIG-0001-F02` | **S2** | `[QUAL]` | `0001_initial_core_schema.py:32-33,54-55,83-84,110-111` | Non-nullable `created_at` and `updated_at` columns across all 4 tables omit `server_default=sa.func.now()`, breaking direct SQL inserts that rely on DB defaults. |
| `BE-MIG-0001-F03` | **S3** | `[QUAL]` | `0001_initial_core_schema.py:37,58-59,88,115` | Categorical enum fields (`role`, `gender`, `blood_group`, `specialty`, `accreditation`) lack database-level `CHECK` constraints enforcing valid domain values. |
| `BE-MIG-0001-F04` | **S4** | `[DOC]` | `0001_initial_core_schema.py:67` | `abha_number` uses `String(length=17)` expecting hyphenated `XX-XXXX-XXXX-XXXX` formatting without documenting normalization expectations vs 14-digit bare inputs. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prevent Clinical Data Loss by Changing `CASCADE` FKs to `RESTRICT` & Add `server_default` (`BE-MIG-0001-F01`, `BE-MIG-0001-F02`)
```diff
--- a/backend/alembic/versions/2026_09_16_0001_initial_core_schema.py
+++ b/backend/alembic/versions/2026_09_16_0001_initial_core_schema.py
@@ -29,8 +29,8 @@ def upgrade() -> None:
     op.create_table(
         "user",
         sa.Column("id", sa.String(length=36), nullable=False),
-        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
-        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
+        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
+        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
         sa.Column("email", sa.String(length=255), nullable=False),
@@ -66,7 +66,7 @@ def upgrade() -> None:
         sa.Column("emergency_contact_relation", sa.String(length=50), nullable=True),
         sa.Column("abha_number", sa.String(length=17), nullable=True),
         sa.Column("abha_address", sa.String(length=100), nullable=True),
-        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
+        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="RESTRICT"),
         sa.PrimaryKeyConstraint("id"),
     )
@@ -93,7 +93,7 @@ def upgrade() -> None:
         sa.Column("bio", sa.Text(), nullable=True),
         sa.Column("is_available_for_teleconsult", sa.Boolean(), server_default=sa.text("true"), nullable=False),
         sa.Column("hpr_id", sa.String(length=50), nullable=True),
-        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
+        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="RESTRICT"),
         sa.PrimaryKeyConstraint("id"),
     )
@@ -124,7 +124,7 @@ def upgrade() -> None:
         sa.Column("pincode", sa.String(length=10), nullable=False),
         sa.Column("supported_tests", sa.Text(), nullable=True),
         sa.Column("hfr_id", sa.String(length=50), nullable=True),
-        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
+        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="RESTRICT"),
         sa.PrimaryKeyConstraint("id"),
     )
```
