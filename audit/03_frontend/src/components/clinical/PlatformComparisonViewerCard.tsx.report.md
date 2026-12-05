# Codebase Technical Audit Report: src/components/clinical/PlatformComparisonViewerCard.tsx

**Target File**: `frontend/src/components/clinical/PlatformComparisonViewerCard.tsx`  
**Subsystem**: Frontend Clinical Components / National Platform Architecture & DPI Comparison Matrix  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/PlatformComparisonViewerCard.tsx` (628 LOC) renders an interactive benchmark dashboard comparing `NIRMAYA` against 5 Indian healthcare platforms (`Apollo 24/7`, `Aarogya Setu`, `eSanjeevani`, `CoWIN`, `ABDM ABHA App`) with a side-by-side matrix, radar scorecard, policy monograph, and JSON exporter (`handleExportJson` `L294-309`). It contains an **S2 static-data & dimension-count mismatch issue**: subtitle copy claims `"across 10 architectural dimensions"` (`L326`) while `DIMENSION_DATA` defines only **7** dimensions (`L174-280`), composite ratings in the radar scorecard (`L551-556`) are static literals uncorrelated to any live evaluation API (`animate-pulse` status indicator `L317`), and JSON download (`L304-307`) clicks a detached `<a>` anchor rather than appending to the DOM. Maintainability hygiene also suffers from **14 unused Lucide icon imports** (`ShieldCheck`, `Layers`, `Lock`, `Cpu`, `Activity`, `FileText`, `AlertTriangle`, `ExternalLink`, `ChevronRight`, `TrendingUp`, `Globe2`, `Stethoscope`, `Building2`, `FileCode2` `L5-22`), invalid Tailwind utility class `py-0.2` (`L562`), and array index keys (`L450`, `477`, `483`, `504`, `558`, `568`).

### Architectural Topology & Flow
```text
  AdminConsole ──▶ PlatformComparisonViewerCard (Static `PLATFORM_PROFILES` & 7 `DIMENSION_DATA`)
                      │
                      ├── Copy claims `10 architectural dimensions` (`L326`) vs 7 in `DIMENSION_DATA`
                      ├── Hardcoded radar rows (`L550-557`) + detached `a.click()` JSON export (`L304-307`)
                      └── Clean `type="button"` hygiene across switcher tabs/pills (`L334-425`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (14 unused icons across `L5-22`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `PlatformId`, `PlatformProfile`, `PLATFORM_PROFILES`, `DimensionComparison`, `DIMENSION_DATA`, `export function PlatformComparisonViewerCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Profiles, Dimensions & Export Handler (lines 28–310)**:
   - Declares 6 `PLATFORM_PROFILES` and 7 `DIMENSION_DATA` entries, filters dimensions by category (`L287-290`), and exports specification JSON (`L294-309`) via Blob URL (`URL.revokeObjectURL` invoked cleanly at `L308`).
2. **Matrix, Radar Scorecard & Policy Views (lines 311–628)**:
   - Renders header subtitle citing `"10 architectural dimensions"` (`L326`), interactive platform/category buttons with `type="button"` (`L334-425`), side-by-side matrix, radar scorecard with `py-0.2` badge (`L562`), and policy summary cards.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Copy-to-Data Consistency & Detached Anchor Cleanup
- **Requirement**: Header copy (`L326`) must match actual `DIMENSION_DATA.length` (`7` dimensions, not `10`), avoid presenting static report metrics with live-pulsing status dots (`L317`), and attach/detach temporary download `<a>` anchors (`L304-307`) cleanly via `document.body`.
- **Implementation State**: Copy states `10` dimensions while `DIMENSION_DATA` has `7`; `L307` calls `a.click()` unmounted.

### 2. Invariant: Import Pruning, Valid Utilities & Key Stability
- **Requirement**: Remove all 14 unused Lucide icon imports (`L5-22`), replace nonexistent `py-0.2` (`L562`) with `py-0.5`, and replace index keys (`L450-568`) with deterministic string keys.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-COMP-F01` | **S2** | `[DATA]` | `PlatformComparisonViewerCard.tsx:174-280,294-327,550-557` | Subtitle advertises `"10 architectural dimensions"` (`L326`) while `DIMENSION_DATA` defines 7 (`L174-280`); all scorecard/benchmark metrics are static literals paired with a live-pulsing indicator (`L317`), and `handleExportJson` (`L304-307`) clicks a detached `<a>` anchor. |
| `FE-CLN-COMP-F02` | **S3** | `[QUAL]` | `PlatformComparisonViewerCard.tsx:5-22,450-568` | Retains 14 unused Lucide icon imports (`ShieldCheck`..`FileCode2`), applies nonexistent Tailwind class `py-0.2` (`L562`), and keys lists via array indices (`L450`, `L477`, `L483`, `L504`, `L558`, `L568`). |
| `FE-CLN-COMP-F03` | **S4** | `[DOC]` | `PlatformComparisonViewerCard.tsx:311-627` | Consistent `type="button"` hygiene across switcher pills and well-structured DPI comparative policy breakdown. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align Dimension Count Copy, Prune 14 Unused Icons & Fix `py-0.2` (`FE-CLN-COMP-F01`, `FE-CLN-COMP-F02`)
```diff
--- a/frontend/src/components/clinical/PlatformComparisonViewerCard.tsx
+++ b/frontend/src/components/clinical/PlatformComparisonViewerCard.tsx
@@ -2,24 +2,9 @@
 
 import React, { useState } from "react";
 import { 
-  ShieldCheck, 
-  Layers, 
-  Lock, 
-  Cpu, 
-  Activity, 
-  FileText, 
   CheckCircle2, 
   XCircle, 
-  AlertTriangle, 
   Download, 
-  ExternalLink,
-  ChevronRight,
-  TrendingUp,
-  Award,
-  Globe2,
-  Stethoscope,
-  Building2,
-  FileCode2
+  Award
 } from "lucide-react";
@@ -303,9 +288,11 @@ export function PlatformComparisonViewerCard() {
     const url = URL.createObjectURL(blob);
     const a = document.createElement("a");
     a.href = url;
     a.download = `nirmaya-vs-${selectedPlatform}-benchmark.json`;
+    document.body.appendChild(a);
     a.click();
+    document.body.removeChild(a);
     URL.revokeObjectURL(url);
   };
@@ -323,7 +310,7 @@ export function PlatformComparisonViewerCard() {
           <p className="text-xs text-[#6b7280] mt-1">
-            Empirical comparative analysis of NIRMAYA vs. Apollo 24/7, Aarogya Setu, eSanjeevani, CoWIN, and ABDM ABHA App across 10 architectural dimensions.
+            Empirical comparative analysis of NIRMAYA vs. Apollo 24/7, Aarogya Setu, eSanjeevani, CoWIN, and ABDM ABHA App across {DIMENSION_DATA.length} architectural dimensions.
           </p>
@@ -559,7 +546,7 @@ export function PlatformComparisonViewerCard() {
                       {row.highlight && (
-                        <span className="ml-1.5 text-[10px] bg-[#0b4d8c] text-white px-1.5 py-0.2 rounded font-semibold">
+                        <span className="ml-1.5 text-[10px] bg-[#0b4d8c] text-white px-1.5 py-0.5 rounded font-semibold">
                           DPI Sovereign
                         </span>
                       )}
```
