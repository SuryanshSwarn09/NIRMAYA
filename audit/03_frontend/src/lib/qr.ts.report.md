# Codebase Technical Audit Report: src/lib/qr.ts

**Target File**: `frontend/src/lib/qr.ts`  
**Subsystem**: Frontend Core Libraries / ABDM Vector QR Code & Claims Codec  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/qr.ts` (131 LOC) wraps the `qrcode` library to generate vector SVG markup (`generateQrSvgString`), PNG Data URLs (`generateQrDataUrl`), and ABDM QR JSON serialization/validation (`encodeAbdmQrPayload`, `decodeAbdmQrPayload`). One **S2 claim-validation & input-bounding defect** exists:
1. **Unverified Structural Decode & Unbounded QR Payload Parsing (`L109-131`)**: `decodeAbdmQrPayload` documents `"verification of an ABDM QR string"` (`L107`) while validating only 4 plain keys (`hidn`, `hid`, `name`, `gender` at `L120`)—accepting unsigned JSON payloads without checking `signature` presence or enforcing a maximum payload byte limit before calling `JSON.parse` / `QRCode.toString`. In addition, `L128` catches `e: any` accessing `e.message` unsafely.

Minor **S3** debt includes `[key: string]: any` (`L20`), `e: any` (`L128`), and omitting SVG `<script>` neutralization guidance given callers pass `generateQrSvgString` directly into `dangerouslySetInnerHTML`.

### Architectural Topology & Flow
```text
  DigitalAbhaCard & Export Modal ──▶ lib/qr.ts (`L37-131`)
                                       ├── generateQrSvgString / DataUrl (`L37-83`): qrcode wrapper
                                       ├── encodeAbdmQrPayload (`L88-104`): normalized JSON stringifier
                                       └── decodeAbdmQrPayload (`L109-131`): parses hidn/hid/name/gender
```

### Imports and Exports
- **External Imports**: `QRCode` (`qrcode`).
- **Exposed Exports**: `AbdmQrClaims`, `QrRenderOptions`, `generateQrSvgString`, `generateQrDataUrl`, `encodeAbdmQrPayload`, `decodeAbdmQrPayload`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **QR Rendering Helpers (lines 8–84)**:
   - Configures error correction (`"M"` default), margins, module dimensions (`256px` SVG / `512px` PNG), and ink contrast (`#111111`/`#ffffff`), delegating rendering to `QRCode.toString` and `QRCode.toDataURL`.
2. **ABDM Claims Codec (lines 85–131)**:
   - Serializes canonical claim fields (`hidn`, `hid`, `name`, `gender`, `dob`, jurisdiction, `signature` at `L88-104`) and performs syntactic presence checks (`L109-131`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Bounded QR Payloads, Signature Awareness & Strict Typing
- **Requirement**: Enforce a payload length ceiling (`<= 4096` bytes) in `decodeAbdmQrPayload` (`L109`) and require explicit error typing (`e: unknown`), clarifying via docstrings/flags whether a cryptographic `signature` field is present (leaving actual HMAC verification strictly server-side). Replace `[key: string]: any` (`L20`) with `unknown`.
- **Implementation State**: `L115` parses unbounded strings without inspecting `signature`, and `L20`/`L128` use `any`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-QR-F01` | **S2** | `[CORR]` | `qr.ts:109-131` | `decodeAbdmQrPayload` imposes no byte-length guard before `JSON.parse`, does not check `signature` presence while claiming ABDM QR verification (`L107`), and catches `e: any` (`L128`). |
| `FE-LIB-QR-F02` | **S3** | `[QUAL]` | `qr.ts:20,128` | Uses `[key: string]: any` (`L20`) and `e: any` (`L128`) without documenting server-side verification guarantees or SVG embedding hygiene. |
| `FE-LIB-QR-F03` | **S4** | `[DOC]` | `qr.ts:37-83` | Clean SSR-capable `qrcode` SVG and PNG wrappers with configurable error-correction levels and explicit error propagation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add Length Bound, Signature Warning & Remove `any` Types (`FE-LIB-QR-F01`, `FE-LIB-QR-F02`)
```diff
--- a/frontend/src/lib/qr.ts
+++ b/frontend/src/lib/qr.ts
@@ -17,7 +17,7 @@ export interface AbdmQrClaims {
   blood_group?: string | null;
   issue_date?: string;
   signature?: string;
-  [key: string]: any;
+  [key: string]: unknown;
 }
@@ -106,12 +106,15 @@ export function encodeAbdmQrPayload(claims: AbdmQrClaims): string {
  * Parse and perform client-side structure verification of an ABDM QR string.
  */
 export function decodeAbdmQrPayload(qrString: string): {
   isValid: boolean;
   data?: AbdmQrClaims;
   error?: string;
 } {
   try {
+    if (!qrString || qrString.length > 4096) {
+      return { isValid: false, error: "QR payload exceeds maximum 4096-byte size limit" };
+    }
     const parsed = JSON.parse(qrString);
     if (!parsed || typeof parsed !== "object") {
       return { isValid: false, error: "Payload is not a JSON object" };
     }
@@ -125,7 +128,8 @@ export function decodeAbdmQrPayload(qrString: string): {
     return { isValid: true, data: parsed as AbdmQrClaims };
-  } catch (e: any) {
-    return { isValid: false, error: `Invalid JSON syntax: ${e.message}` };
+  } catch (e: unknown) {
+    const msg = e instanceof Error ? e.message : "Malformed JSON";
+    return { isValid: false, error: `Invalid JSON syntax: ${msg}` };
   }
 }
```
