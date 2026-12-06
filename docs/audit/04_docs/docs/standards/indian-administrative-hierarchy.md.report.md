# Codebase Technical Audit Report: docs/standards/indian-administrative-hierarchy.md

**Target File**: `docs/standards/indian-administrative-hierarchy.md`  
**Subsystem**: Phase 4 Docs / India 6-Tier Administrative Governance Hierarchy & LGD Multi-Tenancy  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/standards/indian-administrative-hierarchy.md` (206 LOC) documents the 6-tier LGD model, Dual-Plane air-gap, SQL `ltree` DDL, Chain-of-Command provisioning, and 5 `/grill-me` ADRs. Two **S2 schema drifts** exist against `backend/app/models/administrative_hierarchy.py` and `enums.py`:
1. **Nonexistent Sample SQL Columns & Tables (`L153–167`)**: Subtree queries select from **`facilities`** filtering **`WHERE admin_path <@ ...`** and joining **`f.sub_district_id`**, neither of which exists in the SQLAlchemy schema or Alembic migrations (real model table is `administrative_units.path`).
2. **DDL Enum Case/Tier Mismatch (`L96-102, L123-130`)**: Sample SQL creates native PostgreSQL uppercase enums with only 5 tiers in `admin_level_enum` (`COUNTRY`..`SUB_DISTRICT`, omitting Level 0), whereas `administrative_hierarchy.py` (`L50`) stores lowercase values via `native_enum=False` (`AdminLevelEnum` & `GovtDesignationEnum` in `enums.py`).

**S3** findings note inline TeX `$	o$` (`L204`), `80-day` plan ref (`L205`), and omitted SQLite `String(255)` fallback dialect note (`L94, L117`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/standards/indian-administrative-hierarchy.md (`L1-206`)
                        ├── 6-Tier Tree (`L10-49`): Level 5 India .. Level 0 Facility
                        ├── Schema Drift (`L96-167`): native uppercase DDL + nonexistent facilities.admin_path
                        └── Delegation (`L171-205`): Chain-of-Command sequence + 5 ADRs
```

### Imports and Exports
- **Documentation Asset**: Registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Document Scope (lines 1–206)**:
   - Defines Levels 5–0 LGD command hierarchy (`L10-49`), Dual-Plane privacy barrier (`L53-86`), sample PostgreSQL `ltree` DDL & queries (`L90-167`), Chain-of-Command sequence (`L171-191`), and ADR table (`L195-205`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Architecture Stack & Route/Schema Alignment
- **Requirement**: SQL examples must match `administrative_units` (`path`), `administrative_officers` (`jurisdiction_path`), and `native_enum=False` lowercase enums in `enums.py`.
- **Implementation State**: Audited against `backend/app/`, `frontend/src/app/`, and `docs/` companions.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-STD-LGD-F01` | **S2** | `[DOC]` | `docs/standards/indian-administrative-hierarchy.md:96-102,123-130,153-167` | Sample queries reference nonexistent `facilities.admin_path` and `facilities.sub_district_id` (`L153-167`), and DDL shows native uppercase `ENUM` types instead of `native_enum=False` lowercase `AdminLevelEnum`/`GovtDesignationEnum`. |
| `DOC-STD-LGD-F02` | **S3** | `[DOC]` | `docs/standards/indian-administrative-hierarchy.md:94,117,204-205` | Uses raw TeX `$	o$` (`L204`), `80-day` master plan phrasing (`L205`), and omits SQLite `LTreePath` dialect fallback (`L94, L117`). |
| `DOC-STD-LGD-F03` | **S4** | `[DOC]` | `docs/standards/indian-administrative-hierarchy.md:24-86,171-205` | Clear Mermaid hierarchy, Dual-Plane air-gap ASCII topology, and 5-row `/grill-me` ADR log. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align `ltree` Sample Queries with `administrative_units` & `native_enum=False` (`DOC-STD-LGD-F01`)
```diff
--- a/docs/standards/indian-administrative-hierarchy.md
+++ b/docs/standards/indian-administrative-hierarchy.md
@@ -95,9 +95,3 @@
 
-CREATE TYPE admin_level_enum AS ENUM (
-    'COUNTRY', 
-    'STATE', 
-    'DIVISION', 
-    'DISTRICT', 
-    'SUB_DISTRICT'
-);
+-- ORM maps AdminLevelEnum (lowercase strings, native_enum=False) across 5 LGD levels (with facility Level 0 attached downstream):
 
@@ -122,10 +116,3 @@
 ```sql
-CREATE TYPE govt_designation_enum AS ENUM (
-    'NATIONAL_DIRECTOR',
-    'STATE_SECRETARY',
-    'DIVISIONAL_COMMISSIONER',
-    'DISTRICT_MAGISTRATE',
-    'CHIEF_MEDICAL_OFFICER',
-    'BLOCK_MEDICAL_OFFICER'
-);
+-- ORM maps GovtDesignationEnum (lowercase strings, native_enum=False): 'national_director' .. 'block_medical_officer'
 
@@ -150,8 +137,8 @@
 
-1. **Find all hospitals and clinics in their district & all child tehsils:**
+1. **Find all subordinate administrative units in Pune district & child tehsils:**
    ```sql
-   SELECT * FROM facilities 
-   WHERE admin_path <@ 'india.27.492';
+   SELECT * FROM administrative_units
+   WHERE path <@ 'india.27.492';
    ```
-2. **Aggregate all dengue cases across the district in the past 14 days:**
+2. **Conceptual district-level dengue aggregation pattern (command telemetry served by `command_center_service.py`):**
    ```sql
@@ -159,7 +146,4 @@
    FROM clinical_conditions c
-   JOIN facilities f ON c.facility_id = f.id
-   JOIN administrative_units au ON f.sub_district_id = au.id
-   WHERE f.admin_path <@ 'india.27.492'
-     AND c.code_value = '38362002' -- SNOMED code for Dengue
-     AND c.recorded_date >= NOW() - INTERVAL '14 days'
+   JOIN administrative_units au ON au.path <@ 'india.27.492'
+   WHERE c.code = '38362002' -- SNOMED code for Dengue
    GROUP BY au.name
```
