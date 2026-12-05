# Codebase Technical Audit Report: src/components/clinical/SoapNoteEditor.tsx

**Target File**: `frontend/src/components/clinical/SoapNoteEditor.tsx`  
**Subsystem**: Frontend Clinical Components / LOINC 11506-3 Structured SOAP Encounter Editor  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/SoapNoteEditor.tsx` (924 LOC) provides structured clinical SOAP documentation with ICD-10 tagging, telemetry/condition import, Web Crypto SHA-256 hashing, and HL7 FHIR R4 `Composition` inspection. It has an **S1 medical-record immutability & cryptographic defect**: `handleSignNote` (`L267-325`) signs **exclusively in React memory** with zero backend `/api/v1/soap-notes` API persistence, `computeSha256Hex` (`L254-265`) silently falls back to **`Math.random()`** pseudo-hex when `crypto.subtle` is absent, and **`Amend Note` (`L488-498`) calls `setIsSigned(false)` locally** allowing clinicians to alter finalized records without immutable server amendment history. Furthermore, two **S2 bugs** compromise FHIR validity and accessibility: (1) `fhirComposition` (`L327-403`) injects raw clinical text directly into XHTML `div` templates (`<div>${chiefComplaint}</div>` `L372`, `379`, `386`, `393`, `400`, creating broken XML on `<`/`>` clinical characters such as `< 2g/day` / `> 5 days` in `NOTE_TEMPLATES`, and potential markup injection), computes `new Date().toISOString()` on every render (`L364`), and decodes text via regex `.replace(/<\/?div>/g, "")` (`L876`); and (2) FHIR modal (`L802`) lacks `role="dialog"`, `aria-modal`, and `Escape` close, `Amend Note` uses `confirm()` (`L491`), and `navigator.clipboard.writeText` (`L509`, `L893`) lacks `.catch()` with leaked `setTimeout` timers (`L511`, `L895`). Additionally, 5 Lucide icons (`FileText` `L7`, `FileCheck` `L14`, `HelpCircle` `L20`, `ChevronRight` `L21`, `Heart` `L24`) are unused, `py-0.2` (`L575`) is invalid CSS, and defaults hardcode `"doc-ananya-sharma"` (`L137-140`).

### Architectural Topology & Flow
```text
  DoctorConsole ──▶ SoapNoteEditor (`L134-924`)
                       │
                       ├── handleSignNote (`L267-325`): client SHA-256 or Math.random() (`L261-264`), ZERO API!
                       ├── Amend Note (`L488-498`): confirm() -> mutable setIsSigned(false) in local memory!
                       └── fhirComposition (`L364-403`): raw `<div>${...}</div>` HTML + render-time ISO date
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (5 unused icons: `L7`, `L14`, `L20`, `L21`, `L24`).
- **Internal Imports**: `@/components/ui`, `@/lib/api`.
- **Exposed Export**: `SoapTemplate`, `NOTE_TEMPLATES`, `CHIEF_COMPLAINT_PRESETS`, `ICD10_DIAGNOSIS_PRESETS`, `SoapNoteEditorProps`, `export const SoapNoteEditor`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Templates, Prop Sync & Local Cryptographic Signing (lines 42–326)**:
   - Defines 4 rich clinical SOAP templates (`L42-87`) and syncs `initialNote` updates (`L185-199`).
   - `handleSignNote` (`L267-325`) computes canonical SHA-256 (or `Math.random()` fallback `L261-264`) strictly in client memory and triggers `onNoteSigned`/`onNoteSaved`.
2. **FHIR Composition, Section Body & Inspector Modal (lines 327–924)**:
   - Interpolates raw SOAP sections into `<div>` strings (`L367-402`), provides `Amend Note` unlock (`L490-494`), clipboard copy (`L509`, `L893`), `py-0.2` nav badges (`L575`), and FHIR modal (`L801-921`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Persisted Attestation, Non-Random Digest & Auditable Amendments
- **Requirement**: Clinical SOAP signing (`L267-325`) must persist to `/api/v1/soap-notes/{id}/sign` on the server instead of relying on browser `Math.random()` digests (`L261-264`), and post-signature amendments (`L488-498`) must create server-versioned addenda rather than clearing `isSigned` locally.
- **Implementation State**: Zero backend persistence and silent `Math.random()` fallback (`L261-264`).

### 2. Invariant: XML-Escaped FHIR Narrative, Dialog Accessibility & Safe Clipboard Handling
- **Requirement**: XML-escape `<`, `>`, `&` inside FHIR `text.div` (`L372-400`), render `fhirComposition` narrative safely from state fields (`L876`) without regex stripping, wrap `navigator.clipboard.writeText` (`L509`, `L893`) in `try/catch` with cleaned `setTimeout` refs, add `role="dialog"` / `Escape` handling to the FHIR modal (`L802`), fix `py-0.2` (`L575`), and remove 5 unused icons (`L7`, `L14`, `L20`, `L21`, `L24`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-SOAP-F01` | **S1** | `[SEC]` | `SoapNoteEditor.tsx:254-325,488-498` | Client-only signing with zero backend `/api/v1/soap-notes` persistence; `computeSha256Hex` falls back to `Math.random()` (`L261-264`) without `crypto.subtle`; `Amend Note` (`L488-498`) mutates `isSigned` back to `false` locally with no server audit addendum. |
| `FE-CLN-SOAP-F02` | **S2** | `[DATA]` | `SoapNoteEditor.tsx:364,372-400,876` | Unescaped HTML/XML interpolation into FHIR `text.div: <div>${...}</div>` (`L372-400`) produces malformed XHTML on template `<`/`>` operators and risks markup injection; evaluates `new Date().toISOString()` on every render (`L364`) and strips tags via naive `.replace(/<\/?div>/g, "")` (`L876`). |
| `FE-CLN-SOAP-F03` | **S2** | `[A11Y]` | `SoapNoteEditor.tsx:491,509-511,802,893-895` | FHIR Composition Modal (`L802`) omits `role="dialog"`, `aria-modal="true"`, and `Escape` close support; uses blocking `confirm()` (`L491`), unguarded `navigator.clipboard.writeText` (`L509`, `L893`), and uncleaned `setTimeout` timers (`L511`, `L895`). |
| `FE-CLN-SOAP-F04` | **S3** | `[QUAL]` | `SoapNoteEditor.tsx:7,14,20-21,24,137-140,575` | Retains 5 unused icons (`FileText`, `FileCheck`, `HelpCircle`, `ChevronRight`, `Heart`), applies invalid Tailwind utility `py-0.2` (`L575`), and embeds default prescriber strings (`L137-140`). |
| `FE-CLN-SOAP-F05` | **S4** | `[DOC]` | `SoapNoteEditor.tsx:42-105,522-798` | Clean LOINC-indexed (`11506-3`..`18776-5`) clinical documentation flow with vitals/problem-list import and consistent `type="button"` tags. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reject Signing Without Web Crypto, Escape FHIR Narrative XHTML & Add Modal ARIA (`FE-CLN-SOAP-F01`, `FE-CLN-SOAP-F02`, `FE-CLN-SOAP-F03`)
```diff
--- a/frontend/src/components/clinical/SoapNoteEditor.tsx
+++ b/frontend/src/components/clinical/SoapNoteEditor.tsx
@@ -252,18 +252,19 @@ export const SoapNoteEditor: React.FC<SoapNoteEditorProps> = ({
   };
 
+  const escapeXhtml = (s: string) =>
+    s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
+
   const computeSha256Hex = async (text: string): Promise<string> => {
-    if (typeof window !== "undefined" && window.crypto && window.crypto.subtle) {
-      const msgBuffer = new TextEncoder().encode(text);
-      const hashBuffer = await window.crypto.subtle.digest("SHA-256", msgBuffer);
-      const hashArray = Array.from(new Uint8Array(hashBuffer));
-      return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
+    if (typeof window === "undefined" || !window.crypto?.subtle) {
+      throw new Error("Web Crypto SHA-256 is required for attestation in this browser context.");
     }
-    // Fallback pseudo-hash
-    return Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join("");
+    const msgBuffer = new TextEncoder().encode(text);
+    const hashBuffer = await window.crypto.subtle.digest("SHA-256", msgBuffer);
+    return Array.from(new Uint8Array(hashBuffer)).map((b) => b.toString(16).padStart(2, "0")).join("");
   };
@@ -369,8 +370,8 @@ export const SoapNoteEditor: React.FC<SoapNoteEditorProps> = ({
-        text: { status: "generated", div: `<div>${chiefComplaint}</div>` },
+        text: { status: "generated", div: `<div xmlns="http://www.w3.org/1999/xhtml">${escapeXhtml(chiefComplaint)}</div>` },
```
