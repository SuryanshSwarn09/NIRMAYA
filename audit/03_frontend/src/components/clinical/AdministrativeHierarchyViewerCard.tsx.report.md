# Codebase Technical Audit Report: src/components/clinical/AdministrativeHierarchyViewerCard.tsx

**Target File**: `frontend/src/components/clinical/AdministrativeHierarchyViewerCard.tsx`  
**Subsystem**: Frontend Clinical Components / Indian LGD 6-Tier Administrative Hierarchy Explorer  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/AdministrativeHierarchyViewerCard.tsx` (810 LOC) renders a 3-tab explorer (`Territorial Tree Explorer`, `Sub-2ms Scoped Traversal Bench`, `Appointed Healthcare Officers`) illustrating India's 6-tier Local Government Directory (LGD) hierarchy and PostgreSQL `ltree` queries. All unit records (`defaultUnits`), officer profiles (`defaultOfficers`), and KPI metrics (`36 / 36 States`, `785+ Districts`, `6,000+ Sub-Districts`) are strictly static frontend arrays with zero API calls to `/api/v1/admin/hierarchy/...`; additionally, the client-side `handleRunJurisdictionCheck` treats empty `"" === ""` paths as **`Authorized`** and misses handling union root `"india"` prefix semantics safely when untrimmed whitespace is passed.

### Architectural Topology & Flow
```text
  AdminConsolePage ──▶ AdministrativeHierarchyViewerCard (NO backend fetch!)
                          ├── Static Data: defaultUnits (16 rows), defaultOfficers (4 rows)
                          ├── Tab 1 (tree): Recursive renderTreeNode ─▶ displays `path <@ '...'` SQL preview
                          ├── Tab 2 (search): Filter units + Client-only handleRunJurisdictionCheck
                          │      └── BUG: "" === "" evaluates to Authorized!
                          └── Tab 3 (officers): Renders defaultOfficers (aadhaar_verified: true)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, 15 icons from `lucide-react` (`MapPin`, `FileText`, `Clock`, `ArrowRight` unused).
- **Internal Imports**: `@/components/ui/Badge`.
- **Exposed Exports**: `AdministrativeUnitItem`, `AdministrativeOfficerItem`, `AdministrativeHierarchyViewerCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Hardcoded LGD Seed Data & Tree State (lines 52–313)**:
   - Initializes 16 territorial units (`india` down to `Haveli`, `Satara`, `Durgapur`) and 4 appointed government officers, pre-expanding Pune Division paths and auto-selecting LGD `492` (`Pune District`).
2. **Jurisdiction Checker, Recursive Tree & Tabs (lines 314–810)**:
   - Implements `renderTreeNode` recursively, filters search queries across name/code/path, and checks `testOfficerPath === testTargetPath || testTargetPath.startsWith(testOfficerPath + ".")` inside `handleRunJurisdictionCheck`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Non-Empty Path Validation & Authoritative Backend Evaluation
- **Requirement**: Jurisdiction authorization simulators must trim/validate `ltree` path syntax cleanly (`^[a-z0-9_]+(\.[a-z0-9_]+)*$`) and reject empty paths instead of passing `"" === ""` as `Authorized`; administrative unit/officer tabs should hydrate from live backend endpoints with explicit offline notice.
- **Implementation State**: Lines 326–336 omit trimming and non-empty guards (`"" === ""` returns `authorized: true`), and lines 305–306 never query live `/api/v1/hierarchy` endpoints.

### 2. Invariant: Accessible Tree & Search Controls
- **Requirement**: Expandable tree items and clickable unit cards must use semantic `<button type="button">` or ARIA `role="treeitem"` / keyboard handlers rather than plain `<div onClick>`.
- **Implementation State**: Lines 376–404 (`renderTreeNode`) and lines 644–666 (`filteredUnits`) use `<div onClick>`, and lines 491–525 & 715 omit `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-HIER-F01` | **S2** | `[COMP]` | `AdministrativeHierarchyViewerCard.tsx:74-336` | Operates entirely on 16 hardcoded units and 4 mock officers with no backend API sync; `handleRunJurisdictionCheck` returns `"Authorized"` when both inputs are empty/whitespace (`"" === ""`) and lacks `ltree` path syntax validation. |
| `FE-CLN-HIER-F02` | **S3** | `[QUAL]` | `AdministrativeHierarchyViewerCard.tsx:6-19,376,491,644,715` | Four unused icon imports (`MapPin`, `FileText`, `Clock`, `ArrowRight`); interactive tree nodes, search cards, and tab/verify buttons omit `button` / `type="button"` keyboard accessibility. |
| `FE-CLN-HIER-F03` | **S4** | `[DOC]` | `AdministrativeHierarchyViewerCard.tsx:595-616,795-805` | Clearly communicates PostgreSQL `ltree` `<@` GiST indexing and DPDP Act Sec 6/9 patient-data air-gap constraints. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reject Empty/Malformed Paths in Jurisdiction Check, Add `type="button"` & Prune Unused Icons (`FE-CLN-HIER-F01`, `FE-CLN-HIER-F02`)
```diff
--- a/frontend/src/components/clinical/AdministrativeHierarchyViewerCard.tsx
+++ b/frontend/src/components/clinical/AdministrativeHierarchyViewerCard.tsx
@@ -3,7 +3,6 @@
 import React, { useState, useEffect } from "react";
 import {
   Building2,
-  MapPin,
   ChevronRight,
   ChevronDown,
   Search,
@@ -13,10 +12,7 @@ import {
   Users,
   Compass,
   Layers,
-  FileText,
-  Clock,
   Sparkles,
-  ArrowRight,
 } from "lucide-react";
 import { Badge } from "@/components/ui/Badge";
 
@@ -324,14 +320,25 @@ export function AdministrativeHierarchyViewerCard({ className = "" }: Administr
   };
 
   const handleRunJurisdictionCheck = () => {
+    const officer = testOfficerPath.trim().toLowerCase();
+    const target = testTargetPath.trim().toLowerCase();
+    const ltreeRe = /^[a-z0-9_]+(\.[a-z0-9_]+)*$/;
+    if (!officer || !target || !ltreeRe.test(officer) || !ltreeRe.test(target)) {
+      setJurisdictionResult({
+        tested: true,
+        authorized: false,
+        message: "Access Denied: Both officer and target paths must be valid non-empty ltree labels.",
+      });
+      return;
+    }
     const authorized =
-      testOfficerPath === testTargetPath || testTargetPath.startsWith(testOfficerPath + ".");
+      officer === target || target.startsWith(officer + ".");
     setJurisdictionResult({
       tested: true,
       authorized,
       message: authorized
-        ? `Authorized: Target '${testTargetPath}' falls within jurisdiction scope '${testOfficerPath}'.`
-        : `Access Denied: Target '${testTargetPath}' is outside officer's territorial authority '${testOfficerPath}'.`,
+        ? `Authorized: Target '${target}' falls within jurisdiction scope '${officer}'.`
+        : `Access Denied: Target '${target}' is outside officer's territorial authority '${officer}'.`,
     });
   };
```
