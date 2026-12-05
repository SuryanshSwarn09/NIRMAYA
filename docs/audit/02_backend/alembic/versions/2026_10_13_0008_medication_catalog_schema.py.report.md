# Codebase Technical Audit Report: alembic/versions/2026_10_13_0008_medication_catalog_schema.py

**Target File**: `backend/alembic/versions/2026_10_13_0008_medication_catalog_schema.py`  
**Subsystem**: Backend Database / Medication Catalog & Formulary Schema (0008)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/alembic/versions/2026_10_13_0008_medication_catalog_schema.py` creates the master `medication` formulary table storing RxNorm codes, WHO-ATC therapeutic classes, SNOMED dose forms/routes, strength, controlled-substance metadata, formulary tiers, and package payloads. Crucially, this migration introduces a **fatal PostgreSQL deployment blocker (S0)**: `is_prescription_required` and `is_controlled_substance` declare `sa.Boolean()` columns with raw integer literals `server_default=sa.text("1")` and `sa.text("0")`. While SQLite tolerates integers for booleans, PostgreSQL strictly rejects `DEFAULT 1` / `DEFAULT 0` on `BOOLEAN` columns (`DatatypeMismatchError`), crashing `alembic upgrade head` on fresh PostgreSQL setups! Additionally, `rxnorm_code` lacks uniqueness constraints with strength/form, and 11 single-column indexes cause unnecessary write amplification.

### Architectural Topology & Flow
```
               [Alembic Upgrade (`0007` -> `0008_medication_catalog_schema`)]
                                             │
                                             ▼
                         Creates `medication` Formulary Table
                         * BLOCKER (S0): `is_prescription_required` DEFAULT 1
                                         `is_controlled_substance` DEFAULT 0
                           (PostgreSQL rejects integer DEFAULT on BOOLEAN!)
                                             │
                         Referenced by `medication_request` (0009) & `dispense` (0010)
```

### Imports and Exports
- **External Imports**: `typing.Sequence`, `typing.Union`, `alembic.op`, `sqlalchemy as sa`.
- **Revision Metadata**:
  - `revision = "0008_medication_catalog_schema"`
  - `down_revision = "0007_diagnostics_schema"`
- **Exposed Callables**: `upgrade`, `downgrade`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **`medication` Table Definition (lines 26–53)**:
   - Creates `medication` with UUID PK `id`, timestamps, `name`, `generic_name`, `brand_name`, `rxnorm_code`, `atc_code`, `snomed_code`, dosage `form`, `route`, `strength`, `active_ingredient`, boolean flags `is_prescription_required` (`server_default=sa.text("1")`) and `is_controlled_substance` (`server_default=sa.text("0")`), `formulary_tier`, `status`, clinical warnings, and `package_info` (`sa.JSON()`).

2. **Index Setup & Teardown (lines 55–80)**:
   - Creates 11 separate single-column indexes and drops them in reverse during `downgrade()`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Cross-Dialect SQLAlchemy Boolean Default Compatibility (S0 Blocker)
- **Requirement**: Boolean columns in dialect-agnostic Alembic migrations must always use `sa.true()` / `sa.false()` (which compile to PostgreSQL `true`/`false` and SQLite `1`/`0`), NEVER hardcoded integer `sa.text("1")` / `sa.text("0")`.
- **Implementation State**: Lines 44–45 set `sa.Boolean()` with `server_default=sa.text("1")` and `sa.text("0")`. Executing `alembic upgrade head` against PostgreSQL deterministically aborts with `DatatypeMismatchError: column "is_prescription_required" is of type boolean but default expression is of type integer`.

### 2. Invariant: Formulary Deduplication & JSONB Storage
- **Requirement**: Master drug catalogs require uniqueness over normalized identifiers (e.g., `(rxnorm_code, form, strength)` or `rxnorm_code` + `brand_name`) to prevent duplicate formulary records corrupting DDI screens. `package_info` should use `JSONB` on PostgreSQL.
- **Implementation State**: Line 58 indexes `rxnorm_code` with `unique=False`, allowing arbitrary duplicates, and line 51 uses plain `sa.JSON()`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MIG-0008-F01` | **S0** | `[QUAL]` | `0008_medication_catalog_schema.py:44-45` | `is_prescription_required` and `is_controlled_substance` declare `sa.Boolean()` with integer literals `sa.text("1")` / `sa.text("0")` instead of `sa.true()` / `sa.false()`, crashing `alembic upgrade` on PostgreSQL with `DatatypeMismatchError`. |
| `BE-MIG-0008-F02` | **S2** | `[QUAL]` | `0008_medication_catalog_schema.py:34,51,58` | Non-unique `rxnorm_code` index allows conflicting duplicate formulary entries for identical drug formulations, and `package_info` uses plain `sa.JSON()` instead of Postgres `JSONB`. |
| `BE-MIG-0008-F03` | **S3** | `[QUAL]` | `0008_medication_catalog_schema.py:29-30,55-65` | Non-nullable `created_at`/`updated_at` omit `server_default=sa.func.now()`, and 11 single-column B-tree indexes create insert overhead on low-cardinality columns (`form`, `route`, `formulary_tier`). |
| `BE-MIG-0008-F04` | **S4** | `[DOC]` | `0008_medication_catalog_schema.py:7-12` | Missing Indian NLEM (National List of Essential Medicines) and CDSCO Schedule H/H1/X regulatory mapping notes. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace Integer Boolean Defaults with `sa.true()` / `sa.false()` for PostgreSQL Compatibility (`BE-MIG-0008-F01`, `BE-MIG-0008-F02`)
```diff
--- a/backend/alembic/versions/2026_10_13_0008_medication_catalog_schema.py
+++ b/backend/alembic/versions/2026_10_13_0008_medication_catalog_schema.py
@@ -14,6 +14,7 @@
 from typing import Sequence, Union
 from alembic import op
 import sqlalchemy as sa
+from sqlalchemy.dialects import postgresql
 
 # revision identifiers, used by Alembic.
 revision: str = "0008_medication_catalog_schema"
@@ -41,14 +42,14 @@ def upgrade() -> None:
         sa.Column("route", sa.String(length=50), nullable=False, server_default="oral"),
         sa.Column("strength", sa.String(length=64), nullable=False),
         sa.Column("active_ingredient", sa.String(length=255), nullable=False),
-        sa.Column("is_prescription_required", sa.Boolean(), nullable=False, server_default=sa.text("1")),
-        sa.Column("is_controlled_substance", sa.Boolean(), nullable=False, server_default=sa.text("0")),
+        sa.Column("is_prescription_required", sa.Boolean(), nullable=False, server_default=sa.true()),
+        sa.Column("is_controlled_substance", sa.Boolean(), nullable=False, server_default=sa.false()),
         sa.Column("formulary_tier", sa.String(length=50), nullable=False, server_default="tier_1_generic"),
         sa.Column("status", sa.String(length=50), nullable=False, server_default="active"),
         sa.Column("description", sa.Text(), nullable=True),
         sa.Column("contraindications_summary", sa.Text(), nullable=True),
         sa.Column("storage_instructions", sa.String(length=255), nullable=True),
-        sa.Column("package_info", sa.JSON(), nullable=True),
+        sa.Column("package_info", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True),
         sa.PrimaryKeyConstraint("id"),
     )
```
