# Codebase Technical Audit Report: src/components/gateway/UniversalNationalGatewayCard.tsx

**Target File**: `frontend/src/components/gateway/UniversalNationalGatewayCard.tsx`  
**Subsystem**: Frontend Gateway Components / Multi-Modal Citizen, Clinical & Emergency SSO Login Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/gateway/UniversalNationalGatewayCard.tsx` (886 LOC) provides NIRMAYA's 4-portal authentication entry (`Citizen` across Aadhaar OTP, DigiLocker, Mobile OTP, Emergency BTG; `Doctor`; `Diagnostic`; `Pharmacy`) wired via defensive `postGateway` fetches (`L102-141`). While `postGateway` properly enforces `Content-Type: application/json` validation (`L117-129`) and HTTP 429 rate-limit feedback, the component contains **two S1 security/authorization defects**:
1. **Hardcoded Sandbox OTP/Aadhaar/PKCE & Trauma Credentials (`L57-80`, `L233-241`)**: Pre-populates sensitive auth forms (`aadhaarInput = "9184 7210 4821"`, `aadhaarOtp = "123456"`, `mobileOtp = "123456"`, `mobileNumber = "9876543210"`, `abhaHandle = "pooja.sharma@abdm"`, `IN-DL-AIIMS-001`, `HPR-9921-DR`, `TRAUMA-2026-DEL-894`), and **`handleDigiLockerKyc` (`L233-241`) submits static OAuth/PKCE secrets** (`code: "sandbox_auth_code_dl"`, `state: "sandbox_state_csrf"`, `code_verifier: "pkce_verifier_demo"`) directly to `/api/v1/gateway/auth/digilocker/verify` instead of a real dynamic PKCE OAuth authorization flow.
2. **Broken Pharmacy Role Mapping (`L304`, `L872`)**: `handleProSubmit` (`L304`) maps `activeRole === "pharmacy"` to **`targetRole = "patient"`** (and the Pharmacy 1-click demo button at `L872` calls `handleDemoSignIn("patient")`), misrouting pharmacy dispensary logins into the citizen patient vault instead of a staff/pharmacy context.

Additional **S2** issues include unused `useRouter()` (`L39`) alongside destructive `window.location.href` hard reloads (`L177`, `L308`, `L319`), missing password non-empty check in `handleProSubmit` (`L299`), non-numeric OTP/mobile slicing (`L585`, `L653`, `L664` without `\D` stripping), and uneditable hidden BTG `emergencyTriage`/`tamperAttestation` state (`L77-78`, `L284-285`). Five unused imports (`Image` `L4`, `Building2` `L21`, `Clock` `L22`, `Card` `L24`, `DEMO_PERSONAS` `L25`) and unused `authLoading` (`L40`) remain.

### Architectural Topology & Flow
```text
  LoginPage ──▶ UniversalNationalGatewayCard (`L35-885`)
                   │
                   ├── Citizen Channels (`L57-80`, `L180-294`):
                   │      ├── Aadhaar / Mobile OTP: pre-filled `"123456"` (`L60`, `L69`)
                   │      └── DigiLocker (`L233-241`): hardcoded `sandbox_auth_code_dl` & `pkce_verifier_demo`!
                   └── Professional Portals (`L297-321`, `L872`):
                          └── `activeRole === "pharmacy"` mapped to `"patient"` (`L304`, `L872`)!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `Image` (`next/image`, unused `L4`), `useRouter` (`next/navigation`, unused `L39`), `lucide-react` (unused: `Building2` `L21`, `Clock` `L22`).
- **Internal Imports**: `Button`, `Badge`, `Card` (unused `L24`), `useAuth`, `DEMO_PERSONAS` (unused `L25`), `getPortalRouteForRole`, `UserRole`.
- **Exposed Export**: `NationalRole`, `CitizenAuthChannel`, `export function UniversalNationalGatewayCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Pre-Seeded Credentials, Gateway Fetcher & Channel Handlers (lines 42–321)**:
   - Pre-populates citizen Aadhaar/OTP/mobile defaults (`L57-80`), cleans the OTP resend cooldown timer properly (`L87-93`), parses gateway JSON safely (`postGateway` `L102-141`), posts static DigiLocker PKCE values (`L233-241`), maps `"pharmacy"` logins to `"patient"` (`L304`, `L872`), and reloads via `window.location.href` (`L177`, `L308`, `L319`).
2. **4-Role Segmented UI & Emergency BTG Forms (lines 323–886)**:
   - Renders tricolor header + helplines, role/channel toggles with `type="button"` (`L357-515`), citizen identity forms (`L517-783`), and professional login / evaluator shortcuts (`L785-880`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Zero Pre-Seeded Auth Secrets, Real DigiLocker PKCE & Accurate Role Routing
- **Requirement**: OTP and Aadhaar/mobile fields (`L57-70`) must initialize empty (`""`) in production, DigiLocker e-KYC (`L229-248`) must dynamically generate cryptographic `state` + `code_verifier` (`S256`) and redirect through the OAuth callback flow instead of posting static `"sandbox_auth_code_dl"` / `"pkce_verifier_demo"` tokens (`L236-238`), and `"pharmacy"` portal logins (`L304`, `L872`) must resolve to an authorized dispenser/staff role rather than `"patient"`.
- **Implementation State**: Pre-filled `"123456"` OTPs (`L60`, `L69`), hardcoded static PKCE payloads (`L236-238`), and `"pharmacy" -> "patient"` role confusion (`L304`, `L872`).

### 2. Invariant: SPA Navigation, Non-Empty Password Checks & Digit Input Filtering
- **Requirement**: Replace `window.location.href` reloads (`L177`, `L308`, `L319`) with `router.push` (`L39`), require non-empty `proPassword` alongside `proEmail` (`L299`), strip non-digits on `aadhaarOtp`/`mobileNumber`/`mobileOtp` (`L585`, `L653`, `L664`), expose `emergencyTriage` / `tamperAttestation` in UI or remove dead setters (`L77-78`), and prune 5 unused imports (`Image`, `Building2`, `Clock`, `Card`, `DEMO_PERSONAS`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-GW-CARD-F01` | **S1** | `[SEC]` | `UniversalNationalGatewayCard.tsx:57-80,233-241` | Pre-populates live auth inputs with hardcoded Aadhaar/OTP/mobile/BTG sandbox values (`"123456"`, `"9184 7210 4821"`) and in `handleDigiLockerKyc` (`L233-241`) submits static OAuth/PKCE secrets (`sandbox_auth_code_dl`, `sandbox_state_csrf`, `pkce_verifier_demo`) directly to the verification endpoint. |
| `FE-GW-CARD-F02` | **S1** | `[AUTH]` | `UniversalNationalGatewayCard.tsx:304,872` | Maps `"pharmacy"` portal authentication in `handleProSubmit` (`L304`) and Pharmacy Evaluator sign-in (`L872`) to `UserRole` `"patient"`, routing dispensary officers into citizen patient vaults. |
| `FE-GW-CARD-F03` | **S2** | `[REL]` | `UniversalNationalGatewayCard.tsx:39,77-78,177,299,308,319,585,653,664` | Uses destructive `window.location.href` full reloads instead of `router.push` (`L39` unused); omits `proPassword` check (`L299`), digit filtering on OTP/mobile (`L585`, `L653`, `L664`), and UI bindings for sent `emergencyTriage`/`tamperAttestation` fields (`L77-78`). |
| `FE-GW-CARD-F04` | **S3** | `[QUAL]` | `UniversalNationalGatewayCard.tsx:4,21-25,40` | Retains 5 unused imports (`Image` `L4`, `Building2` `L21`, `Clock` `L22`, `Card` `L24`, `DEMO_PERSONAS` `L25`) and unused destructured `authLoading` (`L40`). |
| `FE-GW-CARD-F05` | **S4** | `[DOC]` | `UniversalNationalGatewayCard.tsx:87-141,356-515` | Strong defensive `postGateway` Content-Type & HTTP 429 guardrails, clean timer unmount cleanup (`L87-93`), and accessible `type="button"` button discipline. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Hardcoded Sandbox OTP/PKCE Credentials, Fix SPA Routing & Guard Password/Digits (`FE-GW-CARD-F01`, `FE-GW-CARD-F02`, `FE-GW-CARD-F03`)
```diff
--- a/frontend/src/components/gateway/UniversalNationalGatewayCard.tsx
+++ b/frontend/src/components/gateway/UniversalNationalGatewayCard.tsx
@@ -57,20 +57,17 @@ export function UniversalNationalGatewayCard({
-  const [aadhaarInput, setAadhaarInput] = useState<string>("9184 7210 4821");
+  const [aadhaarInput, setAadhaarInput] = useState<string>("");
   const [aadhaarStep, setAadhaarStep] = useState<"challenge" | "verify">("challenge");
   const [aadhaarTxnId, setAadhaarTxnId] = useState<string | null>(null);
-  const [aadhaarOtp, setAadhaarOtp] = useState<string>("123456");
-  const [maskedMobile, setMaskedMobile] = useState<string>("+91 ******4821");
+  const [aadhaarOtp, setAadhaarOtp] = useState<string>("");
+  const [maskedMobile, setMaskedMobile] = useState<string>("");
   const [cooldown, setCooldown] = useState<number>(0);
 
-  const [mobileNumber, setMobileNumber] = useState<string>("9876543210");
-  const [mobileOtp, setMobileOtp] = useState<string>("123456");
-  const [abhaHandle, setAbhaHandle] = useState<string>("pooja.sharma@abdm");
+  const [mobileNumber, setMobileNumber] = useState<string>("");
+  const [mobileOtp, setMobileOtp] = useState<string>("");
+  const [abhaHandle, setAbhaHandle] = useState<string>("");
@@ -174,7 +171,7 @@ export function UniversalNationalGatewayCard({
     loginWithToken(sessionData.access_token, authUser);
     if (onSuccess) onSuccess();
-    window.location.href = getPortalRouteForRole(role);
+    router.push(getPortalRouteForRole(role));
   };
@@ -229,14 +226,11 @@ export function UniversalNationalGatewayCard({
   const handleDigiLockerKyc = async () => {
     setDigiLockerLoading(true);
     setErrorMessage(null);
     try {
-      const data = await postGateway<GatewaySessionData>("/api/v1/gateway/auth/digilocker/verify", {
-        code: "sandbox_auth_code_dl", state: "sandbox_state_csrf", code_verifier: "pkce_verifier_demo", remember_me: rememberMe,
-      });
-      establishGatewaySession(data.data, "patient");
+      const { authorize_url } = await (await fetch("/api/v1/gateway/auth/digilocker/authorize")).json();
+      window.location.assign(authorize_url);
     } catch (err: unknown) {
       setErrorMessage(err instanceof Error ? err.message : "DigiLocker error.");
     } finally {
       setDigiLockerLoading(false);
     }
   };
@@ -297,11 +291,11 @@ export function UniversalNationalGatewayCard({
   const handleProSubmit = async (e: React.FormEvent) => {
     e.preventDefault();
-    if (!proEmail) {
-      setErrorMessage("Please enter your registered credentials or license ID.");
+    if (!proEmail.trim() || !proPassword) {
+      setErrorMessage("Please enter both your registered identifier and password.");
       return;
     }
     setErrorMessage(null);
-    const targetRole: UserRole = activeRole === "doctor" ? "doctor" : activeRole === "lab" ? "lab" : "patient";
+    const targetRole: UserRole = activeRole === "doctor" ? "doctor" : "lab";
```
