# Codebase Technical Audit Report: docs/journey/month-3/day-48.md

**Target File**: `docs/journey/month-3/day-48.md`  
**Subsystem**: Phase 4 Docs / Day 48 ABDM M2 Patient Discovery & Fuzzy Matcher Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-3/day-48.md` (121 LOC) logs Milestone `10-03` (Month 3, Week 10), documenting ABDM M2 3-tier patient discovery (`POST /v0.5/care-contexts/discover`, Levenshtein & token-set name similarity, honorific stripping, ±1 yr tolerance, 0.08 ambiguity margin / Error 1441), `POST /api/v1/abdm/m2/bridge/discovery/simulate`, `PatientDiscoverySimulatorModal.tsx`, `10/10` `test_abdm_m2_discovery.py` tests, and `312/312` total passing tests. One **S2 nonexistent frontend directory & App Router route** defect exists:
1. **Nonexistent `components/abdm/` Path & Missing `/abdm/page.tsx` Route (`L92, L100`)**: `L92` states **`frontend/src/components/abdm/PatientDiscoverySimulatorModal.tsx`** and `L100` states **`Mounted in frontend/src/app/abdm/page.tsx`**. Neither directory (`components/abdm/`) nor route (`app/abdm/page.tsx`) exists anywhere in the repository; the modal lives at `frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx` and is launched via `HipBridgeConsoleCard.tsx` inside the Doctor EMR Workspace (`/doctor`).

**S3** findings include personal email exposure `suryanshswarn@gmail.com` (`L4`) and omitted Phase 2/3 PII / unauthenticated simulator endpoint caveats.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-3/day-48.md (`L1-121`)
                        ├── 3-Tier Engine (`L23-72`): Exact ABHA -> Mobile+Fuzzy -> Weighted Ambiguity (<=0.08)
                        ├── Path Drift (`L92, L100`): Wrong components/abdm/ and app/abdm/page.tsx paths
                        └── Tests (`L107-121`): 10/10 test_abdm_m2_discovery.py, 312/312 backend
```

### Imports and Exports
- **Journey Entry**: Historical Milestone `10-03` engineering log linked by `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Multi-Tier Discovery Engine & Simulator Modal (lines 1–121)**:
   - Walks through Tier 1–3 demographic matching (`L23-65`), Indian honorific stripping (`L68-71`), `0.08` ambiguity threshold (`L55-57`), async `/v0.5/care-contexts/discover` & `/discovery/simulate` endpoints (`L77-86`), simulator UI breakdown (`L92-101`), and `10` backend unit/integration tests (`L107-117`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Component & Route References Must Resolve to Repository Files
- **Requirement**: Replace nonexistent `frontend/src/components/abdm/PatientDiscoverySimulatorModal.tsx` (`L92`) and `frontend/src/app/abdm/page.tsx` (`L100`) with `frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx` and its real parent (`HipBridgeConsoleCard.tsx` in `frontend/src/app/doctor/page.tsx`).
- **Implementation State**: Both `L92` and `L100` cite nonexistent directory paths and Next.js routes.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D48-F01` | **S2** | `[DOC]` | `docs/journey/month-3/day-48.md:92,100` | Cites nonexistent path `frontend/src/components/abdm/PatientDiscoverySimulatorModal.tsx` (`L92`) and nonexistent route `frontend/src/app/abdm/page.tsx` (`L100`) instead of `components/clinical/PatientDiscoverySimulatorModal.tsx` mounted via `HipBridgeConsoleCard.tsx` on `/doctor`. |
| `DOC-JRN-D48-F02` | **S3** | `[DOC]` | `docs/journey/month-3/day-48.md:4,84-86,93-98` | Exposes personal email `suryanshswarn@gmail.com` (`L4`) and omits Phase 2/3 unauthenticated `/discovery/simulate` PII leakage & sample PII prefill caveats (`L84-86, L98`). |
| `DOC-JRN-D48-F03` | **S4** | `[DOC]` | `docs/journey/month-3/day-48.md:23-72,107-121` | Thorough documentation of multi-tier Levenshtein matching weights (`0.50`/`0.30`/`0.20`), Error `1441` ambiguity check, and `312/312` tests. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Correct Modal File Path & Parent Workspace (`DOC-JRN-D48-F01`)
```diff
--- a/docs/journey/month-3/day-48.md
+++ b/docs/journey/month-3/day-48.md
@@ -89,16 +89,16 @@
 ## 4. Frontend Cal.com Components
 
-- **`PatientDiscoverySimulatorModal.tsx` (`frontend/src/components/abdm/PatientDiscoverySimulatorModal.tsx`):**
+- **`PatientDiscoverySimulatorModal.tsx` (`frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx`):**
   - Cal.com clean design language (`#ffffff` canvas, hairline `#e5e7eb` borders, `rounded-[8px]` containers, `rounded-[6px]` badges, `#111827` action buttons).
   - Search criteria form: Full Name, 10-digit Mobile, Gender, Year of Birth, ABHA Number/Address, and Match Threshold Slider (0.50 to 1.00).
   - Diagnostic Match Result card:
     - Real-time score gauge (e.g. 95% Match).
     - Dimension-by-dimension radar pill badges (Name: 1.0, YOB: 1.0, Gender: 1.0, Mobile: 1.0).
     - Discovered Patient Demographic Card (Legal Name, Masked Phone, DOB, Gender, ABHA Number).
     - Discovered Care Contexts List (Appointments, Consultations, Diagnostic LOINC orders).
-- **Mounted in `frontend/src/app/abdm/page.tsx`:**
-  - Accessible via "Simulate Patient Discovery" button in the ABDM M2 Bridge Cockpit.
+- **Mounted via `HipBridgeConsoleCard.tsx` in `frontend/src/app/doctor/page.tsx`:**
+  - Accessible via "Simulate Discovery" button inside the HIP Bridge console card in the Doctor EMR Workspace.
```
