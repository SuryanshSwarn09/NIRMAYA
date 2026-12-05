# Codebase Technical Audit Report: src/components/patient/DigitalAbhaCard.tsx

**Target File**: `frontend/src/components/patient/DigitalAbhaCard.tsx`  
**Subsystem**: Frontend Patient Components / Interactive 3D Flippable Digital ABHA Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DigitalAbhaCard.tsx` (441 LOC) implements a flippable front/back NHA ABHA digital card with embedded vector QR rendering (`generateQrSvgString`), copy-to-clipboard action (`L115-120`), and callback pills (`onOpenCreateAbha`, `onOpenExport`, `onOpenVerify` at `L388-438`). While its `useEffect` unmount cancellation (`L84-113`) and `e.stopPropagation()` on Copy (`L116`) are cleanly implemented, two **S2 accessibility & card-fidelity defects** exist:
1. **Keyboard-Inaccessible Flip Container, Hidden-Face Focus Collision & Non-Encoded Mock Barcode (`L129-138`, `L277-283`, `L367-381`)**: The 3D flip wrapper (`L129-138`) is a plain `<div onClick={...}>` with no `role="button"`, `tabIndex`, or keyboard handler (`Enter`/`Space`); `Copy` inside the front face (`L253-269`) remains keyboard-focusable when rotated away (`aria-hidden={isFlipped}` / `inert` absent); and the `"Simulated High-Density Code-128 Barcode"` (`L367-381`) renders 48 fixed cosmetic bars `(i % 3) + 1` unrelated to `abhaId`, which cannot scan at any physical kiosk.
2. **Hardcoded Sample PII Props, Static QR `issue_date` & Uncleaned Clipboard Timer (`L43-54`, `L78`, `L115-120`)**: Default props prefill `"Arun Patel"` (`"91-8472-1092-4821"`, `"Pooja Patel (+91 98*** **991)"`, `organDonor = true`), `activePayloadString` hardcodes `issue_date: "2026-10-23T00:00:00Z"` (`L78`), and `handleCopyAbhaId` (`L117-119`) ignores clipboard rejection and doesn't clear `setTimeout` on unmount.

Minor **S3** debt includes unused icon imports (`Printer`, `ExternalLink` at `L13`, `L19`) and `dangerouslySetInnerHTML={{ __html: qrSvg }}` (`L231`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ DigitalAbhaCard (`L42-441`)
                       ├── activePayloadString (`L66-81`): encodeAbdmQrPayload(...)
                       ├── useEffect (`L84-113`): generateQrSvgString with cancelled flag
                       ├── Front Face (`L142-272`): NationalEmblem, Identity, SVG QR, 14-digit ABHA + Copy
                       └── Back Face (`L277-383`): Blood group, Donor, Jurisdiction, Emergency, 48 mock bars
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (`QrCode`, `RotateCcw`, `Download`, `Copy`, `Check`, `ShieldCheck`, `Printer`, `Heart`, `Phone`, `MapPin`, `User`, `Sparkles`, `ExternalLink`).
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`), `NationalEmblem` (`@/components/common/NationalEmblem`), `generateQrSvgString`, `encodeAbdmQrPayload`, `AbdmQrClaims` (`@/lib/qr`).
- **Exposed Exports**: `DigitalAbhaCardProps`, `export function DigitalAbhaCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **QR Generation & Clipboard Handler (lines 42–121)**:
   - Initializes flip and copy state (`L60-63`), encodes ABDM QR JSON claims (`L66-81`), renders `<svg>` vector QR safely using a cancellation boolean (`L84-113`), and stops event propagation on ABHA number copy (`L115-120`).
2. **3D Dual-Face ABHA Card & Action Bar (lines 122–441)**:
   - Renders tricolor top strips, Ashok Stambh branding (`NationalEmblem`), front identity/QR face (`L142-272`), emergency profile back face with cosmetic barcode (`L277-383`), and lower button strip (`Flip`, `Issue / Link ABHA`, `Download & Print`, `Verify QR Code` at `L388-438`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Keyboard Accessibility & Hidden Face Exclusion
- **Requirement**: Flip toggling already has an explicit `<Button type="button">` (`L389-398`), so interactive flipping on the card body (`L129-138`) should either expose `role="button"` / `tabIndex={0}` / `onKeyDown` (`Enter`/`Space`) with `aria-hidden` per face (`aria-hidden={isFlipped}` on front, `aria-hidden={!isFlipped}` on back, plus `tabIndex={isFlipped ? -1 : 0}` on the `Copy` button) so screen readers and keyboard focus never target hidden controls.
- **Implementation State**: `L129-138` uses clickable `<div onClick>` without keyboard support, and hidden faces retain interactive tab stops.

### 2. Invariant: Non-PII Safe Defaults & Authentic Machine-Readable Barcodes
- **Requirement**: Default props (`L43-54`) should not inject sample citizen/emergency PII (`"Arun Patel"`, `"Pooja Patel"`, `organDonor = true`) when omitted, and the back face strip (`L367-381`) should either label itself clearly as an ABHA identifier strip or encode real barcode symbology rather than decorative modulus bars.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DGCD-F01` | **S2** | `[A11Y]` | `DigitalAbhaCard.tsx:129-138,253,277,367-381` | Interactive flip `<div onClick>` (`L129-138`) omits `role="button"`, `tabIndex={0}`, and `onKeyDown` keyboard support; hidden front/back faces omit `aria-hidden`; `"Code-128 Barcode"` (`L367-381`) renders 48 fixed `(i % 3) + 1` decorative stripes instead of encoding `abhaId`. |
| `FE-PAT-DGCD-F02` | **S2** | `[CORR]` | `DigitalAbhaCard.tsx:43-54,78,115-120` | Default props inject sample PII (`"Arun Patel"`, `"91-8472-1092-4821"`, `"Pooja Patel"`, `organDonor = true`), QR hardcodes `issue_date: "2026-10-23T00:00:00Z"` (`L78`), and `handleCopyAbhaId` (`L117-119`) lacks async rejection handling/timer cleanup. |
| `FE-PAT-DGCD-F03` | **S3** | `[QUAL]` | `DigitalAbhaCard.tsx:13,19,231` | Retains unused `Printer` (`L13`) and `ExternalLink` (`L19`) icon imports and uses `dangerouslySetInnerHTML={{ __html: qrSvg }}` (`L231`). |
| `FE-PAT-DGCD-F04` | **S4** | `[DOC]` | `DigitalAbhaCard.tsx:84-116,389-437` | Proper `cancelled` flag guard inside async SVG effect, `e.stopPropagation()` on inline copy control, and explicit `type="button"` on all footer buttons. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports, PII Defaults, Stale `issue_date` & Add Accessible Card Flip (`FE-PAT-DGCD-F01`, `FE-PAT-DGCD-F02`, `FE-PAT-DGCD-F03`)
```diff
--- a/frontend/src/components/patient/DigitalAbhaCard.tsx
+++ b/frontend/src/components/patient/DigitalAbhaCard.tsx
@@ -10,13 +10,11 @@ import {
   Copy, 
   Check, 
   ShieldCheck, 
-  Printer, 
   Heart, 
   Phone, 
   MapPin, 
   User as UserIcon,
   Sparkles,
-  ExternalLink,
 } from "lucide-react";
 import { generateQrSvgString, encodeAbdmQrPayload, AbdmQrClaims } from "@/lib/qr";
@@ -41,25 +39,26 @@ export interface DigitalAbhaCardProps {
 export function DigitalAbhaCard({
-  abhaId = "91-8472-1092-4821",
-  abhaAddress = "arun.patel@abdm",
-  patientName = "Arun Patel",
-  gender = "Male",
-  dob = "1990-06-04",
-  mobile = "+91 98*** **421",
-  bloodGroup = "O Positive (O+)",
-  stateNode = "NCT of Delhi",
-  distName = "South Delhi",
-  emergencyContact = "Pooja Patel (+91 98*** **991)",
-  organDonor = true,
+  abhaId = "",
+  abhaAddress = "",
+  patientName = "Citizen Profile",
+  gender = "",
+  dob = "",
+  mobile = "",
+  bloodGroup = "Not Recorded",
+  stateNode = "",
+  distName = "",
+  emergencyContact = "Not Provided",
+  organDonor = false,
   qrPayload,
   onOpenExport,
   onOpenVerify,
   onOpenCreateAbha,
   className = "",
 }: DigitalAbhaCardProps) {
   const [isFlipped, setIsFlipped] = useState(false);
   const [copiedId, setCopiedId] = useState(false);
   const [qrSvg, setQrSvg] = useState<string>("");
   const [qrLoading, setQrLoading] = useState(true);
+  const [issuedAt] = useState(() => new Date().toISOString());
```
```diff
--- a/frontend/src/components/patient/DigitalAbhaCard.tsx
+++ b/frontend/src/components/patient/DigitalAbhaCard.tsx
@@ -75,11 +74,11 @@ export function DigitalAbhaCard({
       mobile: mobile,
       blood_group: bloodGroup,
-      issue_date: "2026-10-23T00:00:00Z",
+      issue_date: issuedAt,
     };
     return encodeAbdmQrPayload(claims);
-  }, [qrPayload, abhaId, abhaAddress, patientName, gender, dob, stateNode, distName, mobile, bloodGroup]);
+  }, [qrPayload, abhaId, abhaAddress, patientName, gender, dob, stateNode, distName, mobile, bloodGroup, issuedAt]);
@@ -127,13 +126,22 @@ export function DigitalAbhaCard({
       >
         <div
+          role="button"
+          tabIndex={0}
+          aria-pressed={isFlipped}
+          aria-label={isFlipped ? "Showing back of ABHA card, activate to view front" : "Showing front of ABHA card, activate to view back"}
           onClick={() => setIsFlipped(!isFlipped)}
+          onKeyDown={(e) => {
+            if (e.key === "Enter" || e.key === " ") {
+              e.preventDefault();
+              setIsFlipped((prev) => !prev);
+            }
+          }}
           className="relative w-full cursor-pointer transition-transform duration-700 ease-out"
@@ -140,6 +148,7 @@ export function DigitalAbhaCard({
           <div
+            aria-hidden={isFlipped}
             className="w-full rounded-[16px] bg-white border-2 border-[#0b4d8c]/30 shadow-md overflow-hidden flex flex-col justify-between"
@@ -251,6 +260,7 @@ export function DigitalAbhaCard({
                 <button
                   type="button"
+                  tabIndex={isFlipped ? -1 : 0}
                   onClick={handleCopyAbhaId}
@@ -275,6 +285,7 @@ export function DigitalAbhaCard({
           <div
+            aria-hidden={!isFlipped}
             className="absolute inset-0 w-full h-full rounded-[16px] bg-[#ffffff] border-2 border-[#0b4d8c]/30 shadow-md overflow-hidden flex flex-col justify-between"
```
