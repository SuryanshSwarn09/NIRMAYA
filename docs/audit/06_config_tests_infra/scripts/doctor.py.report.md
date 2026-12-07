# Codebase Technical Audit Report: scripts/doctor.py

**Target File**: `scripts/doctor.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Monorepo Pre-Flight Toolchain Validator  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`scripts/doctor.py` (172 LOC) serves as the pre-flight developer validator invoked directly (`npm run doctor`) and as step 1 inside both `scripts/run-dev.ps1` and `scripts/run-dev.sh`. Live execution in `e:\nirmaya-side` passed (`DOCTOR_EXIT: 0` checking Python `3.11.7`, Node.js `v24.13.1`, `.venv` packages, `node_modules`, config examples, and `11` Alembic revisions). However, code inspection uncovered **one S1 gate-bypass defect (`L157, L163`)**: `main()` computes **`b_ok = check_backend_env(root)` (`L157`)** and **completely omits `b_ok` from the exit gate (`if p_ok and n_ok and f_ok and m_ok:` at `L163`)**, allowing `doctor.py` to print `[OK] NIRMAYA Pre-Flight Check PASSED!` and exit `0` even when `backend/.venv` is absent or every backend Python package (`fastapi`, `sqlalchemy`, `alembic`, etc.) is missing; plus **one S2 defect (`L113-128, L153, L167`)** involving unchecked config failures, Unicode `⚠` crashes on `cp1252` consoles, and symlink/junction resolution (`Path(__file__).resolve()` turning worktree `e:\nirmaya-side` into `E:\NIRMAYA`).

### Architectural Topology & Flow
```text
  scripts/doctor.py (L1-172)
   ├── check_python() (p_ok) + check_node() (n_ok)
   ├── check_backend_env() -> b_ok  <-- IGNORED AT L163 EXIT GATE! (S1)
   ├── check_frontend_env() (f_ok) + check_config_files() (void) + check_database_migrations_and_seeder() (m_ok)
   └── L163: if p_ok and n_ok and f_ok and m_ok -> sys.exit(0)
```

### Imports and Exports
- **Imports**: `sys`, `os` (unused `L8`), `shutil`, `subprocess`, `pathlib.Path`.
- **Checks**: `check_python`, `check_node`, `check_backend_env`, `check_frontend_env`, `check_config_files`, `check_database_migrations_and_seeder`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Runtime Checks (`L28-55`)**: Verifies Python `3.11+` (`sys.version_info`) and runs `node -v` via `subprocess.run`.
2. **Backend & Frontend Env (`L57-111`)**: Locates `backend/.venv` (`Scripts/python.exe` or `bin/python`), imports 9 core backend packages (`fastapi`, `pydantic`, `sqlalchemy`, `greenlet`, `alembic`, `asyncpg`, `pytest`, `httpx`, `jwt`), and checks `frontend/node_modules`.
3. **Configs, Migrations & Exit Gate (`L113-169`)**: Prints presence of 5 config files without returning pass/fail, counts `backend/alembic/versions/*.py` revisions, checks `scripts/seed-db.py`, and determines exit code at `L163`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Complete Pre-Flight Gate Enforcement & Cross-Platform Console Safety
- **Requirement**: Every mandatory subsystem validator (`p_ok`, `n_ok`, `b_ok`, `f_ok`, `c_ok`, `m_ok`) must be ANDed into the pre-flight pass condition; non-ASCII symbols (`⚠`) must fail-safe on Windows `cp1252` consoles; and worktree path resolution must not cross workspace boundaries unintentionally.
- **Implementation State**:
  - `L163` omits `b_ok` (boolean returned by `check_backend_env(root)` at `L157`) and omits config validation (`check_config_files` returns `None`).
  - `L167` emits raw UTF-8 `⚠` (`\u26a0`), which raises `UnicodeEncodeError` whenever `stdout.encoding` is `cp1252` without `PYTHONUTF8=1`.
  - `L153` calls `Path(__file__).resolve()`, which dereferenced worktree symlink `e:\nirmaya-side` to `E:\NIRMAYA` during live diagnostic execution (checking sibling `.venv`/`node_modules` instead of the active worktree).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-DOC-01` | **S1** | `[CFG]` | `scripts/doctor.py:157,163` | Final pass gate `if p_ok and n_ok and f_ok and m_ok:` (`L163`) omits `b_ok` (`check_backend_env(root)`, `L157`) and config status, allowing `doctor.py` to report `PASSED` (exit `0`) when `backend/.venv` or core packages (`fastapi`/`sqlalchemy`) are missing. |
| `CFG-DOC-02` | **S2** | `[CFG]` | `scripts/doctor.py:113-128,153,167` | `check_config_files` returns no boolean (`c_ok`), `L167` emits `\u26a0` (`⚠`) crashing non-UTF-8 Windows consoles, `L153` dereferences symlinks via `.resolve()` bypassing active worktree isolation, and `L32` hardcodes `version.major == 3`. |
| `CFG-DOC-03` | **S3** | `[CODE]` | `scripts/doctor.py:8,14-19` | Unused `import os` (`L8`) and unguarded ANSI escapes emitted when stdout is non-TTY or `NO_COLOR` is set. |
| `CFG-DOC-04` | **S4** | `[TEST]` | `scripts/doctor.py:1-172` | Live execution exited `0` (`DOCTOR_EXIT: 0`), verifying Python `3.11.7`, Node.js `v24.13.1`, all 9 backend modules, `node_modules`, 5 config files, and 11 Alembic revisions. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce `b_ok` & `c_ok` in Final Gate, Safe Worktree Root, & Console Portability (`CFG-DOC-01`, `CFG-DOC-02`, `CFG-DOC-03`)
```diff
--- a/scripts/doctor.py
+++ b/scripts/doctor.py
@@ -5,7 +5,6 @@
 """
 
 import sys
-import os
 import shutil
 import subprocess
 from pathlib import Path
@@ -29,7 +28,7 @@
     print(f"[{BOLD}Python Environment{RESET}]")
     version = sys.version_info
     print(f"  Version: {version.major}.{version.minor}.{version.micro}")
-    if version.major == 3 and version.minor >= 11:
+    if version >= (3, 11):
         print(f"  Status:  {GREEN}PASS (>= 3.11 compatible){RESET}")
         return True
     else:
@@ -110,7 +109,7 @@
         return False
 
 
-def check_config_files(root: Path):
+def check_config_files(root: Path) -> bool:
     print(f"\n[{BOLD}Configuration & Secrets Check{RESET}]")
     configs = [
         ("Backend .env.example", root / "backend" / ".env.example"),
@@ -120,12 +119,15 @@
         ("GitBook Summary", root / "docs" / "SUMMARY.md"),
     ]
 
+    all_present = True
     for name, path in configs:
         if path.exists():
             print(f"  {name.ljust(25)} -> {GREEN}PRESENT{RESET}")
         else:
             print(f"  {name.ljust(25)} -> {RED}MISSING{RESET}")
+            all_present = False
+    return all_present
 
 
 def check_database_migrations_and_seeder(root: Path) -> bool:
@@ -150,22 +152,22 @@
 
 def main():
     print_banner()
-    root = Path(__file__).resolve().parent.parent
+    root = Path(__file__).parent.parent.absolute()
 
     p_ok = check_python()
     n_ok = check_node()
     b_ok = check_backend_env(root)
     f_ok = check_frontend_env(root)
-    check_config_files(root)
+    c_ok = check_config_files(root)
     m_ok = check_database_migrations_and_seeder(root)
 
     print(f"\n{BOLD}----------------------------------------------------------------{RESET}")
-    if p_ok and n_ok and f_ok and m_ok:
+    if p_ok and n_ok and b_ok and f_ok and c_ok and m_ok:
         print(f"{GREEN}{BOLD}[OK] NIRMAYA Pre-Flight Check PASSED! Ready for development.{RESET}\n")
         sys.exit(0)
     else:
-        print(f"{YELLOW}{BOLD}⚠ Warning: Some items require attention. Review output above.{RESET}\n")
+        print(f"{YELLOW}{BOLD}[!] Warning: Some items require attention. Review output above.{RESET}\n")
         sys.exit(1)
```
