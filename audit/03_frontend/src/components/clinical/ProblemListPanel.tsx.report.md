# Codebase Technical Audit Report: src/components/clinical/ProblemListPanel.tsx

**Target File**: `frontend/src/components/clinical/ProblemListPanel.tsx`  
**Subsystem**: Frontend Clinical Components / Longitudinal ICD-10 Problem List Panel  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/ProblemListPanel.tsx` (510 LOC) renders active and resolved patient diagnoses (`ClinicalCondition`) with optional plain-language explanations via `useAccessibility().jargonHelper` and an HL7 FHIR R4 `Condition` JSON inspector. It carries two **S2 persistence & accessibility defects**:
1. **Local-Only Mutations, SSR Date Drift & Prop Desync (`L104-137`, `L157-187`)**: `ProblemListPanel` issues zero backend `/api/v1/conditions` HTTP calls on mount, addition, or resolution (`handleAddCondition` `L157-181`, `handleResolveCondition` `L183-187` mutate strictly React memory—and `handleResolveCondition` notifies no parent callback at all); initializes fallback conditions (`"cond-101"` I10, `"cond-102"` E78.5) calling `new Date().toISOString()` during SSR (`L118-119`, `L133-134`); and keeps stale `useState(initialConditions || [...])` (`L104`) across `initialConditions`/`patientId` prop changes.
2. **Missing Modal Dialog Accessibility (`L308-507`)**: Both the `"Record Clinical Condition"` modal (`L309`) and the `"Condition Resource"` FHIR inspector modal (`L434`) omit `role="dialog"`, `aria-modal="true"`, and `Escape`-key handlers. Minor hygiene items include 6 unused Lucide icons (`AlertCircle` `L13`, `CheckCircle2` `L14`, `ShieldCheck` `L18`, `Activity` `L21`, `Calendar` `L22`, `HelpCircle` `L24`) and missing `type="button"` on `"Mark Resolved"` (`L294`) and both modal close `<button>` controls (`L325`, `L443`).

### Architectural Topology & Flow
```text
  Patient / Doctor Portal ──▶ ProblemListPanel
                                 │
                                 ├── Initial state (`L104-137`): SSR new Date().toISOString() + stale prop capture
                                 ├── handleAddCondition / handleResolveCondition (`L157-187`): local-only!
                                 └── 2 Modals (`L309`, `L434`): missing role="dialog", aria-modal, Escape handler
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (6 unused icons: `L13`, `L14`, `L18`, `L21`, `L22`, `L24`).
- **Internal Imports**: `@/components/ui`, `@/lib/api`, `@/context/AccessibilityContext`.
- **Exposed Export**: `export const ProblemListPanel`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Condition Presets, Jargon Explainer & Local State Handlers (lines 36–188)**:
   - Maps ICD-10 prefixes to patient-friendly explanations (`getConditionPlainExplanation` `L74-93`) and mutates in-memory `conditions` in `handleAddCondition` (`L157-181`) and `handleResolveCondition` (`L183-187`).
2. **Problem Card Grid & Condition/FHIR Modals (lines 189–510)**:
   - Displays ICD-10 cards with accessibility layman guide banner (`L277-285`), un-typed `"Mark Resolved"` button (`L294`), Add Condition modal (`L308-430`), and FHIR Condition modal (`L432-507`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Backend Diagnosis Persistence & Synchronized `initialConditions` State
- **Requirement**: Creating or resolving clinical conditions (`L157-187`) must invoke persisted API endpoints (`/api/v1/patients/{id}/conditions`), sync `conditions` whenever `patientId` or `initialConditions` changes via `useEffect`, and avoid invoking `new Date().toISOString()` inside SSR initial state (`L118-134`).
- **Implementation State**: Strictly local state updates and SSR-unsafe initial fixture dates (`L104-137`, `L157-187`).

### 2. Invariant: Accessible Modals, Explicit `type="button"` & Clean Imports
- **Requirement**: Both modals (`L309`, `L434`) require `role="dialog"`, `aria-modal="true"`, and `Escape` close support; `"Mark Resolved"` (`L294`) and close icons (`L325`, `L443`) require `type="button"`; 6 unused icons (`L13-24`) should be removed.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-PROB-F01` | **S2** | `[DATA]` | `ProblemListPanel.tsx:104-137,157-187` | Local-only condition list with zero backend API calls; `handleResolveCondition` (`L183-187`) has no server call or parent callback; fallback defaults evaluate `new Date().toISOString()` at SSR (`L118-134`), and `useState` (`L104`) desyncs when `initialConditions`/`patientId` updates. |
| `FE-CLN-PROB-F02` | **S2** | `[A11Y]` | `ProblemListPanel.tsx:308-507` | `"Record Clinical Condition"` modal (`L309`) and FHIR Condition modal (`L434`) omit `role="dialog"`, `aria-modal="true"`, and `Escape`-key dismissal. |
| `FE-CLN-PROB-F03` | **S3** | `[QUAL]` | `ProblemListPanel.tsx:13-24,294,325,443` | Retains 6 unused Lucide icon imports (`AlertCircle`, `CheckCircle2`, `ShieldCheck`, `Activity`, `Calendar`, `HelpCircle`) and omits `type="button"` on `"Mark Resolved"` (`L294`) and both modal close buttons (`L325`, `L443`). |
| `FE-CLN-PROB-F04` | **S4** | `[DOC]` | `ProblemListPanel.tsx:74-93,277-285` | Well-designed patient literacy integration via `useAccessibility().jargonHelper` translating ICD-10 entries cleanly. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync `initialConditions` Prop Changes, Persist Resolution Callback & Add Modal ARIA (`FE-CLN-PROB-F01`, `FE-CLN-PROB-F02`)
```diff
--- a/frontend/src/components/clinical/ProblemListPanel.tsx
+++ b/frontend/src/components/clinical/ProblemListPanel.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useState } from "react";
@@ -31,6 +31,7 @@ interface ProblemListPanelProps {
   isDoctorView?: boolean;
   initialConditions?: ClinicalCondition[];
   onConditionAdded?: (condition: Partial<ClinicalCondition>) => void;
+  onConditionResolved?: (conditionId: string) => Promise<void> | void;
 }
@@ -98,10 +99,15 @@ export const ProblemListPanel: React.FC<ProblemListPanelProps> = ({
   isDoctorView = false,
   initialConditions,
   onConditionAdded,
+  onConditionResolved,
 }) => {
   const { jargonHelper } = useAccessibility();
 
-  const [conditions, setConditions] = useState<ClinicalCondition[]>(
-    initialConditions || [ ... ]
-  );
+  const [conditions, setConditions] = useState<ClinicalCondition[]>(initialConditions || []);
+  useEffect(() => {
+    if (initialConditions) setConditions(initialConditions);
+  }, [initialConditions, patientId]);
@@ -183,9 +189,11 @@ export const ProblemListPanel: React.FC<ProblemListPanelProps> = ({
-  const handleResolveCondition = (condId: string) => {
+  const handleResolveCondition = async (condId: string) => {
+    await onConditionResolved?.(condId);
     setConditions((prev) =>
       prev.map((c) => (c.id === condId ? { ...c, clinical_status: "resolved" } : c))
     );
   };
@@ -306,7 +314,7 @@ export const ProblemListPanel: React.FC<ProblemListPanelProps> = ({
       {isAddModalOpen && (
-        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-200">
+        <div role="dialog" aria-modal="true" aria-label="Record Clinical Condition" onKeyDown={(e) => e.key === "Escape" && setIsAddModalOpen(false)} className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-200">
```
