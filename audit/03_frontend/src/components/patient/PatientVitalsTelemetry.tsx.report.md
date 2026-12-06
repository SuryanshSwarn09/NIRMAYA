# Codebase Technical Audit Report: src/components/patient/PatientVitalsTelemetry.tsx

**Target File**: `frontend/src/components/patient/PatientVitalsTelemetry.tsx`  
**Subsystem**: Frontend Patient Components / LOINC Vitals Telemetry Dashboard & Observation Table  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/PatientVitalsTelemetry.tsx` (350 LOC) combines 4 quick vital KPI selector tiles, a dual chart switcher (`BloodPressureChart` vs `VitalsMetricChart`), and an `"Observational Telemetry Log"` table generating HL7 FHIR R4 `Observation` JSON snapshots (`onInspectFhir`). One **S2 clinical-fallback & interactive accessibility defect** and **7 unused imports** (`S3`) exist:
1. **Fabricated Default Vitals on Empty `timeSeriesData`, Non-Button Div Cards & Hardcoded Arun Patel FHIR Subject (`L58-152`, `L253`, `L298-299`)**: When `timeSeriesData` is empty (`latestPoint` null), KPI cards silently render fabricated fixture readings (`"134/86 mmHg"`, `"74 BPM"`, `"98%"`, `"74.2 kg"`, `"BMI: 24.2"`) with emerald `"Normal Resting"` / `"SpO2 Optimal"` badges! All 4 interactive metric tiles (`L58`, `L85`, `L108`, `L131`) are clickable `<div>` containers unreachable by keyboard, chart mode buttons (`L158`, `L171`) omit `aria-pressed`, `rec.components` indexing (`L253`) assumes length >= 2, and `Inspect FHIR` (`L298-299`) hardcodes `display: "Arun Patel"` and `"pat-arun-patel"`.

Minor **S3** debt includes **7 unused imports** (`Card` `L4`, plus `Thermometer`, `Calendar`, `CheckCircle2`, `ShieldCheck`, `TrendingUp`, `Download` at `L18-25`) and loose `any[]` types (`L30`, `L32`, `L302`).

### Architectural Topology & Flow
```text
  PatientRecordsTab ──▶ PatientVitalsTelemetry (`L36-350`)
                           ├── 4 Quick Metric Cards (`L56-152`): clickable <div> + hardcoded fallbacks
                           ├── Chart Switcher (`L155-212`): BloodPressureChart <-> VitalsMetricChart
                           └── Observational Log Table (`L215-346`): onInspectFhir(FHIR Observation)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (`Activity`, `Heart`, `Wind`, `Scale`, `Thermometer`, `Plus`, `FileCode`, `Calendar`, `CheckCircle2`, `ShieldCheck`, `TrendingUp`, `Download`).
- **Internal Imports**: `Badge`, `Button`, `Card` (`@/components/ui`), `VitalsTimeSeriesPoint`, `VitalSignRecord`, `evaluateBloodPressure`, `getVitalBadgeConfig` (`@/lib/vitals`), `BloodPressureChart` (`./BloodPressureChart`), `VitalsMetricChart`, `MetricType` (`./VitalsMetricChart`).
- **Exposed Exports**: `PatientVitalsTelemetryProps`, `export function PatientVitalsTelemetry(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Quick KPI Metric Selector & Chart Switcher (lines 36–213)**:
   - Extracts `latestPoint` (`L47`), evaluates BP badge (`L48-50`), renders 4 clickable KPI summary tiles switching between `bp` and `other` sub-metrics (`L56-152`), and renders `BloodPressureChart` or `VitalsMetricChart` (`L200-211`).
2. **LOINC Observational Table & FHIR R4 Exporter (lines 214–350)**:
   - Maps `recordsList` (`L241-342`) formatting single `value_quantity` or dual `components` (`L252-256`) and builds a structured FHIR `Observation` object on `"FHIR"` button click (`L271-333`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Honest Empty Vitals Fallbacks, Semantic `<button>` KPI Cards & Valid Subject Refs
- **Requirement**: Display `"--"` / `"No reading"` instead of `"134/86"` / `"74 BPM"` / `"98%"` / `"74.2 kg"` when `latestPoint` is missing (`L71, L101, L124, L147`), convert clickable `<div>` tiles (`L58`, `L85`, `L108`, `L131`) to `<button type="button" aria-pressed={...}>`, guard `rec.components.length >= 2` (`L252`), and accept `patientName` prop rather than hardcoding `"Arun Patel"` (`L299`).
- **Implementation State**: `latestPoint` gaps fabricate fixture telemetry, interactive cards are `<div>` elements, and `L299` hardcodes `"Arun Patel"`.

### 2. Invariant: Zero Dead Imports
- **Requirement**: Remove the 7 unused imports (`Card` at `L4`, and `Thermometer`, `Calendar`, `CheckCircle2`, `ShieldCheck`, `TrendingUp`, `Download` at `L18-25`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-VTLM-F01` | **S2** | `[CLINICAL]` | `PatientVitalsTelemetry.tsx:58-152,158-183,252-256,298-299` | Missing `timeSeriesData` points fabricate normal fixture vitals (`134/86`, `74 BPM`, `98%`, `74.2 kg`); 4 KPI selectors use inaccessible `<div onClick>`; chart buttons omit `aria-pressed`; `rec.components` lacks length check (`L252`); FHIR subject hardcodes `"Arun Patel"`. |
| `FE-PAT-VTLM-F02` | **S3** | `[QUAL]` | `PatientVitalsTelemetry.tsx:4,18,21-25,30,32` | Retains 7 unused imports (`Card`, `Thermometer`, `Calendar`, `CheckCircle2`, `ShieldCheck`, `TrendingUp`, `Download`) and loose `any` annotations (`L30`, `L32`, `L302`). |
| `FE-PAT-VTLM-F03` | **S4** | `[DOC]` | `PatientVitalsTelemetry.tsx:228-345` | Clean LOINC telemetry log table paired with structured HL7 FHIR R4 `Observation` JSON synthesis. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Fabricated Fallback Vitals, Convert KPI Cards to `<button>` & Clean Unused Imports (`FE-PAT-VTLM-F01`, `FE-PAT-VTLM-F02`)
```diff
--- a/frontend/src/components/patient/PatientVitalsTelemetry.tsx
+++ b/frontend/src/components/patient/PatientVitalsTelemetry.tsx
@@ -1,7 +1,7 @@
 "use client";
 
 import React, { useState } from "react";
-import { Badge, Button, Card } from "@/components/ui";
+import { Badge, Button } from "@/components/ui";
 import { 
   VitalsTimeSeriesPoint, 
   VitalSignRecord, 
@@ -15,14 +15,8 @@ import {
   Heart, 
   Wind, 
   Scale, 
-  Thermometer, 
   Plus, 
   FileCode, 
-  Calendar, 
-  CheckCircle2, 
-  ShieldCheck,
-  TrendingUp,
-  Download
 } from "lucide-react";
 
 export interface PatientVitalsTelemetryProps {
   timeSeriesData: VitalsTimeSeriesPoint[];
   recordsList?: VitalSignRecord[] | any[];
   onOpenLogModal: () => void;
   onInspectFhir: (fhirResource: any) => void;
+  patientName?: string;
   className?: string;
 }
 
 export function PatientVitalsTelemetry({
   timeSeriesData,
   recordsList = [],
   onOpenLogModal,
   onInspectFhir,
+  patientName = "Citizen Profile",
   className = "",
 }: PatientVitalsTelemetryProps) {
@@ -55,21 +49,22 @@ export function PatientVitalsTelemetry({
       {/* 1. Quick Telemetry Metrics Bar */}
       <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
         {/* Blood Pressure Card */}
-        <div 
+        <button
+          type="button"
+          aria-pressed={activeChartTab === "bp"}
           onClick={() => setActiveChartTab("bp")}
-          className={`p-4 rounded-[12px] border cursor-pointer transition-all space-y-1 ${
+          className={`p-4 rounded-[12px] border text-left cursor-pointer transition-all space-y-1 ${
             activeChartTab === "bp"
               ? "bg-white border-[#111111] shadow-xs"
               : "bg-[#f8f9fa] border-[#e5e7eb] hover:bg-white"
           }`}
         >
           <div className="flex items-center justify-between text-[#6b7280]">
             <span className="text-[11px] uppercase font-bold tracking-wider">Blood Pressure</span>
             <Activity className="h-4 w-4 text-[#111111]" />
           </div>
           <div className="text-xl sm:text-2xl font-bold text-[#111111] tracking-tight">
-            {latestPoint?.systolic ? `${latestPoint.systolic} / ${latestPoint.diastolic}` : "134/86"}
+            {latestPoint?.systolic ? `${latestPoint.systolic} / ${latestPoint.diastolic}` : "--/--"}
             <span className="text-xs font-normal text-[#6b7280] ml-1">mmHg</span>
           </div>
@@ -79,7 +74,7 @@ export function PatientVitalsTelemetry({
               {bpEval.label}
             </Badge>
           )}
-        </div>
+        </button>
 
         {/* Heart Rate Card */}
-        <div 
+        <button
+          type="button"
+          aria-pressed={activeChartTab === "other" && selectedSubMetric === "heartRate"}
           onClick={() => {
             setActiveChartTab("other");
             setSelectedSubMetric("heartRate");
           }}
-          className={`p-4 rounded-[12px] border cursor-pointer transition-all space-y-1 ${
+          className={`p-4 rounded-[12px] border text-left cursor-pointer transition-all space-y-1 ${
             activeChartTab === "other" && selectedSubMetric === "heartRate"
               ? "bg-white border-[#e11d48] shadow-xs"
               : "bg-[#f8f9fa] border-[#e5e7eb] hover:bg-white"
           }`}
         >
           <div className="flex items-center justify-between text-[#6b7280]">
             <span className="text-[11px] uppercase font-bold tracking-wider">Resting Pulse</span>
             <Heart className="h-4 w-4 text-[#e11d48]" />
           </div>
           <div className="text-xl sm:text-2xl font-bold text-[#111111] tracking-tight">
-            {latestPoint?.heartRate || 74}
+            {latestPoint?.heartRate ?? "--"}
             <span className="text-xs font-normal text-[#6b7280] ml-1">BPM</span>
           </div>
           <Badge variant="emerald" size="sm">Normal Resting</Badge>
-        </div>
+        </button>
```
```diff
--- a/frontend/src/components/patient/PatientVitalsTelemetry.tsx
+++ b/frontend/src/components/patient/PatientVitalsTelemetry.tsx
@@ -249,10 +244,10 @@ export function PatientVitalsTelemetry({
                     <td className="py-2.5 font-bold text-[#111111] font-mono">
-                      {rec.components ? (
+                      {rec.components && rec.components.length >= 2 ? (
                         `${rec.components[0].value_quantity} / ${rec.components[1].value_quantity} ${rec.value_unit || "mmHg"}`
                       ) : (
                         `${rec.value_quantity ?? "--"} ${rec.value_unit || ""}`
                       )}
                     </td>
@@ -295,8 +290,8 @@ export function PatientVitalsTelemetry({
                             subject: {
-                              reference: `Patient/${rec.patient_id || "pat-arun-patel"}`,
-                              display: "Arun Patel",
+                              reference: `Patient/${rec.patient_id || "self"}`,
+                              display: patientName,
                             },
```
