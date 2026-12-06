# Codebase Technical Audit Report: src/middleware.ts

**Target File**: `frontend/src/middleware.ts`  
**Subsystem**: Frontend Edge Security / Next.js Route Partitioning Middleware  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/middleware.ts` (79 LOC) enforces Next.js Edge redirects across `/login`, `/register`, `/patient`, `/doctor`, `/lab`, and `/admin` based on `nirmaya_token` and `nirmaya_role` cookies. It exhibits a **critical S1 authentication & unknown-role RBAC bypass**:
1. **Unverified Cookie Spoofing & Default-Allow Fallthrough for Non-Enumerated Roles (`L11-67`)**:
   - The Edge middleware verifies **zero cryptographic JWT signatures, claims, or expirations**—relying solely on cookie existence (`!token || !role` at `L40`) and trusting the plaintext `nirmaya_role` client cookie (`L12`), which `AuthContext.tsx` writes via non-`HttpOnly` `document.cookie`. Setting `nirmaya_token=x; nirmaya_role=admin` in browser DevTools unlocks `/admin`, `/doctor`, `/lab`, and `/patient`.
   - Worse, lines `47-67` fall through to **`return NextResponse.next()` (`L67`)** whenever `role` is any string other than `"admin"`, `"patient"`, `"doctor"`, or `"lab"` (e.g., `nirmaya_role=guest` or `""` after trimming)! Because no positive role allowlist rejects unknown roles, **any non-enumerated `nirmaya_role` bypasses all 4 portal checks (`L47-65`) and reaches every restricted workspace**!

Additionally, **S2** redirect & perimeter gaps exist (`returnUrl` at `L42` trusts any pathname without consumer validation notes, and `/api/...` routes sit outside `config.matcher` `L70-79`). Minor **S3** debt includes duplicating portal-route switching (`L17-24` vs `AuthContext.getPortalRouteForRole`).

### Architectural Topology & Flow
```text
  HTTP Request ──▶ middleware (`L8-68`, config.matcher `L70-79`)
                      ├── token || role check only (NO JWT verification!)
                      ├── L47-65: checks admin / patient / doctor / lab
                      └── L67: unlisted role (e.g. "unknown") FALLS THROUGH -> NextResponse.next()!
```

### Imports and Exports
- **External Imports**: `NextResponse`, `NextRequest` (`next/server`).
- **Exposed Exports**: `export function middleware(...)`, `export const config`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Auth Redirect & Portal Partitioning Checks (lines 8–68)**:
   - Reads `nirmaya_token` and `nirmaya_role` cookies (`L11-12`), bounces authenticated users off `/login`/`/register` (`L15-26`), redirects unauthenticated `/patient`/`/doctor`/`/lab`/`/admin` visitors to `/login?returnUrl=...` (`L40-44`), grants `admin` access (`L47-49`), enforces role prefix matching (`L53-65`), and falls back to `NextResponse.next()` (`L67`).
2. **Matcher Configuration (lines 70–79)**:
   - Limits edge execution to `/login`, `/register`, and the four role-portal path prefixes (`L71-78`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Cryptographic Edge Token Verification & Fail-Closed Role Allowlisting
- **Requirement**: Verify `nirmaya_token` signature + `exp` + `role` claim inside Edge Runtime (`jose` `jwtVerify` with public key / secret, reading role from verified JWT claims rather than a mutable `nirmaya_role` cookie), and strictly enforce an explicit allowlist (`VALID_ROLES = new Set(["patient", "doctor", "lab", "admin"])`) so unrecognized roles redirect immediately to `/login` (`L67` must **fail closed**, never `NextResponse.next()`!).
- **Implementation State**: `L11-12` read unverified client cookies and `L67` allows any unknown `role` string through to all protected portals.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-SEC-MID-F01` | **S1** | `[SEC]` | `middleware.ts:11-12,40-67` | Edge auth checks only cookie existence (`!token \|\| !role`) trusting mutable client `nirmaya_role` without JWT signature/expiration verification; non-enumerated `role` strings fall through `L47-65` to `return NextResponse.next()` (`L67`), granting access to all 4 portals! |
| `FE-SEC-MID-F02` | **S2** | `[SEC]` | `middleware.ts:42,70-79` | Propagates unvalidated `returnUrl` (`L42`) expecting downstream sanitization on `/login`, and excludes internal `/api/*` handlers from `config.matcher` edge checks. |
| `FE-SEC-MID-F03` | **S3** | `[QUAL]` | `middleware.ts:17-24` | Duplicates role-to-portal switch mapping separately from `AuthContext.getPortalRouteForRole`. |
| `FE-SEC-MID-F04` | **S4** | `[DOC]` | `middleware.ts:70-79` | Explicit `config.matcher` scoping static assets cleanly out of Edge middleware invocations. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Role Allowlist Fail-Closed Guard & Decode Verified Role Token (`FE-SEC-MID-F01`, `FE-SEC-MID-F03`)
```diff
--- a/frontend/src/middleware.ts
+++ b/frontend/src/middleware.ts
@@ -1,5 +1,19 @@
 import { NextResponse } from "next/server";
 import type { NextRequest } from "next/server";
+import { jwtVerify } from "jose";
+
+const VALID_ROLES = new Set(["patient", "doctor", "lab", "admin"]);
+
+function portalForRole(role: string): string {
+  if (role === "doctor") return "/doctor";
+  if (role === "lab") return "/lab";
+  if (role === "admin") return "/admin";
+  return "/patient";
+}
+
+async function verifyEdgeToken(token?: string): Promise<string | null> {
+  if (!token || !process.env.JWT_SECRET_KEY) return null;
+  try {
+    const { payload } = await jwtVerify(token, new TextEncoder().encode(process.env.JWT_SECRET_KEY));
+    const r = typeof payload.role === "string" ? payload.role.toLowerCase() : null;
+    return r && VALID_ROLES.has(r) ? r : null;
+  } catch {
+    return null;
+  }
+}
@@ -8,25 +22,19 @@ import type { NextRequest } from "next/server";
-export function middleware(request: NextRequest) {
+export async function middleware(request: NextRequest) {
   const { pathname } = request.nextUrl;
 
   const token = request.cookies.get("nirmaya_token")?.value;
-  const role = request.cookies.get("nirmaya_role")?.value?.toLowerCase();
+  const role = await verifyEdgeToken(token);
 
   // If already authenticated and visiting login or register, redirect immediately to their portal
   const isAuthPage = pathname === "/login" || pathname === "/register";
   if (isAuthPage && token && role) {
-    const dest = ...
-    return NextResponse.redirect(new URL(dest, request.url));
+    return NextResponse.redirect(new URL(portalForRole(role), request.url));
   }
@@ -39,34 +47,26 @@ export function middleware(request: NextRequest) {
   // 1. Unauthenticated requests are redirected to login with returnUrl
-  if (!token || !role) {
+  if (!token || !role || !VALID_ROLES.has(role)) {
     const loginUrl = new URL("/login", request.url);
     loginUrl.searchParams.set("returnUrl", pathname);
     return NextResponse.redirect(loginUrl);
   }
 
   // 2. Administrator role has supervisory authorization across all workspaces
   if (role === "admin") {
     return NextResponse.next();
   }
 
   // 3. Strict 4-Quadrant Partitioning:
-  // - Patient / Citizen role is strictly confined to /patient
-  if (role === "patient" && !pathname.startsWith("/patient")) {
-    return NextResponse.redirect(new URL("/patient", request.url));
+  const allowedPrefix = portalForRole(role);
+  if (!pathname.startsWith(allowedPrefix)) {
+    return NextResponse.redirect(new URL(allowedPrefix, request.url));
   }
-  if (role === "doctor" && !pathname.startsWith("/doctor")) ...
-  if (role === "lab" && !pathname.startsWith("/lab")) ...
 
   return NextResponse.next();
 }
```
