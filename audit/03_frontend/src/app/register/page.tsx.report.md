# Codebase Technical Audit Report: src/app/register/page.tsx

**Target File**: `frontend/src/app/register/page.tsx`  
**Subsystem**: Frontend App Router / Citizen, Doctor (HPR) & Lab Registration  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/register/page.tsx` (260 LOC) implements `RegisterPage`, supporting passwordless citizen ABHA creation via `PatientPasswordlessAuthCard` alongside an onboarding form for `Doctor (HPR)` and `Lab Facility` roles. For clinical/lab registration (`handleSubmit`), however, the handler enforces an **S1 authentication bypass / privilege fabrication flaw**: inside a `600ms` `setTimeout`, it fabricates a client-side `newUser` object marked **`isVerified: true`**, calls `loginWithToken('jwt-token-' + Date.now(), newUser)` with **no backend API request, password hashing, or HPR/HFR registry verification**, and redirects immediately into `/doctor` or `/lab`. Additionally, redirects use full-page `window.location.href` reloads despite instantiating `useRouter()`, `setTimeout` is uncleaned on unmount, password fields lack `minLength={8}`, and 4 imports are unused.

### Architectural Topology & Flow
```text
  [ /register ] ─▶ RegisterPage (useAuth: isAuthenticated, user, isLoading, loginWithToken)
                      │
                      ├─ role === "patient" ─▶ <PatientPasswordlessAuthCard />
                      │
                      └─ role === "doctor" | "lab"
                            └── handleSubmit ─▶ setTimeout(600ms) [NO BACKEND API!]
                                   ├── newUser = { ..., isVerified: true }
                                   ├── loginWithToken(`jwt-token-${Date.now()}`, newUser)
                                   └── window.location.href = getPortalRouteForRole(role)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `next/link`, `next/image` (`Image` unused), `next/navigation` (`useRouter`), 10 icons from `lucide-react` (`ShieldCheck`, `FlaskConical`, `CreditCard` unused).
- **Internal Imports**: `@/components/ui`, `@/components/common/NationalEmblem`, `@/context/AuthContext`, `@/components/patient` (`PatientPasswordlessAuthCard`).
- **Exposed Export**: `export default function RegisterPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Authenticated Redirect Gate & Fake Provider Submit Handler (lines 25–74)**:
   - Redirects authenticated sessions via `window.location.href = getPortalRouteForRole(user.role)`; for unauthenticated `doctor`/`lab` signups, `handleSubmit` waits `600ms`, fabricates a `jwt-token-${Date.now()}` credential and `isVerified: true` profile locally, updates `AuthContext`, and hard-reloads into the portal.
2. **Role Switcher & Forms (lines 76–260)**:
   - Renders a 3-way tab bar (`Citizen (Patient)`, `Doctor (HPR)`, `Lab Facility`) switching between `<PatientPasswordlessAuthCard />` and the email/council/password form plus `/login` link.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Backed Registration & Attested HPR/HFR Provisioning
- **Requirement**: Doctor and diagnostic lab accounts must register through a backend authentication endpoint (`/api/v1/auth/register` or `/api/v1/abdm/...`), obtain server-signed JWT tokens, and default `isVerified: false` until Healthcare Professional Registry (HPR) or Health Facility Registry (HFR) attestation succeeds.
- **Implementation State**: Lines 41–61 bypass backend validation entirely, mint pseudo-JWT `"jwt-token-..."`, and self-assert `isVerified: true`.

### 2. Invariant: SPA Routing, Timer Lifecycle & Password Length Constraints
- **Requirement**: Client redirects must use `router.replace(...)`, timeouts should cancel on unmount, and password inputs advertising 8+ characters should enforce `minLength={8}` / strong password policy.
- **Implementation State**: `router` (line 26) is unused while lines 37 & 59 reload via `window.location.href`, the 600ms timeout is uncleaned, and line 220 omits `minLength={8}`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-REGISTER-F01` | **S1** | `[SEC]` | `register/page.tsx:41-61` | `handleSubmit` bypasses backend APIs, invents a fake `jwt-token-${Date.now()}` string, sets `isVerified: true` on self-asserted `doctor`/`lab` accounts in client JS, and logs the caller directly into `/doctor` or `/lab`. |
| `FE-APP-REGISTER-F02` | **S2** | `[PERF]` | `register/page.tsx:26,37,45,59,220` | Assigns `window.location.href` twice despite initializing `router`, causing full-page reloads; leaks an uncleaned 600ms `setTimeout`; omits `minLength={8}` on password input despite `"At least 8 characters"` placeholder. |
| `FE-APP-REGISTER-F03` | **S3** | `[QUAL]` | `register/page.tsx:5,12-23,206` | Four unused imports (`Image`, `ShieldCheck`, `FlaskConical`, `CreditCard`), unused `router` reference, and optional `idNumber` field allowing blank Medical Council / Facility License onboarding. |
| `FE-APP-REGISTER-F04` | **S4** | `[DOC]` | `register/page.tsx:97-244` | Separates citizen zero-password ABHA provisioning from clinician council signup cleanly, though lacks sandbox-mode disclaimer before practitioner registration. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Server Registration API Call, Remove Client-Forged `isVerified: true` & Switch to `router.replace` (`FE-APP-REGISTER-F01`, `FE-APP-REGISTER-F02`, `FE-APP-REGISTER-F03`)
```diff
--- a/frontend/src/app/register/page.tsx
+++ b/frontend/src/app/register/page.tsx
@@ -2,23 +2,18 @@
 
 import React, { useState, useEffect } from "react";
 import Link from "next/link";
-import Image from "next/image";
 import { useRouter } from "next/navigation";
 
 import { Button, Card, Badge } from "@/components/ui";
 import { NationalEmblem } from "@/components/common/NationalEmblem";
 import { useAuth, getPortalRouteForRole, type UserRole } from "@/context/AuthContext";
 import { PatientPasswordlessAuthCard } from "@/components/patient";
 import { 
-  ShieldCheck, 
   Stethoscope, 
-  FlaskConical, 
   ArrowRight, 
   User, 
   Mail, 
   Lock, 
-  CreditCard,
   Building2,
   RefreshCw
 } from "lucide-react";
@@ -31,34 +26,41 @@ export default function RegisterPage() {
   const [idNumber, setIdNumber] = useState("");
   const [password, setPassword] = useState("");
   const [isSubmitting, setIsSubmitting] = useState(false);
+  const [errorMsg, setErrorMsg] = useState<string | null>(null);
 
   useEffect(() => {
     if (!isLoading && isAuthenticated && user) {
-      window.location.href = getPortalRouteForRole(user.role);
+      router.replace(getPortalRouteForRole(user.role));
     }
-  }, [isAuthenticated, user, isLoading]);
+  }, [isAuthenticated, user, isLoading, router]);
 
-  const handleSubmit = (e: React.FormEvent) => {
+  const handleSubmit = async (e: React.FormEvent) => {
     e.preventDefault();
     setIsSubmitting(true);
-
-    setTimeout(() => {
-      // Simulate account creation and auto-login
-      const newUser = {
-        id: `user-${Date.now()}`,
-        email,
-        role,
-        fullName: fullName || email.split("@")[0],
-        abhaId: role === "patient" ? (idNumber || "91-9988-7766-5544") : undefined,
-        hprId: role === "doctor" ? (idNumber || `${email.split("@")[0]}@hpr.abdm`) : undefined,
-        isVerified: true,
-      };
-
-      loginWithToken(`jwt-token-${Date.now()}`, newUser);
+    setErrorMsg(null);
+    try {
+      const res = await fetch("/api/v1/auth/register", {
+        method: "POST",
+        headers: { "Content-Type": "application/json" },
+        body: JSON.stringify({
+          email,
+          password,
+          full_name: fullName,
+          role,
+          registration_number: idNumber || undefined,
+        }),
+      });
+      if (!res.ok) {
+        throw new Error(`Registration rejected (HTTP ${res.status})`);
+      }
+      const data = await res.json();
+      loginWithToken(data.access_token, data.user);
+      router.replace(getPortalRouteForRole(role));
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Registration failed.");
+    } finally {
       setIsSubmitting(false);
-      window.location.href = getPortalRouteForRole(role);
-    }, 600);
+    }
   };
```
