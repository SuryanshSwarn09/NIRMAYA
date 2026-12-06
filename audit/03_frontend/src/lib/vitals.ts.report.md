# Codebase Technical Audit Report: src/lib/vitals.ts

**Target File**: `frontend/src/lib/vitals.ts`  
**Subsystem**: Frontend Core Libraries / LOINC Clinical Vitals Classification Engine  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/vitals.ts` (331 LOC) defines canonical LOINC code constants (`LOINC_CODES`) and 5 clinical threshold evaluators (`evaluateBloodPressure`, `evaluateHeartRate`, `evaluateSpo2`, `calculateBmi` / `evaluateBmi`, `evaluateTemperature`) plus `getVitalBadgeConfig`. One **S2 clinical boundary & `NaN` classification defect** was identified:
1. **`NaN` / Non-Finite Inputs Falsely Graded as `"Normal"` & Discordant BP Precedence (`L71-308`)**: Because JavaScript comparisons with `NaN` always evaluate `false`, passing `NaN` (e.g., from unparsed numeric strings) into `evaluateBloodPressure`, `evaluateHeartRate`, `evaluateSpo2`, `evaluateBmi`, or `evaluateTemperature` falls past every branch and returns **`"Normal"`** (`L119`, `L168`, `L199`, `L254`, `L303`)! Similarly, `calculateBmi(0, 175)` returns `0` (`L210`), which triggers `bmi < 18.5` -> `"Underweight"` (`L243-251`), and `evaluateBloodPressure(85, 95)` hits `diastolic >= 90` (`Stage 2 Hypertension` `L81`) before `systolic < 90` hypotension (`L108`), while `180/120` misses `Crisis` (`> 180 || > 120` `L72`).

Minor **S3** debt includes implicit Fahrenheit assumption in `evaluateTemperature` (`L264`: passing Celsius `37.0°C` hits `tempF < 95.0` and flags `"Hypothermia"` Critical Low).

### Architectural Topology & Flow
```text
  PatientModals & Charts ──▶ lib/vitals.ts (`L47-331`)
                               ├── LOINC_CODES (`L47-58`)
                               └── evaluateBloodPressure / HR / SpO2 / BMI / Temp (`L71-308`) -> ClinicalEvaluation
```

### Imports and Exports
- **Internal Imports**: `ObservationInterpretation` (`./api`).
- **Exposed Exports**: `VitalSignComponent`, `VitalSignRecord`, `VitalsTimeSeriesPoint`, `LOINC_CODES`, `ClinicalEvaluation`, `evaluateBloodPressure`, `evaluateHeartRate`, `evaluateSpo2`, `calculateBmi`, `evaluateBmi`, `evaluateTemperature`, `getVitalBadgeConfig`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **LOINC Registry & Threshold Evaluators (lines 47–331)**:
   - Maps standard vital LOINC codes (`85354-9` BP panel, `8867-4` HR, `2708-6` SpO2, `29463-7` Weight, `8302-2` Height, `39156-5` BMI, `8310-5` Temp, `9279-1` RR), implements guideline severity bands (`L71-308`), and maps interpretations to UI `Badge` colors (`L313-331`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Reject `NaN`/Non-Positive Telemetry Instead of Returning `"Normal"`
- **Requirement**: Guard `!Number.isFinite(...)` / `<= 0` at the top of each clinical evaluator (`L71`, `L129`, `L178`, `L215`, `L264`)—returning an explicit indeterminate/invalid state (`"Invalid Reading"`) or throwing/returning neutral rather than grading `NaN` as `"Normal"`, and check `systolic < 90 && diastolic < 60` shock awareness cleanly (`L81`, `L108`). Accept explicit temperature units (`"F" | "C"`) in `evaluateTemperature`.
- **Implementation State**: `NaN` falls through every inequality to `return { interpretation: "normal", label: "Normal..." }`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-VTL-F01` | **S2** | `[CLINICAL]` | `vitals.ts:71-308` | Passing `NaN` or `<= 0` inputs bypasses threshold checks in all 5 clinical evaluators (`L71-308`) and returns `"Normal"` (`evaluateBmi(0)` returns `"Underweight"`); hypotension/hypertension precedence gaps (`L81` vs `L108`). |
| `FE-LIB-VTL-F02` | **S3** | `[CLINICAL]` | `vitals.ts:264-308` | `evaluateTemperature` implicitly assumes `°F` without a unit parameter (`37.0°C` misclassified as `"Hypothermia"`). |
| `FE-LIB-VTL-F03` | **S4** | `[DOC]` | `vitals.ts:47-124,313-331` | Canonical LOINC code registry and clear AHA/ACC 2017 clinical stage recommendations. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `NaN` / Non-Positive Measurements Across Evaluators (`FE-LIB-VTL-F01`, `FE-LIB-VTL-F02`)
```diff
--- a/frontend/src/lib/vitals.ts
+++ b/frontend/src/lib/vitals.ts
@@ -68,9 +68,17 @@ export interface ClinicalEvaluation {
 /**
  * AHA/ACC 2017 Guideline Blood Pressure Evaluation
  */
 export function evaluateBloodPressure(systolic: number, diastolic: number): ClinicalEvaluation {
+  if (!Number.isFinite(systolic) || !Number.isFinite(diastolic) || systolic <= 0 || diastolic <= 0) {
+    return {
+      interpretation: "abnormal",
+      label: "Invalid Reading",
+      stage: "Indeterminate",
+      category: "warning",
+      recommendation: "Verify blood pressure cuff reading and enter positive numeric values.",
+    };
+  }
   if (systolic > 180 || diastolic > 120) {
@@ -126,6 +134,10 @@ export function evaluateBloodPressure(systolic: number, diastolic: number): Cli
  * Heart Rate / Pulse Evaluation (Adult Resting BPM)
  */
 export function evaluateHeartRate(bpm: number): ClinicalEvaluation {
+  if (!Number.isFinite(bpm) || bpm <= 0) {
+    return { interpretation: "abnormal", label: "Invalid Reading", stage: "Indeterminate", category: "warning", recommendation: "Enter a valid positive heart rate." };
+  }
   if (bpm > 120) {
@@ -175,6 +187,10 @@ export function evaluateHeartRate(bpm: number): ClinicalEvaluation {
  * Oxygen Saturation SpO2 Evaluation (%)
  */
 export function evaluateSpo2(percentage: number): ClinicalEvaluation {
+  if (!Number.isFinite(percentage) || percentage <= 0 || percentage > 100) {
+    return { interpretation: "abnormal", label: "Invalid Reading", stage: "Indeterminate", category: "warning", recommendation: "SpO2 must be between 1% and 100%." };
+  }
   if (percentage < 90) {
@@ -212,6 +228,10 @@ export function calculateBmi(weightKg: number, heightCm: number): number {
 }
 
 export function evaluateBmi(bmi: number): ClinicalEvaluation {
+  if (!Number.isFinite(bmi) || bmi <= 0) {
+    return { interpretation: "abnormal", label: "Invalid Weight / Height", stage: "Indeterminate", category: "warning", recommendation: "Enter positive weight and height values." };
+  }
   if (bmi >= 35) {
@@ -261,6 +281,10 @@ export function evaluateBmi(bmi: number): ClinicalEvaluation {
  * Body Temperature Evaluation (°F)
  */
 export function evaluateTemperature(tempF: number): ClinicalEvaluation {
+  if (!Number.isFinite(tempF) || tempF <= 0) {
+    return { interpretation: "abnormal", label: "Invalid Temperature", stage: "Indeterminate", category: "warning", recommendation: "Enter a valid core temperature measurement." };
+  }
   if (tempF > 103) {
```
