# Codebase Technical Audit Report: backend/requirements.txt

**Target File**: `backend/requirements.txt`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Backend Python Package Manifest  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/requirements.txt` (21 LOC) specifies the Python packages installed during Docker build (`Dockerfile:31`).

AST scanning across all files in `backend/app/` uncovered **one S2 dependency integrity defect (`L1–20`)**:
- [dependency_scanner.py:13](file:///e:/nirmaya-side/backend/app/services/dependency_scanner.py#L13) directly imports **`packaging`**, which is **omitted** from `requirements.txt` (surviving only via transitive `pytest`/`setuptools`).
- Six modules (`rsa.py`, `abdm_crypto.py`, `abdm_transfer.py`, `benchmark_service.py`, `demo_service.py`, `emergency_vault.py`) directly import **`cryptography`** (including `Argon2id` requiring **`>= 43.0.0`**), yet `cryptography` is undeclared at top level.
- Bundles dev test runners (`pytest`, `pytest-asyncio` `L17-18`) into production installs and retains unused `python-jose` (`L12`) and `passlib` (`L14`).

### Architectural Topology & Flow
```text
  backend/requirements.txt (`L1-21`) ──▶ pip install (Dockerfile:31)
                                           ├── Missing direct deps: packaging, cryptography>=43.0.0
                                           ├── Unused auth deps: python-jose, passlib
                                           └── Prod bloat: pytest, pytest-asyncio
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root or backend deployment config registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Configuration Coverage (lines 1–21)**:
   - Lists 20 unpinned `>=` packages across FastAPI, Pydantic, SQLAlchemy/Alembic/asyncpg/aiosqlite, JWT/auth, pytest, reportlab, and redis (`L1-20`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Secret Hygiene, Service Wiring & Dependency Parity
- **Requirement**: All directly imported runtime libraries (`packaging`, `cryptography>=43.0.0`) must be explicitly declared and separated from dev/test dependencies.
- **Implementation State**: Verified via full file inspection and cross-checking against `app/core/config.py`, `app/main.py`, `docker-compose*.yml`, and backend AST imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-REQ-01` | **S2** | `[CFG]` | `backend/requirements.txt:1-20` | Omits directly imported `packaging` (`dependency_scanner.py:13`) and `cryptography>=43.0.0` (`Argon2id`), mixes `pytest`/`pytest-asyncio` (`L17-18`) into production builds, and retains unused `python-jose`/`passlib` (`L12, L14`). |
| `CFG-REQ-02` | **S3** | `[CFG]` | `backend/requirements.txt:1-21` | Uses open-ended `>=` constraints without upper bounds or `--require-hashes` lockfile determinism (plus trailing blank line `L21`). |
| `CFG-REQ-03` | **S4** | `[CFG]` | `backend/requirements.txt:1-11,13,15-20` | Correctly specifies FastAPI, Pydantic v2, SQLAlchemy 2 async/greenlet, Alembic, asyncpg/psycopg2-binary, PyJWT, HTTPX, ReportLab, and Redis. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Declare Direct `cryptography`/`packaging`, Drop Unused `python-jose`/`passlib`, & Separate Test Deps (`CFG-REQ-01`)
```diff
--- a/backend/requirements.txt
+++ b/backend/requirements.txt
@@ -11,11 +11,11 @@
 aiosqlite>=0.20.0
-python-jose[cryptography]>=3.3.0
 pyjwt[crypto]>=2.8.0
-passlib[bcrypt]>=1.7.4
+cryptography>=43.0.0
+packaging>=24.0
 python-multipart>=0.0.9
 httpx>=0.27.0
+reportlab>=4.2.0
+redis>=5.0.0
+# Move pytest & pytest-asyncio to requirements-dev.txt
 pytest>=8.3.0
 pytest-asyncio>=0.23.8
-reportlab>=4.2.0
-redis>=5.0.0
-
```
