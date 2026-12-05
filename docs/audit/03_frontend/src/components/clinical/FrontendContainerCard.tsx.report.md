# Codebase Technical Audit Report: src/components/clinical/FrontendContainerCard.tsx

**Target File**: `frontend/src/components/clinical/FrontendContainerCard.tsx`  
**Subsystem**: Frontend Clinical Components / Next.js Standalone Container Telemetry Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/FrontendContainerCard.tsx` (347 LOC) monitors the Next.js 15 standalone container (`UID 1001`, V8 memory footprint, uptime, 3-stage Alpine layers, and CIS Docker 4.1 scorecard). It contains an **S2 telemetry reliability defect**: `handleRefresh` (`L98-121`) pre-seeds optimistic `INITIAL_FRONTEND_STATUS` and `INITIAL_FRONTEND_AUDIT` (`100.0% CIS 4.1`), **swallows all `fetch("/api/health")` exceptions inside `catch {}` (`L113-115`)**, ignores non-`res.ok` HTTP failures (`L102`), schedules an uncleaned `setTimeout(..., 400)` (`L116-119`), and unconditionally resets `setLastRefreshed("Just now")`—displaying stale `"CIS 4.1 Compliant"` green telemetry even when the health endpoint is down. Furthermore, falsy `||` operators (`L107-110`) discard `0`-valued fields, tab `<button>` controls omit `type="button"` (`L221-250`), and stage/finding lists rely on array index keys (`L299`, `L334`).

### Architectural Topology & Flow
```text
  AdminInfrastructurePage ──▶ FrontendContainerCard
                                 │
                                 ├── Seeds optimistic `INITIAL_FRONTEND_STATUS` & `100.0%` CIS audit
                                 └── handleRefresh (`L98-121`):
                                        fetch("/api/health")
                                          ├── !res.ok or network error -> silently ignored!
                                          └── finally -> uncleaned setTimeout(400) stamps `"Just now"`
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `INITIAL_FRONTEND_STATUS`, `INITIAL_FRONTEND_AUDIT`, `FRONTEND_BUILD_STAGES`, `export const FrontendContainerCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Initial Telemetry Fixtures & Probe Handler (lines 40–128)**:
   - Declares static `INITIAL_FRONTEND_STATUS` (`UID 1001`, `14820.5s` uptime) and `INITIAL_FRONTEND_AUDIT` (`100.0%`).
   - `handleRefresh` (`L98-121`) fetches `/api/health`, uses `||` defaults (`L107-110`), ignores errors/non-2xx responses (`L113-115`), and sets `lastRefreshed = "Just now"` via an uncleaned timer (`L116-119`).
2. **KPI Banner & 3-Tab Telemetry Inspector (lines 130–346)**:
   - Renders header metrics, tab buttons without `type="button"` (`L221-250`), build stages with `key={idx}` (`L299`), and security findings with `key={i}` (`L334`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Honest `/api/health` Probing, Nullish Coalescing & Timer Cleanup
- **Requirement**: `handleRefresh` (`L98-121`) must surface HTTP or network errors instead of swallowing them in `catch {}` (`L113-115`), avoid stamping `"Just now"` unless the probe succeeded, use `??` instead of `||` (`L107-110`) so zero metrics aren't dropped, and clear `setTimeout` (`L116`) on unmount.
- **Implementation State**: Errors are suppressed silently and `lastRefreshed` updates unconditionally to `"Just now"`.

### 2. Invariant: Accessible Tabs & Stable React Keys
- **Requirement**: Navigation `<button>` tags (`L221`, `L232`, `L242`) should declare `type="button"` (`aria-pressed`), and `FRONTEND_BUILD_STAGES` (`L298`) should key by `stage.stage_name` rather than index.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-FCONT-F01` | **S2** | `[REL]` | `FrontendContainerCard.tsx:96,98-121` | Swallows `/api/health` errors in `catch {}` (`L113-115`) and ignores `!res.ok`, always resetting `lastRefreshed` to `"Just now"` inside an uncleaned `setTimeout(..., 400)` (`L116-119`); uses falsy `\|\|` instead of `??` (`L107-110`) dropping zero values. |
| `FE-CLN-FCONT-F02` | **S3** | `[QUAL]` | `FrontendContainerCard.tsx:118,221-250,299,334` | Stores literal `"Just now"` string instead of localized/ISO timestamp, omits `type="button"` on 3 tab buttons (`L221`, `L232`, `L242`), and uses array index keys (`L299`, `L334`). |
| `FE-CLN-FCONT-F03` | **S4** | `[DOC]` | `FrontendContainerCard.tsx:130-346` | Clean multi-stage Docker Alpine breakdown (`deps`, `builder`, `runner`) and V8 memory inspection layout. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Propagate Probe Failures, Use Nullish Coalescing, Clean Timer & Add `type="button"` (`FE-CLN-FCONT-F01`, `FE-CLN-FCONT-F02`)
```diff
--- a/frontend/src/components/clinical/FrontendContainerCard.tsx
+++ b/frontend/src/components/clinical/FrontendContainerCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -94,25 +94,35 @@ export const FrontendContainerCard: React.FC = () => {
   const [audit, setAudit] = useState<FrontendAuditData>(INITIAL_FRONTEND_AUDIT);
   const [isRefreshing, setIsRefreshing] = useState(false);
-  const [lastRefreshed, setLastRefreshed] = useState<string>("Just now");
+  const [lastRefreshed, setLastRefreshed] = useState<string>("Not probed");
+  const [probeError, setProbeError] = useState<string | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
 
   const handleRefresh = async () => {
     setIsRefreshing(true);
+    setProbeError(null);
     try {
       const res = await fetch("/api/health");
-      if (res.ok) {
-        const data = await res.json();
-        setStatus((prev) => ({
-          ...prev,
-          node_version: data.runtime?.version || prev.node_version,
-          uptime_seconds: data.uptimeSeconds || prev.uptime_seconds,
-          memory_rss_mb: data.memory?.rssMb || prev.memory_rss_mb,
-          memory_heap_total_mb: data.memory?.heapTotalMb || prev.memory_heap_total_mb,
-          memory_heap_used_mb: data.memory?.heapUsedMb || prev.memory_heap_used_mb,
-        }));
-      }
-    } catch {
-      // Local fallback in simulated environments
+      if (!res.ok) throw new Error(`Health endpoint returned ${res.status}`);
+      const data = await res.json();
+      setStatus((prev) => ({
+        ...prev,
+        node_version: data.runtime?.version ?? prev.node_version,
+        uptime_seconds: data.uptimeSeconds ?? prev.uptime_seconds,
+        memory_rss_mb: data.memory?.rssMb ?? prev.memory_rss_mb,
+        memory_heap_total_mb: data.memory?.heapTotalMb ?? prev.memory_heap_total_mb,
+        memory_heap_used_mb: data.memory?.heapUsedMb ?? prev.memory_heap_used_mb,
+      }));
+      setLastRefreshed(new Date().toISOString());
+    } catch (err) {
+      setProbeError(err instanceof Error ? err.message : "Probe failed");
     } finally {
-      setTimeout(() => {
-        setIsRefreshing(false);
-        setLastRefreshed("Just now");
-      }, 400);
+      timerRef.current = setTimeout(() => setIsRefreshing(false), 400);
     }
   };
```
