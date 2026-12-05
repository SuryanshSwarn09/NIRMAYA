# Codebase Technical Audit Report: src/components/patient/GeriatricCareAssessmentCard.tsx

**Target File**: `frontend/src/components/patient/GeriatricCareAssessmentCard.tsx`  
**Subsystem**: Frontend Patient Components / Comprehensive Geriatric Assessment (CGA) & Beers Criteria Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/GeriatricCareAssessmentCard.tsx` (176 LOC) renders a Comprehensive Geriatric Assessment (CGA) card covering Fried Frailty, Timed Up & Go (`TUG`), Katz ADL independence, Beers Criteria medication warnings, Mini-Cog score, and fall-prevention notes. One **S2 data-wiring defect** and **S3** icon bloat were identified:
1. **Zero-Prop Static Mock Clinical Assessment (`L18-175`)**: The component takes zero arguments (`export function GeriatricCareAssessmentCard()`) and hardcodes static patient scores (`"18 Oct 2026"`, `"2 / 5"` Pre-Frail, `"13.8 s"` TUG, `"5 / 6"` Katz ADL, `"5 Rx Drugs"`, `Amlodipine 5mg + Atorvastatin 20mg`, `Pantoprazole 40mg`, Mini-Cog `"4 / 5"`). Regardless of which senior dependent context is active via `CalcomDependentSwitcher`, callers cannot bind live backend `/api/v1/workflow/...` CGA records—creating a wrong-patient clinical assessment hazard.

Minor **S3** debt consists of **5 unused Lucide icon imports** (`Activity`, `CheckCircle2`, `Pill`, `ShieldAlert`, `Zap` at `L7-15`).

### Architectural Topology & Flow
```text
  PatientPortal (GERIATRIC_SENIOR) ──▶ GeriatricCareAssessmentCard (`L18-176`)
                                          ├── Static KPI Grid: Fried Frailty, TUG, Katz ADL, Polypharmacy
                                          ├── Static Beers Criteria panel (`L115-150`)
                                          └── Static Mini-Cog & Caregiver Notes (`L153-173`)
```

### Imports and Exports
- **External Imports**: `React`, `lucide-react` (`Activity`, `AlertTriangle`, `CheckCircle2`, `FileText`, `HeartHandshake`, `Pill`, `ShieldAlert`, `ShieldCheck`, `Zap`).
- **Internal Imports**: `Badge` (`@/components/ui/Badge`), `Card` (`@/components/ui/Card`).
- **Exposed Exports**: `export function GeriatricCareAssessmentCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Clinical Metrics Grid (lines 18–113)**:
   - Renders header badges (`GERIATRIC CGA`, `BEERS CRITERIA`) alongside hardcoded 4-column geriatric mobility and polypharmacy metrics (`L48-112`).
2. **Beers Criteria Advisories & Cognitive Summary (lines 114–176)**:
   - Renders two medication interaction warning cards (`L115-150`) and two bottom panels covering Mini-Cog recall and home fall-prevention checklist status (`L153-173`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Parameterize Clinical Assessments by Active Patient Context
- **Requirement**: Accept typed props (or optional `assessment` payload defaulting explicitly in demo/storybook mode with an `isSimulated` badge) so senior patients view their actual Fried Frailty, TUG, Katz ADL, Beers warnings, and Mini-Cog measurements rather than static `"18 Oct 2026"` fixture data.
- **Implementation State**: Signature accepts no props (`L18`) and hardcodes all numbers and medications verbatim.

### 2. Invariant: Zero Dead Icon Imports
- **Requirement**: Remove the 5 unrendered imports (`Activity`, `CheckCircle2`, `Pill`, `ShieldAlert`, `Zap` at `L7`, `L9`, `L12`, `L13`, `L15`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-GERI-F01` | **S2** | `[CORR]` | `GeriatricCareAssessmentCard.tsx:18-175` | Zero-prop stateless component hardcodes `"18 Oct 2026"`, `"2 / 5"` frailty, `"13.8 s"` TUG, `Amlodipine`/`Pantoprazole` Beers warnings, and Mini-Cog `"4 / 5"` instead of rendering dynamic patient assessment props. |
| `FE-PAT-GERI-F02` | **S3** | `[QUAL]` | `GeriatricCareAssessmentCard.tsx:7,9,12,13,15` | Retains 5 unused Lucide icon imports (`Activity`, `CheckCircle2`, `Pill`, `ShieldAlert`, `Zap`). |
| `FE-PAT-GERI-F03` | **S4** | `[DOC]` | `GeriatricCareAssessmentCard.tsx:48-173` | Well-organized multi-domain geriatric assessment layout covering Fried, TUG, Katz ADL, AGS Beers Criteria, and Mini-Cog. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Parameterize Assessment Data Props & Remove 5 Unused Icons (`FE-PAT-GERI-F01`, `FE-PAT-GERI-F02`)
```diff
--- a/frontend/src/components/patient/GeriatricCareAssessmentCard.tsx
+++ b/frontend/src/components/patient/GeriatricCareAssessmentCard.tsx
@@ -4,18 +4,27 @@ import React from "react";
 import { Badge } from "@/components/ui/Badge";
 import { Card } from "@/components/ui/Card";
 import {
-  Activity,
   AlertTriangle,
-  CheckCircle2,
   FileText,
   HeartHandshake,
-  Pill,
-  ShieldAlert,
   ShieldCheck,
-  Zap,
 } from "lucide-react";
 
-export function GeriatricCareAssessmentCard() {
+export interface GeriatricAssessmentProps {
+  evaluatedAt?: string;
+  frailtyScore?: string;
+  frailtyStatus?: string;
+  tugSeconds?: number;
+  katzAdlScore?: string;
+  polypharmacyCount?: number;
+}
+
+export function GeriatricCareAssessmentCard({
+  evaluatedAt = "Not Evaluated",
+  frailtyScore = "Pending",
+  frailtyStatus = "UNASSESSED",
+  tugSeconds,
+  katzAdlScore = "Pending",
+  polypharmacyCount = 0,
+}: GeriatricAssessmentProps) {
   return (
     <Card className="p-6 bg-white border border-[#e5e7eb] rounded-xl shadow-none font-sans space-y-6">
@@ -40,7 +49,7 @@ export function GeriatricCareAssessmentCard() {
         <div className="flex items-center gap-2">
           <span className="text-xs text-[#6b7280]">Last Evaluated:</span>
-          <span className="text-xs font-semibold text-[#111111]">18 Oct 2026</span>
+          <span className="text-xs font-semibold text-[#111111]">{evaluatedAt}</span>
         </div>
       </div>
@@ -52,10 +61,10 @@ export function GeriatricCareAssessmentCard() {
           <div className="flex items-baseline gap-2">
-            <span className="text-xl font-bold text-[#111111]">2 / 5</span>
+            <span className="text-xl font-bold text-[#111111]">{frailtyScore}</span>
             <Badge variant="warning" size="sm">
-              PRE-FRAIL
+              {frailtyStatus}
             </Badge>
           </div>
@@ -68,7 +77,7 @@ export function GeriatricCareAssessmentCard() {
           <div className="flex items-baseline gap-2">
-            <span className="text-xl font-bold text-[#111111]">13.8 s</span>
+            <span className="text-xl font-bold text-[#111111]">{tugSeconds !== undefined ? `${tugSeconds} s` : "Pending"}</span>
             <Badge variant="warning" size="sm">
@@ -84,7 +93,7 @@ export function GeriatricCareAssessmentCard() {
           <div className="flex items-baseline gap-2">
-            <span className="text-xl font-bold text-[#111111]">5 / 6</span>
+            <span className="text-xl font-bold text-[#111111]">{katzAdlScore}</span>
             <Badge variant="emerald" size="sm">
@@ -100,7 +109,7 @@ export function GeriatricCareAssessmentCard() {
           <div className="flex items-baseline gap-2">
-            <span className="text-xl font-bold text-[#111111]">5 Rx Drugs</span>
+            <span className="text-xl font-bold text-[#111111]">{polypharmacyCount} Rx Drugs</span>
             <Badge variant="neutral" size="sm">
```
