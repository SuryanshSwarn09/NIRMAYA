# Codebase Technical Audit Report: src/components/clinical/SystemAuditLicenseCard.tsx

**Target File**: `frontend/src/components/clinical/SystemAuditLicenseCard.tsx`  
**Subsystem**: Frontend Clinical Components / OSS License Compliance, 16-Gate Integrity & CycloneDX SBOM Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/SystemAuditLicenseCard.tsx` (513 LOC) displays open-source license compliance for 29 cataloged PyPI/npm packages (`DEPENDENCY_CATALOG`), a 16-item invariant matrix (`SYSTEM_INTEGRITY_CHECKS`), and an exportable CycloneDX 1.5 JSON SBOM (`mockCycloneDxJson`). It exhibits an **S2 static-SBOM & clipboard-lifecycle bug**: the entire scorecard, 16 integrity results, visual license percentages (`51.7%`/`31.0%`/`13.8%`/`3.4%` hardcoded at `L286-293`), and `mockCycloneDxJson` (`L120-147`, with fixed `serialNumber` & `"2026-11-01T12:00:00Z"`) are static client literals with zero backend `/api/v1/security/sbom` verification; and `handleCopySbom` (`L149-153`) omits `.catch()` rejection handling on `navigator.clipboard.writeText` alongside an uncleaned `setTimeout(..., 2000)` (`L152`). Additionally, unused Lucide icon `ShieldAlert` (`L16`) and dead computations `permissiveCount` (`L117`) / `copyleftCount` (`L118`) remain (while KPI tile at `L247` hardcodes literal `0`), and `pytest` description notes `681+` tests (`L55`) contrasting with `664` and `712` across sibling release cards.

### Architectural Topology & Flow
```text
  AdminConsole ──▶ SystemAuditLicenseCard (`L94-512`)
                      │
                      ├── Static `DEPENDENCY_CATALOG` (29) + `SYSTEM_INTEGRITY_CHECKS` (16 PASSED)
                      ├── Static `mockCycloneDxJson` (`L120-147`) & hardcoded bar widths (`L288-293`)
                      └── handleCopySbom (`L149-153`): unguarded clipboard Promise + uncleaned 2s timeout
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `ShieldAlert` `L16`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `DependencyUI`, `IntegrityCheckUI`, `DEPENDENCY_CATALOG`, `SYSTEM_INTEGRITY_CHECKS`, `export function SystemAuditLicenseCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Catalog, 16-Gate Checks & SBOM Serialization (lines 40–165)**:
   - Declares 20 PyPI + 9 npm dependency entries (`DEPENDENCY_CATALOG`), 16 invariant records (`SYSTEM_INTEGRITY_CHECKS`), filters by search/ecosystem/license (`L102-114`), constructs `mockCycloneDxJson` (`L120-147`), and defines clipboard copy (`L149-153`) plus clean DOM download (`L155-165`).
2. **Scorecard & 3-Tab Viewer (lines 167–513)**:
   - Renders permissive license KPI cards, properly typed navigation/filter buttons (`type="button"` `L189`, `202`, `215`, `314`, `332`), and dependency/invariant/SBOM panels.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Dynamic SBOM Telemetry & Safe Clipboard Handling
- **Requirement**: Compute license breakdown bar percentages (`L286-293`) dynamically from catalog items (wiring `copyleftCount` `L118` to the KPI tile `L247`), hydrate live audit results when `/api/v1/security/...` endpoints are active rather than serving static `CLEARED` status, guard `navigator.clipboard.writeText` (`L150`), and clean `setTimeout` (`L152`) on unmount.
- **Implementation State**: Hardcoded `mockCycloneDxJson` (`L120-147`), static widths (`L288-293`), unguarded clipboard promise, and unused `permissiveCount`/`copyleftCount` (`L117-118`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-LIC-F01` | **S2** | `[DATA]` | `SystemAuditLicenseCard.tsx:40-153,286-293` | Serves static dependency/integrity fixtures & `mockCycloneDxJson` (`L120-147`) with hardcoded `51.7%`/`31.0%`/`13.8%`/`3.4%` progress widths (`L286-293`); `handleCopySbom` (`L149-153`) omits `.catch()` on `navigator.clipboard.writeText` and leaks `setTimeout` (`L152`). |
| `FE-CLN-LIC-F02` | **S3** | `[QUAL]` | `SystemAuditLicenseCard.tsx:16,55,117-118,247,322` | Retains unused `ShieldAlert` (`L16`), leaves `permissiveCount`/`copyleftCount` (`L117-118`) unused while hardcoding `0` (`L247`) and `All (29)` (`L322`), and cites `681+` tests (`L55`) vs `664`/`712` elsewhere. |
| `FE-CLN-LIC-F03` | **S4** | `[DOC]` | `SystemAuditLicenseCard.tsx:155-512` | Clean `type="button"` filter button hygiene and safe DOM attach/detach/revoke download pattern (`L155-165`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard SBOM Clipboard Write, Wire Dynamic `copyleftCount` & Clean Timer (`FE-CLN-LIC-F01`, `FE-CLN-LIC-F02`)
```diff
--- a/frontend/src/components/clinical/SystemAuditLicenseCard.tsx
+++ b/frontend/src/components/clinical/SystemAuditLicenseCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -13,7 +13,6 @@ import {
   FileCode2,
   Layers,
   Search,
-  ShieldAlert,
   ShieldCheck,
 } from "lucide-react";
@@ -98,6 +97,8 @@ export function SystemAuditLicenseCard() {
   const [selectedLicense, setSelectedLicense] = useState<string>("ALL");
   const [copiedSbom, setCopiedSbom] = useState<boolean>(false);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
@@ -149,11 +150,16 @@ export function SystemAuditLicenseCard() {
-  const handleCopySbom = () => {
-    navigator.clipboard.writeText(mockCycloneDxJson);
-    setCopiedSbom(true);
-    setTimeout(() => setCopiedSbom(false), 2000);
+  const handleCopySbom = async () => {
+    try {
+      await navigator.clipboard.writeText(mockCycloneDxJson);
+      setCopiedSbom(true);
+      if (timerRef.current) clearTimeout(timerRef.current);
+      timerRef.current = setTimeout(() => setCopiedSbom(false), 2000);
+    } catch {
+      setCopiedSbom(false);
+    }
   };
@@ -244,7 +250,7 @@ export function SystemAuditLicenseCard() {
             <div className="flex items-baseline gap-1.5 mt-0.5">
-              <span className="text-xl font-bold font-mono text-[#059669]">0</span>
+              <span className="text-xl font-bold font-mono text-[#059669]">{copyleftCount}</span>
```
