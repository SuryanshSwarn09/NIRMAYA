# Codebase Technical Audit Report: src/components/patient/PatientHeader.tsx

**Target File**: `frontend/src/components/patient/PatientHeader.tsx`  
**Subsystem**: Frontend Patient Components / Citizen Vault Top Header & Action Cluster  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/PatientHeader.tsx` (99 LOC) renders the citizen portal's top identity bar displaying initials avatar, `"Self-Sovereign"` and `"ABHA Active"` pills, ABHA handle/ID, and quick controls (`Export FHIR Bundle`, `Book Consultation` / `Back to Dashboard`). One **S2 identity-default & control-type defect** exists:
1. **Hardcoded Sample ABHA Identity Defaults & Omitted Button `type="button"` (`L18-19`, `L65-95`)**: Omitting `abhaId` or `abhaAddress` defaults to hardcoded Arun Patel PII (`abhaId = "91-8472-1092-4821"`, `abhaAddress = "arun.patel@abdm"` at `L18-19`), displaying mismatched government health IDs under an arbitrary logged-in user's name! In addition, all three `<Button>` actions (`L65`, `L76`, `L86`) omit explicit `type="button"`.

Minor **S3** debt includes naive whitespace splitting in `initials` (`patientName.split(" ")` at `L25-30`, yielding `"undefined"` on double spaces or blank strings) and unconditionally displaying `"ABHA Active"` (`L47`) even when `abhaId` is absent.

### Architectural Topology & Flow
```text
  PatientPortal ──▶ PatientHeader (`L16-99`)
                       ├── Identity Strip (`L35-61`): Initials, Self-Sovereign, ABHA Active, Handle & ID
                       └── Quick Actions (`L64-96`): Export FHIR Bundle (`onExportFhir`) + Book/Back Toggle
```

### Imports and Exports
- **External Imports**: `React`, `lucide-react` (`Download`, `Calendar`, `ArrowLeft`, `ShieldCheck`, `CheckCircle2`).
- **Internal Imports**: `Button`, `Badge` (`@/components/ui`).
- **Exposed Exports**: `PatientHeaderProps`, `export function PatientHeader(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Avatar Initials & Default Props (lines 16–31)**:
   - Initializes `abhaId` and `abhaAddress` defaults (`L18-19`) and builds 2-character initials (`L25-30`) via `.split(" ")`.
2. **Header Identity & Action Cluster JSX (lines 32–99)**:
   - Renders the avatar, `<h1>` patient name, ABDM trust badges (`L44-58`), and conditional `"Book Consultation"` vs `"Back to Dashboard"` controls (`L64-96`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Non-PII ABHA Fallback Defaults & Explicit Button Types
- **Requirement**: Default `abhaId` and `abhaAddress` (`L18-19`) to `""` (rendering `"Pending Issuance"` or hiding `"ABHA Active"` when empty), split initials safely via `trim().split(/\s+/).filter(Boolean)`, and attach `type="button"` to all `<Button>` actions (`L65`, `L76`, `L86`).
- **Implementation State**: `L18-19` populate sample credentials (`"91-8472-1092-4821"`, `"arun.patel@abdm"`) and `L65-95` omit `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-PHDR-F01` | **S2** | `[CORR]` | `PatientHeader.tsx:18-19,65-95` | Default props hardcode Arun Patel ABHA credentials (`"91-8472-1092-4821"`, `"arun.patel@abdm"`), risking mismatched PII display when omitted; all three `<Button>` actions (`L65`, `L76`, `L86`) omit `type="button"`. |
| `FE-PAT-PHDR-F02` | **S3** | `[QUAL]` | `PatientHeader.tsx:25-30,45-48` | Naive `patientName.split(" ")` (`L25-30`) fails on empty strings or extra spaces, and `"ABHA Active"` badge renders unconditionally even if `abhaId` is empty. |
| `FE-PAT-PHDR-F03` | **S4** | `[DOC]` | `PatientHeader.tsx:33-97` | Clean responsive header layout toggling `"Book Consultation"` vs `"Back to Dashboard"` contextually. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Clear PII Defaults, Harden Initials & Add `type="button"` (`FE-PAT-PHDR-F01`, `FE-PAT-PHDR-F02`)
```diff
--- a/frontend/src/components/patient/PatientHeader.tsx
+++ b/frontend/src/components/patient/PatientHeader.tsx
@@ -15,19 +15,20 @@ export interface PatientHeaderProps {
 export function PatientHeader({
   patientName,
-  abhaId = "91-8472-1092-4821",
-  abhaAddress = "arun.patel@abdm",
+  abhaId = "",
+  abhaAddress = "",
   activeTab,
   onTabChange,
   onExportFhir,
 }: PatientHeaderProps) {
   // Initials for avatar
   const initials = patientName
-    .split(" ")
+    .trim()
+    .split(/\s+/)
+    .filter(Boolean)
     .map((n) => n[0])
     .join("")
     .slice(0, 2)
-    .toUpperCase();
+    .toUpperCase() || "PT";
@@ -42,16 +43,20 @@ export function PatientHeader({
             <Badge variant="verified">Self-Sovereign</Badge>
-            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#ecfdf5] text-[#065f46] border border-[#a7f3d0]">
-              <CheckCircle2 className="h-3 w-3 text-[#059669]" />
-              ABHA Active
-            </span>
+            {abhaId && (
+              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#ecfdf5] text-[#065f46] border border-[#a7f3d0]">
+                <CheckCircle2 className="h-3 w-3 text-[#059669]" />
+                ABHA Active
+              </span>
+            )}
           </div>
           <div className="flex flex-wrap items-center gap-2 mt-1 text-xs text-[#6b7280]">
-            <span className="font-mono text-[#111111] font-semibold">{abhaAddress}</span>
+            <span className="font-mono text-[#111111] font-semibold">{abhaAddress || "ABHA Handle Unlinked"}</span>
             <span>•</span>
-            <span>ABHA ID: <strong className="text-[#374151] font-mono">{abhaId}</strong></span>
+            <span>ABHA ID: <strong className="text-[#374151] font-mono">{abhaId || "Not Issued"}</strong></span>
             <span>•</span>
@@ -62,6 +67,7 @@ export function PatientHeader({
       <div className="flex items-center gap-2.5 self-start sm:self-auto shrink-0">
         <Button
+          type="button"
           variant="secondary"
           size="sm"
@@ -73,6 +79,7 @@ export function PatientHeader({
         {activeTab === "book" ? (
           <Button
+            type="button"
             variant="secondary"
             size="sm"
@@ -83,6 +90,7 @@ export function PatientHeader({
         ) : (
           <Button
+            type="button"
             variant="primary"
             size="sm"
```
