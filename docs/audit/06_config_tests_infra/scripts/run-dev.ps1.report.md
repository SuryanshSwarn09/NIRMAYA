# Codebase Technical Audit Report: scripts/run-dev.ps1

**Target File**: `scripts/run-dev.ps1`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Windows PowerShell Monorepo Dev Launcher  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`scripts/run-dev.ps1` (42 LOC) orchestrates local development on Windows (`npm run dev`), running `scripts/doctor.py`, displaying service URLs, spawning a FastAPI backend window, and starting `next dev --turbopack` in the foreground. While PowerShell AST parsing passed (`PS1_PARSE_ERRORS: 0`), runtime inspection proved **one S1 launcher-crash defect (`L37`)**: **`Start-Process powershell -ArgumentList ... -Title "..."` (`L37`) passes a nonexistent `-Title` parameter** (verified via `(Get-Command Start-Process).Parameters.ContainsKey('Title')` -> `False`), throwing `ParameterBindingException` on every execution and preventing backend startup; plus **one S2 defect (`L18, L36, L42`)**: invokes `.venv\Scripts\python.exe` without `Test-Path` existence validation, interpolates `$RootPath` unescaped inside nested single-quoted command strings, orphans the spawned PowerShell window on termination, and omits port `8000`/`3000` conflict checks.

### Architectural Topology & Flow
```text
  scripts/run-dev.ps1 (L1-42)
   ├── L6-7: Set-Location $RootPath
   ├── L18-22: backend\.venv\Scripts\python.exe scripts\doctor.py (no Test-Path precheck)
   ├── L36-37: Start-Process powershell ... -Title "..."  <-- ParameterBindingException CRASH (S1)
   └── L41-42: Set-Location frontend; npm run dev
```

### Imports and Exports
- **Invoked By**: Root `package.json` (`"dev": "powershell -ExecutionPolicy Bypass -File ./scripts/run-dev.ps1"`).
- **Sub-Processes**: `backend\.venv\Scripts\python.exe`, `scripts/doctor.py`, `uvicorn app.main:app --reload --port 8000`, `npm run dev`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Root Resolution & Pre-Flight (`L6-22`)**: Moves to the repository parent directory and runs `scripts/doctor.py` with the backend `.venv` interpreter, exiting `1` on non-zero status.
2. **Backend & Frontend Startup (`L25-42`)**: Prints service URLs (`:3000`, `:8000`, `/docs`), opens a child PowerShell window to run `uvicorn`, changes into `frontend/`, and launches `npm run dev`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Valid PowerShell Cmdlet Parameters, Venv Pre-Check, & Clean Lifecycle Handling
- **Requirement**: Launcher scripts invoked as the primary `npm run dev` entrypoint must pass valid cmdlet parameters supported by Windows PowerShell 5.1+ / PowerShell 7+, guard against missing `.venv` executables, handle workspace paths containing quotes, and propagate frontend exit codes cleanly.
- **Implementation State**:
  - `L37` passes `-Title "NIRMAYA FastAPI Backend (:8000)"` to `Start-Process`, which rejects `-Title` (`False` on parameter inspection) with `ParameterBindingException`.
  - `L18` executes `$RootPath\backend\.venv\Scripts\python.exe` directly without checking `Test-Path`, `L36` interpolates `$RootPath` raw inside `'...'` single quotes, and `L37` uses `-NoExit` spawning an unlinked window that survives parent Ctrl+C.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-RDP-01` | **S1** | `[BUILD]` | `scripts/run-dev.ps1:37` | `Start-Process powershell ... -Title "NIRMAYA FastAPI Backend (:8000)"` passes an invalid `-Title` parameter (confirmed `False` via `(Get-Command Start-Process).Parameters.ContainsKey('Title')`), throwing `ParameterBindingException` and crashing backend startup whenever `npm run dev` runs. |
| `CFG-RDP-02` | **S2** | `[CFG]` | `scripts/run-dev.ps1:18,36,42` | Executes `backend\.venv\Scripts\python.exe` without `Test-Path` guard, interpolates unescaped `$RootPath` into nested PowerShell single quotes, leaks child PowerShell windows on exit, omits `--host 127.0.0.1` & port `8000`/`3000` availability checks, and ignores `npm run dev` failure exit status. |
| `CFG-RDP-03` | **S3** | `[CODE]` | `scripts/run-dev.ps1:6-42` | Omits `#Requires -Version 5.1`, `$ErrorActionPreference = 'Stop'` pre-launch scoping, and `Set-Location` restoration (`Push-Location`/`Pop-Location`). |
| `CFG-RDP-04` | **S4** | `[TEST]` | `scripts/run-dev.ps1:1-42` | Verified `0` PowerShell AST syntax errors (`PS1_PARSE_ERRORS: 0`) and clean sequential pre-flight integration with `scripts/doctor.py`. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Invalid `-Title` Parameter, Guard Missing `.venv`, & Quote Workspace Paths Safely (`CFG-RDP-01`, `CFG-RDP-02`, `CFG-RDP-03`)
```diff
--- a/scripts/run-dev.ps1
+++ b/scripts/run-dev.ps1
@@ -1,4 +1,5 @@
 # ==============================================================================
+#Requires -Version 5.1
 # NIRMAYA Local Monorepo Development Launcher (Windows PowerShell)
 # Launches FastAPI Backend (:8000) and Next.js Frontend (:3000) concurrently
 # ==============================================================================
@@ -15,7 +16,13 @@
 
 # 1. Run Pre-flight Health Check
 Write-Host "[1/3] Running pre-flight system diagnostics..." -ForegroundColor Yellow
-& "$RootPath\backend\.venv\Scripts\python.exe" "$RootPath\scripts\doctor.py"
+$VenvPython = Join-Path $RootPath "backend\.venv\Scripts\python.exe"
+if (-not (Test-Path $VenvPython)) {
+    Write-Host "Missing backend/.venv Python at $VenvPython. Run 'py -3.11 -m venv backend\.venv' first." -ForegroundColor Red
+    exit 1
+}
+& $VenvPython "$RootPath\scripts\doctor.py"
 if ($LASTEXITCODE -ne 0) {
     Write-Host "Pre-flight checks failed. Please resolve above issues." -ForegroundColor Red
     exit 1
@@ -33,10 +40,15 @@
 # 3. Launch Backend in new window/job
 Write-Host "[3/3] Launching background services..." -ForegroundColor Yellow
 
-$BackendCmd = "Set-Location '$RootPath\backend'; & '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --reload --port 8000"
-Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd -Title "NIRMAYA FastAPI Backend (:8000)"
+$EscapedBackend = (Join-Path $RootPath "backend").Replace("'", "''")
+$BackendCmd = "`$Host.UI.RawUI.WindowTitle = 'NIRMAYA FastAPI Backend (:8000)'; Set-Location '$EscapedBackend'; & '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
+$BackendProc = Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $BackendCmd) -PassThru
 
 # 4. Launch Frontend in foreground
 Write-Host "Starting Next.js 15 App Router in current shell..." -ForegroundColor Cyan
-Set-Location "$RootPath\frontend"
-npm run dev
+try {
+    Set-Location (Join-Path $RootPath "frontend")
+    npm run dev
+} finally {
+    if ($BackendProc -and -not $BackendProc.HasExited) { Stop-Process -Id $BackendProc.Id -ErrorAction SilentlyContinue }
+}
```
