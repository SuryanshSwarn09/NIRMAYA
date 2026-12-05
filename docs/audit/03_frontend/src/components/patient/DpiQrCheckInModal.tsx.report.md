# Codebase Technical Audit Report: src/components/patient/DpiQrCheckInModal.tsx

**Target File**: `frontend/src/components/patient/DpiQrCheckInModal.tsx`  
**Subsystem**: Frontend Patient Components / ABDM OPD Fast-Track QR Check-In Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DpiQrCheckInModal.tsx` (141 LOC) presents an enlarged, high-contrast QR check-in modal with a 60-minute countdown timer (`L25-33`) for hospital OPD counters. Two **S2 functional & accessibility defects** exist:
1. **Non-Scannable Decorative 6×6 CSS Grid Masquerading as Hospital Counter QR (`L22`, `L80-102`)**: Despite instructing citizens `"Point this high-contrast screen directly at the hospital counter camera or barcode scanner"` (`L75`), the QR container renders a static decorative CSS mosaic (`L83-97`) with no data encoding (`patientId` at `L22` is completely unused, and neither `abhaNumber` nor `abhaAddress` is encoded via `generateQrSvgString`). Furthermore, closing and reopening the modal does not reset `secondsRemaining` (`L25`) back to `3600`, and `handleCopyAbha` (`L38`) omits `navigator.clipboard?.writeText` protection and timeout cleanup.
2. **Missing Dialog ARIA Semantics, Escape Handler & Control Labels (`L48`, `L59`, `L108`)**: Overlay `<div className="fixed inset-0 ...">` (`L48`) omits `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape`-key close handling, while the icon-only close (`L59`) and copy (`L108`) buttons lack `aria-label` attributes.

Minor **S3** debt includes 3 unused Lucide imports (`QrCode`, `CheckCircle2`, `Building2` at `L4`), unused `patientId` prop (`L22`), and unexported `DpiQrCheckInModalProps` (`L7`).

### Architectural Topology & Flow
```text
  DpiHealthIdTile ──▶ DpiQrCheckInModal (`L16-141`)
                         ├── Countdown effect (`L27-33`): ticks 3600s TTL while isOpen
                         ├── QR Box (`L80-102`): static 6x6 CSS mosaic [NOT SCANNABLE]
                         └── ABHA Copy + Done (`L104-137`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (`X`, `QrCode`, `CheckCircle2`, `ShieldCheck`, `Clock`, `Building2`, `Copy`, `Check`).
- **Internal Imports**: `Button`, `Badge` (`@/components/ui`).
- **Exposed Exports**: `export function DpiQrCheckInModal(...)` (`DpiQrCheckInModalProps` unexported).

---

## Layer B: Plain-Language Developer Walkthrough

1. **TTL Timer & Copy Logic (lines 16–46)**:
   - Runs a 1-second `setInterval` whenever `isOpen` is true (`L27-33`), handles clipboard copying of `abhaNumber` (`L37-41`), and formats `MM:SS` countdown display (`L43-45`).
2. **OPD Counter Card Overlay (lines 47–141)**:
   - Renders tricolor border stripe (`L52-56`), `"ABDM OPD Fast-Track Check-In"` header (`L68-77`), static CSS finder-pattern grid (`L80-102`), citizen ABHA identity block (`L104-117`), expiration timer footer (`L121-127`), and Done button (`L130-137`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Machine-Scannable ABDM Check-In QR Payload & Safe Clipboard
- **Requirement**: Replace the static 6×6 `<div>` mosaic (`L83-97`) with a real encoded SVG/QR output generated from `patientId`, `abhaNumber`, and `abhaAddress` (e.g., via `generateQrSvgString` in `@/lib/qr`), reset `secondsRemaining` to `3600` when `isOpen` becomes `true`, and wrap clipboard writes in `try/catch` with `?.`.
- **Implementation State**: `L83-97` draws hardcoded finder squares ignoring `patientId` (`L22`), `abhaNumber`, and `abhaAddress`.

### 2. Invariant: Accessible Modal Dialog & Clean Imports
- **Requirement**: Add `role="dialog"`, `aria-modal="true"`, `aria-label`, `onKeyDown` Escape handling on `L48`, `aria-label` on icon buttons (`L59`, `L108`), export `DpiQrCheckInModalProps` (`L7`), and drop unused `QrCode`, `CheckCircle2`, and `Building2` (`L4`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-QRCI-F01` | **S2** | `[CORR]` | `DpiQrCheckInModal.tsx:22-41,80-102` | Renders a static decorative 6×6 CSS grid (`L83-97`) instead of a scannable QR code encoding `patientId`/`abhaNumber`/`abhaAddress`; `secondsRemaining` never resets on reopen; `navigator.clipboard.writeText` (`L38`) lacks null/rejection guards. |
| `FE-PAT-QRCI-F02` | **S2** | `[A11Y]` | `DpiQrCheckInModal.tsx:48,59,108` | Overlay (`L48`) omits `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` close handling; close (`L59`) and copy (`L108`) icon buttons omit `aria-label`. |
| `FE-PAT-QRCI-F03` | **S3** | `[QUAL]` | `DpiQrCheckInModal.tsx:4,7,22` | Retains 3 unused Lucide imports (`QrCode`, `CheckCircle2`, `Building2`), unexported `DpiQrCheckInModalProps`, and unused `patientId` prop (`L22`). |
| `FE-PAT-QRCI-F04` | **S4** | `[DOC]` | `DpiQrCheckInModal.tsx:27-33,59,130` | Clean `clearInterval` cleanup on unmount/close and explicit `type="button"` controls. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reset TTL on Reopen, Safe Clipboard, Add Dialog ARIA & Clean Imports (`FE-PAT-QRCI-F01`, `FE-PAT-QRCI-F02`, `FE-PAT-QRCI-F03`)
```diff
--- a/frontend/src/components/patient/DpiQrCheckInModal.tsx
+++ b/frontend/src/components/patient/DpiQrCheckInModal.tsx
@@ -1,10 +1,11 @@
 "use client";
 
 import React, { useState, useEffect } from "react";
-import { X, QrCode, CheckCircle2, ShieldCheck, Clock, Building2, Copy, Check } from "lucide-react";
+import { X, ShieldCheck, Clock, Copy, Check } from "lucide-react";
 import { Button, Badge } from "@/components/ui";
+import { generateQrSvgString } from "@/lib/qr";
 
-interface DpiQrCheckInModalProps {
+export interface DpiQrCheckInModalProps {
   isOpen: boolean;
   onClose: () => void;
   patientName: string;
@@ -23,29 +24,42 @@ export function DpiQrCheckInModal({
 }: DpiQrCheckInModalProps) {
   const [copied, setCopied] = useState(false);
   const [secondsRemaining, setSecondsRemaining] = useState(3600); // 60 min TTL
+  const [qrSvg, setQrSvg] = useState<string>("");
 
   useEffect(() => {
     if (!isOpen) return;
+    setSecondsRemaining(3600);
+    let cancelled = false;
+    const payload = JSON.stringify({ patientId, abhaNumber, abhaAddress, patientName });
+    generateQrSvgString(payload, { width: 176, margin: 0, color: { dark: "#111111", light: "#ffffff" } })
+      .then((svg) => { if (!cancelled) setQrSvg(svg); })
+      .catch(console.error);
     const timer = setInterval(() => {
       setSecondsRemaining((prev) => (prev > 0 ? prev - 1 : 0));
     }, 1000);
-    return () => clearInterval(timer);
-  }, [isOpen]);
+    return () => {
+      cancelled = true;
+      clearInterval(timer);
+    };
+  }, [isOpen, patientId, abhaNumber, abhaAddress, patientName]);
 
   if (!isOpen) return null;
 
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
+      // Ignore clipboard failures in restricted frames
+    }
   };
 
   const minutes = Math.floor(secondsRemaining / 60);
   const seconds = secondsRemaining % 60;
   const timeFormatted = `${minutes}:${seconds < 10 ? "0" : ""}${seconds}`;
 
   return (
-    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-xs">
+    <div role="dialog" aria-modal="true" aria-label="ABDM OPD Fast-Track Check-In QR" onKeyDown={(e) => e.key === "Escape" && onClose()} className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-xs">
       <div className="relative w-full max-w-sm rounded-[14px] bg-white border border-[#e5e7eb] shadow-xl overflow-hidden p-6 space-y-5 animate-in fade-in zoom-in-95 duration-150">
@@ -57,9 +71,10 @@ export function DpiQrCheckInModal({
         {/* Modal Close Button */}
         <button
           type="button"
           onClick={onClose}
+          aria-label="Close OPD check-in modal"
           className="absolute top-4 right-4 p-1.5 rounded-full hover:bg-[#f3f4f6] text-[#6b7280] hover:text-[#111827] transition-colors cursor-pointer"
         >
@@ -79,26 +94,9 @@ export function DpiQrCheckInModal({
         {/* High-Contrast Maximum-Legibility QR Container */}
         <div className="bg-white p-5 rounded-[12px] border-2 border-[#111111] shadow-inner text-center space-y-3">
-          <div className="relative mx-auto w-48 h-48 bg-[#111111] rounded-[8px] flex items-center justify-center text-white">
-            {/* High-Contrast Stylized QR Representation */}
-            <div className="w-40 h-40 bg-white p-2.5 rounded-[6px] grid grid-cols-6 grid-rows-6 gap-1">
-              ...
-            </div>
-            {/* Center ABDM Crest Pill */}
-            <div className="absolute inset-0 m-auto w-10 h-10 rounded-full bg-white border-2 border-[#111111] flex items-center justify-center text-[10px] font-bold text-[#111111]">
-              ABDM
-            </div>
+          <div className="relative mx-auto w-48 h-48 bg-white rounded-[8px] border border-[#e5e7eb] flex items-center justify-center p-2 [&>svg]:w-full [&>svg]:h-full" dangerouslySetInnerHTML={{ __html: qrSvg }} />
-          </div>
@@ -107,6 +105,7 @@ export function DpiQrCheckInModal({
               <button
                 type="button"
                 onClick={handleCopyAbha}
+                aria-label="Copy ABHA number"
                 className="hover:text-black cursor-pointer text-[#6b7280]"
               >
```
