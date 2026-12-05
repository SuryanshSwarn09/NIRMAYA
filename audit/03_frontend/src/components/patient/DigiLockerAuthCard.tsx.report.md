# Codebase Technical Audit Report: src/components/patient/DigiLockerAuthCard.tsx

**Target File**: `frontend/src/components/patient/DigiLockerAuthCard.tsx`  
**Subsystem**: Frontend Patient Components / DigiLocker OAuth PKCE & Aadhaar e-KYC Identity Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DigiLockerAuthCard.tsx` (305 LOC) orchestrates DigiLocker e-Aadhaar verification and falls back to `AadhaarOtpVerificationModal` for direct OTP onboarding. It exhibits an **S1 authentication & PKCE handshake bypass**:
1. **Hardcoded PKCE Client Bypass & Unconditional Identity Forgery (`L47-59`, `L91-153`)**: Instead of redirecting the citizen to `urlJson.data.authorize_url` with a random CSPRNG PKCE verifier, `handleDigiLockerConnect` (`L91-103`) sends a static literal `verifier = "mock_pkce_verifier_token"` (`L92`) and synthetic `code = "mock_code_${Date.now()}"` (`L99`) to `/api/v1/auth/digilocker/verify`. Worse, if `authorize-url` or `verify` returns `!res.ok` or throws a network error (`L87`, `L105`, `L137-153`), `catch` **swallows the error completely** (`errorMsg` at `L60` / `L185` is dead code for DigiLocker!), constructs `fallbackDemo` (`"Arun Kumar Patel"`, `"XXXX-XXXX-4821"`, `signature_valid: true`), stamps **"UIDAI X.509 Digital Signature Valid • Govt. Certified"** (`L224-226`), and invokes **`onVerificationComplete(fallbackDemo)`** (`L151-153`).

Additionally, **S2** bugs include silent swallowing of `/sync-patient/${patientId}` failures (`L125-129` omits `res.ok` check and `encodeURIComponent`) plus prefilling `"Arun Kumar Patel"` whenever `isVerified={true}` without `initialDemographics` (`L47-58`) or when fields are missing (`L111-120`). Minor **S3** debt includes unused imports (`CheckCircle2`, `FileText` at `L6`, `L10`) and `err: any` (`L137`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ DigiLockerAuthCard (`L37-305`)
                       ├── handleDigiLockerConnect (`L81-157`):
                       │     ├── mock PKCE code+verifier (`L92`, `L99`) -> /digilocker/verify
                       │     ├── sync-patient (`L125`): ignores !res.ok
                       │     └── catch (`L137-153`): FORGES "Arun Kumar Patel" Govt. Certified + fires onVerificationComplete!
                       └── Verify via Direct Aadhaar OTP (`L282-302`) -> AadhaarOtpVerificationModal
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (`ShieldCheck`, `CheckCircle2`, `Lock`, `ExternalLink`, `RefreshCw`, `FileText`, `Building`, `Check`, `Smartphone`).
- **Internal Imports**: `Badge`, `Button` (`@/components/ui`), `AadhaarOtpVerificationModal`, `AadhaarDemographics` (`./AadhaarOtpVerificationModal`).
- **Exposed Exports**: `DigiLockerDemographics`, `DigiLockerAuthCardProps`, `export function DigiLockerAuthCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Verification State & PKCE Handler (lines 37–158)**:
   - Initializes `verified` and `demographics` (defaulting to hardcoded `"Arun Kumar Patel"` when `isVerified && !initialDemographics` at `L47-58`), adapts modal OTP results (`L63-79`), and runs `handleDigiLockerConnect` (`L81-157`).
2. **Verified Profile & Unverified CTA Cards (lines 159–305)**:
   - Displays verified legal name, masked Aadhaar, DOB, gender, address, `"UIDAI X.509 Digital Signature Valid"` banner (`L192-244`), or unverified DigiLocker + Direct Aadhaar OTP actions (`L246-294`) wired to `AadhaarOtpVerificationModal` (`L297-302`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed DigiLocker OAuth PKCE & Verified Sync
- **Requirement**: `authorize-url` / `verify` failures (`L87-108`) must propagate to `setErrorMsg(...)` without forging `fallbackDemo` or invoking `onVerificationComplete`; callers must pass real OAuth redirect/callback parameters rather than `"mock_pkce_verifier_token"` (`L92`); and `sync-patient/${encodeURIComponent(patientId)}` (`L125`) must validate `syncRes.ok`.
- **Implementation State**: Both `!res.ok` errors fall through to `catch` (`L137-153`), minting `"Arun Kumar Patel"` as `"Govt. Certified"`.

### 2. Invariant: No Silent Demo PII Backfill on `isVerified` or Incomplete Responses
- **Requirement**: Avoid fabricating `"Arun Kumar Patel"` defaults in state initialization (`L47-58`) or partial API field mapping (`L111-120`); remove unused `CheckCircle2` (`L6`) and `FileText` (`L10`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DLOCK-F01` | **S1** | `[SEC]` | `DigiLockerAuthCard.tsx:81-156` | Auth & PKCE bypass: sends literal `"mock_pkce_verifier_token"` (`L92`) and `"mock_code_..."` (`L99`); any failure falls into `catch` (`L137-153`), forging `"Arun Kumar Patel"` `"UIDAI X.509 Digital Signature Valid • Govt. Certified"` and invoking `onVerificationComplete`. |
| `FE-PAT-DLOCK-F02` | **S2** | `[CORR]` | `DigiLockerAuthCard.tsx:47-58,111-130` | Hardcoded `"Arun Kumar Patel"` state/field fallback (`L47-58`, `L112-120`), unencoded `patientId` URL interpolation (`L125`), and missing `syncRes.ok` check (`L125-129`). |
| `FE-PAT-DLOCK-F03` | **S3** | `[QUAL]` | `DigiLockerAuthCard.tsx:6,10,60,137` | Retains unused `CheckCircle2` (`L6`) and `FileText` (`L10`) imports, `err: any` (`L137`), and dead `errorMsg` UI branch (`L185`) never populated by DigiLocker catch blocks. |
| `FE-PAT-DLOCK-F04` | **S4** | `[DOC]` | `DigiLockerAuthCard.tsx:230-292` | Explicit `type="button"` controls, clear Aadhaar-masking privacy copy, and modular reuse of `AadhaarOtpVerificationModal`. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on DigiLocker Errors, Verify `sync-patient` Status & Clean Unused Imports (`FE-PAT-DLOCK-F01`, `FE-PAT-DLOCK-F02`, `FE-PAT-DLOCK-F03`)
```diff
--- a/frontend/src/components/patient/DigiLockerAuthCard.tsx
+++ b/frontend/src/components/patient/DigiLockerAuthCard.tsx
@@ -3,11 +3,9 @@
 import React, { useState } from "react";
 import {
   ShieldCheck,
-  CheckCircle2,
   Lock,
   ExternalLink,
   RefreshCw,
-  FileText,
   Building,
   Check,
   Smartphone,
@@ -43,19 +41,7 @@ export function DigiLockerAuthCard({
   const [verified, setVerified] = useState<boolean>(isVerified || !!initialDemographics);
   const [loading, setLoading] = useState<boolean>(false);
-  const [demographics, setDemographics] = useState<DigiLockerDemographics | null>(
-    initialDemographics ||
-      (isVerified
-        ? {
-            name: "Arun Kumar Patel",
-            gender: "male",
-            date_of_birth: "1990-06-04",
-            masked_aadhaar: "XXXX-XXXX-4821",
-            formatted_address: "Flat 402, Shanti Heights, Koramangala 4th Block, Bengaluru, Karnataka 560034",
-            pincode: "560034",
-            state: "Karnataka",
-            signature_valid: true,
-          }
-        : null)
-  );
+  const [demographics, setDemographics] = useState<DigiLockerDemographics | null>(initialDemographics);
   const [errorMsg, setErrorMsg] = useState<string | null>(null);
   const [isAadhaarModalOpen, setIsAadhaarModalOpen] = useState<boolean>(false);
```
```diff
--- a/frontend/src/components/patient/DigiLockerAuthCard.tsx
+++ b/frontend/src/components/patient/DigiLockerAuthCard.tsx
@@ -88,7 +74,8 @@ export function DigiLockerAuthCard({
       const urlJson = await resUrl.json();
-      const state = urlJson.data?.state || "mock_state";
-      const verifier = "mock_pkce_verifier_token";
+      const authorizeUrl: string | undefined = urlJson.data?.authorize_url;
+      if (authorizeUrl && typeof window !== "undefined" && !urlJson.data?.sandbox_code) {
+        window.location.assign(authorizeUrl);
+        return;
+      }
 
       // 2. Perform verification exchange (sandbox/simulation mode)
       const resVerify = await fetch("/api/v1/auth/digilocker/verify", {
@@ -106,50 +93,31 @@ export function DigiLockerAuthCard({
       }
       const verifyJson = await resVerify.json();
       const demoData = verifyJson.data?.demographics;
+      if (!demoData?.name || !demoData?.masked_aadhaar) {
+        throw new Error("DigiLocker response missing verified identity demographics.");
+      }
 
       const formattedDemo: DigiLockerDemographics = {
-        name: demoData?.name || "Arun Kumar Patel",
-        gender: demoData?.gender || "male",
-        date_of_birth: demoData?.date_of_birth || "1990-06-04",
-        masked_aadhaar: demoData?.masked_aadhaar || "XXXX-XXXX-4821",
+        name: demoData.name,
+        gender: demoData.gender || "",
+        date_of_birth: demoData.date_of_birth || "",
+        masked_aadhaar: demoData.masked_aadhaar,
         photo_base64: demoData?.photo_base64 || null,
-        formatted_address: demoData?.address?.formatted_address || "Bengaluru Urban, Karnataka 560034",
-        pincode: demoData?.address?.pincode || "560034",
-        state: demoData?.address?.state || "Karnataka",
-        signature_valid: demoData?.signature_valid ?? true,
+        formatted_address: demoData?.address?.formatted_address || "",
+        pincode: demoData?.address?.pincode || null,
+        state: demoData?.address?.state || null,
+        signature_valid: Boolean(demoData?.signature_valid),
       };
 
       // 3. Optional sync to patient vault if patientId provided
       if (patientId) {
-        await fetch(`/api/v1/auth/digilocker/sync-patient/${patientId}`, {
+        const syncRes = await fetch(`/api/v1/auth/digilocker/sync-patient/${encodeURIComponent(patientId)}`, {
           method: "POST",
           headers: { "Content-Type": "application/json" },
           body: JSON.stringify(verifyJson.data),
         });
+        if (!syncRes.ok) throw new Error(`Patient DigiLocker sync failed (HTTP ${syncRes.status})`);
       }
 
       setDemographics(formattedDemo);
       setVerified(true);
       if (onVerificationComplete) {
         onVerificationComplete(formattedDemo);
       }
-    } catch (err: any) {
-      // Fallback for offline demo state if local API is unreachable directly
-      const fallbackDemo: DigiLockerDemographics = { ... };
-      setDemographics(fallbackDemo);
-      setVerified(true);
-      if (onVerificationComplete) {
-        onVerificationComplete(fallbackDemo);
-      }
+    } catch (err: unknown) {
+      setVerified(false);
+      setErrorMsg(err instanceof Error ? err.message : "DigiLocker identity verification failed.");
     } finally {
       setLoading(false);
     }
```
