# Codebase Technical Audit Report: package.json

**Target File**: `package.json`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Monorepo Root Orchestration Manifest  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
Root `package.json` (35 LOC) coordinates cross-stack developer workflows for the NIRMAYA monorepo (`"name": "nirmaya"`, `"version": "0.1.0"`, `"private": true`) via npm lifecycle scripts spanning PowerShell/Bash dev launchers (`dev`, `dev:bash`), backend/frontend build & test commands (`dev:frontend`, `dev:backend`, `build`, `build:frontend`, `test:backend`, `test`), and environment diagnostics (`doctor`). Audit identified **zero S0/S1 defects**, **one S2 defect (`L10-15`, `L34`)**: declares **`"license": "MIT"` (`L34`)** directly contradicting `"Apache-2.0"` asserted in `backend/Dockerfile` and backend `release_service`, AND invokes bare **`python`** (`cd backend && python -m uvicorn ...`, `cd backend && python -m pytest ...`, `python scripts/doctor.py`) instead of `backend/.venv` + includes `&&` chains incompatible with legacy Windows PowerShell 5.1 shells; plus **one S3 version skew defect (`L3`)**: `"version": "0.1.0"` disagrees with `VERSION` (`1.2.0`).

### Architectural Topology & Flow
```text
  package.json (L1-35)
   ├── L3: version "0.1.0" (stale vs VERSION "1.2.0")
   ├── scripts: dev (./scripts/run-dev.ps1), dev:bash, dev:frontend, dev:backend (bare python)
   │            build, build:frontend, test:backend, test (&& chains + bare python), doctor
   └── L34: "license": "MIT" (CONFLICTS with Apache-2.0 in backend artifacts!)
```

### Imports and Exports
- **Lifecycle Scripts**: `dev`, `dev:bash`, `dev:frontend`, `dev:backend`, `build`, `build:frontend`, `test:backend`, `test`, `doctor`.
- **Metadata**: `"homepage": "https://suryanshs-projects.gitbook.io/nirmaya-docs"`, `"author": "Suryansh Swarn"`, `"license": "MIT"` (`L34`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Monorepo Identity (`L1-4`, `L32-35`)**: Names the repository `"nirmaya"`, marks it `"private": true`, pins stale `"version": "0.1.0"` (`L3`), links to the GitBook documentation homepage, credits author `"Suryansh Swarn"`, and declares `"license": "MIT"` (`L34`).
2. **Task Runner Scripts (`scripts`)**: Delegates dual-stack startup to `./scripts/run-dev.ps1` / `run-dev.sh`, runs frontend tasks via `npm --prefix frontend ...`, and invokes backend Uvicorn, pytest, and `scripts/doctor.py` through bare `python` invocations chained with `&&`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Canonical License Consistency & Isolated Virtualenv Execution
- **Requirement**: Repository-wide license metadata must agree across root `package.json`, `LICENSE`, `frontend/package.json`, `backend/Dockerfile`, and runtime `release_service`; developer scripts must avoid leaking into global system Python installs when `backend/.venv` exists and avoid failing silently on outdated shells.
- **Implementation State**:
  - `"license": "MIT"` (`L34`) conflicts with `"Apache-2.0"` shipped in backend release metadata (`S2`).
  - Bare `python` in `dev:backend`, `test:backend`, `test`, and `doctor` resolves whichever interpreter leads `%PATH%` (frequently lacking `pytest`/`uvicorn`/ML deps isolated in `backend/.venv`), while `build` re-runs `npm --prefix frontend install` instead of reproducible `npm --prefix frontend ci` (`S2`).
  - `"version": "0.1.0"` (`L3`) remains pinned at initial scaffolding version while `VERSION` sits at `1.2.0` (`S3`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-RPJ-01` | **S2** | `[COMP]` | `package.json:10-15,34` | Declares conflicting `"license": "MIT"` (`L34`) contradicting `Apache-2.0` declared in backend Docker/release services; invokes bare `python` ignoring `backend/.venv` across `dev:backend`, `test:backend`, `test`, and `doctor`; and runs `npm install` instead of `npm ci` inside `build`. |
| `CFG-RPJ-02` | **S3** | `[CFG]` | `package.json:3` | Stale `"version": "0.1.0"` mismatches `VERSION` (`1.2.0`). |
| `CFG-RPJ-03` | **S4** | `[BUILD]` | `package.json:1-35` | Clean root orchestration shortcuts (`dev`, `dev:bash`, `dev:frontend`, `build:frontend`, `doctor`), `"private": true`, and canonical GitBook `homepage` URL. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align Monorepo Version & License Metadata (`CFG-RPJ-01`, `CFG-RPJ-02`)
```diff
--- a/package.json
+++ b/package.json
@@ -1,10 +1,10 @@
 {
   "name": "nirmaya",
-  "version": "0.1.0",
+  "version": "1.2.0",
   "private": true,
```
```diff
--- a/package.json
+++ b/package.json
@@ -31,5 +31,5 @@
   "homepage": "https://suryanshs-projects.gitbook.io/nirmaya-docs",
   "author": "Suryansh Swarn",
-  "license": "MIT"
+  "license": "Apache-2.0"
 }
```
> **Note**: Also update `dev:backend`, `test:backend`, `test`, and `doctor` scripts to resolve `.venv` Python (`node` wrapper or cross-env helper) and swap `npm --prefix frontend install` in `build` for `npm --prefix frontend ci`.
