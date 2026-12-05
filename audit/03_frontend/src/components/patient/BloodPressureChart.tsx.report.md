# Codebase Technical Audit Report: src/components/patient/BloodPressureChart.tsx

**Target File**: `frontend/src/components/patient/BloodPressureChart.tsx`  
**Subsystem**: Frontend Patient Components / LOINC 85354-9 Systolic & Diastolic Time-Series Chart  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/BloodPressureChart.tsx` (317 LOC) renders a Recharts dual `AreaChart` (`LOINC 85354-9`) with clinical hypertension reference lines (`140`, `120`, `80` mmHg) and timeframe filters (`7D`, `30D`, `90D`, `All`). Two **S2 clinical-calculation & charting defects** can distort telemetry readouts:
1. **Stale Data Substitution on Empty Window & `±Infinity` Aggregation (`L45`, `L54-60`)**: When `filtered` contains zero points inside the selected `"7D"`/`"30D"`/`"90D"` window, `L45` silently returns `sorted.slice(-days)`—presenting months-old readings under an active `"7D"` filter! Conversely, when points exist without systolic values (`sysVals.length === 0`), `Math.max(...sysVals)` and `Math.min(...sysVals)` (`L59-60`) display **`-Infinity` / `Infinity`** in `"Systolic Peak"` (`L153`) and `"Systolic Nadir"` (`L168`).
2. **Hard-Clipped Y-Axis Domain & Unscoped SVG Gradient IDs (`L186-193`, `L204`)**: `domain={[50, 180]}` (`L204`) clips severe Stage-2/hypertensive crisis values above `180 mmHg` (`allowDataOverflow` unset / fixed top bound), while global `<linearGradient id="systolicGradient">` / `id="diastolicGradient"` (`L186-193`) collide if multiple instances mount on the same DOM.

Minor **S3** debt includes 3 unused imports (`getVitalBadgeConfig` at `L15`, `Heart` and `Info` at `L16`) and missing `aria-pressed` on the timeframe toggle group (`L91-106`).

### Architectural Topology & Flow
```text
  PatientVitals ──▶ BloodPressureChart (`L24-317`)
                       ├── filteredData (`L32-46`): sort by timestamp + cutoff filter (fallback to old points!)
                       ├── stats (`L49-63`): latest, avgSys/avgDia, Math.max/min (Infinity on empty sysVals)
                       └── Recharts AreaChart (`L180-286`): ReferenceLine(140, 120, 80) + custom Tooltip
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useMemo`, `recharts` (`ResponsiveContainer`, `AreaChart`, `Area`, `XAxis`, `YAxis`, `Tooltip`, `ReferenceLine`, `CartesianGrid`), `lucide-react` (`Activity`, `Heart`, `ArrowUpRight`, `ArrowDownRight`, `Info`).
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`), `VitalsTimeSeriesPoint`, `evaluateBloodPressure`, `getVitalBadgeConfig` (`@/lib/vitals`).
- **Exposed Exports**: `BloodPressureChartProps`, `export function BloodPressureChart(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Window Filtering & Summary Metrics (lines 29–68)**:
   - Maintains `timeRange` state (`"7D" | "30D" | "90D" | "All"`), clones and chronologically sorts `data` (`L36`), filters by cutoff date with a fallback slice (`L44-45`), computes means and systolic peak/nadir (`L49-63`), and classifies the latest point via `evaluateBloodPressure` (`L65-67`).
2. **KPI Strip, AreaChart & Legend (lines 69–317)**:
   - Renders 4 KPI cards (`Latest Reading`, `Period Average`, `Systolic Peak`, `Systolic Nadir` at `L110-176`), a 260px Recharts `AreaChart` (`L179-287`) with Stage 2 (`140`) and normal (`120`/`80`) thresholds, and optional `+ Log New BP Reading` callback (`L302-312`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Truthful Time-Window Filtering & Safe Numeric Empty Bounds
- **Requirement**: Selecting `"7D"` when no points exist in the last 7 days must yield `[]` (showing an empty-window state) rather than secretly rendering stale historical data (`L45`), and `maxSys`/`minSys` (`L59-60`) must guard `sysVals.length === 0` (`null` -> `"N/A"`) rather than evaluating `Math.max(...[])` to `-Infinity`.
- **Implementation State**: `L45` substitutes older readings and `L59-60` spread empty arrays directly into `Math.max`/`Math.min`.

### 2. Invariant: Unclipped Clinical Range & Component-Scoped Gradient IDs
- **Requirement**: `YAxis` (`L204`) should use `domain={[50, "auto"]}` so readings exceeding `180 mmHg` scale visibly above the `140` threshold line, and gradient IDs (`L186-193`) should use `React.useId()`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-BPCH-F01` | **S2** | `[CORR]` | `BloodPressureChart.tsx:44-63,117,153,168` | Silent stale-data fallback (`L45`) shows outdated points under recent `"7D"`/`"30D"` filters when no matching points exist; `Math.max(...sysVals)` / `Math.min(...sysVals)` (`L59-60`) yield `-Infinity`/`Infinity` when `sysVals` is empty. |
| `FE-PAT-BPCH-F02` | **S2** | `[CLINICAL]` | `BloodPressureChart.tsx:186-193,204` | Hard-coded `YAxis` `domain={[50, 180]}` (`L204`) clips hypertensive crisis spikes (`>180 mmHg`); unscoped gradient IDs (`systolicGradient`, `diastolicGradient`) collide across multiple chart instances. |
| `FE-PAT-BPCH-F03` | **S3** | `[QUAL]` | `BloodPressureChart.tsx:15-16,91-106` | Retains 3 unused imports (`getVitalBadgeConfig`, `Heart`, `Info`), omits `aria-pressed` on range filter buttons (`L93-105`), and lacks an empty-window chart message. |
| `FE-PAT-BPCH-F04` | **S4** | `[DOC]` | `BloodPressureChart.tsx:36,211-228` | Non-mutating timestamp sort (`[...data]`), clinical threshold reference lines (`140`/`120`/`80`), and LOINC `85354-9` header attribution. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix Stale Fallback, `±Infinity` Aggregation & Y-Axis Domain (`FE-PAT-BPCH-F01`, `FE-PAT-BPCH-F02`, `FE-PAT-BPCH-F03`)
```diff
--- a/frontend/src/components/patient/BloodPressureChart.tsx
+++ b/frontend/src/components/patient/BloodPressureChart.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState, useMemo } from "react";
+import React, { useState, useMemo, useId } from "react";
 import { Badge, Button } from "@/components/ui";
 import { 
   ResponsiveContainer, 
@@ -12,8 +12,8 @@ import {
   ReferenceLine, 
   CartesianGrid 
 } from "recharts";
-import { VitalsTimeSeriesPoint, evaluateBloodPressure, getVitalBadgeConfig } from "@/lib/vitals";
-import { Activity, Heart, ArrowUpRight, ArrowDownRight, Info } from "lucide-react";
+import { VitalsTimeSeriesPoint, evaluateBloodPressure } from "@/lib/vitals";
+import { Activity, ArrowUpRight, ArrowDownRight } from "lucide-react";
 
 export interface BloodPressureChartProps {
   data: VitalsTimeSeriesPoint[];
@@ -26,6 +26,9 @@ export function BloodPressureChart({
   className = "",
   onOpenLogModal,
 }: BloodPressureChartProps) {
+  const chartUid = useId().replace(/:/g, "");
+  const sysGradId = `systolicGradient-${chartUid}`;
+  const diaGradId = `diastolicGradient-${chartUid}`;
   const [timeRange, setTimeRange] = useState<"7D" | "30D" | "90D" | "All">("30D");
 
   // Filter data based on selected time range
@@ -42,22 +45,21 @@ export function BloodPressureChart({
     const cutoff = new Date(now.getTime() - days * 24 * 60 * 60 * 1000);
     
-    const filtered = sorted.filter((d) => new Date(d.timestamp) >= cutoff);
-    return filtered.length > 0 ? filtered : sorted.slice(-Math.min(sorted.length, days));
+    return sorted.filter((d) => new Date(d.timestamp) >= cutoff);
   }, [data, timeRange]);
 
   // Compute statistics
   const stats = useMemo(() => {
-    if (filteredData.length === 0) {
-      return { latest: null, avgSys: 0, avgDia: 0, maxSys: 0, minSys: 0 };
-    }
     const latest = filteredData[filteredData.length - 1];
     const sysVals = filteredData.map((d) => d.systolic || 0).filter((v) => v > 0);
     const diaVals = filteredData.map((d) => d.diastolic || 0).filter((v) => v > 0);
+    if (filteredData.length === 0 || sysVals.length === 0) {
+      return { latest: latest || null, avgSys: 0, avgDia: 0, maxSys: 0, minSys: 0 };
+    }
 
     const avgSys = Math.round(sysVals.reduce((a, b) => a + b, 0) / (sysVals.length || 1));
     const avgDia = Math.round(diaVals.reduce((a, b) => a + b, 0) / (diaVals.length || 1));
     const maxSys = Math.max(...sysVals);
     const minSys = Math.min(...sysVals);
 
     return { latest, avgSys, avgDia, maxSys, minSys };
   }, [filteredData]);
```
```diff
--- a/frontend/src/components/patient/BloodPressureChart.tsx
+++ b/frontend/src/components/patient/BloodPressureChart.tsx
@@ -91,6 +93,7 @@ export function BloodPressureChart({
           {(["7D", "30D", "90D", "All"] as const).map((r) => (
             <button
               key={r}
               type="button"
+              aria-pressed={timeRange === r}
               onClick={() => setTimeRange(r)}
@@ -183,11 +186,11 @@ export function BloodPressureChart({
             <defs>
-              <linearGradient id="systolicGradient" x1="0" y1="0" x2="0" y2="1">
+              <linearGradient id={sysGradId} x1="0" y1="0" x2="0" y2="1">
                 <stop offset="5%" stopColor="#111111" stopOpacity={0.2} />
                 <stop offset="95%" stopColor="#111111" stopOpacity={0.0} />
               </linearGradient>
-              <linearGradient id="diastolicGradient" x1="0" y1="0" x2="0" y2="1">
+              <linearGradient id={diaGradId} x1="0" y1="0" x2="0" y2="1">
                 <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.2} />
                 <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
               </linearGradient>
             </defs>
@@ -201,7 +204,7 @@ export function BloodPressureChart({
             <YAxis 
-              domain={[50, 180]} 
+              domain={[50, "auto"]} 
               tick={{ fontSize: 11, fill: "#6b7280" }}
@@ -269,16 +272,16 @@ export function BloodPressureChart({
               fillOpacity={1}
-              fill="url(#systolicGradient)"
+              fill={`url(#${sysGradId})`}
               activeDot={{ r: 5, fill: "#111111", stroke: "#ffffff", strokeWidth: 2 }}
             />
 
             <Area
               type="monotone"
               dataKey="diastolic"
               stroke="#3b82f6"
               strokeWidth={2}
               fillOpacity={1}
-              fill="url(#diastolicGradient)"
+              fill={`url(#${diaGradId})`}
               activeDot={{ r: 4, fill: "#3b82f6", stroke: "#ffffff", strokeWidth: 2 }}
             />
```
