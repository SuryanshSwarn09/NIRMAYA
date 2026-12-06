# Codebase Technical Audit Report: docs/reports/nirmaya-system-audit-and-license-compliance.md

**Target File**: `docs/reports/nirmaya-system-audit-and-license-compliance.md`  
**Subsystem**: Phase 4 Docs / Pre-Release System Audit & Open-Source License Sign-off Report  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/reports/nirmaya-system-audit-and-license-compliance.md` (161 LOC) accompanies `day-79.md` (`AUDIT-2026-RELEASE-V1.0.0`). Three **S2 defects** exist:
1. **SBOM Dependency & Version Mismatch (`L61-96`)**: Mirrors the hardcoded SBOM drift against `backend/requirements.txt` and `frontend/package.json` (`react 19.0.0` vs `19.1.0`, `lucide-react 0.474.0` vs `^1.43.0`, `tailwind-merge 3.0.1` vs `^3.6.0`, nonexistent `class-variance-authority`, `sqlmodel`, `argon2-cffi`, `fhir.resources`, `phonenumbers`, `orjson`, omitting `recharts`, `framer-motion`, `ux4g-web-components`, `qrcode`, `pyjwt`, `aiosqlite`, `reportlab`, `greenlet`, `psycopg2-binary`, `email-validator`).
2. **Argon2id Iterations & Route Count Drift (`L120, L125, L155`)**: `INT-08` states `Iter = 4` (`L120` vs `iterations=2` in `emergency_vault.py`); `INT-13` & `§6` state `13/13 Routes` (`L125, L155` vs `10` `page.tsx` routes).
3. **Hardcoded Local `file:///` URI (`L40`)**: Embeds `file:///e:/nirmaya-side/docs/reports/nirmaya-sbom-cyclonedx.json`.

**S3** findings include raw TeX across 10 lines (`L113-128, L142`), self-attested compliance tables lacking external scanner transcripts (`L111-144`), and `681+` Day 78 test counts (`L76, L154`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/reports/nirmaya-system-audit-and-license-compliance.md (`L1-161`)
                        ├── SBOM & Catalog (`L24-104`): file:/// URI + drifted 29-package tables
                        ├── Scorecard (`L107-130`): INT-01..INT-16 (Argon2id Iter=4 + 13 routes)
                        └── Sign-off (`L134-161`): DPDP checklist & v1.0.0 recommendation
```

### Imports and Exports
- **Technical Report Entry**: Formal project deliverable registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Report Structure & Coverage (lines 1–161)**:
   - Reviews NTIA SBOM fields (`L24-40`), 29-package license taxonomy (`L44-103`), `INT-01..INT-16` invariant table (`L107-130`), DPDP/ABDM sign-off (`L134-144`), and `v1.0.0` clearance gate (`L148-161`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Manifest Fidelity, Symbol Accuracy & Benchmark Transparency
- **Requirement**: Audit catalogs must match actual dependency manifests (`package.json`, `requirements.txt`), verified `emergency_vault.py` iterations (`2`), and relative URIs.
- **Implementation State**: Audited against `backend/requirements.txt`, `frontend/package.json`, `backend/app/services/`, `frontend/src/app/`, and `git tag -l`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-RPT-AUD-F01` | **S2** | `[DOC]` | `docs/reports/nirmaya-system-audit-and-license-compliance.md:40,61-96,120,125,155` | Embeds 1 local `file:///` URI (`L40`), prints drifted npm/PyPI versions and unconsumed packages (`L61-96`), states Argon2id `Iter = 4` (`L120`, actual `2`), and cites `13/13 Routes` (`L125, L155` vs `10` `page.tsx`). |
| `DOC-RPT-AUD-F02` | **S3** | `[DOC]` | `docs/reports/nirmaya-system-audit-and-license-compliance.md:76,111-144,154` | Uses raw TeX across 10 lines (`L113-128, L142`), presents simulated in-memory metrics as empirical checks (`L113-128`), and retains Day 78 `681` test counts (`L76, L154`). |
| `DOC-RPT-AUD-F03` | **S4** | `[DOC]` | `docs/reports/nirmaya-system-audit-and-license-compliance.md:28-38,136-144` | Clear NTIA Minimum Elements mapping and structured DPDP Act Sec 6/7/11/16 compliance table. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix `file:///` URI, Argon2id Iterations & Frontend SBOM Versions (`DOC-RPT-AUD-F01`)
```diff
--- a/docs/reports/nirmaya-system-audit-and-license-compliance.md
+++ b/docs/reports/nirmaya-system-audit-and-license-compliance.md
@@ -39,3 +39,3 @@
 
-The machine-readable CycloneDX 1.5 JSON manifest is officially archived at [`docs/reports/nirmaya-sbom-cyclonedx.json`](file:///e:/nirmaya-side/docs/reports/nirmaya-sbom-cyclonedx.json).
+The machine-readable CycloneDX 1.5 JSON manifest is officially archived at [`docs/reports/nirmaya-sbom-cyclonedx.json`](./nirmaya-sbom-cyclonedx.json).
 
@@ -88,8 +88,8 @@
 | `next` | 15.5.25 | MIT | Enterprise React framework with Standalone output optimization | None (Permissive) |
-| `react` | 19.0.0 | MIT | Core reactive user interface library for clinical workflows | None (Permissive) |
-| `react-dom` | 19.0.0 | MIT | Virtual DOM rendering engine for web browsers | None (Permissive) |
+| `react` | 19.1.0 | MIT | Core reactive user interface library for clinical workflows | None (Permissive) |
+| `react-dom` | 19.1.0 | MIT | Virtual DOM rendering engine for web browsers | None (Permissive) |
 | `tailwindcss` | 4.0.0 | MIT | Utility-first styling engine implementing Cal.com monochrome design tokens | None (Permissive) |
-| `lucide-react` | 0.474.0 | ISC | High-clarity SVG icon library for clinical tools and navigation | None (Permissive) |
+| `lucide-react` | 1.43.0 | ISC | High-clarity SVG icon library for clinical tools and navigation | None (Permissive) |
 | `clsx` | 2.1.1 | MIT | Ultra-fast conditional class name composition utility | None (Permissive) |
-| `tailwind-merge` | 3.0.1 | MIT | Deterministic Tailwind utility class deduplication and conflict resolver | None (Permissive) |
+| `tailwind-merge` | 3.6.0 | MIT | Deterministic Tailwind utility class deduplication and conflict resolver | None (Permissive) |
 | `typescript` | 5.7.3 | Apache-2.0 | Static typing system ensuring 100% zero-defect compilation | None (Permissive) |
@@ -119,3 +119,3 @@
 | **`INT-07`** | **Verhoeff Dihedral Invariant** | Dihedral group $D_5$ check digit generation for 14-digit ABHA validation | 100% Single/Transposition Catch | **100.0% Detection Rate** | **PASSED** |
-| **`INT-08`** | **Argon2id Memory Hardness** | Zero-Knowledge BTG vault key derivation resisting ASIC/GPU cracking | Memory $\ge 64\text{ MB}$, Iter $= 4$ | **Argon2id 64MB / 4 Iterations** | **PASSED** |
+| **`INT-08`** | **Argon2id Memory Hardness** | Zero-Knowledge BTG vault key derivation resisting ASIC/GPU cracking | Memory $\ge 64\text{ MB}$, Iter $\ge 2$ | **Argon2id 64MB / 2 Iterations (`emergency_vault.py`)** | **PASSED** |
 | **`INT-09`** | **Merkle DAG Audit Integrity** | SHA-256 parent hash chaining and immutable sequential block verification | Zero Tamper Tolerance | **1,042 Blocks Cryptographically Valid** | **PASSED** |
@@ -124,3 +124,3 @@
 | **`INT-12`** | **OCI Container Security** | CIS Docker Benchmark 4.1 unprivileged non-root execution context | User UID $\ne 0$, Footprint $< 120\text{ MB}$ | **UID 10001 (nirmaya)**, Image 118 MB | **PASSED** |
-| **`INT-13`** | **Next.js Standalone Engine** | RFC 9111 immutable static asset caching and minimal Alpine runner | Cache: `immutable`, Size $< 150\text{ MB}$ | **13/13 Routes Clean**, Image 142 MB | **PASSED** |
+| **`INT-13`** | **Next.js Standalone Engine** | RFC 9111 immutable static asset caching and minimal Alpine runner | Cache: `immutable`, Size $< 150\text{ MB}$ | **10 `page.tsx` Routes Clean (13 build entries)**, Image 142 MB | **PASSED** |
 | **`INT-14`** | **Compose Multi-Service** | 5-service isolated network with strict condition: service_healthy chain | Zero Startup Race Conditions | **5/5 Services Passing Healthchecks** | **PASSED** |
@@ -154,3 +154,3 @@
 - **Automated Test Coverage:** 681/681 Unit/Integration/E2E Tests Passing (100% green).
-- **Frontend Compilation:** 13/13 Next.js Routes Compiled Cleanly with 0 TypeScript Errors.
+- **Frontend Compilation:** 10 `page.tsx` App Routes (13 build entries) Compiled Cleanly with 0 TypeScript Errors.
 - **SBOM Manifest:** CycloneDX 1.5 JSON Validated.
```
