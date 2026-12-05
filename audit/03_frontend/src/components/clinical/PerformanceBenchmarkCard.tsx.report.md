# Codebase Technical Audit Report: src/components/clinical/PerformanceBenchmarkCard.tsx

**Target File**: `frontend/src/components/clinical/PerformanceBenchmarkCard.tsx`  
**Subsystem**: Frontend Clinical Components / Empirical SLA Performance Benchmark & Exporter Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/PerformanceBenchmarkCard.tsx` (510 LOC) renders latency quantiles (`P50/P90/P95/P99/Min/Max/Mean/StdDev`) and throughput metrics across 6 core NIRMAYA subsystems with CSV and IEEE Markdown table clipboard export (`Milestone 16-02`). It carries an **S2 synthetic-benchmark & clipboard-lifecycle bug**: `BENCHMARK_ITEMS` (`L55-152`) and the summary strip (`L282-303`) are static client fixtures with zero `/api/v1/benchmarks` API integration; `handleRunLiveBenchmark` (`L160-169`) sleeps for `1200ms` via `setTimeout` and reports `"Live execution complete: 5,700 operations executed across 6 subsystems. 100% SLA compliance certified."` without running any live benchmark; and `handleCopyExport` (`L171-194`) calls `navigator.clipboard.writeText` without `.catch()` rejection handling alongside uncleaned `setTimeout` timers (`L163`, `L193`). Minor hygiene issues include 6 unused Lucide icon imports (`Activity` `L8`, `Cpu` `L10`, `Database` `L11`, `FileCode2` `L13`, `Lock` `L15`, `Zap` `L20`), 8 buttons omitting `type="button"` (`L268`, `L308-368`), and index key `key={idx}` (`L483`).

### Architectural Topology & Flow
```text
  AdminDashboard ──▶ PerformanceBenchmarkCard (Static `BENCHMARK_ITEMS` L55-152)
                        │
                        ├── handleRunLiveBenchmark (`L160-169`): uncleaned 1200ms setTimeout (ZERO API calls!)
                        └── handleCopyExport (`L171-194`): unguarded clipboard Promise + uncleaned 2.5s timeout
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (6 unused icons: `Activity` `L8`, `Cpu` `L10`, `Database` `L11`, `FileCode2` `L13`, `Lock` `L15`, `Zap` `L20`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `LatencyStats`, `ThroughputStats`, `BenchmarkItem`, `BENCHMARK_ITEMS`, `export const PerformanceBenchmarkCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Subsystem Metrics & Simulated Run/Export (lines 55–199)**:
   - Declares 6 static benchmark fixtures (`BM-01`..`BM-06`), triggers fake `1200ms` live execution (`L160-169`), and serializes `JSON`/`CSV`/`IEEE` exports to clipboard (`L171-194`) without `.catch()`.
2. **KPI Banner, Subsystem Filter Pills & Latency Cards (lines 201–510)**:
   - Renders fixed KPI metrics (`1.12 ms`, `2.18 ms`, `6,849 ops/s`, `100.0%`), dismiss & 7 filter buttons lacking `type="button"` (`L268`, `L308-368`), and quantile bars (`L407-490`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Live Benchmark Execution Endpoint, Clipboard Guard & Timer Cleanup
- **Requirement**: `handleRunLiveBenchmark` (`L160-169`) must invoke a live backend benchmark endpoint (or clearly indicate static offline baseline) rather than using a `1200ms` timer to claim `"Live execution complete"`; `navigator.clipboard.writeText` (`L191`) must handle permission rejections gracefully; and timers (`L163`, `L193`) must clear on unmount.
- **Implementation State**: Pure `setTimeout` claim without backend execution, unguarded clipboard call, and leaked timers.

### 2. Invariant: Import Hygiene & Button Attributes
- **Requirement**: Remove 6 unused icons (`Activity`, `Cpu`, `Database`, `FileCode2`, `Lock`, `Zap`), add `type="button"` to dismiss and filter pills (`L268`, `L308-368`), and replace array index key `key={idx}` (`L483`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-BENCH-F01` | **S2** | `[DATA]` | `PerformanceBenchmarkCard.tsx:55-194,282-303` | Static `BENCHMARK_ITEMS` & KPI counters with zero backend API calls; `handleRunLiveBenchmark` (`L160-169`) fakes live benchmark execution via `1200ms` `setTimeout`; `handleCopyExport` (`L191-193`) lacks `.catch()` on `navigator.clipboard.writeText` and leaks timers (`L163`, `L193`). |
| `FE-CLN-BENCH-F02` | **S3** | `[QUAL]` | `PerformanceBenchmarkCard.tsx:8-20,268,308-378,483` | Retains 6 unused Lucide icon imports (`Activity`, `Cpu`, `Database`, `FileCode2`, `Lock`, `Zap`), omits `type="button"` on dismiss & 7 filter pills (`L268`, `L308-368`), and uses index `key={idx}` (`L483`). |
| `FE-CLN-BENCH-F03` | **S4** | `[DOC]` | `PerformanceBenchmarkCard.tsx:201-509` | Clean SLA quantile visualization (`P50`–`P99`, `StdDev`) and reproducible IEEE/CSV table exporter. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard Clipboard Write, Clean Timers & Wire Benchmark API (`FE-CLN-BENCH-F01`, `FE-CLN-BENCH-F02`)
```diff
--- a/frontend/src/components/clinical/PerformanceBenchmarkCard.tsx
+++ b/frontend/src/components/clinical/PerformanceBenchmarkCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -158,39 +158,32 @@ export const PerformanceBenchmarkCard: React.FC = () => {
   const [copyStatus, setCopyStatus] = useState<string | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
 
-  const handleRunLiveBenchmark = () => {
+  const handleRunLiveBenchmark = async () => {
     setIsRunning(true);
     setExecutionMessage("Executing live micro-benchmarks across backend subsystems...");
-    setTimeout(() => {
+    try {
+      const res = await fetch("/api/v1/benchmarks/run", { method: "POST" });
+      if (!res.ok) throw new Error(`Benchmark run failed (${res.status})`);
+      const data = await res.json();
+      setExecutionMessage(data.summary ?? "Live benchmark execution complete.");
+    } catch (err) {
+      setExecutionMessage(err instanceof Error ? err.message : "Benchmark execution unavailable");
+    } finally {
       setIsRunning(false);
-      setExecutionMessage("Live execution complete: 5,700 operations executed across 6 subsystems. 100% SLA compliance certified.");
-    }, 1200);
+    }
   };
 
-  const handleCopyExport = (format: "JSON" | "CSV" | "IEEE") => {
+  const handleCopyExport = async (format: "JSON" | "CSV" | "IEEE") => {
     ...
-    navigator.clipboard.writeText(text);
-    setCopyStatus(`Copied ${format} to clipboard`);
-    setTimeout(() => setCopyStatus(null), 2500);
+    try {
+      await navigator.clipboard.writeText(text);
+      setCopyStatus(`Copied ${format} to clipboard`);
+      if (timerRef.current) clearTimeout(timerRef.current);
+      timerRef.current = setTimeout(() => setCopyStatus(null), 2500);
+    } catch {
+      setCopyStatus("Clipboard write denied; copy failed.");
+    }
   };
```
