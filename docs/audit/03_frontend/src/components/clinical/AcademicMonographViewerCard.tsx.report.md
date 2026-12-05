# Codebase Technical Audit Report: src/components/clinical/AcademicMonographViewerCard.tsx

**Target File**: `frontend/src/components/clinical/AcademicMonographViewerCard.tsx`  
**Subsystem**: Frontend Clinical Components / 80-Day Engineering Monograph & Benchmark Viewer  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/AcademicMonographViewerCard.tsx` (518 LOC) exports `MONOGRAPH_CHAPTERS`, `ARCHITECTURAL_PROOFS`, `BENCHMARK_SCORES`, and `AcademicMonographViewerCard`, presenting a 4-tab academic showcase (10 thesis chapters, 6 formal proofs, 8 benchmark metrics, and IEEE/BibTeX citations). Every displayed statistic (`10 (17,130 Words)`, `630 / 630 Green`, `98.4% Hit Ratio`) is statically hardcoded in client constants without synchronizing from `/api/v1/monograph/chapters/...`, `handleCopyBibtex` calls `navigator.clipboard.writeText(...)` without async `.catch` error handling or timeout cleanup, and chapter selection cards use non-semantic `<div onClick>` elements unreachable via keyboard Tab navigation.

### Architectural Topology & Flow
```text
  AdminConsolePage ──▶ AcademicMonographViewerCard
                          ├── Static Constants: MONOGRAPH_CHAPTERS, ARCHITECTURAL_PROOFS, BENCHMARK_SCORES
                          ├── Tabs: chapters | proofs | benchmarks | citations
                          └── Citations ─▶ handleCopyBibtex ─▶ navigator.clipboard.writeText (unguarded)
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui/Badge`, `@/components/ui/Button`, `@/components/ui/Card`.
- **Exposed Exports**: `MonographChapterSummary`, `ProofItem`, `BenchmarkScore`, `MONOGRAPH_CHAPTERS`, `ARCHITECTURAL_PROOFS`, `BENCHMARK_SCORES`, `AcademicMonographViewerCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Thesis Constants (lines 37–255)**:
   - Stores 10 capstone chapter outlines (`ch-01-national-crisis` through `ch-10-conclusion-future-roadmap`), 6 formal mathematical/cryptographic proof cards (`PRF-01-VERHOEFF` through `PRF-06-VECTOR-CLOCK`), and 8 empirical SLA benchmark rows.
2. **Interactive 4-Tab Viewer (lines 257–518)**:
   - Lets operators switch tabs, click chapter cards to inspect section abstracts and FastAPI chapter URLs, inspect formalized proof statements/test references, view benchmark tables, and copy a BibTeX citation block.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clipboard Error Handling & Live Benchmark Source Labeling
- **Requirement**: Async clipboard APIs must handle permission or non-HTTPS origin failures gracefully without triggering unhandled promise rejections, and static baseline figures should not masquerade as live API metrics.
- **Implementation State**: Lines 272–276 invoke `navigator.clipboard.writeText` unguarded with an uncleaned `setTimeout(..., 3000)`, while all monograph metrics remain hardcoded constants disconnected from `/api/v1/monograph`.

### 2. Invariant: Keyboard Accessibility for Interactive Lists (`WCAG 2.1.1`)
- **Requirement**: Selectable list cards and navigation tabs must use native `<button type="button">` elements so keyboard-only users and screen readers can navigate and activate items.
- **Implementation State**: Chapter cards at lines 364–389 use `<div onClick={...}>` with no `tabIndex`, `role`, or keyboard handlers, and tab buttons (lines 314–353) omit `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-MONO-F01` | **S2** | `[QUAL]` | `AcademicMonographViewerCard.tsx:272-309` | Calls `navigator.clipboard.writeText` without `.catch()` handling (unhandled rejection on insecure origins) or timer cleanup; renders static baseline telemetry without live `/api/v1/monograph` API binding or static disclaimer. |
| `FE-CLN-MONO-F02` | **S3** | `[QUAL]` | `AcademicMonographViewerCard.tsx:314-389` | Chapter selector cards use non-keyboard-accessible `<div onClick>` instead of `<button type="button">`, and tab buttons omit `type="button"` / `aria-pressed`. |
| `FE-CLN-MONO-F03` | **S4** | `[DOC]` | `AcademicMonographViewerCard.tsx:37-255,490-515` | Clean 10-chapter thesis index linking formal invariants (`PRF-01`..`PRF-06`) directly to backend services and test suites. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard Async Clipboard Write, Clear Copy Timer & Convert Chapter Cards to Accessible Buttons (`FE-CLN-MONO-F01`, `FE-CLN-MONO-F02`)
```diff
--- a/frontend/src/components/clinical/AcademicMonographViewerCard.tsx
+++ b/frontend/src/components/clinical/AcademicMonographViewerCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useState, useRef, useEffect } from "react";
 import { Badge } from "@/components/ui/Badge";
 import { Button } from "@/components/ui/Button";
 import { Card } from "@/components/ui/Card";
@@ -258,6 +258,13 @@ export const AcademicMonographViewerCard: React.FC = () => {
   const [activeTab, setActiveTab] = useState<"chapters" | "proofs" | "benchmarks" | "citations">("chapters");
   const [selectedChapter, setSelectedChapter] = useState<MonographChapterSummary>(MONOGRAPH_CHAPTERS[0]);
   const [copiedBibtex, setCopiedBibtex] = useState(false);
+  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+
+  useEffect(() => {
+    return () => {
+      if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
+    };
+  }, []);
 
   const bibtexCitation = `@article{nirmaya2026sovereign,
   title={NIRMAYA: A Sovereign, Interoperable, and Zero-Trust National Health Information Network},
@@ -269,10 +276,14 @@ export const AcademicMonographViewerCard: React.FC = () => {
   publisher={NIRMAYA Sovereign Digital Infrastructure}
 }`;
 
-  const handleCopyBibtex = () => {
-    navigator.clipboard.writeText(bibtexCitation);
-    setCopiedBibtex(true);
-    setTimeout(() => setCopiedBibtex(false), 3000);
+  const handleCopyBibtex = async () => {
+    try {
+      await navigator.clipboard.writeText(bibtexCitation);
+      setCopiedBibtex(true);
+      copyTimerRef.current = setTimeout(() => setCopiedBibtex(false), 3000);
+    } catch {
+      // Clipboard write unavailable in non-secure context
+    }
   };
 
@@ -361,10 +372,12 @@ export const AcademicMonographViewerCard: React.FC = () => {
             {MONOGRAPH_CHAPTERS.map((ch) => {
               const isSelected = selectedChapter.num === ch.num;
               return (
-                <div
+                <button
+                  type="button"
                   key={ch.num}
+                  aria-pressed={isSelected}
                   onClick={() => setSelectedChapter(ch)}
-                  className={`p-3 rounded-lg border cursor-pointer transition-all ${
+                  className={`w-full text-left p-3 rounded-lg border cursor-pointer transition-all ${
                     isSelected
                       ? "bg-gray-50 border-gray-900 ring-1 ring-gray-900"
                       : "bg-white border-gray-200 hover:border-gray-300"
@@ -386,7 +399,7 @@ export const AcademicMonographViewerCard: React.FC = () => {
                       </span>
                     )}
                   </div>
-                </div>
+                </button>
               );
             })}
           </div>
```
