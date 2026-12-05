# Codebase Technical Audit Report: src/components/clinical/VitalsTelemetryPanel.tsx

**Target File**: `frontend/src/components/clinical/VitalsTelemetryPanel.tsx`  
**Subsystem**: Frontend Clinical Components / LOINC Vital Signs & Telemetry Panel  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/VitalsTelemetryPanel.tsx` (414 LOC) renders a 6-card LOINC biometric panel (`85354-9` BP, `8867-4` HR, `2708-6` SpO2, `39156-5` BMI, `9279-1` RR, `8310-5` Temp) with telemetry entry and FHIR `Observation` inspection modals. It contains two **S2 data-integrity & modal-accessibility defects**:
1. **Local-Only Telemetry, Invalid Numeric/FHIR Parsing & Stale Modal State (`L39-148`, `L209`, `L340-355`)**: `VitalsTelemetryPanel` performs zero `/api/v1/observations` API calls on mount or in `handleSaveTelemetry` (`L59-85`, leaking `setTimeout(..., 3500)` at `L84` and stamping `"Just now"` `L68`), fails to sync modal draft inputs (`L49-55`) when vitals/patient props change, accepts unvalidated free text on Temperature (`L340`) & BMI (`L350`) where `NaN < 25` silently evaluates `false` to label invalid BMI `"Overweight"` (`L123`), and emits compound `"134 / 86"` strings inside numeric FHIR `valueQuantity.value` (`L209`).
2. **Missing Dialog ARIA & `Escape` Handling (`L243-411`)**: Both `"Record Patient Vital Signs"` (`L244`) and `"Observation Resource"` (`L379`) modals omit `role="dialog"`, `aria-modal="true"`, and `Escape`-key handlers. Additionally, 6 imports (`ClinicalObservation`, `ObservationCategory`, `ObservationInterpretation`, `VitalsSummary` `L6-9`, `Clock` `L18`, `ShieldCheck` `L21`) are unused, and 3 `<button>` elements omit `type="button"` (`L202`, `L260`, `L388`).

### Architectural Topology & Flow
```text
  Doctor / Patient Portal ──▶ VitalsTelemetryPanel (`L33-413`)
                                 │
                                 ├── handleSaveTelemetry (`L59-85`): local setState only + leaked 3.5s timer
                                 ├── L123 (`Number(bmi) < 25`): NaN evaluates `false` -> "Overweight"!
                                 ├── L209 (FHIR `valueQuantity.value`): invalid string `"134 / 86"`
                                 └── 2 Modals (`L244`, `L379`): missing role="dialog"/aria-modal/Esc + 3 missing button types
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `Clock` `L18`, `ShieldCheck` `L21`).
- **Internal Imports**: `@/components/ui`, `@/lib/api` (4 unused type imports: `L6-9`).
- **Exposed Export**: `export const VitalsTelemetryPanel`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Vitals State, Save Handler & LOINC Threshold Classification (lines 33–149)**:
   - Pre-populates default vital values (`134/86`, `72`, `98%`, `16`, `98.4`, `24.2`), handles modal submission locally (`handleSaveTelemetry` `L59-85`), and builds 6 interpreted LOINC cards (`L87-148`).
2. **Telemetry Cards, Record Modal & FHIR Modal (lines 150–414)**:
   - Renders grid cards (`L188-240`) with inline FHIR inspector button (`L202`), record entry modal (`L243-375`) using text inputs for Temp/BMI (`L340`, `L350`), and FHIR JSON viewer modal (`L378-411`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Valid Numeric Telemetry Bounds, Valid FHIR Components & Timer Cleanup
- **Requirement**: Blood Pressure (`85354-9`) must map Systolic/Diastolic as FHIR `component[]` entries rather than placing `"134 / 86"` in `valueQuantity.value` (`L209`); Temperature and BMI inputs (`L340`, `L350`) must enforce `type="number" step="0.1"` and guard `Number.isFinite` before interpreting `"Overweight"`/`"Febrile"` (`L123`, `L143`); modal state (`L49-55`) must refresh when opening; and `setTimeout` (`L84`) must clear on unmount.
- **Implementation State**: Compound string inside numeric `valueQuantity`, text inputs yielding `NaN`, and uncleaned timer (`L84`).

### 2. Invariant: Accessible Dialogs & Clean Imports/Buttons
- **Requirement**: Add `role="dialog"`, `aria-modal="true"`, and `Escape` dismissal to both modals (`L244`, `L379`), specify `type="button"` on FHIR inspect and close controls (`L202`, `L260`, `L388`), and prune unused imports (`L6-9`, `L18`, `L21`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-VITAL-F01` | **S2** | `[DATA]` | `VitalsTelemetryPanel.tsx:46-85,123,143,209,340,350` | Local-only vitals without `/api/v1/observations` calls; leaked `setTimeout` (`L84`); text inputs for Temp/BMI (`L340`, `L350`) produce `NaN` silently misclassified as `"Overweight"` (`L123`); emits string `"134 / 86"` inside numeric FHIR `valueQuantity.value` (`L209`). |
| `FE-CLN-VITAL-F02` | **S2** | `[A11Y]` | `VitalsTelemetryPanel.tsx:243-411` | Both modals (`L244`, `L379`) omit `role="dialog"`, `aria-modal="true"`, and `Escape`-key close support. |
| `FE-CLN-VITAL-F03` | **S3** | `[QUAL]` | `VitalsTelemetryPanel.tsx:6-9,18,21,202,260,388` | Retains 6 unused imports (`ClinicalObservation`, `ObservationCategory`, `ObservationInterpretation`, `VitalsSummary`, `Clock`, `ShieldCheck`) and omits `type="button"` on 3 `<button>` controls (`L202`, `L260`, `L388`). |
| `FE-CLN-VITAL-F04` | **S4** | `[DOC]` | `VitalsTelemetryPanel.tsx:87-239` | Clean 6-panel LOINC vitals overview with clear physiological range badges. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Finite BMI/Temp Input Parsing, Valid Timer Cleanup & Modal Dialog ARIA (`FE-CLN-VITAL-F01`, `FE-CLN-VITAL-F02`)
```diff
--- a/frontend/src/components/clinical/VitalsTelemetryPanel.tsx
+++ b/frontend/src/components/clinical/VitalsTelemetryPanel.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -56,6 +56,8 @@ export const VitalsTelemetryPanel: React.FC<VitalsTelemetryPanelProps> = ({
   const [recordSuccess, setRecordSuccess] = useState(false);
   const [viewingFhirObservation, setViewingFhirObservation] = useState<Record<string, unknown> | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
@@ -82,7 +84,8 @@ export const VitalsTelemetryPanel: React.FC<VitalsTelemetryPanelProps> = ({
     }
 
-    setTimeout(() => setRecordSuccess(false), 3500);
+    if (timerRef.current) clearTimeout(timerRef.current);
+    timerRef.current = setTimeout(() => setRecordSuccess(false), 3500);
   };
@@ -242,7 +245,7 @@ export const VitalsTelemetryPanel: React.FC<VitalsTelemetryPanelProps> = ({
       {isRecordModalOpen && (
-        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-200">
+        <div role="dialog" aria-modal="true" aria-label="Record Vital Signs" onKeyDown={(e) => e.key === "Escape" && setIsRecordModalOpen(false)} className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-200">
@@ -338,14 +341,16 @@ export const VitalsTelemetryPanel: React.FC<VitalsTelemetryPanelProps> = ({
                   <input
-                    type="text"
+                    type="number"
+                    step="0.1"
                     value={modalTemp}
                     onChange={(e) => setModalTemp(e.target.value)}
                     className="w-full text-xs font-mono px-3 py-2 border border-[#e5e7eb] rounded-lg focus:outline-none focus:ring-1 focus:ring-[#111111]"
                   />
                 </div>
                 <div>
                   <label className="block text-xs font-medium text-[#374151] mb-1">
                     BMI (kg/m²)
                   </label>
                   <input
-                    type="text"
+                    type="number"
+                    step="0.1"
                     value={modalBmi}
                     onChange={(e) => setModalBmi(e.target.value)}
                     className="w-full text-xs font-mono px-3 py-2 border border-[#e5e7eb] rounded-lg focus:outline-none focus:ring-1 focus:ring-[#111111]"
                   />
```
