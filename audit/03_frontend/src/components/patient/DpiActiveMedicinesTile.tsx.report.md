# Codebase Technical Audit Report: src/components/patient/DpiActiveMedicinesTile.tsx

**Target File**: `frontend/src/components/patient/DpiActiveMedicinesTile.tsx`  
**Subsystem**: Frontend Patient Components / DPI Tile 2 Bilingual Daily Medicine Schedule  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DpiActiveMedicinesTile.tsx` (264 LOC) renders the citizen's plain-language `"Tile 2: Today's Active Medicines"` schedule with bilingual (`en`/`hi`) morning/afternoon/night intake boxes (`सुबह`/`दोपहर`/`रात`) and Web Speech readout (`speakText`). One **S2 runtime calculation & speech defect** and notable **S3** cleanup debt were identified:
1. **Division-by-Zero `NaN%` & Negative Course Progress Width + Empty TTS Schedule Grammar (`L39`, `L79-89`, `L137-140`, `L243`)**: `const progressPct = Math.min(100, Math.round(((med.total_days - med.remaining_days) / med.total_days) * 100));` (`L137-140`) produces `NaN`/`Infinity` when `med.total_days <= 0` (e.g., chronic/PRN refills) and negative percentages when `remaining_days > total_days` (`Math.max(0, ...)` missing). Additionally, `handleSpeakMedicines` (`L79-89`) emits grammatically broken TTS strings (`"Take Med in the ."`) when a PRN medication has all three slots (`morning`, `afternoon`, `night`) false, and `L39` assumes `medicines` is always a non-null array.

Minor **S3** debt includes **6 unused imports** (`Pill`, `Clock`, `AlertCircle`, `Calendar`, `ChevronRight` at `L4`, `Button` at `L5`), unused `patientName` prop (`L32`, `L35`), loose `any` unions (`L31`, `L44`), and partial Hindi localization (`L128-130`, `L161-165`, `L228`, `L236-255` hardcoded English).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ DpiActiveMedicinesTile (`L35-264`)
                       ├── normalizedMedicines (`L39-68`): unifies ActiveMedicine & CitizenActiveMedicineItem
                       ├── handleSpeakMedicines (`L70-96`): bilingual Hindi/English TTS summary -> speakText()
                       └── Medicine Card List (`L135-258`): Morning/Afternoon/Night slots + progress bar (`L137-140`)
```

### Imports and Exports
- **External Imports**: `React`, `lucide-react` (`Pill`, `Clock`, `AlertCircle`, `CheckCircle2`, `Calendar`, `Stethoscope`, `ChevronRight`, `Volume2`).
- **Internal Imports**: `Card`, `Badge`, `Button` (`@/components/ui`), `useAccessibility` (`@/context/AccessibilityContext`).
- **Exposed Exports**: `PlainSchedule`, `ActiveMedicine`, `DpiActiveMedicinesTileProps`, `export function DpiActiveMedicinesTile(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Schedule Normalization & TTS Readout (lines 35–97)**:
   - Maps heterogeneous API shapes (`ActiveMedicine` vs `CitizenActiveMedicineItem`) into normalized schedules (`L39-68`) and builds spoken Hindi/English intake instructions (`L70-96`).
2. **Tile Header & Daily Intake Cards (lines 98–264)**:
   - Renders the tile header with `Listen` button and active count badge (`L101-122`), empty-course banner (`L125-132`), or medication cards showing urgency badges (`L159-167`), Morning/Afternoon/Night intake tiles (`L175-223`), instructions (`L227-230`), progress bar (`L233-246`), and prescriber footer (`L249-255`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Bounded Course Progress Calculation `[0, 100]` & PRN Speech Fallback
- **Requirement**: `progressPct` (`L137-140`) must guard `med.total_days > 0` before dividing and clamp with `Math.max(0, Math.min(100, ...))`; `(medicines ?? [])` must guard nullish arrays (`L39`); and `handleSpeakMedicines` (`L79-89`) must gracefully fall back to `m.plain_instruction` when `times.length === 0`.
- **Implementation State**: `L139` performs unguarded `/ med.total_days` without lower clamping, and `L85-88` outputs empty `timesStr` for PRN prescriptions.

### 2. Invariant: Zero Dead Imports & Tight Schedule Typing
- **Requirement**: Remove the 6 unused imports (`Pill`, `Clock`, `AlertCircle`, `Calendar`, `ChevronRight`, `Button`), accept or remove unused `patientName` (`L35`), and narrow `any` types (`L31`, `L44`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DMED-F01` | **S2** | `[CORR]` | `DpiActiveMedicinesTile.tsx:39,79-89,137-140,243` | Division-by-zero (`total_days <= 0` -> `NaN%`) and negative percentage width (`remaining_days > total_days`) in `progressPct` (`L137-140`); empty `times` produces trailing `"in the ."` in `handleSpeakMedicines` (`L88`); nullish `medicines` crashes `.map` (`L39`). |
| `FE-PAT-DMED-F02` | **S3** | `[QUAL]` | `DpiActiveMedicinesTile.tsx:4-5,31-35,44,128-130,228` | Contains 6 unused imports (`Pill`, `Clock`, `AlertCircle`, `Calendar`, `ChevronRight`, `Button`), unused `patientName` prop (`L35`), `any` casts (`L31`, `L44`), and partial Hindi translation for headings/progress labels. |
| `FE-PAT-DMED-F03` | **S4** | `[DOC]` | `DpiActiveMedicinesTile.tsx:39-68,70-96,175-223` | Plain-language Hindi/English slot cards (`सुबह`/`दोपहर`/`रात`) replacing Latin pharmacy abbreviations, with explicit `type="button"` audio controls. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `progressPct`, Array Nullability, Empty TTS Slots & Remove 6 Unused Imports (`FE-PAT-DMED-F01`, `FE-PAT-DMED-F02`)
```diff
--- a/frontend/src/components/patient/DpiActiveMedicinesTile.tsx
+++ b/frontend/src/components/patient/DpiActiveMedicinesTile.tsx
@@ -1,8 +1,8 @@
 "use client";
 
 import React from "react";
-import { Pill, Clock, AlertCircle, CheckCircle2, Calendar, Stethoscope, ChevronRight, Volume2 } from "lucide-react";
-import { Card, Badge, Button } from "@/components/ui";
+import { CheckCircle2, Stethoscope, Volume2 } from "lucide-react";
+import { Card, Badge } from "@/components/ui";
 import { useAccessibility } from "@/context/AccessibilityContext";
@@ -32,12 +32,12 @@ export interface DpiActiveMedicinesTileProps {
   patientName?: string;
 }
 
-export function DpiActiveMedicinesTile({ medicines, patientName }: DpiActiveMedicinesTileProps) {
+export function DpiActiveMedicinesTile({ medicines }: DpiActiveMedicinesTileProps) {
   const { t, locale, speakText } = useAccessibility();
 
   // Normalize items whether they conform to ActiveMedicine or CitizenActiveMedicineItem
-  const normalizedMedicines: ActiveMedicine[] = medicines.map((item, idx) => {
+  const normalizedMedicines: ActiveMedicine[] = (medicines ?? []).map((item, idx) => {
     if ("medicine_id" in item && "schedule" in item) {
       return item as ActiveMedicine;
     }
@@ -82,10 +82,13 @@ export function DpiActiveMedicinesTile({ medicines, patientName }: DpiActiveMedi
         if (m.schedule.morning) times.push(locale === "hi" ? "सुबह" : "morning");
         if (m.schedule.afternoon) times.push(locale === "hi" ? "दोपहर" : "afternoon");
         if (m.schedule.night) times.push(locale === "hi" ? "रात" : "night");
+        if (times.length === 0) {
+          return `${m.name}: ${m.plain_instruction}`;
+        }
         const timesStr = times.join(locale === "hi" ? " और " : " and ");
         return locale === "hi"
           ? `${m.name}, ${timesStr} में लें।`
           : `Take ${m.name} in the ${timesStr}.`;
       })
       .join(" ");
@@ -134,10 +137,11 @@ export function DpiActiveMedicinesTile({ medicines, patientName }: DpiActiveMedi
           <div className="space-y-3.5">
             {normalizedMedicines.map((med) => {
 
-              const progressPct = Math.min(
-                100,
-                Math.round(((med.total_days - med.remaining_days) / med.total_days) * 100)
-              );
+              const rawPct = med.total_days > 0
+                ? Math.round(((med.total_days - med.remaining_days) / med.total_days) * 100)
+                : 0;
+              const progressPct = Math.max(0, Math.min(100, rawPct));
 
               return (
```
