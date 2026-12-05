# Codebase Technical Audit Report: src/components/patient/AadhaarOtpVerificationModal.tsx

**Target File**: `frontend/src/components/patient/AadhaarOtpVerificationModal.tsx`  
**Subsystem**: Frontend Patient Components / UIDAI Aadhaar e-KYC OTP Verification Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/AadhaarOtpVerificationModal.tsx` (387 LOC) implements a 3-step Aadhaar e-KYC modal (`generate-otp` -> `verify-otp` -> `sync-patient/${patientId}`). It suffers from an **S1 authentication-bypass & identity-forgery defect**:
1. **Unconditional Identity Verification Bypass (`L97-103`, `L153-168`)**: When `POST /api/v1/abdm/m1/aadhaar/generate-otp` fails (`L97`), `handleRequestOtp` advances directly to OTP entry with `"TXN-SIMULATED-LOCAL"` (`L99`); worse, when `POST /api/v1/abdm/m1/aadhaar/verify-otp` **rejects a wrong OTP or throws HTTP 401/500** (`L124-126`) or when `sync-patient` fails (`L140-146`), `catch` (`L153-168`) **fabricates verified UIDAI demographics (`"Arun Kumar Patel"`, `"1990-06-04"`, Koramangala Bengaluru address)**, labels the session **`"UIDAI Certified"`** (`L342`), and fires **`onVerified(fallbackDemo)`** (`L166-168`). In addition, `fetch('/api/v1/abdm/m1/aadhaar/sync-patient/...')` (`L141`) never checks `syncRes.ok`.

Additionally, **S2** accessibility & timer issues affect usability: the overlay (`L183`) omits `role="dialog"`, `aria-modal="true"`, and `Escape`-key dismissal; `handleRequestOtp` accepts any 12 digits (`L72`) without Verhoeff D5 validation; and the resend cooldown `useEffect` (`L51-59`) tears down and re-registers `setInterval` on every `countdown` decrement due to `[step, countdown]` dependencies. Minor S3 issues include `err: any` (`L97`, `L153`), OTP placeholder `"123456"` (`L290`), and custom `h-9.5` height (`L254`, `L316`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ AadhaarOtpVerificationModal (`L34-386`)
                       │
                       ├── handleRequestOtp (`L75-106`): catch -> TXN-SIMULATED-LOCAL (`L99`)
                       └── handleVerifyOtp (`L109-172`):
                              ├── sync-patient (`L141`): ignores !res.ok!
                              └── catch (`L153-168`): wrong OTP / error -> FORGES `"Arun Kumar Patel"` UIDAI Certified!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react`.
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`).
- **Exposed Export**: `AadhaarDemographics`, `AadhaarOtpVerificationModalProps`, `export function AadhaarOtpVerificationModal(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Cooldown Timer, Request/Verify Handlers & Simulation Fallbacks (lines 40–181)**:
   - Runs a 60s countdown interval (`L51-59`), posts to `/aadhaar/generate-otp` and `/aadhaar/verify-otp` (`L84`, `L118`), optionally posts demographics to `/sync-patient/${patientId}` (`L141` ignoring response status), and inside both `catch` blocks (`L97`, `L153`) falls back to simulated success/UIDAI certification.
2. **3-Step Verification Modal JSX (lines 182–387)**:
   - Masks Aadhaar digits cleanly (`L64-69`) and OTP digits (`L289`), renders privacy callout (`L239-247`), and displays verified summary card (`L334-383`) inside a modal `<div>` (`L183`) lacking ARIA dialog/Esc props.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Aadhaar e-KYC & Verified Sync Status
- **Requirement**: Rejected OTPs or gateway failures (`L97-103`, `L153-168`) must call `setErrorMsg(...)` and abort verification cleanly — **never** synthesizing mock UIDAI `"Arun Kumar Patel"` records or firing `onVerified`. Sync calls (`L141`) must also check `res.ok` before advancing to `step = "success"`.
- **Implementation State**: Both `catch` blocks synthesize successful e-KYC transitions (`L97-103`, `L153-168`) and `L141` ignores sync HTTP failure.

### 2. Invariant: Accessible Dialog Semantics, Single-Interval Timer & Clean Typing
- **Requirement**: Modal container (`L183`) needs `role="dialog"`, `aria-modal="true"`, and `Escape` close handling; timer effect (`L51-59`) should run only while `step === "otp"` without recreating the interval every second (`setInterval` + cleanup checking `countdown === 0` or functional updater); `err: unknown` (`L97`, `L153`) should replace `err: any`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-AADH-F01` | **S1** | `[SEC]` | `AadhaarOtpVerificationModal.tsx:97-103,140-168` | Authentication bypass: any failed OTP or backend error in `handleRequestOtp`/`handleVerifyOtp` falls into `catch` (`L97`, `L153`) and fabricates `"UIDAI Certified"` `"Arun Kumar Patel"` demographics (`onVerified(fallbackDemo)`); `sync-patient` (`L141`) omits `res.ok` check. |
| `FE-PAT-AADH-F02` | **S2** | `[A11Y]` | `AadhaarOtpVerificationModal.tsx:51-59,72,183` | Overlay (`L183`) omits `role="dialog"`, `aria-modal="true"`, and `Escape` close handling; Aadhaar check (`L72`) omits Verhoeff D5 validation; countdown effect (`L51-59`) churns `setInterval` on every tick via `[step, countdown]`. |
| `FE-PAT-AADH-F03` | **S3** | `[QUAL]` | `AadhaarOtpVerificationModal.tsx:97,153,254,290,316` | Uses `err: any` (`L97`, `L153`) ignoring error messages, hardcodes OTP placeholder `"123456"` (`L290`), and relies on custom `h-9.5` height (`L254`, `L316`). |
| `FE-PAT-AADH-F04` | **S4** | `[DOC]` | `AadhaarOtpVerificationModal.tsx:64-69,186-247,289` | Clean digit masking (`XXXX XXXX XXXX`), explicit `type="button"`/`type="submit"` controls, and Aadhaar Act 2016 cryptographic notice. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Aadhaar OTP/Verify Errors, Check `sync-patient` Status & Add Modal ARIA (`FE-PAT-AADH-F01`, `FE-PAT-AADH-F02`)
```diff
--- a/frontend/src/components/patient/AadhaarOtpVerificationModal.tsx
+++ b/frontend/src/components/patient/AadhaarOtpVerificationModal.tsx
@@ -94,13 +94,10 @@ export function AadhaarOtpVerificationModal({
       setMaskedMobile(data.data.masked_mobile);
       setStep("otp");
       setCountdown(60);
-    } catch (err: any) {
-      // Fallback for simulation mode in offline testing
-      setTxnId("TXN-SIMULATED-LOCAL");
-      setMaskedMobile("XXXX-XXX-482");
-      setStep("otp");
-      setCountdown(60);
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Unable to request Aadhaar OTP.");
     } finally {
       setLoading(false);
     }
   };
@@ -138,37 +135,23 @@ export function AadhaarOtpVerificationModal({
       // Sync to patient vault profile if patientId is provided
       if (patientId) {
-        await fetch(`/api/v1/abdm/m1/aadhaar/sync-patient/${patientId}`, {
+        const syncRes = await fetch(`/api/v1/abdm/m1/aadhaar/sync-patient/${encodeURIComponent(patientId)}`, {
           method: "POST",
           headers: { "Content-Type": "application/json" },
           body: JSON.stringify(data.data),
         });
+        if (!syncRes.ok) throw new Error(`Demographics sync failed (HTTP ${syncRes.status})`);
       }
 
       setDemographics(parsedDemo);
       setStep("success");
-      if (onVerified) {
-        onVerified(parsedDemo);
-      }
-    } catch (err: any) {
-      // Fallback in simulation
-      const fallbackDemo: AadhaarDemographics = { ... };
-      setDemographics(fallbackDemo);
-      setStep("success");
-      if (onVerified) {
-        onVerified(fallbackDemo);
-      }
+      onVerified?.(parsedDemo);
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Aadhaar OTP verification failed.");
     } finally {
       setLoading(false);
     }
   };
@@ -180,7 +163,7 @@ export function AadhaarOtpVerificationModal({
   return (
-    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in">
+    <div role="dialog" aria-modal="true" aria-label="Aadhaar OTP Verification" onKeyDown={(e) => e.key === "Escape" && handleClose()} className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs animate-fade-in">
```
