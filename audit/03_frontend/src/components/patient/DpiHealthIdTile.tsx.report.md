# Codebase Technical Audit Report: src/components/patient/DpiHealthIdTile.tsx

**Target File**: `frontend/src/components/patient/DpiHealthIdTile.tsx`  
**Subsystem**: Frontend Patient Components / DPI Tile 1 Citizen ABHA Health ID Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DpiHealthIdTile.tsx` (213 LOC) renders `"Tile 1: My Health ID (ABHA Card)"` with Hindi/English audio readout (`handleSpeakCard`), ABHA number copy button, OPD QR modal trigger (`DpiQrCheckInModal`), and a PDF card button. Two **S2 functional & accessibility defects** exist:
1. **Non-Functional `Download ABHA Card (PDF)` Alert Stub & Unprotected Clipboard Access (`L58-62`, `L188-197`)**: Clicking `"Download ABHA Card (PDF)"` executes a blocking `window.alert(...)` dialog (`L193`) instead of invoking an export/print workflow or downloading a file, and `handleCopyAbha` (`L59`) calls `navigator.clipboard.writeText(abhaNumber)` without `?.` optional chaining or async error handling.
2. **Keyboard-Inaccessible Interactive QR Box & Unmounted Copy Timeout (`L58-62`, `L159-172`)**: The `"Tap to Enlarge QR"` card container (`L159-172`) is a `<div onClick={...}>` with no `role="button"`, `tabIndex`, or keyboard handler (`Enter`/`Space`), locking keyboard-only users out of that trigger (`Button` at `L178` offers an alternate path, leaving the decorative/clickable box trap intact).

Minor **S3** debt includes **5 unused Lucide imports** (`ShieldCheck`, `User`, `Calendar`, `Droplet`, `Phone` at `L5`, `L10-13`), unused `mobile` prop (`L30`, `L43`), and partial `t(...)` internationalization (`L114-154`, `L196`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ DpiHealthIdTile (`L35-213`)
                       ├── handleSpeakCard (`L51-56`) -> speakText() (en/hi)
                       ├── handleCopyAbha (`L58-62`)  -> navigator.clipboard.writeText
                       ├── Download PDF (`L188-197`)  -> blocking window.alert(...) [STUB]
                       └── OPD Check-In (`L203-210`)  -> <DpiQrCheckInModal />
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (`ShieldCheck`, `QrCode`, `Copy`, `Check`, `Download`, `User`, `Calendar`, `Droplet`, `Phone`, `Maximize2`, `Volume2`).
- **Internal Imports**: `Card`, `Button`, `Badge` (`@/components/ui`), `NationalEmblem` (`@/components/common/NationalEmblem`), `useAccessibility` (`@/context/AccessibilityContext`), `DpiQrCheckInModal` (`./DpiQrCheckInModal`).
- **Exposed Exports**: `DpiHealthIdTileProps`, `export function DpiHealthIdTile(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Speech & Copy Handlers (lines 35–63)**:
   - Tracks `isQrModalOpen` and `copied` state (`L48-49`), synthesizes Hindi or English ABHA narration (`L51-56`), and writes `abhaNumber` to the clipboard (`L58-62`).
2. **Tile Surface, Demographic Grid & Check-In Modal (lines 64–213)**:
   - Renders tricolor top bar (`L68-72`), `NationalEmblem` header with Listen/Verified badges (`L75-101`), clickable QR preview box (`L159-172`), oversized touch-friendly OPD Registration and PDF buttons (`L177-198`), and `DpiQrCheckInModal` (`L203-210`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Replace Blocking `alert()` Stub & Use Safe Semantic Triggers
- **Requirement**: Replace `window.alert` (`L193`) with an `onDownloadCard` callback / printable window flow (`window.print()` or modal trigger), wrap `navigator.clipboard?.writeText` defensively (`L59`), and convert the clickable QR box (`L159-172`) to a native `<button type="button">` element so keyboard/screen-reader users can trigger it consistently.
- **Implementation State**: `L193` uses `alert(...)`, `L59` calls unguarded `.writeText(...)`, and `L159` attaches `onClick` to a `<div>`.

### 2. Invariant: Clean Unused Lucide Imports & Consumed Props
- **Requirement**: Remove the 5 unused icon imports (`ShieldCheck`, `User`, `Calendar`, `Droplet`, `Phone`) and either render or remove `mobile` (`L30`, `L43`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DHID-F01` | **S2** | `[CORR]` | `DpiHealthIdTile.tsx:58-62,188-197` | `"Download ABHA Card (PDF)"` executes a blocking `window.alert(...)` stub (`L193`) instead of exporting or printing; `navigator.clipboard.writeText` (`L59`) lacks optional chaining/error guard. |
| `FE-PAT-DHID-F02` | **S2** | `[A11Y]` | `DpiHealthIdTile.tsx:159-172` | Interactive QR preview container (`L159-172`) uses `<div onClick={...}>` with no `role="button"`, `tabIndex`, or keyboard handler (`Enter`/`Space`). |
| `FE-PAT-DHID-F03` | **S3** | `[QUAL]` | `DpiHealthIdTile.tsx:5,10-13,30,43,114-154` | Retains 5 unused Lucide imports (`ShieldCheck`, `User`, `Calendar`, `Droplet`, `Phone`), leaves `mobile` prop unused, and mixes localized header strings with hardcoded English labels. |
| `FE-PAT-DHID-F04` | **S4** | `[DOC]` | `DpiHealthIdTile.tsx:51-56,75-101,177-187` | Clean Hindi/English TTS narration, `h-12` high-touch action buttons, National Emblem tricolor framing, and explicit `type="button"` controls. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Semantic Button for QR Trigger, Export Callback & Clean Imports (`FE-PAT-DHID-F01`, `FE-PAT-DHID-F02`, `FE-PAT-DHID-F03`)
```diff
--- a/frontend/src/components/patient/DpiHealthIdTile.tsx
+++ b/frontend/src/components/patient/DpiHealthIdTile.tsx
@@ -2,16 +2,10 @@
 
 import React, { useState } from "react";
 import { 
-  ShieldCheck, 
   QrCode, 
   Copy, 
   Check, 
   Download, 
-  User, 
-  Calendar, 
-  Droplet, 
-  Phone,
   Maximize2,
   Volume2
 } from "lucide-react";
@@ -30,6 +24,7 @@ export interface DpiHealthIdTileProps {
   mobile?: string;
   isDependent?: boolean;
   relationship?: string | null;
+  onDownloadCard?: () => void;
 }
 
 export function DpiHealthIdTile({
@@ -40,9 +35,9 @@ export function DpiHealthIdTile({
   gender,
   dateOfBirth,
   bloodGroup = "O+",
-  mobile = "+91 ******4821",
   isDependent = false,
   relationship,
+  onDownloadCard,
 }: DpiHealthIdTileProps) {
@@ -55,11 +50,15 @@ export function DpiHealthIdTile({
   };
 
-  const handleCopyAbha = () => {
-    navigator.clipboard.writeText(abhaNumber);
-    setCopied(true);
-    setTimeout(() => setCopied(false), 2000);
+  const handleCopyAbha = async () => {
+    try {
+      await navigator.clipboard?.writeText(abhaNumber);
+      setCopied(true);
+      setTimeout(() => setCopied(false), 2000);
+    } catch {
+      // Clipboard API unavailable in non-secure context
+    }
   };
```
```diff
--- a/frontend/src/components/patient/DpiHealthIdTile.tsx
+++ b/frontend/src/components/patient/DpiHealthIdTile.tsx
@@ -156,11 +155,13 @@ export function DpiHealthIdTile({
               {/* QR Code Action Box */}
-              <div 
+              <button
+                type="button"
                 onClick={() => setIsQrModalOpen(true)}
-                className="w-full sm:w-auto p-3 rounded-[10px] bg-white border border-[#e5e7eb] hover:border-[#111827] hover:shadow-xs transition-all flex sm:flex-col items-center justify-between sm:justify-center gap-3 cursor-pointer group shrink-0"
+                aria-label="Enlarge ABHA QR Code for OPD registration"
+                className="w-full sm:w-auto p-3 rounded-[10px] bg-white border border-[#e5e7eb] hover:border-[#111827] hover:shadow-xs transition-all flex sm:flex-col items-center justify-between sm:justify-center gap-3 cursor-pointer group shrink-0 text-left"
               >
                 <div className="w-20 h-20 bg-[#111827] rounded-[6px] flex items-center justify-center text-white relative group-hover:scale-102 transition-transform">
                   <QrCode className="h-14 w-14 text-white" />
                   <div className="absolute inset-0 bg-black/20 rounded-[6px] opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity">
                     <Maximize2 className="h-5 w-5 text-white" />
                   </div>
                 </div>
                 <span className="text-[11px] font-semibold text-[#111827] text-center group-hover:underline">
                   Tap to Enlarge QR
                 </span>
-              </div>
+              </button>
             </div>
           </div>
 
           {/* Primary Big Touch Target Action */}
           <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
             <Button
               type="button"
               variant="primary"
               size="lg"
               className="flex-1 justify-center h-12 text-sm font-semibold shadow-xs"
               onClick={() => setIsQrModalOpen(true)}
             >
               <QrCode className="h-4 w-4 mr-2" />
               <span>{t("citizen.tile1.action", "Show at Hospital Counter / OPD Registration")}</span>
             </Button>
             <Button
               type="button"
               variant="outline"
               size="lg"
               className="justify-center h-12 text-xs bg-white hover:bg-[#f0f6ff] border-[#d1d5db]"
-              onClick={() => alert(`ABHA Card for ${patientName} is digitally stamped under Ayushman Bharat Digital Mission.`)}
+              onClick={() => (onDownloadCard ? onDownloadCard() : window.print())}
             >
               <Download className="h-4 w-4 mr-1.5" />
               <span>Download ABHA Card (PDF)</span>
             </Button>
```
