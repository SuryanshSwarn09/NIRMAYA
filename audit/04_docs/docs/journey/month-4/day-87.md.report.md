# Codebase Technical Audit Report: docs/journey/month-4/day-87.md

**Target File**: `docs/journey/month-4/day-87.md`  
**Subsystem**: Phase 4 Docs / Day 87 Strict CoWIN/DigiLocker 3-Tile Citizen Portal Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-4/day-87.md` (103 LOC) documents `Milestone 18-02`: `/api/v1/patient/citizen-portal/*` (`4` routes matching `citizen_portal.py`), 4 patient UI components (`DpiHealthIdTile`, `DpiQrCheckInModal`, `DpiActiveMedicinesTile`, `DpiPastVisitsTile` verified via `patient/page.tsx`), and `26/26` tests in `test_citizen_portal.py`.

One **S2 defect**: **11 hardcoded local `file:///e:/nirmaya-side/...` URIs** (`L79-83, L98-103`).

**S3** notes inline LaTeX (`L6, L69, L92`), speculative `Test Suite Target` header (`L6`), in-memory LRU/fixture delivery in `citizen_portal_service.py` (`AsyncSession=False`, `L41-51, L66-70`) rather than live EHR DB queries, and `13` route phrasing (`L89`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-4/day-87.md (`L1-103`)
                        ├── 3-Tile Architecture (`L25-52`): Health ID + Medicines + Visits
                        ├── Defect (`L79-83,98-103`): 11 file:///e:/nirmaya-side/... URIs
                        └── Verification (`L72-93`): 4 REST routes + 26/26 tests + 903/903 total
```

### Imports and Exports
- **Journey Entry**: Month-4 engineering log registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Daily Engineering Scope (lines 1–103)**:
   - Describes CoWIN-inspired 3-tile UI (`L10-19`), Mermaid topology (`L25-52`), schemas and `_parse_frequency_code` service logic (`L58-70`), 4 REST endpoints (`L72-76`), React components (`L78-83`), and `26/26` / `903/903` test metrics (`L87-103`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Repository Link Integrity & Codebase Grounding
- **Requirement**: All documentation links must use relative repository paths.
- **Implementation State**: Directly verified against `backend/` (`endpoints/`, `services/`, `tests/`) and `frontend/src/app/*/page.tsx`; discrepancies are patched below.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D87-F01` | **S2** | `[DOC]` | `docs/journey/month-4/day-87.md:79-83,98-103` | Embeds 11 local Windows `file:///e:/nirmaya-side/...` URIs across UI and artifact lists that fail externally. |
| `DOC-JRN-D87-F02` | **S3** | `[DOC]` | `docs/journey/month-4/day-87.md:6,41-51,66-70,89,92` | Contains raw LaTeX (`L6, L69, L92`), prospective `Test Suite Target` phrasing (`L6`), omits volatile RAM/fixture store caveat for `citizen_portal_service.py` (`AsyncSession=False`), and cites `13` routes vs `10` `page.tsx` routes (`L89`). |
| `DOC-JRN-D87-F03` | **S4** | `[DOC]` | `docs/journey/month-4/day-87.md:25-83,87-91` | Accurate 3-tile design, exact `/api/v1/patient/citizen-portal/*` REST routes, verified `patient/page.tsx` integration, and `26` test defs in `test_citizen_portal.py` (`903/903` cumulative). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace 11 `file:///` URIs with Relative Repository Paths (`DOC-JRN-D87-F01`)
```diff
--- a/docs/journey/month-4/day-87.md
+++ b/docs/journey/month-4/day-87.md
@@ -78,7 +78,7 @@
 ### Component D: Cal.com Design System Frontend UI
-- [`DpiHealthIdTile`](file:///e:/nirmaya-side/frontend/src/components/patient/DpiHealthIdTile.tsx): Tile 1 component rendering the ABHA ID card, 1-click copy action, and hospital OPD scan button.
-- [`DpiQrCheckInModal`](file:///e:/nirmaya-side/frontend/src/components/patient/DpiQrCheckInModal.tsx): Full-screen maximum-brightness modal for hospital OPD scanners.
-- [`DpiActiveMedicinesTile`](file:///e:/nirmaya-side/frontend/src/components/patient/DpiActiveMedicinesTile.tsx): Tile 2 component rendering plain Morning/Afternoon/Night indicators, meal instructions, and refill countdowns.
-- [`DpiPastVisitsTile`](file:///e:/nirmaya-side/frontend/src/components/patient/DpiPastVisitsTile.tsx): Tile 3 component with tabbed filtering and 1-click signed PDF summaries.
-- [`PatientVaultPage`](file:///e:/nirmaya-side/frontend/src/app/patient/page.tsx): Updated with dual-mode switching and integrated with `CalcomDependentSwitcher`.
+- [`DpiHealthIdTile`](../../../frontend/src/components/patient/DpiHealthIdTile.tsx): Tile 1 component rendering the ABHA ID card, 1-click copy action, and hospital OPD scan button.
+- [`DpiQrCheckInModal`](../../../frontend/src/components/patient/DpiQrCheckInModal.tsx): Full-screen maximum-brightness modal for hospital OPD scanners.
+- [`DpiActiveMedicinesTile`](../../../frontend/src/components/patient/DpiActiveMedicinesTile.tsx): Tile 2 component rendering plain Morning/Afternoon/Night indicators, meal instructions, and refill countdowns.
+- [`DpiPastVisitsTile`](../../../frontend/src/components/patient/DpiPastVisitsTile.tsx): Tile 3 component with tabbed filtering and 1-click signed PDF summaries.
+- [`PatientVaultPage`](../../../frontend/src/app/patient/page.tsx): Updated with dual-mode switching and integrated with `CalcomDependentSwitcher`.
 
@@ -97,7 +97,7 @@
 
-- Schemas: [`backend/app/schemas/citizen_portal.py`](file:///e:/nirmaya-side/backend/app/schemas/citizen_portal.py)
-- Service: [`backend/app/services/citizen_portal_service.py`](file:///e:/nirmaya-side/backend/app/services/citizen_portal_service.py)
-- Endpoints: [`backend/app/api/v1/endpoints/citizen_portal.py`](file:///e:/nirmaya-side/backend/app/api/v1/endpoints/citizen_portal.py)
-- UI Components: [`frontend/src/components/patient/`](file:///e:/nirmaya-side/frontend/src/components/patient/)
-- Tests: [`backend/tests/test_citizen_portal.py`](file:///e:/nirmaya-side/backend/tests/test_citizen_portal.py)
-- Page: [`frontend/src/app/patient/page.tsx`](file:///e:/nirmaya-side/frontend/src/app/patient/page.tsx)
+- Schemas: [`backend/app/schemas/citizen_portal.py`](../../../backend/app/schemas/citizen_portal.py)
+- Service: [`backend/app/services/citizen_portal_service.py`](../../../backend/app/services/citizen_portal_service.py)
+- Endpoints: [`backend/app/api/v1/endpoints/citizen_portal.py`](../../../backend/app/api/v1/endpoints/citizen_portal.py)
+- UI Components: [`frontend/src/components/patient/`](../../../frontend/src/components/patient/)
+- Tests: [`backend/tests/test_citizen_portal.py`](../../../backend/tests/test_citizen_portal.py)
+- Page: [`frontend/src/app/patient/page.tsx`](../../../frontend/src/app/patient/page.tsx)
```
