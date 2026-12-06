# Codebase Technical Audit Report: src/context/AuthContext.tsx

**Target File**: `frontend/src/context/AuthContext.tsx`  
**Subsystem**: Frontend Context Providers / Session State, Demo Persona Auth & Edge Cookies  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/context/AuthContext.tsx` (233 LOC) manages client-side session state, token persistence across `localStorage` and `document.cookie` (`nirmaya_token`, `nirmaya_role`), demo personas (`DEMO_PERSONAS`), and role-portal routing (`getPortalRouteForRole`). It contains an **S1 authentication bypass & client-side privilege forgery vulnerability**:
1. **Unconditional Simulated-JWT Auth Bypass & Arbitrary Role Forgery (`L46-51`, `L121-198`)**:
   - `login(email, _password, roleHint)` (`L126-173`) ignores `_password`, requests a signed token from `/api/v1/auth/test-token` for any caller-chosen `roleHint` (`doctor`, `lab`, `admin`, `patient`), and—whenever the backend rejects or disables `/test-token` (HTTP 401/403/404/500)—its **`catch` block (`L158-170`) unconditionally succeeds** (`return true`), writing **`"simulated-jwt-token-active"`** (`L168`) and **`isVerified: true`** (`L166`) into state and cookies!
   - Identically, `loginAsDemoRole(role)` (`L175-198`) catches any backend denial (`L191-195`) and forges **`"simulated-jwt-role-${role}"`** for privileged personas (`admin-system-root`, `doc-ananya-sharma`).
   - Session tokens are stored in XSS-accessible `localStorage` (`L121-122`) and JS-written `document.cookie` (`L48-49`) omitting the `Secure` attribute.

Additionally, **S2** session-integrity issues exist (`L105-110`): `JSON.parse(storedUser)` hydrates any tampered `localStorage.nirmaya_user` object directly into `nirmaya_role` cookies without validating `role` membership (`patient|doctor|lab|admin`) or JWT `exp` claims. Minor **S3** debt includes bundling PII `DEMO_PERSONAS` into all builds (`L61-92`) and allocating an unmemoized provider `value` (`L210-220`).

### Architectural Topology & Flow
```text
  AppShell ──▶ AuthProvider (`L94-225`)
                  ├── restore (`L100-116`): localStorage -> setToken/setUser + JS document.cookie
                  ├── login (`L126-173`): POST /auth/test-token (catch -> "simulated-jwt-token-active", return true!)
                  └── loginAsDemoRole (`L175-198`): POST /auth/test-token (catch -> "simulated-jwt-role-${role}", return true!)
```

### Imports and Exports
- **External Imports**: `React`, `createContext`, `useContext`, `useState`, `useEffect`.
- **Internal Imports**: `apiClient` (`@/lib/api`).
- **Exposed Exports**: `UserRole`, `AuthUser`, `AuthContextType`, `getPortalRouteForRole`, `DEMO_PERSONAS`, `export function AuthProvider`, `export function useAuth`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Role Routing, Cookie Helpers & Preset Personas (lines 30–93)**:
   - Maps roles (`doctor`, `lab`, `admin`, `patient`) to Next.js App Router paths (`L30-41`), writes 24-hour `nirmaya_token` and `nirmaya_role` JS cookies (`L46-58`), and defines 4 static `DEMO_PERSONAS` (`L61-92`).
2. **Session Restore, Login & Logout Provider (lines 94–233)**:
   - Restores session on mount (`L100-116`), exposes `login`, `loginWithToken`, `loginAsDemoRole`, and `logout` (`L118-206`), and exports `useAuth()` consumer guard (`L227-233`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Authentication & Zero Forged `"simulated-jwt-*"` Tokens
- **Requirement**: `login` (`L158-170`) and `loginAsDemoRole` (`L191-195`) must call `logout()` / `return false` when backend authentication fails (`catch` must never return `true` or set `"simulated-jwt-*"` tokens!); real password sign-in must invoke an authenticated endpoint (`/api/v1/auth/login`) verifying credentials rather than discarding `_password` for `/test-token`; and cookies set on HTTPS origins must append `; Secure`.
- **Implementation State**: Both `catch` blocks synthesize fake JWT strings (`L168`, `L193`) and return `true`, and `L48-49` omit `; Secure`.

### 2. Invariant: Validated Session Hydration & Memoized Provider Callbacks
- **Requirement**: Validate restored `parsedUser?.role` (`["patient", "doctor", "lab", "admin"]`) and `parsedUser?.id` before restoring cookies (`L105-110`), clearing invalid/corrupted state; wrap context methods with `useCallback` and `useMemo`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CTX-AUTH-F01` | **S1** | `[SEC]` | `AuthContext.tsx:46-51,126-198` | Auth bypass: `login` ignores `_password` and posts `roleHint` to `/auth/test-token`; both `login` (`L158-170`) and `loginAsDemoRole` (`L191-195`) catch failures and return `true` with forged `"simulated-jwt-*"` tokens; tokens live in `localStorage` and non-`Secure`/`HttpOnly` cookies. |
| `FE-CTX-AUTH-F02` | **S2** | `[CORR]` | `AuthContext.tsx:48-49,105-110` | Hydrating `localStorage.nirmaya_user` (`L106`) trusts arbitrary mutated `role` strings without schema validation and sets `document.cookie` without `; Secure` when on HTTPS. |
| `FE-CTX-AUTH-F03` | **S3** | `[QUAL]` | `AuthContext.tsx:61-92,210-220` | Bundles hardcoded `DEMO_PERSONAS` PII constants unconditionally and reconstructs context value/functions on every render. |
| `FE-CTX-AUTH-F04` | **S4** | `[DOC]` | `AuthContext.tsx:30-41,227-233` | Clean `getPortalRouteForRole` switch helper and strict `useAuth()` context boundary assertion. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Auth Errors, Validate Restored Role & Harden HTTPS Cookies (`FE-CTX-AUTH-F01`, `FE-CTX-AUTH-F02`)
```diff
--- a/frontend/src/context/AuthContext.tsx
+++ b/frontend/src/context/AuthContext.tsx
@@ -45,13 +45,15 @@ const AuthContext = createContext<AuthContextType | undefined>(undefined);
 // Helper to set cookies for Next.js Edge Middleware
 function setAuthCookies(token: string, role: string) {
   if (typeof document !== "undefined") {
-    document.cookie = `nirmaya_token=${token}; path=/; max-age=86400; SameSite=Lax`;
-    document.cookie = `nirmaya_role=${role}; path=/; max-age=86400; SameSite=Lax`;
+    const secureAttr = typeof window !== "undefined" && window.location.protocol === "https:" ? "; Secure" : "";
+    document.cookie = `nirmaya_token=${encodeURIComponent(token)}; path=/; max-age=86400; SameSite=Lax${secureAttr}`;
+    document.cookie = `nirmaya_role=${encodeURIComponent(role)}; path=/; max-age=86400; SameSite=Lax${secureAttr}`;
   }
 }
+const VALID_ROLES = new Set<UserRole>(["patient", "doctor", "lab", "admin"]);
 
 function clearAuthCookies() {
   if (typeof document !== "undefined") {
@@ -102,11 +104,15 @@ export function AuthProvider({ children }: { children: React.ReactNode }) {
       const storedToken = localStorage.getItem("nirmaya_token");
       const storedUser = localStorage.getItem("nirmaya_user");
 
       if (storedToken && storedUser) {
         const parsedUser = JSON.parse(storedUser) as AuthUser;
-        setToken(storedToken);
-        setUser(parsedUser);
-        setAuthCookies(storedToken, parsedUser.role);
+        if (parsedUser?.id && VALID_ROLES.has(parsedUser.role)) {
+          setToken(storedToken);
+          setUser(parsedUser);
+          setAuthCookies(storedToken, parsedUser.role);
+        } else {
+          clearAuthCookies();
+        }
       }
     } catch {
       clearAuthCookies();
@@ -155,19 +161,8 @@ export function AuthProvider({ children }: { children: React.ReactNode }) {
       loginWithToken(response.access_token, resolvedUser);
       return true;
     } catch {
-      // Fallback client simulation if backend is not actively responding
-      const fallbackRole: UserRole = roleHint || "patient";
-      const fallbackUser: AuthUser = {
-        id: `sim-${Date.now()}`,
-        email,
-        role: fallbackRole,
-        fullName: email.split("@")[0],
-        isVerified: true,
-      };
-      loginWithToken("simulated-jwt-token-active", fallbackUser);
-      return true;
+      return false;
     } finally {
       setIsLoading(false);
     }
   };
@@ -188,10 +183,7 @@ export function AuthProvider({ children }: { children: React.ReactNode }) {
       loginWithToken(response.access_token, persona);
       return true;
     } catch {
-      // Simulated offline token
-      loginWithToken(`simulated-jwt-role-${role}`, persona);
-      return true;
+      return false;
     } finally {
       setIsLoading(false);
     }
```
