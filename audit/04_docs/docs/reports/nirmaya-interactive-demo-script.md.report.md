# Codebase Technical Audit Report: docs/reports/nirmaya-interactive-demo-script.md

**Target File**: `docs/reports/nirmaya-interactive-demo-script.md`  
**Subsystem**: Phase 4 Docs / Timed 10-Minute Interactive Demonstration Script  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/reports/nirmaya-interactive-demo-script.md` (117 LOC) provides the 10-minute committee walkthrough aligned with `demo_service.py`. Two concrete **S2 defects** exist:
1. **Wrong Portal URL for Benchmark & Sandbox Cards (`L7, L29, L32`)**: Directs presenters to `http://localhost:3000/doctor` to view the `Subsystem Performance Benchmark Suite`, `Interactive Demonstration Sandbox`, and `Slide Deck Navigator`, whereas `PerformanceBenchmarkCard`, `InteractiveDemoSandboxCard`, and `ProductionReleaseCard` are mounted in **`frontend/src/app/admin/page.tsx` (`/admin`)**, NOT `/doctor`.
2. **Unencrypted SQLite & Wrong Argon2id Iterations (`L66, L82`)**: Line `66` prints Argon2id `$t=4$` (actual in `emergency_vault.py`: `iterations=2`), and line `82` claims `local encrypted SQLite database (nirmaya_edge.db)` (actual: unencrypted `sqlite+aiosqlite`).

**S3** notes raw TeX (`L48, L66, L100`) and omission that `demo_service.py` scenarios execute in-memory deterministic responses (`AsyncSession=False`) rather than live Argon2id, `postgres_fdw`, or SQLite mutations.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/reports/nirmaya-interactive-demo-script.md (`L1-117`)
                        ├── Defect 1 (`L7,29,32`): Points sandbox/benchmark walkthrough to /doctor instead of /admin
                        ├── Defect 2 (`L66,82`): Argon2id t=4 vs 2 & encrypted SQLite overclaim
                        └── Parts 1–6 (`L26-117`): 5 demo scenarios + Slide Deck Navigator
```

### Imports and Exports
- **Technical Report Entry**: Formal project deliverable registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Report Structure & Coverage (lines 1–117)**:
   - Provides timing breakdown (`L11-21`), presenter talking points and UI clicks for Benchmark (`L26-35`), 5 demo scenarios (`L39-101`), and `pytest backend/tests/test_interactive_demo.py` close (`L105-117`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Manifest Fidelity, Symbol Accuracy & Benchmark Transparency
- **Requirement**: Demo runbooks must direct operators to the actual mounted route (`/admin`) and match implemented Argon2id/SQLite parameters.
- **Implementation State**: Audited against `backend/requirements.txt`, `frontend/package.json`, `backend/app/services/`, `frontend/src/app/`, and `git tag -l`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-RPT-DEMO-F01` | **S2** | `[DOC]` | `docs/reports/nirmaya-interactive-demo-script.md:7,29,32,66,82` | Directs presenters to `/doctor` (`L7, L29, L32`) where `PerformanceBenchmarkCard` and `InteractiveDemoSandboxCard` are NOT mounted (they reside in `/admin`), states Argon2id `t=4` (`L66`, actual: `2`), and claims encrypted SQLite (`L82`). |
| `DOC-RPT-DEMO-F02` | **S3** | `[DOC]` | `docs/reports/nirmaya-interactive-demo-script.md:48,66,100,108` | Contains inline TeX (`L48, L66, L100`) and omits disclaimer that all 5 scenarios in `demo_service.py` run simulated in-memory step outputs. |
| `DOC-RPT-DEMO-F03` | **S4** | `[DOC]` | `docs/reports/nirmaya-interactive-demo-script.md:11-21,113-116` | Structured 6-segment 10-minute presentation pacing and valid `pytest backend/tests/test_interactive_demo.py -v` command. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Update Walkthrough URL to `/admin` & Correct Argon2id/SQLite Claims (`DOC-RPT-DEMO-F01`)
```diff
--- a/docs/reports/nirmaya-interactive-demo-script.md
+++ b/docs/reports/nirmaya-interactive-demo-script.md
@@ -6,3 +6,3 @@
 **Environment Prerequisites:** NIRMAYA Full-Stack Cluster (FastAPI + Next.js 15 + PostgreSQL 16 + Redis 7 + Caddy)  
-**Host URL:** `http://localhost:3000/doctor` or Production Domain  
+**Host URL:** `http://localhost:3000/admin` (and `/doctor`) or Production Domain  
 
@@ -14,3 +14,3 @@
 | :--- | :--- | :--- | :--- |
-| **Part 1** | 00:00 - 01:30 | Sovereign Monorepo & Clinical EMR | Overview of clinician portal, queue management, demographic lookup |
+| **Part 1** | 00:00 - 01:30 | Sovereign Monorepo & Clinical EMR | Overview of admin/benchmark portal, metrics, live micro-benchmarks |
 | **Part 2** | 01:30 - 03:30 | Citizen Consultation & HL7 FHIR R4 | Patient intake, LOINC vitals, DDI check, prescription, Merkle append |
@@ -25,9 +25,9 @@
 
-### Part 1: Sovereign Monorepo & Clinician Portal (00:00 - 01:30)
+### Part 1: Sovereign Monorepo & Platform Portal (00:00 - 01:30)
 
 **Presenter Talking Points:**
-> "Welcome everyone. NIRMAYA is an open-source, sovereign, and zero-trust national health information network engineered for 1.4 billion Indian citizens. We are currently viewing the live clinician portal at `/doctor`. Notice the clean Cal.com minimalist monochrome interface with zero gradients and clear visual affordances designed for high-throughput OPD environments."
+> "Welcome everyone. NIRMAYA is an open-source, sovereign, and zero-trust national health information network engineered for 1.4 billion Indian citizens. We are currently viewing the platform administration & benchmark console at `/admin`. Notice the clean Cal.com minimalist monochrome interface with zero gradients and clear visual affordances."
 
 **Actions to Perform:**
-1. Open web browser to `http://localhost:3000/doctor`.
+1. Open web browser to `http://localhost:3000/admin`.
 2. Scroll to the **Subsystem Performance & Interoperability Benchmark Suite** card.
@@ -65,3 +65,3 @@
    - Step 1: Authenticates ER attending physician and records clinical justification.
-   - Step 2: Derives ephemeral 256-bit vault master key using Argon2id ($m=64\text{MB}, t=4$).
+   - Step 2: Derives ephemeral 256-bit vault master key using Argon2id ($m=64\text{MB}, t=2, p=2$).
    - Step 3: Executes authenticated AES-256-GCM decryption: reveals critical blood group `O+` and Penicillin allergy in 3.12ms.
@@ -81,3 +81,3 @@
 2. Click **Execute Live Scenario**:
-   - Step 1: Authors patient encounter in local encrypted SQLite database (`nirmaya_edge.db`) while disconnected.
+   - Step 1: Authors patient encounter in local `sqlite+aiosqlite` database (`nirmaya_edge.db`) while disconnected.
    - Step 2: Packages events into batch payload with monotonic vector clock timestamps (`phc_rampur: 142`).
```
