# Codebase Technical Audit Report: src/app/login/page.tsx

**Target File**: `frontend/src/app/login/page.tsx`  
**Subsystem**: Frontend App Router / Universal National Health Gateway SSO Login  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/login/page.tsx` (68 LOC) implements `LoginPage`, wrapping `UniversalNationalGatewayCard` and automatically redirecting already-authenticated sessions to their role-specific workspace (`getPortalRouteForRole(user.role)`). While functional, the post-login redirect uses a blocking full-document reload (`window.location.href = ...`) rather than Next.js `useRouter().replace(...)`, discarding client memory state and ignoring validated relative `?next=` return URLs. Furthermore, two imports (`next/image` `Image` and `@/components/ui` `Badge`) are unused, and initial auth hydration shares the `"Redirecting..."` copy with the authenticated redirect state.

### Architectural Topology & Flow
```text
  [ /login ] ─▶ LoginPage (useAuth: { isAuthenticated, user, isLoading })
                   │
                   ├─ if (isLoading || (isAuthenticated && user))
                   │     └─ Full-page spinner ("Redirecting to your authorized workspace...")
                   │        + useEffect ─▶ window.location.href = getPortalRouteForRole(user.role)
                   │
                   └─ else ─▶ UniversalNationalGatewayCard + Link("/register")
```

### Imports and Exports
- **External Imports**: `React`, `useEffect`, `next/link`, `next/image` (`Image` — unused), `lucide-react` (`RefreshCw`).
- **Internal Imports**: `@/components/gateway` (`UniversalNationalGatewayCard`), `@/components/ui` (`Badge` — unused), `@/components/common/NationalEmblem`, `@/context/AuthContext` (`useAuth`, `getPortalRouteForRole`).
- **Exposed Export**: `export default function LoginPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Authenticated Redirect Hook & Loading Gate (lines 12–32)**:
   - Checks `useAuth()` inside `useEffect` and assigns `window.location.href = getPortalRouteForRole(user.role)` when `!isLoading && isAuthenticated && user`, rendering a loading spinner while auth state resolves or redirects.
2. **Gateway Card & Onboarding Link (lines 33–67)**:
   - Renders the government SSO header (`NationalEmblem`), `UniversalNationalGatewayCard`, and a bottom citizen registration callout linking to `/register`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: SPA Client Navigation & Safe Post-Login Redirect Preservation
- **Requirement**: Authenticated redirects within a Next.js App Router application should use `useRouter().replace(...)` to preserve client providers/theme state cleanly and respect safe internal `?next=/...` targets (blocking protocol-relative `//` or external URLs to prevent open redirects).
- **Implementation State**: Line 17 invokes `window.location.href = getPortalRouteForRole(user.role)`, triggering a redundant full page reload and dropping any `?next=` deep link.

### 2. Invariant: Accurate Hydration vs Redirect Feedback
- **Requirement**: Unauthenticated users experiencing initial auth check (`isLoading === true`) should see neutral verification copy rather than `"Redirecting to your authorized workspace..."`.
- **Implementation State**: Lines 21–30 share one branch and message for both `isLoading` and `isAuthenticated && user`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-LOGIN-F01` | **S2** | `[PERF]` | `login/page.tsx:15-19` | Uses `window.location.href` full-document reload instead of Next.js `router.replace(...)`, tearing down client contexts (`AuthContext`, `AccessibilityContext`) and discarding validated relative `?next=` return URLs. |
| `FE-APP-LOGIN-F02` | **S3** | `[QUAL]` | `login/page.tsx:5,7` | Unused imports `Image` (`next/image`) and `Badge` (`@/components/ui`). |
| `FE-APP-LOGIN-F03` | **S4** | `[DOC]` | `login/page.tsx:21-30` | Shares `"Redirecting to your authorized workspace..."` copy even when `isLoading` is resolving an unauthenticated session. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Switch to Next.js `router.replace` with Safe Relative `?next=` Support & Clean Unused Imports (`FE-APP-LOGIN-F01`, `FE-APP-LOGIN-F02`)
```diff
--- a/frontend/src/app/login/page.tsx
+++ b/frontend/src/app/login/page.tsx
@@ -2,21 +2,27 @@
 
 import React, { useEffect } from "react";
 import Link from "next/link";
-import Image from "next/image";
+import { useRouter } from "next/navigation";
 import { UniversalNationalGatewayCard } from "@/components/gateway";
-import { Badge } from "@/components/ui";
 import { NationalEmblem } from "@/components/common/NationalEmblem";
 import { useAuth, getPortalRouteForRole } from "@/context/AuthContext";
 import { RefreshCw } from "lucide-react";
 
 export default function LoginPage() {
   const { isAuthenticated, user, isLoading } = useAuth();
+  const router = useRouter();
 
   useEffect(() => {
     if (!isLoading && isAuthenticated && user) {
-      window.location.href = getPortalRouteForRole(user.role);
+      const params = new URLSearchParams(window.location.search);
+      const nextParam = params.get("next");
+      const safeTarget =
+        nextParam && nextParam.startsWith("/") && !nextParam.startsWith("//")
+          ? nextParam
+          : getPortalRouteForRole(user.role);
+      router.replace(safeTarget);
     }
-  }, [isAuthenticated, user, isLoading]);
+  }, [isAuthenticated, user, isLoading, router]);
```
