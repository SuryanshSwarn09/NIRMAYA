# Codebase Technical Audit Report: scripts/run-dev.sh

**Target File**: `scripts/run-dev.sh`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / POSIX Bash Monorepo Dev Launcher  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`scripts/run-dev.sh` (53 LOC) coordinates local development on Linux/macOS/Git-Bash (`npm run dev:bash`), running `scripts/doctor.py`, starting `uvicorn app.main:app --reload --port 8000` in the background with a `trap cleanup SIGINT SIGTERM EXIT`, and running `npm run dev` in the foreground. Audit uncovered **zero S0/S1 defects** and **one S2 defect (`L21, L35-48`)**: invokes global `python3 "$ROOT_DIR/scripts/doctor.py"` (`L21`) BEFORE activating `.venv` (`L35-37`, checking the wrong Python runtime), executes `uvicorn` directly without validating `.venv` existence or `--host 127.0.0.1`, kills only `$BACKEND_PID` (`L44`, leaving `--reload` child workers orphaned unless terminated cleanly), and calls **`exit 0` inside the `EXIT` trap (`L45`)**, silently overwriting and masking non-zero failure exit codes from `npm run dev` (`L53`).

### Architectural Topology & Flow
```text
  scripts/run-dev.sh (L1-53)
   ├── L21: python3 doctor.py (runs BEFORE .venv activation!)
   ├── L35-38: .venv activate -> uvicorn ... & BACKEND_PID=$!
   ├── L41-48: trap cleanup SIGINT SIGTERM EXIT -> forces exit 0 (masks non-zero crash!)
   └── L52-53: cd frontend -> npm run dev
```

### Imports and Exports
- **Invoked By**: Root `package.json` (`"dev:bash": "bash ./scripts/run-dev.sh"`).
- **Sub-Processes**: `python3` / `.venv`, `scripts/doctor.py`, `uvicorn`, `npm run dev`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Path Setup & Pre-Flight (`L7-21`)**: Enables `set -e`, calculates `ROOT_DIR`, and executes `python3 "$ROOT_DIR/scripts/doctor.py"`.
2. **Backend Daemon & Exit Trap (`L33-48`)**: Changes into `backend/`, activates `.venv` if present (`L35-37`), starts `uvicorn` in the background, records `$BACKEND_PID`, and registers `cleanup` on `SIGINT`, `SIGTERM`, and `EXIT`.
3. **Frontend Launch (`L51-53`)**: Changes into `frontend/` and executes `npm run dev` in the foreground.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Virtualenv-First Diagnostics, Accurate Exit Propagation, & Process-Group Cleanup
- **Requirement**: Dev launchers should activate `.venv` before checking interpreter versions, fail explicitly if `.venv` is absent, bind dev servers safely (`127.0.0.1`), clean up background reload workers without masking caller exit codes, and safely quote PID variables.
- **Implementation State**:
  - `L21` runs `doctor.py` under system `python3` prior to `.venv` activation (`L35-37`).
  - `L45` executes `exit 0` inside `cleanup()` bound to `EXIT`, causing `bash ./scripts/run-dev.sh` to return exit `0` even when `npm run dev` (`L53`) fails!
  - `L44` leaves unquoted `$BACKEND_PID` and omits child-process signaling (`pkill -P "$BACKEND_PID"` or process group kill) for `uvicorn --reload`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-RDS-01` | **S2** | `[CFG]` | `scripts/run-dev.sh:21,35-48` | Runs global `python3` for `doctor.py` before activating `.venv`, omits missing-`.venv` failure guard & `--host 127.0.0.1`, kills only `$BACKEND_PID` (orphaning `--reload` subprocesses), and executes `exit 0` inside `EXIT` trap masking non-zero `npm run dev` failures. |
| `CFG-RDS-02` | **S3** | `[CODE]` | `scripts/run-dev.sh:38,44` | Unquoted `$BACKEND_PID` (`L44`) and invoking bare `uvicorn` (`L38`) instead of `python -m uvicorn` inside activated venv. |
| `CFG-RDS-03` | **S4** | `[BUILD]` | `scripts/run-dev.sh:7-37` | Clean `set -e`, `BASH_SOURCE` directory resolution, dual POSIX/Windows Git-Bash venv activation fallback (`L36`), and organized service banner. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Activate `.venv` Before Diagnostics, Preserve Exit Code in Cleanup, & Bind Localhost (`CFG-RDS-01`, `CFG-RDS-02`)
```diff
--- a/scripts/run-dev.sh
+++ b/scripts/run-dev.sh
@@ -17,9 +17,18 @@
 echo "================================================================"
 echo ""
 
+VENV_PY="$ROOT_DIR/backend/.venv/bin/python"
+if [ ! -x "$VENV_PY" ] && [ -x "$ROOT_DIR/backend/.venv/Scripts/python.exe" ]; then
+    VENV_PY="$ROOT_DIR/backend/.venv/Scripts/python.exe"
+fi
+if [ ! -x "$VENV_PY" ]; then
+    echo "ERROR: Missing backend/.venv. Create it with python3 -m venv backend/.venv"
+    exit 1
+fi
+
 # 1. Run Pre-flight Health Check
 echo "[1/3] Running pre-flight system diagnostics..."
-python3 "$ROOT_DIR/scripts/doctor.py"
+"$VENV_PY" "$ROOT_DIR/scripts/doctor.py"
 
 # 2. Display System Dashboard
 echo ""
@@ -32,18 +41,16 @@
 # 3. Launch Backend in background with trap
 echo "[3/3] Launching FastAPI backend server..."
 cd "$ROOT_DIR/backend"
-if [ -d ".venv" ]; then
-    source .venv/bin/activate || source .venv/Scripts/activate
-fi
-uvicorn app.main:app --reload --port 8000 &
+"$VENV_PY" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 &
 BACKEND_PID=$!
 
 cleanup() {
+    local rc=$?
     echo ""
     echo "Stopping NIRMAYA development processes..."
-    kill $BACKEND_PID 2>/dev/null || true
-    exit 0
+    pkill -P "$BACKEND_PID" 2>/dev/null || true
+    kill "$BACKEND_PID" 2>/dev/null || true
+    return "$rc"
 }
 
 trap cleanup SIGINT SIGTERM EXIT
```
