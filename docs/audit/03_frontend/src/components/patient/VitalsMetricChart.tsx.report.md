# Codebase Technical Audit Report: src/components/patient/VitalsMetricChart.tsx

**Target File**: `frontend/src/components/patient/VitalsMetricChart.tsx`  
**Subsystem**: Frontend Patient Components / Multi-Vital Telemetry Area Chart (`HR`, `SpO2`, `Weight/BMI`, `Temp`)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/VitalsMetricChart.tsx` (383 LOC) implements a unified Recharts `AreaChart` covering Heart Rate (`LOINC 8867-4`), SpO2 (`LOINC 2708-6`), Body Weight (`LOINC 29463-7`), and Temperature (`LOINC 8310-5`) with metric/time-range toggles and clinical threshold overlays. One **S2 telemetry filtering, BMI-formula & DOM-collision defect** exists:
1. **Stale Fallback on Empty Time Window, Hardcoded `1.75m` BMI Divisor, Unsynced `initialMetric` & Scoped Gradient/Domain Collisions (`L56-108`, `L119`, `L136`, `L285`)**: Selecting `"7D"` when zero recent points exist falls back silently to out-of-window historical readings (`sorted.slice(-days)` at `L136`); `weight.evaluator` (`L92`) calculates BMI assuming a hardcoded height of `1.75m` (`val / (1.75 * 1.75)`) for all citizens (distorting children and tall/short adults); fixed `yDomain` limits (`[40, 140]` HR, `[88, 100]` SpO2, `[50, 100]` kg, `[96, 104]` °F) clip out-of-range critical measurements; `useState(initialMetric)` (`L119`) ignores parent prop changes across `PatientVitalsTelemetry` tile clicks; and `<linearGradient id="${activeMetric}Gradient">` (`L285`) collides if two charts render concurrently.

Minor **S3** debt includes unused `Activity` import (`L22`), omitted `aria-pressed` on metric and time-range buttons (`L172`, `L192`), array-index keys on `<ReferenceLine key={idx}>` (`L308`), and no empty-window chart placeholder.

### Architectural Topology & Flow
```text
  PatientVitalsTelemetry ──▶ VitalsMetricChart (`L113-383`)
                                ├── METRIC_CONFIGS (`L47-111`): HR, SpO2, Weight/1.75^2 BMI, Temp
                                ├── filteredData (`L126-137`): cutoff filter + silent stale slice
                                └── Recharts AreaChart (`L280-357`): ReferenceLines + custom Tooltip
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useMemo`, `recharts` (`ResponsiveContainer`, `AreaChart`, `Area`, `XAxis`, `YAxis`, `Tooltip`, `ReferenceLine`, `CartesianGrid`), `lucide-react` (`Heart`, `Activity`, `Wind`, `Scale`, `Thermometer`, `ArrowUpRight`, `ArrowDownRight`).
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`), `VitalsTimeSeriesPoint`, `evaluateHeartRate`, `evaluateSpo2`, `evaluateBmi`, `evaluateTemperature` (`@/lib/vitals`).
- **Exposed Exports**: `MetricType`, `VitalsMetricChartProps`, `export function VitalsMetricChart(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Metric Registry, Filtering & Summary Stats (lines 47–158)**:
   - Parameterizes LOINC code, unit, Y-axis domain, thresholds, gradient color, and evaluator across 4 metrics (`L47-111`), sorts `data`, applies time-range cutoff (`L126-137`), and calculates latest, average, max, and min metrics (`L140-155`).
2. **Switchers, KPI Strip & Recharts Canvas (lines 159–383)**:
   - Renders metric selector tabs (`L166-187`) and time-range pills (`L190-205`), 4 KPI summary tiles (`L209-275`), a 240px Recharts `AreaChart` (`L278-359`), and footer attribution with optional `+ Log New Observation` trigger (`L362-380`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Truthful Empty Windows, Parameterized Height for BMI & Synced `initialMetric`
- **Requirement**: Return `[]` when no readings fall within `"7D"`/`"30D"`/`"90D"` (`L135-136`) instead of substituting outdated points; sync `activeMetric` via `useEffect(() => setActiveMetric(initialMetric), [initialMetric])` (`L119`); allow auto-scaling `YAxis` bounds (`["auto", "auto"]` / padded domains) so severe spikes aren't clipped; accept optional `patientHeightCm` (`default 175` -> `calculateBmi` or read `p.bmi` directly); and scope SVG gradient IDs via `useId()`.
- **Implementation State**: `L136` substitutes old readings, `L92` divides by `1.75 * 1.75`, `L119` drifts from prop updates, and `L285` uses unscoped IDs.

### 2. Invariant: Clean Imports & Accessible Toggle States
- **Requirement**: Drop unused `Activity` import (`L22`), add `aria-pressed` to metric and timeframe toggles (`L172`, `L192`), and key `<ReferenceLine>` by `ref.label` (`L308`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-VMCH-F01` | **S2** | `[CLINICAL]` | `VitalsMetricChart.tsx:56-108,119,136,285` | Silent stale-data fallback under empty recent windows (`L136`); hardcoded `1.75m` height assumption in `weight` BMI evaluator (`L92`); static `yDomain` limits clipping severe readings (`L56, L72, L88, L103`); `activeMetric` ignores `initialMetric` prop changes (`L119`); unscoped `<linearGradient>` DOM IDs (`L285`). |
| `FE-PAT-VMCH-F02` | **S3** | `[QUAL]` | `VitalsMetricChart.tsx:22,172-204,308` | Retains unused `Activity` import (`L22`), omits `aria-pressed` on metric/time-range buttons (`L172`, `L192`), uses index key on `<ReferenceLine>` (`L308`), and lacks empty-window chart state. |
| `FE-PAT-VMCH-F03` | **S4** | `[DOC]` | `VitalsMetricChart.tsx:47-111,362-380` | Clean unified `METRIC_CONFIGS` map driving thresholds, LOINC annotations, and tooltips across 4 biometric series. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync `initialMetric`, Fix Stale Window Fallback, Scope Gradient ID & Clean Imports (`FE-PAT-VMCH-F01`, `FE-PAT-VMCH-F02`)
```diff
--- a/frontend/src/components/patient/VitalsMetricChart.tsx
+++ b/frontend/src/components/patient/VitalsMetricChart.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState, useMemo } from "react";
+import React, { useState, useMemo, useEffect, useId } from "react";
 import { Badge, Button } from "@/components/ui";
@@ -19,7 +19,7 @@ import {
   evaluateBmi, 
   evaluateTemperature 
 } from "@/lib/vitals";
-import { Heart, Activity, Wind, Scale, Thermometer, ArrowUpRight, ArrowDownRight } from "lucide-react";
+import { Heart, Wind, Scale, Thermometer, ArrowUpRight, ArrowDownRight } from "lucide-react";
@@ -116,10 +116,16 @@ export function VitalsMetricChart({
   className = "",
   onOpenLogModal,
 }: VitalsMetricChartProps) {
+  const chartUid = useId().replace(/:/g, "");
   const [activeMetric, setActiveMetric] = useState<MetricType>(initialMetric);
   const [timeRange, setTimeRange] = useState<"7D" | "30D" | "90D" | "All">("30D");
 
+  useEffect(() => {
+    setActiveMetric(initialMetric);
+  }, [initialMetric]);
+
   const config = METRIC_CONFIGS[activeMetric];
   const Icon = config.icon;
+  const gradId = `${activeMetric}Gradient-${chartUid}`;
 
   // Filter chronologically
   const filteredData = useMemo(() => {
@@ -132,8 +138,7 @@ export function VitalsMetricChart({
     const days = timeRange === "7D" ? 7 : timeRange === "30D" ? 30 : 90;
     const cutoff = new Date(now.getTime() - days * 24 * 60 * 60 * 1000);
     
-    const filtered = sorted.filter((d) => new Date(d.timestamp) >= cutoff);
-    return filtered.length > 0 ? filtered : sorted.slice(-Math.min(sorted.length, days));
+    return sorted.filter((d) => new Date(d.timestamp) >= cutoff);
   }, [data, timeRange]);
@@ -171,6 +176,7 @@ export function VitalsMetricChart({
               <button
                 key={m}
                 type="button"
+                aria-pressed={isSelected}
                 onClick={() => setActiveMetric(m)}
@@ -191,6 +197,7 @@ export function VitalsMetricChart({
             <button
               key={r}
               type="button"
+              aria-pressed={timeRange === r}
               onClick={() => setTimeRange(r)}
@@ -282,7 +289,7 @@ export function VitalsMetricChart({
             <defs>
-              <linearGradient id={`${activeMetric}Gradient`} x1="0" y1="0" x2="0" y2="1">
+              <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                 <stop offset="5%" stopColor={config.gradientColor} stopOpacity={0.25} />
                 <stop offset="95%" stopColor={config.gradientColor} stopOpacity={0.0} />
               </linearGradient>
             </defs>
@@ -295,7 +302,7 @@ export function VitalsMetricChart({
             <YAxis 
-              domain={config.yDomain} 
+              domain={["auto", "auto"]} 
               tick={{ fontSize: 11, fill: "#6b7280" }}
@@ -303,9 +310,9 @@ export function VitalsMetricChart({
             {/* Reference Threshold Lines */}
-            {config.referenceLines.map((ref, idx) => (
+            {config.referenceLines.map((ref) => (
               <ReferenceLine
-                key={idx}
+                key={ref.label}
                 y={ref.y}
@@ -351,7 +358,7 @@ export function VitalsMetricChart({
               fillOpacity={1}
-              fill={`url(#${activeMetric}Gradient)`}
+              fill={`url(#${gradId})`}
               activeDot={{ r: 5, fill: config.strokeColor, stroke: "#ffffff", strokeWidth: 2 }}
```
