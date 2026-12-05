# Codebase Technical Audit Report: src/components/clinical/TerritorialCommandCenterCard.tsx

**Target File**: `frontend/src/components/clinical/TerritorialCommandCenterCard.tsx`  
**Subsystem**: Frontend Clinical Components / LGD Scoped Epidemiological & ICU Command Center Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/TerritorialCommandCenterCard.tsx` (856 LOC) implements a 4-tab territorial public health surveillance dashboard (`Disease Outbreaks`, `Critical Care & ICU Bed Census`, `Specialist Workforce Roster`, `Containment Directives`) scoped by Indian LGD hierarchy path (`india.27.492.*`). It exhibits an **S2 local-only simulation & fabricated-telemetry defect**: all outbreak clusters (`INITIAL_OUTBREAKS`), ICU censuses (`INITIAL_FACILITIES`), and directives (`INITIAL_DIRECTIVES`) are static client fixtures with zero `/api/v1/command/...` backend API integration despite `"Real-time"` / pulsing status branding (`L368`, `L377`); `workforce` metrics (`L317-332`) fabricate physician/intensivist/nurse headcounts using fixed multipliers (`count * 18`, `physicians * 4`); **`handleIssueDirective` (`L334-356`)** persists orders solely in React memory and never renders an input control for `newPopulation` (`L270` stays locked to `250000`) while stamping literal `"Just now"` (`L348`) and `"In 14 days"` (`L349`) strings. Additionally, 8 sub-tab and severity filter `<button>` elements omit `type="button"` (`L462`, `472`, `482`, `492`, `517`).

### Architectural Topology & Flow
```text
  AdminDashboard ──▶ TerritorialCommandCenterCard (`L259-855`)
                        │
                        ├── Static `INITIAL_OUTBREAKS` / `INITIAL_FACILITIES` (zero API hydration!)
                        ├── `workforce` (`L317-332`): multiplies facility count by 18 / 3 / 4!
                        └── handleIssueDirective (`L334-356`):
                               └── Client-only state; `newPopulation` stuck at 250000; `"Just now"` stamp
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useMemo`.
- **Internal Imports**: `@/components/ui` (`Badge`, `Button`, `Card`, `CardContent`, `CardDescription`, `CardHeader`, `CardTitle`).
- **Exposed Export**: `export function TerritorialCommandCenterCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Hierarchical Territory Filtering & KPI Synthesis (lines 57–359)**:
   - Matches hierarchical paths (`recordPath === selectedJurisdiction || recordPath.startsWith(selectedJurisdiction + ".")` `L273-276`), computes ICU occupancy and synthetic workforce headcounts (`L296-332`), and creates directives locally (`L334-356`).
2. **4-Tab Epidemiological, ICU, Workforce & Directive Views (lines 361–856)**:
   - Renders territory selector (`L386-396`), emergency diversion banner (`L401-413`), untyped sub-tabs/filters (`L462-528`), outbreak cards (`L538-606`), bed census table (`L616-679`), and directive dispatcher (`L754-850`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Backend Command Telemetry, Persisted Directives & Real Workforce Counts
- **Requirement**: Real-time outbreak surveillance, hospital bed capacity, workforce ratios (`L317-332`), and public health containment directives (`handleIssueDirective` `L334-356`) must integrate with `/api/v1/command/...` endpoints with editable `affectedPopulation` (`L270`) and ISO timestamps (`L348-349`).
- **Implementation State**: Hardcoded arrays, synthetic headcount multipliers (`L319-322`), unexposed `newPopulation` state (`L270`), and literal timestamps (`L348-349`).

### 2. Invariant: Accessible Control Semantics
- **Requirement**: All sub-tab and severity filter `<button>` elements (`L462-501`, `L517-528`) must specify `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-CMD-F01` | **S2** | `[DATA]` | `TerritorialCommandCenterCard.tsx:66-270,317-356,368` | Purely static client fixtures masquerading as real-time telemetry (`L368`, `L377`); fabricates workforce headcounts (`count * 18`, `physicians * 4` `L319-322`); `handleIssueDirective` (`L334-356`) saves only locally with unused setter `setNewPopulation` (`L270` locked at `250000`) and literal `"Just now"` / `"In 14 days"` (`L348-349`). |
| `FE-CLN-CMD-F02` | **S3** | `[QUAL]` | `TerritorialCommandCenterCard.tsx:406-408,462-501,517-528` | Omits `type="button"` on all 8 sub-tab and severity filter `<button>` controls (`L462-501`, `L517-528`) and lacks singular/plural inflection on diversion banner (`L406-407`). |
| `FE-CLN-CMD-F03` | **S4** | `[DOC]` | `TerritorialCommandCenterCard.tsx:273-294,537-854` | Clean PostgreSQL `ltree`-compatible hierarchical path matching (`india.state.dist.subdist`) and visual ICU occupancy meters. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live Directive Dispatch Endpoint, Expose `affectedPopulation` Input & Add `type="button"` (`FE-CLN-CMD-F01`, `FE-CLN-CMD-F02`)
```diff
--- a/frontend/src/components/clinical/TerritorialCommandCenterCard.tsx
+++ b/frontend/src/components/clinical/TerritorialCommandCenterCard.tsx
@@ -332,20 +332,24 @@ export function TerritorialCommandCenterCard({ className = "" }: { className?:
-  const handleIssueDirective = (e: React.FormEvent) => {
+  const handleIssueDirective = async (e: React.FormEvent) => {
     e.preventDefault();
     if (!newHeadline.trim() || !newDetails.trim()) return;
-
-    const newOrder: PublicDirective = { ... };
-    setDirectives([newOrder, ...directives]);
+    const res = await fetch("/api/v1/command/directives", {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({
+        jurisdiction_path: selectedJurisdiction,
+        category: newCategory,
+        headline: newHeadline.trim(),
+        details: newDetails.trim(),
+        affected_population: newPopulation,
+      }),
+    });
+    if (!res.ok) throw new Error(`Directive dispatch failed (${res.status})`);
+    const created: PublicDirective = await res.json();
+    setDirectives((prev) => [created, ...prev]);
     setNewHeadline("");
     setNewDetails("");
     setShowDirectiveForm(false);
   };
@@ -460,10 +464,12 @@ export function TerritorialCommandCenterCard({ className = "" }: { className?:
         <div className="flex border-b border-slate-200 dark:border-slate-800 gap-4 mt-4 text-xs font-medium">
           <button
+            type="button"
             onClick={() => setActiveTab("surveillance")}
```
