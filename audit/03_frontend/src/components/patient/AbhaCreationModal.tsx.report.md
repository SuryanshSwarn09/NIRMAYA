# Codebase Technical Audit Report: src/components/patient/AbhaCreationModal.tsx

**Target File**: `frontend/src/components/patient/AbhaCreationModal.tsx`  
**Subsystem**: Frontend Patient Components / ABHA M1 Issuance & PHR Handle Reservation Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/AbhaCreationModal.tsx` (554 LOC) implements a 3-step ABDM M1 onboarding flow (`mint` -> `phr` -> `complete`). It contains an **S1 credential-minting bypass & Verhoeff checksum forgery vulnerability**:
1. **Unconditional Catch Synthesis Across Minting, Availability & PHR Linking (`L98-106`, `L152-163`, `L196-207`)**: When `POST /api/v1/abdm/m1/abha/create` throws or returns `!res.ok || !data.success` (`L142-144`), `catch` (`L152-163`) generates a random 14-digit string via `Math.random()` (`L154` — **without** computing a Verhoeff check digit), asserts `verhoeffValid: true` (`L159`, badged `"Verhoeff Checksum Valid"` at `L376`), and advances to `step = "phr"`. Worse, when `POST /api/v1/abdm/m1/phr/link` fails with any non-`"already registered"` error (`L197`), `catch` (`L200-207`) displays `"provisioned in the ABDM M1 National Registry"` (`L487`) and fires `onSuccess?.({ abhaNumber, phrAddress: fullAddress })` (`L203-206`). Offline `check-availability` (`L98-106`) likewise declares arbitrary handles available.

Additionally, **S2** correctness & accessibility defects exist: default demographic props hardcode PII (`"Arun Patel"`, `"1990-06-04"`, `"+91 98765 43210"` at `L33-36`) and show a static `"Aadhaar Verified"` badge (`L289`) even while the user edits every input (`L294-330`); `L67-76` immediately overwrites `phrHandle` if a user clears it; overlay (`L214`) omits `role="dialog"`, `aria-modal="true"`, `Escape` close, close `aria-label` (`L231`), and input `id`/`htmlFor` associations (`L293-329`, `L381-397`); and `handleCopy` (`L118`) calls `navigator.clipboard.writeText` unguarded. Minor **S3** debt includes unused `Search` import (`L14`) and `err: any` (`L152`, `L196`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ AbhaCreationModal (`L30-554`)
                       ├── Step "mint" -> handleMintAbha (`L124-166`):
                       │     └── catch (`L152-163`): random non-Verhoeff ABHA + verhoeffValid: true
                       ├── Step "phr"  -> availability effect (`L79-113`) + handleLinkPhr (`L169-211`):
                       │     └── catch (`L200-207`): fakes registry provisioning + fires onSuccess!
                       └── Step "complete" (`L479-549`): displays & copies minted ABHA + @abdm PHR
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (`ShieldCheck`, `CheckCircle2`, `X`, `AlertCircle`, `RefreshCw`, `ArrowRight`, `Copy`, `Check`, `Sparkles`, `Search`, `AtSign`, `Fingerprint`).
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`).
- **Exposed Exports**: `AbhaCreationModalProps`, `export function AbhaCreationModal(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **State, Debounced Handle Check & API Handlers (lines 39–212)**:
   - Initializes editable demographic fields (`L40-43`), auto-suggests a dotted PHR handle from `patientName` (`L67-76`), runs a 350ms debounced availability lookup (`L79-113`), and executes `handleMintAbha` (`L124-166`) and `handleLinkPhr` (`L169-211`) — each containing `catch` simulation fallbacks.
2. **Stepper Dialog JSX (lines 213–554)**:
   - Renders a 3-step visual progress header (`L241-272`), inline demographic editors (`L286-332`), PHR availability & suggestion selector (`L364-476`), and credential summary copy card (`L479-549`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Registry Issuance & Authentic Verhoeff Checksums
- **Requirement**: Errors from `/abdm/m1/abha/create`, `/abdm/m1/phr/link`, and `/abdm/m1/phr/check-availability` must surface actionable errors via `setErrorMsg` and never mint fake `Math.random()` ABHA numbers marked `verhoeffValid: true` or emit `onSuccess`.
- **Implementation State**: Both mint (`L152-163`) and link (`L200-207`) fall into `catch` and commit unverified synthetic identities.

### 2. Invariant: Accessible Dialogs, Editable Empty Handles & Non-PII Defaults
- **Requirement**: Modal container (`L214`) requires `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` dismissal; `<label htmlFor>` links for form fields (`L293-330`, `L381`); empty demographic defaults (`""`); safe `navigator.clipboard?.writeText`; and seeding `phrHandle` once on open/mint rather than fighting user backspace (`L67-76`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-CREA-F01` | **S1** | `[SEC]` | `AbhaCreationModal.tsx:98-106,152-163,196-207` | Credential issuance bypass: failed `/abha/create` (`L152-163`) synthesizes a `Math.random()` ABHA number falsely labeled `verhoeffValid: true`, and failed `/phr/link` (`L200-207`) marks registration complete and fires `onSuccess`. |
| `FE-PAT-CREA-F02` | **S2** | `[CORR]` | `AbhaCreationModal.tsx:33-36,67-76,118,289` | Default props populate hardcoded PII (`"Arun Patel"`, `"1990-06-04"`, `"+91 98765 43210"`); `"Aadhaar Verified"` badge (`L289`) stays active even when user edits demographics; `useEffect` (`L67-76`) re-fills `phrHandle` if user deletes it; `navigator.clipboard.writeText` (`L118`) is unguarded. |
| `FE-PAT-CREA-F03` | **S2** | `[A11Y]` | `AbhaCreationModal.tsx:214,231,293-330,381-397` | Modal backdrop (`L214`) omits `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` close; close `<button>` (`L231`) omits `aria-label`; form labels omit `htmlFor`/`id` bindings. |
| `FE-PAT-CREA-F04` | **S3** | `[QUAL]` | `AbhaCreationModal.tsx:14,152,196` | Retains unused `Search` import (`L14`) and `err: any` catch parameters (`L152`, `L196`). |
| `FE-PAT-CREA-F05` | **S4** | `[DOC]` | `AbhaCreationModal.tsx:79-113,240-272,392` | Clean 350ms debounced PHR lookup cleanup, explicit `type="button"` actions, and handle character sanitization (`L392`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Mint/Availability/Link Errors (`FE-PAT-CREA-F01`, `FE-PAT-CREA-F04`)
```diff
--- a/frontend/src/components/patient/AbhaCreationModal.tsx
+++ b/frontend/src/components/patient/AbhaCreationModal.tsx
@@ -11,7 +11,6 @@ import {
   Copy,
   Check,
   Sparkles,
-  Search,
   AtSign,
   Fingerprint
 } from "lucide-react";
@@ -95,15 +94,10 @@ export function AbhaCreationModal({
             suggestions: json.data.suggested_alternatives || [],
           });
         }
       } catch {
-        // Fallback simulated check if backend offline
-        const cleanHandle = phrHandle.trim().toLowerCase().replace(/@.*$/, "");
-        const isReserved = ["admin", "root", "nha", "abdm", "gov"].includes(cleanHandle);
-        setPhrStatus({
-          isAvailable: !isReserved && cleanHandle.length >= 3,
-          reason: isReserved ? "Reserved keyword" : undefined,
-          suggestions: isReserved ? [`${cleanHandle}.102`, `${cleanHandle}.2026`, `${cleanHandle}.in`] : [],
-        });
+        setPhrStatus(null);
+        setErrorMsg("Unable to verify PHR handle availability against the ABDM gateway.");
       } finally {
         setCheckingPhr(false);
       }
@@ -149,17 +143,8 @@ export function AbhaCreationModal({
       });
       setStep("phr");
-    } catch (err: any) {
-      // Local fallback generation for testing
-      const simRaw = "91" + Math.floor(100000000000 + Math.random() * 900000000000).toString().slice(0, 12);
-      const formatted = `${simRaw.slice(0, 2)}-${simRaw.slice(2, 6)}-${simRaw.slice(6, 10)}-${simRaw.slice(10, 14)}`;
-      setMintedAbha({
-        abhaNumber: formatted,
-        rawDigits: simRaw,
-        verhoeffValid: true,
-        authMethod: "direct_otp",
-      });
-      setStep("phr");
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Failed to generate ABHA Number.");
     } finally {
       setLoading(false);
     }
@@ -193,18 +180,8 @@ export function AbhaCreationModal({
       onSuccess?.({
         abhaNumber: mintedAbha.abhaNumber,
         phrAddress: data.data.phr_address,
       });
-    } catch (err: any) {
-      if (err.message && err.message.includes("already registered")) {
-        setErrorMsg(err.message);
-      } else {
-        // Fallback for simulation
-        setLinkedPhr(fullAddress);
-        setStep("complete");
-        onSuccess?.({
-          abhaNumber: mintedAbha.abhaNumber,
-          phrAddress: fullAddress,
-        });
-      }
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Failed to link @abdm PHR address.");
     } finally {
       setLoading(false);
     }
```

### Patch 2: Remove Hardcoded PII Defaults & Add Dialog ARIA (`FE-PAT-CREA-F02`, `FE-PAT-CREA-F03`)
```diff
--- a/frontend/src/components/patient/AbhaCreationModal.tsx
+++ b/frontend/src/components/patient/AbhaCreationModal.tsx
@@ -30,10 +30,10 @@ export interface AbhaCreationModalProps {
 export function AbhaCreationModal({
   isOpen,
   onClose,
-  defaultPatientName = "Arun Patel",
-  defaultGender = "M",
-  defaultDob = "1990-06-04",
-  defaultMobile = "+91 98765 43210",
+  defaultPatientName = "",
+  defaultGender = "M",
+  defaultDob = "",
+  defaultMobile = "",
   onSuccess,
 }: AbhaCreationModalProps) {
@@ -211,7 +211,7 @@ export function AbhaCreationModal({
   };
 
   return (
-    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in">
+    <div role="dialog" aria-modal="true" aria-label="ABHA Identification and PHR Handle Setup" onKeyDown={(e) => e.key === "Escape" && onClose()} className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in">
       <div className="relative w-full max-w-lg bg-white rounded-[8px] border border-[#e5e7eb] shadow-xl overflow-hidden">
@@ -229,6 +229,7 @@ export function AbhaCreationModal({
           <button
             type="button"
             onClick={onClose}
+            aria-label="Close ABHA creation modal"
             className="p-1 rounded-[6px] text-[#6b7280] hover:text-[#111827] hover:bg-[#f3f4f6] transition-colors"
           >
```
