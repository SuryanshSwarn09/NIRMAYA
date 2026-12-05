# Codebase Technical Audit Report: src/components/patient/AbhaCardExportModal.tsx

**Target File**: `frontend/src/components/patient/AbhaCardExportModal.tsx`  
**Subsystem**: Frontend Patient Components / ABHA CR80 Wallet Print, SVG & JSON Export Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/AbhaCardExportModal.tsx` (462 LOC) implements a 3-tab export modal (`wallet`, `svg`, `json`) supporting CR80 ID-1 `@media print` wallet sheets, vector QR SVG downloads, and downloadable/copyable ABDM JSON certificates. While its print stylesheet isolation (`L164-185`) and numeric filename sanitization (`L106`, `L154`) are well-structured, **2 S2 defects** compromise clinical card accuracy and accessibility:
1. **Fabricated Emergency Defaults & Stale Timestamp Divergence (`L63-65`, `L83`, `L135-136`)**: Omitting optional `distName`, `emergencyContact`, or `organDonor` props causes the modal to stamp hardcoded fake emergency details (`distName = "South Delhi"`, `emergencyContact = "Pooja Patel (+91 98*** **991)"`, `organDonor = true`) onto the printed back face (`L329-335`) and exported JSON (`L127-132`). In addition, the signed QR payload hardcodes `issue_date: "2026-10-23T00:00:00Z"` (`L83`) while JSON exports embed `issued_at: new Date().toISOString()` (`L136`).
2. **Missing Modal ARIA, Unmount Guard & Empty Export Guard (`L87-93`, `L101-111`, `L143-147`, `L162`, `L201`)**: The overlay (`L162`) omits `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` dismissal; the close `<button>` (`L201`) omits `aria-label`; `useEffect` (`L87-93`) lacks an unmount cancellation guard; `handleDownloadSvg` (`L101-111`) exports empty `""` before async QR rendering finishes; and `handleCopyJson` (`L144`) swallows clipboard rejections without cleanup.

Minor **S3** debt includes unused icon imports (`Sparkles`, `Heart`, `MapPin`, `Phone` at `L14`, `L17-19`), `rawResponse?: any` (`L40`), and raw `dangerouslySetInnerHTML={{ __html: qrSvg }}` (`L302`, `L376`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ AbhaCardExportModal (`L44-462`)
                       ├── activeQrPayload (`L71-85`): encodeAbdmQrPayload(claims, issue_date="2026-10-23...")
                       ├── Tab "wallet" (`L255-366`): CR80 front/back sheet (`#nirmaya-printable-abha-card`) + window.print()
                       ├── Tab "svg" (`L371-407`): Vector SVG preview + Blob download
                       └── Tab "json" (`L412-458`): ABDM JSON certificate preview, copy & download
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `useRef`, `lucide-react` (`X`, `Printer`, `Download`, `Copy`, `Check`, `FileCode`, `CreditCard`, `FileImage`, `Sparkles`, `ShieldCheck`, `User`, `Heart`, `MapPin`, `Phone`, `Landmark`).
- **Internal Imports**: `Button`, `Badge` (`@/components/ui`), `generateQrSvgString`, `encodeAbdmQrPayload` (`@/lib/qr`).
- **Exposed Exports**: `AbhaCardExportModalProps`, `export function AbhaCardExportModal(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **QR Payload Construction & Export Handlers (lines 44–160)**:
   - Destructures `cardData` with hardcoded fallback strings (`L54-68`), memoizes an ABDM QR payload (`L71-85`), renders `<svg>` markup asynchronously (`L87-93`), formats `jsonContent` (`L113-141`), and implements Blob download / clipboard copy helpers (`L101-159`).
2. **Three-Tab Print, Vector & JSON UI (lines 161–462)**:
   - Injects scoped `@media print` CSS (`L164-185`) targeting `#nirmaya-printable-abha-card`, renders a 3-button mode pill switcher (`L211-250`), displays CR80 Front/Back wallet cards (`L271-342`), previews SVG (`L374-377`), and renders a dark JSON `<pre>` box (`L415-435`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Never Fabricate Emergency Contact or Organ Donor Claims on Printed Medical Cards
- **Requirement**: Undefined emergency contacts (`emergencyContact`), district metadata (`distName`), or organ donor registration (`organDonor`) must default to explicit empty/unregistered placeholders (`"Not Provided"`, `false`) rather than hardcoded fictional person PII (`"Pooja Patel (+91 98*** **991)"`), and QR/JSON timestamps must stay consistent.
- **Implementation State**: `L63-65` inject `"South Delhi"`, `"Pooja Patel (+91 98*** **991)"`, and `organDonor = true` whenever props are omitted.

### 2. Invariant: Accessible Dialog Semantics, Async Unmount Safety & Non-Empty SVG Export
- **Requirement**: The modal container (`L162`) must expose `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` dismissal; the close icon button (`L201`) needs `aria-label`; QR generation `useEffect` (`L87-93`) requires a `cancelled` flag; and `handleDownloadSvg` (`L101`) must bail out when `!qrSvg`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-EXPT-F01` | **S2** | `[CORR]` | `AbhaCardExportModal.tsx:63-65,83,136` | Default destructuring injects fictional `"South Delhi"`, `"Pooja Patel (+91 98*** **991)"`, and `organDonor = true` into printable cards and JSON exports; QR hardcodes `issue_date: "2026-10-23T00:00:00Z"` (`L83`) vs `new Date().toISOString()` (`L136`). |
| `FE-PAT-EXPT-F02` | **S2** | `[A11Y]` | `AbhaCardExportModal.tsx:87-93,101-111,143-147,162,201` | Overlay (`L162`) lacks `role="dialog"`, `aria-modal="true"`, and `Escape` close handler; close button (`L201`) omits `aria-label`; `useEffect` (`L87-93`) lacks unmount cancellation; `handleDownloadSvg` allows empty SVG downloads; clipboard copy lacks rejection handling/timer cleanup. |
| `FE-PAT-EXPT-F03` | **S3** | `[QUAL]` | `AbhaCardExportModal.tsx:14,17-19,40,302,376` | Retains 4 unused icon imports (`Sparkles`, `Heart`, `MapPin`, `Phone`), types `rawResponse?: any` (`L40`), and injects `qrSvg` via `dangerouslySetInnerHTML` (`L302`, `L376`). |
| `FE-PAT-EXPT-F04` | **S4** | `[DOC]` | `AbhaCardExportModal.tsx:106,154,164-185,212-250` | Clean CR80 `@media print` isolation (`#nirmaya-printable-abha-card`), numeric filename sanitization, and explicit `type="button"` across all actions. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Fabricated Emergency Defaults & Add Dialog ARIA / Effect Cleanup (`FE-PAT-EXPT-F01`, `FE-PAT-EXPT-F02`)
```diff
--- a/frontend/src/components/patient/AbhaCardExportModal.tsx
+++ b/frontend/src/components/patient/AbhaCardExportModal.tsx
@@ -60,10 +60,11 @@ export function AbhaCardExportModal({
     mobile,
     bloodGroup,
     stateNode,
-    distName = "South Delhi",
-    emergencyContact = "Pooja Patel (+91 98*** **991)",
-    organDonor = true,
+    distName = "",
+    emergencyContact = "Not Provided",
+    organDonor = false,
     qrPayload,
     rawResponse,
   } = cardData;
+  const [issuedAt] = useState(() => new Date().toISOString());
 
   // Resolve QR payload string
   const activeQrPayload = React.useMemo(() => {
@@ -80,19 +81,28 @@ export function AbhaCardExportModal({
       dist_name: distName,
       mobile: mobile,
       blood_group: bloodGroup,
-      issue_date: "2026-10-23T00:00:00Z",
+      issue_date: issuedAt,
     });
-  }, [qrPayload, abhaId, abhaAddress, patientName, gender, dob, stateNode, distName, mobile, bloodGroup]);
+  }, [qrPayload, abhaId, abhaAddress, patientName, gender, dob, stateNode, distName, mobile, bloodGroup, issuedAt]);
 
   useEffect(() => {
+    let cancelled = false;
     generateQrSvgString(activeQrPayload, {
       width: 140,
       margin: 0,
       color: { dark: "#111111", light: "#ffffff" },
-    }).then(setQrSvg).catch(console.error);
+    })
+      .then((svg) => {
+        if (!cancelled) setQrSvg(svg);
+      })
+      .catch(console.error);
+    return () => {
+      cancelled = true;
+    };
   }, [activeQrPayload]);
 
   if (!isOpen) return null;
 
   const handlePrint = () => {
     window.print();
   };
 
   const handleDownloadSvg = () => {
+    if (!qrSvg) return;
     const blob = new Blob([qrSvg], { type: "image/svg+xml;charset=utf-8" });
```

### Patch 2: Add Modal Dialog ARIA, Escape Handler & Button Label (`FE-PAT-EXPT-F02`, `FE-PAT-EXPT-F03`)
```diff
--- a/frontend/src/components/patient/AbhaCardExportModal.tsx
+++ b/frontend/src/components/patient/AbhaCardExportModal.tsx
@@ -11,13 +11,9 @@ import {
   FileCode, 
   CreditCard, 
   FileImage, 
-  Sparkles,
   ShieldCheck,
   User as UserIcon,
-  Heart,
-  MapPin,
-  Phone,
   Landmark
 } from "lucide-react";
@@ -159,7 +155,7 @@ export function AbhaCardExportModal({
   };
 
   return (
-    <div className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4 animate-fade-in overflow-y-auto">
+    <div role="dialog" aria-modal="true" aria-label="Export and Print ABHA ID Card" onKeyDown={(e) => e.key === "Escape" && onClose()} className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4 animate-fade-in overflow-y-auto">
       {/* Hidden Print-Specific Stylesheet */}
@@ -200,6 +196,7 @@ export function AbhaCardExportModal({
           <button
             type="button"
             onClick={onClose}
+            aria-label="Close export modal"
             className="text-[#9ca3af] hover:text-[#111111] transition-colors p-1"
           >
```
