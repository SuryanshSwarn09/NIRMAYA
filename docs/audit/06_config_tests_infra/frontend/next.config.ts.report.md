# Codebase Technical Audit Report: frontend/next.config.ts

**Target File**: `frontend/next.config.ts`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Next.js Standalone Build, Security Headers & API Rewrites  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/next.config.ts` (68 LOC) enables `reactStrictMode`, `output: "standalone"`, disables `X-Powered-By`, attaches security and cache headers, and proxies `/api/v1/:path*` to the FastAPI backend via `rewrites()`. Cross-checking against [docker-compose.edge.yml](file:///e:/nirmaya-side/docker-compose.edge.yml#L77) and WebRTC telemedicine flows uncovered **one S1 defect (`L45-64`)**: `Permissions-Policy: camera=(), microphone=(), geolocation=()` (`L46`) blocks camera and microphone permissions across every page (breaking WebRTC video consultations and camera ABHA QR scanning), AND `rewrites()` (`L55-63`) falls back to `NEXT_PUBLIC_API_URL` without normalizing a trailing `/api/v1` suffix—generating **`/api/v1/api/v1/:path*`** double-prefix redirects under edge configuration (`http://localhost:8000/api/v1`); plus **one S2 defect (`L36-48`)**: emits deprecated `X-XSS-Protection: 1; mode=block` (`L38`) and omits `Content-Security-Policy` & HSTS headers.

### Architectural Topology & Flow
```text
  next.config.ts (standalone)
   ├── headers() (L14-51): 1y static cache + Permissions-Policy camera=()/microphone=() BREAK (L46)
   └── rewrites() (L54-65): /api/v1/:path* -> ${backendUrl}/api/v1/:path* (double /api/v1 if suffixed!)
```

### Imports and Exports
- **Imports**: `NextConfig` (`next` type `L1`).
- **Exports**: Default `nextConfig` (`L68`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Security & Static Headers (`L14-51`)**:
   - Attaches immutable 1-year `Cache-Control` to `/_next/static/*` and injects `nosniff`, `DENY`, `X-XSS-Protection`, `Referrer-Policy`, and `Permissions-Policy` across all paths.
2. **Backend Proxy Rewrites (`L54-65`)**:
   - Reads `BACKEND_API_URL`, `NEXT_PUBLIC_API_URL`, or `"http://localhost:8000"` and rewrites `/api/v1/:path*` upstream.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Scoped Media Permissions & Normalized Rewrite Destinations
- **Requirement**: Clinical telehealth applications require `camera=(self), microphone=(self)` permissions rather than hard `()` blocks; proxy destination construction must strip both trailing `/` and trailing `/api/v1` before appending `/api/v1/:path*`.
- **Implementation State**: `L46` disables camera/microphone globally, `L62` blindly appends `/api/v1/:path*` to `backendUrl.replace(/\/$/, "")`, `L38` sets legacy `X-XSS-Protection`, and CSP is absent.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-NCF-01` | **S1** | `[CFG]` | `frontend/next.config.ts:45-64` | Globally blocks `camera=(), microphone=()` (`L46`, breaking WebRTC video consults & QR scans) and blindly appends `/api/v1/` (`L62`), causing double `/api/v1/api/v1/` rewrites when `NEXT_PUBLIC_API_URL` includes `/api/v1`. |
| `CFG-NCF-02` | **S2** | `[CFG]` | `frontend/next.config.ts:26-49` | Injects deprecated `X-XSS-Protection: 1; mode=block` (`L38`) and omits `Content-Security-Policy` & `Strict-Transport-Security`. |
| `CFG-NCF-03` | **S3** | `[CFG]` | `frontend/next.config.ts:55-58` | Falls back unconditionally to plaintext `"http://localhost:8000"` without URL validation or environment warnings. |
| `CFG-NCF-04` | **S4** | `[PERF]` | `frontend/next.config.ts:4-25` | Clean `standalone` image tracing, `reactStrictMode`, `poweredByHeader: false`, `compress: true`, and immutable static asset caching. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Scope Camera/Mic to Same-Origin, Normalize `/api/v1` Suffix, & Modernize Headers (`CFG-NCF-01`, `CFG-NCF-02`)
```diff
--- a/frontend/next.config.ts
+++ b/frontend/next.config.ts
@@ -35,14 +35,18 @@
           {
             key: "X-XSS-Protection",
-            value: "1; mode=block",
+            value: "0",
           },
           {
             key: "Referrer-Policy",
             value: "strict-origin-when-cross-origin",
           },
           {
             key: "Permissions-Policy",
-            value: "camera=(), microphone=(), geolocation=()",
+            value: "camera=(self), microphone=(self), geolocation=()",
           },
+          {
+            key: "Content-Security-Policy",
+            value: "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'",
+          },
         ],
       },
     ];
   },
 
   // Proxy /api/v1/* requests to the FastAPI backend service
   async rewrites() {
     const backendUrl =
       process.env.BACKEND_API_URL ||
       process.env.NEXT_PUBLIC_API_URL ||
-      "http://localhost:8000";
+      "http://127.0.0.1:8000";
+    const origin = backendUrl.replace(/\/api\/v1\/?$/, "").replace(/\/$/, "");
     return [
       {
         source: "/api/v1/:path*",
-        destination: `${backendUrl.replace(/\/$/, "")}/api/v1/:path*`,
+        destination: `${origin}/api/v1/:path*`,
       },
     ];
   },
```
