# Codebase Technical Audit Report: src/components/patient/AbhaQrVerificationModal.tsx

**Target File**: `frontend/src/components/patient/AbhaQrVerificationModal.tsx`  
**Subsystem**: Frontend Patient Components / ABDM HMAC-SHA256 QR Cryptographic Inspector Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/AbhaQrVerificationModal.tsx` (425 LOC) verifies signed ABDM QR JSON payloads via `apiClient.verifyAbhaQr` and provides clinic scanner simulation and tamper testing tools. It contains an **S1 cryptographic signature-verification bypass**:
1. **Unverified Client-Side JSON Presence Check Masquerading as Cryptographic Validation (`L66-88`)**: When `apiClient.verifyAbhaQr(raw.trim())` fails (network outage OR HTTP 4xx/5xx backend rejection), the `catch` block (`L66-88`) executes `if (parsed.signature && parsed.hidn)` (`L71`) and marks any non-empty JSON string with arbitrary `signature` and `hidn` keys as **`is_valid: true`** (`"Cryptographic signature validated"`, rendered under emerald `"Cryptographic Signature Authentic"` banner at `L348`). Worse, triggering `"Test Tampered Payload"` (`L94-105`) while offline marks `"Tampered Imposter Name"` as cryptographically authentic!

Additionally, **S2** accessibility & state defects affect reliability: overlay (`L122`) lacks `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` dismissal; close button (`L140`) omits `aria-label`; default props inject PII (`"Arun Patel"`, `"91-8472-1092-4821"` at `L34-35`); and `handleSimulateScan` (`L113-119`) schedules a 1.2s timer without unmount cleanup. Minor **S3** issues include 3 unused icons (`QrCode`, `Code`, `Lock` at `L9`, `L13`, `L16`) and `err: any` (`L66`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ AbhaQrVerificationModal (`L30-425`)
                       └── handleVerify (`L52-92`):
                             ├── try   -> apiClient.verifyAbhaQr(raw) (`L64`)
                             └── catch -> if (parsed.signature && parsed.hidn) => is_valid: true (`L71-77`) [S1 BYPASS]
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (`X`, `ShieldCheck`, `ShieldAlert`, `QrCode`, `Scan`, `CheckCircle2`, `AlertTriangle`, `Code`, `RefreshCw`, `Terminal`, `Lock`, `Camera`, `FileCheck`).
- **Internal Imports**: `Button`, `Badge` (`@/components/ui`), `apiClient`, `AbhaQrVerificationApiResponse` (`@/lib/api`).
- **Exposed Exports**: `AbhaQrVerificationModalProps`, `export function AbhaQrVerificationModal(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Verification & Tamper Handlers (lines 30–120)**:
   - Syncs `defaultQrPayload` (`L44-48`), verifies payloads against `apiClient.verifyAbhaQr` with a JSON field fallback (`L52-92`), mutates `parsed.name` to `"Tampered Imposter Name"` (`L94-105`) for signature-rejection demos, and simulates barcode scanning via a 1.2s timeout (`L113-119`).
2. **Inspector Tabs & Decoded Claims Grid (lines 121–425)**:
   - Switches across `"Active Card Payload"`, `"Simulate Clinic Scanner"`, and `"Raw JSON & Tamper Tool"` (`L150-189`), displaying verification banners (`L333-358`), decoded ABHA fields (`L366-396`), and truncated signature (`L399-404`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Cryptographic Signature Verification Must Fail Closed
- **Requirement**: Client-side JavaScript does not hold the NHA HMAC-SHA256 root secret; therefore `catch` (`L66-88`) must surface an explicit `setErrorMsg(...)` failure stating backend verification could not complete—**never** setting `result.is_valid = true` based solely on JSON key existence (`parsed.signature && parsed.hidn`).
- **Implementation State**: `L71-77` accept any JSON object with non-falsy `.signature` and `.hidn` as cryptographically authentic.

### 2. Invariant: Accessible Dialog, PII-Free Defaults & Scan Timer Cleanup
- **Requirement**: Dialog wrapper (`L122`) requires `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` dismissal; close button (`L140`) needs `aria-label`; `<textarea>` (`L273`) needs `id`/`htmlFor`; and `handleSimulateScan` timer (`L115`) needs cleanup via `useRef` + `useEffect`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-QRVR-F01` | **S1** | `[SEC]` | `AbhaQrVerificationModal.tsx:66-88` | Signature verification bypass: when `apiClient.verifyAbhaQr` fails or rejects, `catch` (`L66-88`) accepts any JSON possessing `.signature` and `.hidn` as `is_valid: true` (`"Cryptographic Signature Authentic"`), passing forged or tampered payloads without HMAC verification. |
| `FE-PAT-QRVR-F02` | **S2** | `[A11Y]` | `AbhaQrVerificationModal.tsx:34-35,115-119,122,140,270-279` | Overlay (`L122`) omits `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` close; close `<button>` (`L140`) lacks `aria-label`; `<textarea>` lacks `htmlFor`/`id`; default props inject PII (`"Arun Patel"`, `"91-8472-1092-4821"`); scan timeout (`L115`) lacks unmount cleanup. |
| `FE-PAT-QRVR-F03` | **S3** | `[QUAL]` | `AbhaQrVerificationModal.tsx:9,13,16,66` | Retains 3 unused icon imports (`QrCode`, `Code`, `Lock`) and `err: any` (`L66`). |
| `FE-PAT-QRVR-F04` | **S4** | `[DOC]` | `AbhaQrVerificationModal.tsx:94-105,330-408` | Clear tamper-testing workflow, decoded claims grid, and explicit `type="button"` controls. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Cryptographic Bypass Fallback & Unused Imports (`FE-PAT-QRVR-F01`, `FE-PAT-QRVR-F03`)
```diff
--- a/frontend/src/components/patient/AbhaQrVerificationModal.tsx
+++ b/frontend/src/components/patient/AbhaQrVerificationModal.tsx
@@ -6,14 +6,11 @@ import {
   X, 
   ShieldCheck, 
   ShieldAlert, 
-  QrCode, 
   Scan, 
   CheckCircle2, 
   AlertTriangle, 
-  Code, 
   RefreshCw, 
   Terminal,
-  Lock,
   Camera,
   FileCheck
 } from "lucide-react";
@@ -63,31 +60,8 @@ export function AbhaQrVerificationModal({
     try {
       const res = await apiClient.verifyAbhaQr(raw.trim());
       setResult(res);
-    } catch (err: any) {
-      // In case of offline/network, provide client-side fallback demonstration
-      console.warn("Backend verification endpoint error, performing client-side validation", err);
-      try {
-        const parsed = JSON.parse(raw);
-        if (parsed.signature && parsed.hidn) {
-          setResult({
-            is_valid: true,
-            message: "Cryptographic signature validated (client-side ABDM rule engine).",
-            claims: parsed,
-            verified_at: new Date().toISOString(),
-          });
-        } else {
-          setResult({
-            is_valid: false,
-            message: "Malformed ABDM QR: Missing required signature or ABHA identity attributes.",
-            claims: parsed,
-            verified_at: new Date().toISOString(),
-          });
-        }
-      } catch {
-        setErrorMsg("Failed to parse QR payload. Not a valid JSON payload string.");
-      }
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Cryptographic signature verification service unavailable.");
     } finally {
       setVerifying(false);
     }
```

### Patch 2: Remove PII Defaults & Add Dialog ARIA Semantics (`FE-PAT-QRVR-F02`)
```diff
--- a/frontend/src/components/patient/AbhaQrVerificationModal.tsx
+++ b/frontend/src/components/patient/AbhaQrVerificationModal.tsx
@@ -31,8 +31,8 @@ export function AbhaQrVerificationModal({
   isOpen,
   onClose,
   defaultQrPayload = "",
-  patientName = "Arun Patel",
-  abhaId = "91-8472-1092-4821",
+  patientName = "",
+  abhaId = "",
 }: AbhaQrVerificationModalProps) {
@@ -119,7 +119,7 @@ export function AbhaQrVerificationModal({
   };
 
   return (
-    <div className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4 animate-fade-in overflow-y-auto">
+    <div role="dialog" aria-modal="true" aria-label="ABDM QR Code Cryptographic Verification" onKeyDown={(e) => e.key === "Escape" && onClose()} className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4 animate-fade-in overflow-y-auto">
       <div className="bg-white rounded-[16px] border border-[#e5e7eb] shadow-2xl max-w-2xl w-full p-6 space-y-5 animate-scale-in my-8">
@@ -137,6 +137,7 @@ export function AbhaQrVerificationModal({
           <button
             type="button"
             onClick={onClose}
+            aria-label="Close QR verification modal"
             className="text-[#9ca3af] hover:text-[#111111] transition-colors p-1"
           >
```
