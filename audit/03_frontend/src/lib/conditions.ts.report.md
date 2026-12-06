# Codebase Technical Audit Report: src/lib/conditions.ts

**Target File**: `frontend/src/lib/conditions.ts`  
**Subsystem**: Frontend Core Libraries / SNOMED-CT & ICD-10 Terminology Dictionary Helpers  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/conditions.ts` (371 LOC) bridges SNOMED-CT and ICD-10 diagnostic codes (`38341003`/`I10`, `44054006`/`E11.9`, `55822004`/`E78.5`, `53741008`/`I25.10`, `195967001`/`J45.909`, `709044004`/`N18.9`, `235595009`/`K21.9`) to plain-English explanations, self-care advice, and badge styles. One **S2 runtime rendering defect** exists:
1. **`"Invalid Date"` Leakage & Nullable `status` Crash (`L320-355`)**: `formatConditionDate` (`L343-355`) invokes `new Date(isoDate).toLocaleDateString(...)` inside `try/catch`, unaware that invalid JavaScript dates never throw—they silently return `"Invalid Date"` into the patient UI! Meanwhile, `getClinicalStatusBadgeConfig(status)` (`L320-338`) invokes `status.toLowerCase()` unguarded, throwing `TypeError` if `status` is nullish at runtime.

Minor **S3** debt includes repeating every `SnomedMapping` object twice (`L22-274` indexes by both SNOMED and ICD-10 via duplicate literals) and unanchored `.includes(lower)` queries in `findConditionTerminology` (`L292-294`).

### Architectural Topology & Flow
```text
  PatientConditionCard & Modals ──▶ lib/conditions.ts (`L22-371`)
                                      ├── SNOMED_ICD_MAPPINGS (`L22-274`): 7 concepts x 2 aliases
                                      ├── findConditionTerminology (`L279-296`)
                                      └── Badge/date formatters (`L301-371`)
```

### Imports and Exports
- **Internal Imports**: `ConditionCategory`, `ConditionSeverity`, `ClinicalStatus`, `VerificationStatus` (`./api`).
- **Exposed Exports**: `SnomedMapping`, `SNOMED_ICD_MAPPINGS`, `findConditionTerminology`, `getSeverityBadgeConfig`, `getClinicalStatusBadgeConfig`, `formatConditionDate`, `getCategoryLabel`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Terminology Registry & Fuzzy Lookup (lines 8–296)**:
   - Stores 14 dictionary keys (7 chronic/problem pairs under SNOMED and ICD-10 codes) and resolves lookups via exact key check (`L283`) followed by case-insensitive equality/substring matching (`L288-295`).
2. **Badge & Date Formatters (lines 298–371)**:
   - Maps severity (`L301-315`), clinical status (`L320-338`), `en-IN` onset date (`L343-355`), and FHIR category headings (`L360-371`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Guarded `isNaN(d.getTime())` Date Formatting & Null-Safe Status Checks
- **Requirement**: Return `isoDate` when `Number.isNaN(d.getTime())` inside `formatConditionDate` (`L346`) instead of rendering `"Invalid Date"`, and coerce `(status || "").toLowerCase()` inside `getClinicalStatusBadgeConfig` (`L324`). Deduplicate `SNOMED_ICD_MAPPINGS` (`L22-274`) by building the lookup map from a single 7-entry canonical array.
- **Implementation State**: `L347` emits `"Invalid Date"` on invalid inputs and `L324` assumes non-null `status`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-COND-F01` | **S2** | `[CORR]` | `conditions.ts:324,346-352` | `formatConditionDate` (`L346-351`) never checks `Number.isNaN(d.getTime())`, rendering `"Invalid Date"`; `getClinicalStatusBadgeConfig` (`L324`) crashes on nullish `status.toLowerCase()`. |
| `FE-LIB-COND-F02` | **S3** | `[QUAL]` | `conditions.ts:22-274,288-295` | Duplicates every condition payload object across 14 SNOMED/ICD-10 keys (`L22-274`), and short search queries hit arbitrary first substring matches (`L292-294`). |
| `FE-LIB-COND-F03` | **S4** | `[DOC]` | `conditions.ts:1-20,301-315,360-371` | Accurate patient-friendly disease explanations, self-care targets, and clean specialist routing. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `Invalid Date` & Nullish `status` (`FE-LIB-COND-F01`)
```diff
--- a/frontend/src/lib/conditions.ts
+++ b/frontend/src/lib/conditions.ts
@@ -317,11 +317,11 @@ export function getSeverityBadgeConfig(severity?: string): {
  * Visual badge variant mapping for clinical status.
  */
-export function getClinicalStatusBadgeConfig(status: string): {
+export function getClinicalStatusBadgeConfig(status?: string): {
   variant: "verified" | "emerald" | "critical" | "warning" | "neutral";
   label: string;
 } {
-  switch (status.toLowerCase()) {
+  switch ((status || "").toLowerCase()) {
@@ -333,7 +333,7 @@ export function getClinicalStatusBadgeConfig(status: string): {
     case "resolved":
       return { variant: "verified", label: "Resolved" };
     default:
-      return { variant: "neutral", label: status };
+      return { variant: "neutral", label: status || "Unknown" };
   }
 }
@@ -344,12 +344,13 @@ export function getClinicalStatusBadgeConfig(status: string): {
 export function formatConditionDate(isoDate?: string): string {
   if (!isoDate) return "Date Not Specified";
   try {
     const d = new Date(isoDate);
+    if (Number.isNaN(d.getTime())) return isoDate;
     return d.toLocaleDateString("en-IN", {
       year: "numeric",
       month: "short",
       day: "numeric",
     });
   } catch {
     return isoDate;
   }
 }
```
