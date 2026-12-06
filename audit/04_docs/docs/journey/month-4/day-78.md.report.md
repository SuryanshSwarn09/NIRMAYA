# Codebase Technical Audit Report: docs/journey/month-4/day-78.md

**Target File**: `docs/journey/month-4/day-78.md`  
**Subsystem**: Phase 4 Docs / Day 78 High-Definition Demo, Presentation Suite & Sandbox Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-4/day-78.md` (83 LOC) documents `Milestone 16-03` (`demo_service.py`, 5 reproducible demo scenarios `SCN-OPD-01`..`SCN-IDSP-05`, 12 defense slides, `/api/v1/demo/*`, `InteractiveDemoSandboxCard.tsx`, and `17/17` tests). One **S2 discrepancy** was found: `L13` and `L60` state `InteractiveDemoSandboxCard.tsx` is mounted inside the clinician workspace (`frontend/src/app/doctor/page.tsx`), whereas codebase search proves it is mounted in `frontend/src/app/admin/page.tsx`.

**S3** findings note that `demo_service.py` (`AsyncSession=False`) returns deterministic in-memory scripted scenario steps rather than real SQL/MED `postgres_fdw`, Kerberos mTLS, or SQLite WAL operations (`L25-29`), and cites `13/13` Next.js routes vs `10` `page.tsx` files (`L82`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-4/day-78.md (`L1-83`)
                        ├── Demo Matrix (`L19-47`): 5 scenarios + 12 presentation slides
                        ├── Defect (`L13,60`): mounted in admin/page.tsx, not doctor/page.tsx
                        └── Verification (`L49-83`): 5 REST routes + 17/17 test_interactive_demo.py
```

### Imports and Exports
- **Journey Entry**: Month-4 engineering log registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Daily Engineering Scope (lines 1–83)**:
   - Documents 5 deterministic scenarios (`L19-29`), 12-slide defense index (`L31-47`), 5 `/api/v1/demo/*` endpoints (`L49-56`), `InteractiveDemoSandboxCard.tsx` UI (`L58-65`), companion scripts (`L67-70`), and `17/17` / `681/681` test coverage (`L74-83`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Repository Link Integrity & Codebase Grounding
- **Requirement**: Verify exact `frontend/src/app/*/page.tsx` import location for `InteractiveDemoSandboxCard.tsx`.
- **Implementation State**: Directly verified against `backend/` (`endpoints/`, `services/`, `tests/`) and `frontend/src/app/*/page.tsx`; discrepancies are patched below.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D78-F01` | **S2** | `[DOC]` | `docs/journey/month-4/day-78.md:13,60` | Claims `InteractiveDemoSandboxCard.tsx` is mounted in the clinician workspace / `frontend/src/app/doctor/page.tsx` (`L13, L60`), whereas it is actually mounted in `frontend/src/app/admin/page.tsx`. |
| `DOC-JRN-D78-F02` | **S3** | `[DOC]` | `docs/journey/month-4/day-78.md:25-29,82` | Describes live `postgres_fdw`, Kerberos mTLS, and SQLite WAL steps (`L25-29`) without clarifying `demo_service.py` runs in-memory simulated scenarios (`AsyncSession=False`); cites `13/13` routes vs `10` `page.tsx` routes (`L82`). |
| `DOC-JRN-D78-F03` | **S4** | `[DOC]` | `docs/journey/month-4/day-78.md:19-57,67-80` | Accurately documents all 5 scenarios, 12 slide topics, 5 `/api/v1/demo/*` endpoints, companion docs (`nirmaya-capstone-presentation-deck.md`, `nirmaya-interactive-demo-script.md`), and `17/17` tests. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Correct `InteractiveDemoSandboxCard.tsx` Mount Route to `admin/page.tsx` (`DOC-JRN-D78-F01`)
```diff
--- a/docs/journey/month-4/day-78.md
+++ b/docs/journey/month-4/day-78.md
@@ -12,3 +12,3 @@
 
-The implementation introduces 5 reproducible clinical demonstration scenarios that execute deterministically without external network flakiness, a 12-slide capstone presentation deck engine embedded directly in the API and markdown, a timed 10-minute live demonstration script with explicit operator actions, and an interactive Cal.com monochrome UI sandbox (`InteractiveDemoSandboxCard.tsx`) mounted inside the clinician workspace.
+The implementation introduces 5 reproducible clinical demonstration scenarios that execute deterministically without external network flakiness, a 12-slide capstone presentation deck engine embedded directly in the API and markdown, a timed 10-minute live demonstration script with explicit operator actions, and an interactive Cal.com monochrome UI sandbox (`InteractiveDemoSandboxCard.tsx`) mounted inside the administrative portal (`/admin`).
 
@@ -59,3 +59,3 @@
 
-A dedicated interactive React component mounted in `frontend/src/app/doctor/page.tsx`:
+A dedicated interactive React component mounted in `frontend/src/app/admin/page.tsx`:
 - **Visual Design:** Strictly compliant with Cal.com monochrome design tokens (`#ffffff` canvas, `#f9fafb` card surfaces, `#e5e7eb` hairline borders, `#111111` action buttons, neutral/emerald badges).
```
