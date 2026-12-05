# Codebase Technical Audit Report: src/components/clinical/SecurityScanReportCard.tsx

**Target File**: `frontend/src/components/clinical/SecurityScanReportCard.tsx`  
**Subsystem**: Frontend Clinical Components / SAST AST Scanner, CVE Audit & DB Pool Telemetry Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/SecurityScanReportCard.tsx` (674 LOC) provides an interactive AST SAST dashboard (`POST /api/v1/security/scan/sast`), CVE dependency auditor (`POST /api/v1/security/scan/dependencies`), PostgreSQL connection pool monitor (`GET /api/v1/security/pool/status`), and live Python snippet inspector. It carries an **S1 false-negative security-scanner defect**:
1. **Naive Fail-Open Fallback & Silent Scan Errors (`L84-255`)**: Pre-seeds `report` as `"PASSED"` (`0` vulnerabilities `L84-109`) and `poolMetrics` as `"HEALTHY"` (`L111-125`). Whenever `/api/v1/security/scan/sast` or `/dependencies` fails or returns non-`res.ok` HTTP errors (e.g., 401/500), `fetchPoolMetrics`, `handleRunSAST`, and `handleRunDependencyAudit` swallow errors silently (`L138-143`, `L158-169`, `L183-191`) keeping `"PASSED"` / `"0 Vulns"` rendered; worse, `handleScanSnippet` catches errors (`L210-252`) with a **2-substring check (`md5`, `eval(` only `L212-213`)** that grades snippets containing `exec()`, `os.system()`, `sha1`, or raw SQL injection as **`"PASSED"` (`status: "PASSED"`)**.

Additionally, `new Date().toISOString()` executes in initial `useState` (`L86`, `L124`) risking SSR hydration drift, mount `fetchPoolMetrics` (`L257-259`) omits an `AbortController`, 9 `<button>` elements omit `type="button"` (`L302`, `310`, `318`, `395`, `405`, `415`, `425`, `607`, `617`), 2 icons (`ShieldAlert` `L5`, `AlertTriangle` `L13`) are unused, and snippet findings use `key={i}` (`L649`).

### Architectural Topology & Flow
```text
  AdminSecurityPage ──▶ SecurityScanReportCard (`L78-673`)
                           │
                           ├── Pre-seeds `report.status = "PASSED"` (`L84-109`) & `"HEALTHY"` pool (`L111-125`)
                           ├── SAST / Deps / Pool fetch (`L134-195`): swallows catch & !res.ok silently!
                           └── handleScanSnippet (`L198-255`):
                                  catch (`L210-252`) checks ONLY `md5` & `eval(` -> grades SQLi/exec as PASSED!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (unused: `ShieldAlert` `L5`, `AlertTriangle` `L13`).
- **Internal Imports**: `@/components/ui/Badge`.
- **Exposed Export**: `SASTFindingItem`, `DependencyVulnerabilityItem`, `DatabasePoolMetricsItem`, `SecurityReportState`, `export function SecurityScanReportCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Optimistic Defaults & Security Scan Handlers (lines 78–260)**:
   - Initializes SAST status `"PASSED"` (`L84-109`) and DB pool `"HEALTHY"` (`L111-125`), triggers live pool fetch on mount (`L257-259`), and executes SAST/dependency/snippet scans (`L150-255`) using local fallbacks on failure.
2. **KPI Cards, Tabs & AST Inspection Views (lines 278–674)**:
   - Renders 4 metric tiles (`Overall Status`, `Modules Evaluated`, `DB Pool Utilization`, `Multi-Tenant RLS`), 4 sub-tabs (`L395-434`), interactive insecure sample loader (`L607`), and finding cards (`L452-666`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Security Scanning Without Naive Substring Fallbacks
- **Requirement**: SAST/CVE/pool failures (`L134-255`) must surface an `"SCAN UNAVAILABLE"` error state rather than retaining `"PASSED"` / `"0 Vulns"` (`L84-109`) or reporting `"PASSED"` (`L250`) after checking only `"md5"` and `"eval("` (`L212-213`).
- **Implementation State**: Silent catches and a 2-rule substring fallback falsify clean security verification (`L210-252`).

### 2. Invariant: Deterministic SSR State, Abort Cleanup & Explicit Button Types
- **Requirement**: Defer `new Date().toISOString()` out of initial `useState` (`L86`, `L124`), cancel mount `fetchPoolMetrics` via `AbortController` (`L257-259`), add `type="button"` across all 9 `<button>` elements (`L302-617`), and prune `ShieldAlert` (`L5`) / `AlertTriangle` (`L13`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-SAST-F01` | **S1** | `[SEC]` | `SecurityScanReportCard.tsx:84-125,134-255` | `handleScanSnippet` catch (`L210-252`) checks only `"md5"` and `"eval("` (`L212-213`), marking `exec()`, `os.system()`, and SQLi as `"PASSED"` (`L250`) during backend outages; `handleRunSAST`, `handleRunDependencyAudit`, and `fetchPoolMetrics` swallow errors/non-2xx leaving optimistic `"PASSED"` / `"HEALTHY"` defaults intact. |
| `FE-CLN-SAST-F02` | **S2** | `[REL]` | `SecurityScanReportCard.tsx:86,124,257-259` | Calls `new Date().toISOString()` inside initial `useState` (`L86`, `L124`) creating SSR hydration mismatches, and lacks `AbortController` cleanup on mount `fetchPoolMetrics` (`L257-259`). |
| `FE-CLN-SAST-F03` | **S3** | `[QUAL]` | `SecurityScanReportCard.tsx:5,13,302-325,395-434,607-624,649` | Retains unused `ShieldAlert` (`L5`) and `AlertTriangle` (`L13`), omits `type="button"` on 9 `<button>` controls (`L302`, `310`, `318`, `395`, `405`, `415`, `425`, `607`, `617`), and uses index `key={i}` (`L649`). |
| `FE-CLN-SAST-F04` | **S4** | `[DOC]` | `SecurityScanReportCard.tsx:278-673` | Clear 4-tab SAST/CVE/Pool security inspector with informative rule remediation cards. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Security Scan Errors Instead of Naive Substring `PASSED` Fallback (`FE-CLN-SAST-F01`, `FE-CLN-SAST-F02`)
```diff
--- a/frontend/src/components/clinical/SecurityScanReportCard.tsx
+++ b/frontend/src/components/clinical/SecurityScanReportCard.tsx
@@ -80,8 +80,9 @@ export function SecurityScanReportCard({ className = "" }: SecurityScanReportCar
   const [loading, setLoading] = useState(false);
   const [snippetLoading, setSnippetLoading] = useState(false);
+  const [scanError, setScanError] = useState<string | null>(null);
 
   // Baseline SAST and dependency mock states for instant interactive review
   const [report, setReport] = useState<SecurityReportState>({
     scan_id: "scan_init_66",
-    scanned_at: new Date().toISOString(),
+    scanned_at: "",
@@ -197,59 +198,27 @@ export function SecurityScanReportCard({ className = "" }: SecurityScanReportCar
   // Run snippet scan
   const handleScanSnippet = async () => {
     setSnippetLoading(true);
+    setScanError(null);
     try {
       const res = await fetch("/api/v1/security/scan/sast", {
         method: "POST",
         headers: { "Content-Type": "application/json" },
         body: JSON.stringify({ code_snippet: codeSnippet }),
       });
-      if (res.ok) {
-        const data = await res.json();
-        setSnippetResult(data);
-      }
-    } catch {
-      // Fallback local check (naive md5/eval check masked SQLi/os.system/exec as PASSED)
-      ...
+      if (!res.ok) throw new Error(`SAST scanner returned HTTP ${res.status}`);
+      const data = await res.json();
+      setSnippetResult(data);
+    } catch (err) {
+      setSnippetResult(null);
+      setScanError(err instanceof Error ? err.message : "AST security scanner unavailable.");
     } finally {
       setSnippetLoading(false);
     }
   };
```
