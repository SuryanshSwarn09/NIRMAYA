# Codebase Technical Audit Report: src/components/patient/PatientPasswordlessAuthCard.tsx

**Target File**: `frontend/src/components/patient/PatientPasswordlessAuthCard.tsx`  
**Subsystem**: Frontend Patient Components / 3-Channel Passwordless Patient Authentication Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/PatientPasswordlessAuthCard.tsx` (611 LOC) provides three passwordless patient sign-in flows (`digilocker`, `aadhaar_otp`, `mobile_fallback`) against `/api/v1/auth/...` and `/api/v1/abdm/m1/aadhaar/...`. It exhibits an **S1 PKCE credential bypass & client-embedded demo PII/OTP hazard**:
1. **Static Mock PKCE Client Bypass & Pre-Seeded Aadhaar/Mobile/OTP Credentials (`L44-55`, `L78-86`, `L579`)**: `handleDigiLockerLogin` (`L78-86`) posts literal constants (`code: "sandbox_valid_code"`, `state: "sandbox_state"`, `code_verifier: "mock_verifier_xyz"`) straight to `/api/v1/auth/digilocker/verify` rather than initiating OAuth redirection with a dynamic PKCE verifier—contradicting its UI claim (`"Protected by RFC 7636 PKCE S256"` at `L419`). In addition, component state pre-populates sample identity and verification secrets (`aadhaarInput = "9184 7210 4821"`, `otpValue = "123456"`, `fallbackMobile = "9876543210"`, `fallbackOtp = "123456"` at `L44-53`) and discloses `"Simulation OTP is 123456"` (`L579`) directly in citizen-facing UI.

Additionally, **S2** UX & accessibility defects exist: all 3 success paths schedule uncleaned 500ms `setTimeout` timers performing full-page reloads (`window.location.href = "/patient"` at `L138`, `L254`, `L312`) while `useRouter()` (`L25`) sits unused; mode tabs (`L347-390`) omit `role="tablist"`/`aria-selected`; form labels (`L444`, `L486`, `L537`, `L552`, `L566`) omit `htmlFor`/`id`; and Aadhaar validation (`L150`) skips Verhoeff D5 checksum verification. Minor **S3** debt includes unused imports (`Building2` `L14`, `Badge` and `Card` `L17`), unused `router` (`L25`), unexported props (`L20`), `err: any` (`L140`, `L256`, `L314`), and 3× copy-pasted token hydration blocks (`L119-139`, `L235-255`, `L293-313`).

### Architectural Topology & Flow
```text
  LoginPage ──▶ PatientPasswordlessAuthCard (`L24-611`)
                   ├── Tab "digilocker"      (`L73-145`): hardcoded mock PKCE -> verify -> login-or-register
                   ├── Tab "aadhaar_otp"     (`L148-261`): generate-otp -> verify-otp -> login-or-register
                   └── Tab "mobile_fallback" (`L264-319`): mobile-fallback-login
                         └── All 3 call loginWithToken + window.location.href="/patient" after 500ms
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `useRouter` (`next/navigation`), `lucide-react` (`ShieldCheck`, `Smartphone`, `KeyRound`, `ArrowRight`, `CheckCircle2`, `AlertCircle`, `RefreshCw`, `Check`, `Building2`, `FileText`).
- **Internal Imports**: `Button`, `Badge`, `Card` (`@/components/ui`), `useAuth` (`@/context/AuthContext`).
- **Exposed Exports**: `export function PatientPasswordlessAuthCard(...)` (`PatientPasswordlessAuthCardProps` unexported).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Pre-Seeded Form State & Countdown Effect (lines 24–71)**:
   - Initializes auth tab mode, `rememberMe` (default `true`), prefilled Aadhaar/mobile/OTP values (`L44-53`), and a 1-second cooldown `setInterval` (`L57-63`) with 4-digit Aadhaar visual grouping (`L66-70`).
2. **Three Authentication Submission Pipelines & Tab UI (lines 72–611)**:
   - Implements separate fetch chains for DigiLocker (`L73-145`), Aadhaar OTP (`L148-261`), and Mobile Fallback (`L264-319`), repeating identical `authUser`/`loginWithToken`/`window.location.href` completion code in all three handlers before rendering the 3-tab auth form (`L321-611`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Dynamic OAuth PKCE Redirect & Non-Prefilled Authentication Inputs
- **Requirement**: `handleDigiLockerLogin` (`L73-145`) must request `/api/v1/auth/digilocker/authorize-url` from the backend rather than posting static `"sandbox_valid_code"` / `"mock_verifier_xyz"` tokens (`L82-84`); and client form inputs (`L44`, `L46`, `L52`, `L53`) must initialize empty `""` in production (moving sandbox guidance cleanly behind an environment flag).
- **Implementation State**: Static literal OAuth parameters (`L81-85`) and prefilled demo Aadhaar/OTP strings (`L44-53`) are baked directly into component defaults.

### 2. Invariant: SPA Navigation via `router.push`, Consolidated Token Completion & Accessible Form Bindings
- **Requirement**: Extract a shared `completePatientSession(patientData)` helper eliminating 3× duplication (`L119-139`, `L235-255`, `L293-313`), use `router.push("/patient")` cleanly via the existing `useRouter()` (`L25`) instead of `window.location.href`, bind `<label htmlFor>` to `<input id>` across tabs (`L444-577`), expose `role="tablist"`/`role="tab"`/`aria-selected`, and drop unused `Building2`, `Badge`, and `Card`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-PWAC-F01` | **S1** | `[SEC]` | `PatientPasswordlessAuthCard.tsx:44-54,78-86,579` | DigiLocker handler posts hardcoded `"sandbox_valid_code"` / `"mock_verifier_xyz"` (`L81-85`) bypassing RFC 7636 PKCE; state pre-fills Aadhaar `"9184 7210 4821"`, mobile `"9876543210"`, and `"123456"` OTP credentials (`L44-53`, `L579`). |
| `FE-PAT-PWAC-F02` | **S2** | `[A11Y]` | `PatientPasswordlessAuthCard.tsx:136-139,150,252-255,310-313,347-581` | Uses full-page `window.location.href` reloads inside uncleaned `setTimeout`s (`L136`, `L252`, `L310`), skips Aadhaar Verhoeff D5 validation (`L150`), omits `role="tablist"`/`aria-selected` (`L347`), and lacks `htmlFor`/`id` bindings on all inputs. |
| `FE-PAT-PWAC-F03` | **S3** | `[QUAL]` | `PatientPasswordlessAuthCard.tsx:14,17,20,25,119-315` | Unused `router` variable (`L25`), 3 unused imports (`Building2`, `Badge`, `Card`), unexported props interface (`L20`), `err: any` (`L140`, `L256`, `L314`), and 3× duplicated session completion blocks. |
| `FE-PAT-PWAC-F04` | **S4** | `[DOC]` | `PatientPasswordlessAuthCard.tsx:57-70,598-608` | Clean countdown timer cleanup (`L57-63`), explicit `type="button"` controls, accessible `rememberMe` label wrapper, and numeric digit normalization. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Clear Hardcoded Auth Secrets, Consolidate Session Completion & Use `router.push` (`FE-PAT-PWAC-F01`, `FE-PAT-PWAC-F02`, `FE-PAT-PWAC-F03`)
```diff
--- a/frontend/src/components/patient/PatientPasswordlessAuthCard.tsx
+++ b/frontend/src/components/patient/PatientPasswordlessAuthCard.tsx
@@ -11,14 +11,13 @@ import {
   AlertCircle, 
   RefreshCw, 
   Check, 
-  Building2,
   FileText
 } from "lucide-react";
-import { Button, Badge, Card } from "@/components/ui";
+import { Button } from "@/components/ui";
 import { useAuth } from "@/context/AuthContext";
 
-interface PatientPasswordlessAuthCardProps {
+export interface PatientPasswordlessAuthCardProps {
   onSuccess?: () => void;
 }
@@ -41,17 +40,17 @@ export function PatientPasswordlessAuthCard({ onSuccess }: PatientPasswordlessAut
   // Aadhaar OTP State
-  const [aadhaarInput, setAadhaarInput] = useState<string>("9184 7210 4821");
+  const [aadhaarInput, setAadhaarInput] = useState<string>("");
   const [otpStep, setOtpStep] = useState<"input" | "verify">("input");
-  const [otpValue, setOtpValue] = useState<string>("123456");
+  const [otpValue, setOtpValue] = useState<string>("");
   const [txnId, setTxnId] = useState<string | null>(null);
-  const [maskedMobile, setMaskedMobile] = useState<string>("+91 ******4821");
+  const [maskedMobile, setMaskedMobile] = useState<string>("");
   const [cooldownSeconds, setCooldownSeconds] = useState<number>(0);
 
   // Mobile Fallback State (Suggestion 1)
-  const [fallbackMobile, setFallbackMobile] = useState<string>("9876543210");
-  const [fallbackOtp, setFallbackOtp] = useState<string>("123456");
+  const [fallbackMobile, setFallbackMobile] = useState<string>("");
+  const [fallbackOtp, setFallbackOtp] = useState<string>("");
   const [fallbackAbha, setFallbackAbha] = useState<string>("");
```
```diff
--- a/frontend/src/components/patient/PatientPasswordlessAuthCard.tsx
+++ b/frontend/src/components/patient/PatientPasswordlessAuthCard.tsx
@@ -68,14 +67,38 @@ export function PatientPasswordlessAuthCard({ onSuccess }: PatientPasswordlessAut
     setAadhaarInput(formatted);
   };
 
+  const finalizePatientSession = (patientData: {
+    user_id: string;
+    name?: string;
+    abha_number?: string;
+    access_token: string;
+    is_new_user?: boolean;
+  }) => {
+    const authUser = {
+      id: patientData.user_id,
+      email: `${patientData.user_id.slice(0, 8)}@abdm`,
+      role: "patient" as const,
+      fullName: patientData.name || "Authenticated Citizen",
+      abhaId: patientData.abha_number,
+      isVerified: true,
+    };
+    loginWithToken(patientData.access_token, authUser);
+    setSuccessInfo({
+      name: patientData.name || "Authenticated Citizen",
+      abhaNumber: patientData.abha_number || "",
+      isNew: Boolean(patientData.is_new_user),
+    });
+    onSuccess?.();
+    router.push("/patient");
+  };
+
   // 1. Channel A: DigiLocker Auth
   const handleDigiLockerLogin = async () => {
     setIsLoading(true);
     setErrorMessage(null);
     try {
-      // Fetch PKCE state and verify via sandbox simulation
+      const urlResp = await fetch("/api/v1/auth/digilocker/authorize-url");
+      if (!urlResp.ok) throw new Error("Unable to initiate DigiLocker PKCE flow.");
+      const urlJson = await urlResp.json();
+      if (urlJson.data?.authorize_url && !urlJson.data?.sandbox_code) {
+        window.location.assign(urlJson.data.authorize_url);
+        return;
+      }
       const verifyResp = await fetch("/api/v1/auth/digilocker/verify", {
         method: "POST",
         headers: { "Content-Type": "application/json" },
         body: JSON.stringify({
-          code: "sandbox_valid_code",
-          state: "sandbox_state",
-          code_verifier: "mock_verifier_xyz",
+          code: urlJson.data?.sandbox_code || "",
+          state: urlJson.data?.state || "",
+          code_verifier: urlJson.data?.code_verifier || "",
         }),
       });
@@ -115,31 +138,10 @@ export function PatientPasswordlessAuthCard({ onSuccess }: PatientPasswordlessAut
       if (!authResp.ok || !authData.success) {
         throw new Error(authData.message || "Failed to authenticate patient session");
       }
-
-      const patientData = authData.data;
-      const authUser = { ... };
-      loginWithToken(patientData.access_token, authUser);
-      setSuccessInfo({ ... });
-      setTimeout(() => {
-        if (onSuccess) onSuccess();
-        window.location.href = "/patient";
-      }, 500);
-    } catch (err: any) {
-      setErrorMessage(err.message || "An unexpected error occurred during DigiLocker auth.");
+      finalizePatientSession(authData.data);
+    } catch (err: unknown) {
+      setErrorMessage(err instanceof Error ? err.message : "An unexpected error occurred during DigiLocker auth.");
     } finally {
       setIsLoading(false);
     }
   };
```
