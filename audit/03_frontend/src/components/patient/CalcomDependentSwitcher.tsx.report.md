# Codebase Technical Audit Report: src/components/patient/CalcomDependentSwitcher.tsx

**Target File**: `frontend/src/components/patient/CalcomDependentSwitcher.tsx`  
**Subsystem**: Frontend Patient Components / DPDP Section 9 Family & Dependent Persona Switcher  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/CalcomDependentSwitcher.tsx` (204 LOC) renders a header strip and dropdown switcher allowing caregivers to pivot between `SELF`, `PEDIATRIC_MINOR`, and `GERIATRIC_SENIOR` patient vaults with a `"Zero-Contamination Boundary Active"` banner (`L188-201`). Two **S2 correctness & accessibility defects** exist:
1. **Hardcoded Static `SEEDED_CONTEXTS` Roster & Silent Wrong-Patient Fallback (`L31-62`, `L75-76`, `L153`)**: The component ignores dynamic guardian-dependent graphs (accepting no `contexts` prop) and hardcodes 3 static family personas (`"Dr. Priya Sharma (Self)"`, `"Aarav Sharma"`, `"Kavita Sharma"`). Worse, `SEEDED_CONTEXTS.find((c) => c.id === activeContextId) || SEEDED_CONTEXTS[0]` (`L75-76`) silently renders `"Dr. Priya Sharma"` even if an authenticated user passes their own distinct `activeContextId`.
2. **Dropdown Missing `type="button"`, `aria-expanded`, `Escape` / Outside-Click Close & Listbox Semantics (`L137-182`)**: Both the trigger `<Button>` (`L137`) and menu item `<button>` elements (`L154`) omit `type="button"`; trigger lacks `aria-expanded={dropdownOpen}` and `aria-haspopup="listbox"`; and the dropdown lacks `Escape` dismissal or click-outside handling.

Minor **S3** debt includes unused imports (`Card` at `L6`, `ShieldCheck` at `L13`) and unexported `CalcomDependentSwitcherProps` (`L64`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ CalcomDependentSwitcher (`L69-204`)
                       ├── lookup: SEEDED_CONTEXTS.find(activeContextId) || SEEDED_CONTEXTS[0] (`L75-76`)
                       ├── Dropdown trigger & menu (`L137-182`): selects DependentContext -> onContextChange(ctx)
                       └── Zero-Contamination callout (`L188-201`): displayed when activeContext.type !== "SELF"
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (`Baby`, `Check`, `ChevronDown`, `HeartHandshake`, `Lock`, `ShieldCheck`, `User`, `Users`).
- **Internal Imports**: `Badge` (`@/components/ui/Badge`), `Button` (`@/components/ui/Button`), `Card` (`@/components/ui/Card`).
- **Exposed Exports**: `ContextType`, `DependentContext`, `SEEDED_CONTEXTS`, `export function CalcomDependentSwitcher(...)` (`CalcomDependentSwitcherProps` unexported).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Seeded Personas & Selection Helpers (lines 18–104)**:
   - Defines `ContextType`, `DependentContext`, and 3 hardcoded `SEEDED_CONTEXTS` (`L31-62`), resolves `activeContext` (`L75-76`), and maps persona icons and badges (`L83-103`).
2. **Active Persona Strip, Switcher Dropdown & Isolation Banner (lines 105–204)**:
   - Renders active persona name, ABHA number, age/gender, and DPDP Section 9 badge (`L108-132`), dropdown option buttons (`L135-184`), and dependent isolation disclaimer (`L188-201`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Data-Driven Family Contexts & Strict ID Resolution
- **Requirement**: Accept an optional `contexts?: DependentContext[]` prop (defaulting to `SEEDED_CONTEXTS` only for preview/demo usage) so real authenticated patients switch only within their verified guardian graph.
- **Implementation State**: `SEEDED_CONTEXTS` (`L31-62`) is referenced directly at `L76` and `L153`, blocking caller-supplied dependents.

### 2. Invariant: Accessible Popover Controls & Clean Imports
- **Requirement**: Add `type="button"`, `aria-expanded={dropdownOpen}`, `aria-haspopup="listbox"`, `role="listbox"` / `role="option"` / `aria-selected`, and `Escape` close handling; remove unused `Card` (`L6`) and `ShieldCheck` (`L13`); export `CalcomDependentSwitcherProps`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DEPS-F01` | **S2** | `[CORR]` | `CalcomDependentSwitcher.tsx:31-62,64-76,153` | Component hardcodes `SEEDED_CONTEXTS` (`"Dr. Priya Sharma"`, `"Aarav Sharma"`, `"Kavita Sharma"`) with no `contexts` prop and silently defaults unrecognized `activeContextId` values to `SEEDED_CONTEXTS[0]`. |
| `FE-PAT-DEPS-F02` | **S2** | `[A11Y]` | `CalcomDependentSwitcher.tsx:137-182` | Trigger `<Button>` (`L137`) and option `<button>` elements (`L154`) omit `type="button"`; menu omits `aria-expanded`, `aria-haspopup="listbox"`, `role="listbox"`, `role="option"`, `aria-selected`, and `Escape` close handling. |
| `FE-PAT-DEPS-F03` | **S3** | `[QUAL]` | `CalcomDependentSwitcher.tsx:6,13,64` | Unused imports `Card` (`L6`) and `ShieldCheck` (`L13`), plus unexported `CalcomDependentSwitcherProps` (`L64`). |
| `FE-PAT-DEPS-F04` | **S4** | `[DOC]` | `CalcomDependentSwitcher.tsx:83-103,188-201` | Crisp zero-contamination isolation callout for minor/senior contexts and uniform icon/badge lookup helpers. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Support Dynamic `contexts` Prop, Fix Accessible Dropdown & Clean Unused Imports (`FE-PAT-DEPS-F01`, `FE-PAT-DEPS-F02`, `FE-PAT-DEPS-F03`)
```diff
--- a/frontend/src/components/patient/CalcomDependentSwitcher.tsx
+++ b/frontend/src/components/patient/CalcomDependentSwitcher.tsx
@@ -3,13 +3,11 @@
 import React, { useState } from "react";
 import { Badge } from "@/components/ui/Badge";
 import { Button } from "@/components/ui/Button";
-import { Card } from "@/components/ui/Card";
 import {
   Baby,
   Check,
   ChevronDown,
   HeartHandshake,
   Lock,
-  ShieldCheck,
   User,
   Users,
 } from "lucide-react";
@@ -61,19 +59,21 @@ export const SEEDED_CONTEXTS: DependentContext[] = [
 ];
 
-interface CalcomDependentSwitcherProps {
+export interface CalcomDependentSwitcherProps {
   activeContextId: string;
   onContextChange: (context: DependentContext) => void;
+  contexts?: DependentContext[];
 }
 
 export function CalcomDependentSwitcher({
   activeContextId,
   onContextChange,
+  contexts = SEEDED_CONTEXTS,
 }: CalcomDependentSwitcherProps) {
   const [dropdownOpen, setDropdownOpen] = useState(false);
 
   const activeContext =
-    SEEDED_CONTEXTS.find((c) => c.id === activeContextId) || SEEDED_CONTEXTS[0];
+    contexts.find((c) => c.id === activeContextId) || contexts[0] || SEEDED_CONTEXTS[0];
```
```diff
--- a/frontend/src/components/patient/CalcomDependentSwitcher.tsx
+++ b/frontend/src/components/patient/CalcomDependentSwitcher.tsx
@@ -134,11 +134,15 @@ export function CalcomDependentSwitcher({
         {/* Switcher Dropdown Action */}
         <div className="flex items-center gap-2">
-          <div className="relative">
+          <div className="relative" onKeyDown={(e) => e.key === "Escape" && setDropdownOpen(false)}>
             <Button
+              type="button"
               variant="outline"
               size="sm"
+              aria-expanded={dropdownOpen}
+              aria-haspopup="listbox"
               onClick={() => setDropdownOpen(!dropdownOpen)}
               className="text-xs border-[#e5e7eb] bg-[#f9fafb] text-[#111111] hover:bg-white flex items-center gap-2"
             >
@@ -146,15 +150,18 @@ export function CalcomDependentSwitcher({
             </Button>
 
             {dropdownOpen && (
-              <div className="absolute right-0 mt-2 w-72 bg-white border border-[#e5e7eb] rounded-xl shadow-lg z-50 p-1.5 space-y-1">
+              <div role="listbox" aria-label="Select Family Account" className="absolute right-0 mt-2 w-72 bg-white border border-[#e5e7eb] rounded-xl shadow-lg z-50 p-1.5 space-y-1">
                 <div className="px-2.5 py-1.5 text-[11px] font-semibold text-[#6b7280] uppercase tracking-wider">
                   Select Family Account
                 </div>
-                {SEEDED_CONTEXTS.map((ctx) => (
+                {contexts.map((ctx) => (
                   <button
                     key={ctx.id}
+                    type="button"
+                    role="option"
+                    aria-selected={ctx.id === activeContext.id}
                     onClick={() => handleSelect(ctx)}
```
