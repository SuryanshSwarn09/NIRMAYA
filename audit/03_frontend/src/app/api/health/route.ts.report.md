# Codebase Technical Audit Report: src/app/api/health/route.ts

**Target File**: `frontend/src/app/api/health/route.ts`  
**Subsystem**: Frontend App Router / Container Liveness & Runtime Telemetry Probe  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/api/health/route.ts` implements the Next.js Route Handler for `GET /api/health` (`dynamic = "force-dynamic"`). Rather than returning a minimal load-balancer liveness ACK (`{ status: "ok" }`), the handler returns detailed Node.js runtime internals (`process.version`, `platform`, `arch`, `pid`), live RSS/heap memory metrics, container UID/username (`1001`, `nextjs`), and hardcoded metadata (`version: "0.1.0"`, `isStandalone: true`, `targetFootprintMb: 145.0`) to unauthenticated callers while always returning HTTP `200` with no backend readiness verification.

### Architectural Topology & Flow
```text
  [ Docker HEALTHCHECK / Load Balancer / Public Internet ]
                          │
                          ▼  GET /api/health
  frontend/src/app/api/health/route.ts (dynamic = "force-dynamic")
         │
         ├─ Reads process.memoryUsage(), process.uptime(), process.version, process.pid
         ├─ Derives isContainer from env vars / HOSTNAME length === 12
         └─ Returns HTTP 200 JSON (runtime + container UID/user + heap memory + headers)
```

### Imports and Exports
- **External Imports**: `next/server` (`NextResponse`).
- **Exports**:
  - `export const dynamic = "force-dynamic"`
  - `export async function GET()`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Runtime Introspection (lines 5–15)**:
   - Reads `process.memoryUsage()`, `process.uptime()`, `process.version`, and `process.env.NODE_ENV || "production"`, and infers `isContainer` if `NIRMAYA_CONTAINER`, `DOCKER_CONTAINER`, or a 12-character `HOSTNAME` exists.
2. **Response Construction (lines 16–56)**:
   - Serializes runtime, container non-root metadata (`uid: 1001`, `user: "nextjs"`), rounded heap statistics, and caching config (`immutable`), returning HTTP `200` with `Cache-Control: no-store, no-cache, must-revalidate`, `X-Container-Service`, and `X-Health-Status: healthy`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Principle of Minimal Liveness Surface
- **Requirement**: Unauthenticated `/api/health` endpoints must avoid leaking runtime patch versions, OS architecture, PIDs, non-root UIDs, and live heap pressure (which assist reconnaissance and side-channel memory profiling).
- **Implementation State**: Lines 23–46 unconditionally emit full process, memory, and UID metadata without an admin token or internal header check.

### 2. Invariant: Runtime Truthfulness Over Hardcoded Assertions
- **Requirement**: Health probes should report observed runtime attributes (or package version from build env) instead of statically claiming `isStandalone: true` and `nonRootUid: 1001`.
- **Implementation State**: Lines 19 and 31–35 hardcode `"0.1.0"`, `1001`, `"nodejs"`, and `"nextjs"` unconditionally even if launched locally on Windows as another user or in `next dev`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-HEALTH-F01` | **S2** | `[SEC]` | `api/health/route.ts:6-48` | Unauthenticated `GET /api/health` discloses Node.js patch version (`process.version`), OS `platform`/`arch`, `pid`, heap/RSS memory footprint, and container UID/username to any external caller. |
| `FE-APP-HEALTH-F02` | **S2** | `[ARCH]` | `api/health/route.ts:19,31-35,45` | Hardcodes static version `"0.1.0"`, `isStandalone: true`, and `nonRootUid: 1001` regardless of actual execution mode or OS user (`process.getuid`), producing false container assertions in local or non-standalone runs. |
| `FE-APP-HEALTH-F03` | **S3** | `[QUAL]` | `api/health/route.ts:5-57` | Omits an upstream backend readiness check path (`?probe=ready` or `/api/health/ready`) to verify FastAPI connectivity before routing traffic. |
| `FE-APP-HEALTH-F04` | **S4** | `[DOC]` | `api/health/route.ts:1-5` | Lacks JSDoc documenting Docker/Kubernetes liveness contract and cache-control guarantees. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Restrict Public Health Payload to Minimal Liveness ACK & Guard Diagnostics Behind Internal Token (`FE-APP-HEALTH-F01`, `FE-APP-HEALTH-F02`)
```diff
--- a/frontend/src/app/api/health/route.ts
+++ b/frontend/src/app/api/health/route.ts
@@ -2,49 +2,37 @@ import { NextResponse } from "next/server";
 
 export const dynamic = "force-dynamic";
 
-export async function GET() {
-  const memory = process.memoryUsage();
-  const uptime = process.uptime();
-  const nodeVersion = process.version;
-  const env = process.env.NODE_ENV || "production";
-  const isContainer = Boolean(
-    process.env.NIRMAYA_CONTAINER ||
-    process.env.DOCKER_CONTAINER ||
-    process.env.HOSTNAME?.length === 12
-  );
+export async function GET(request: Request) {
+  const diagToken = process.env.INTERNAL_HEALTH_TOKEN;
+  const callerToken = request.headers.get("x-internal-health-token");
+  const includeTelemetry = Boolean(diagToken && callerToken === diagToken);
 
-  const payload = {
+  const basePayload: Record<string, unknown> = {
     status: "healthy",
     service: "nirmaya-frontend",
-    version: "0.1.0",
-    environment: env,
+    version: process.env.NEXT_PUBLIC_APP_VERSION || "0.1.0",
     timestamp: new Date().toISOString(),
-    uptimeSeconds: Math.round(uptime * 100) / 100,
-    runtime: {
-      engine: "nodejs",
-      version: nodeVersion,
-      platform: process.platform,
-      arch: process.arch,
-      pid: process.pid,
-    },
-    container: {
-      isContainer,
-      isStandalone: true,
-      nonRootUid: 1001,
-      nonRootGroup: "nodejs",
-      nonRootUser: "nextjs",
-    },
-    memory: {
-      rssMb: Math.round((memory.rss / (1024 * 1024)) * 10) / 10,
-      heapTotalMb: Math.round((memory.heapTotal / (1024 * 1024)) * 10) / 10,
-      heapUsedMb: Math.round((memory.heapUsed / (1024 * 1024)) * 10) / 10,
-      externalMb: Math.round((memory.external / (1024 * 1024)) * 10) / 10,
-    },
-    caching: {
-      staticCacheHeader: "public, max-age=31536000, immutable",
-      targetFootprintMb: 145.0,
-    },
   };
 
-  return NextResponse.json(payload, {
+  if (includeTelemetry) {
+    const memory = process.memoryUsage();
+    const uid = typeof process.getuid === "function" ? process.getuid() : null;
+    basePayload.environment = process.env.NODE_ENV || "production";
+    basePayload.uptimeSeconds = Math.round(process.uptime() * 100) / 100;
+    basePayload.runtime = {
+      engine: "nodejs",
+      version: process.version,
+      platform: process.platform,
+      arch: process.arch,
+      uid,
+    };
+    basePayload.memory = {
+      rssMb: Math.round((memory.rss / (1024 * 1024)) * 10) / 10,
+      heapTotalMb: Math.round((memory.heapTotal / (1024 * 1024)) * 10) / 10,
+      heapUsedMb: Math.round((memory.heapUsed / (1024 * 1024)) * 10) / 10,
+    };
+  }
+
+  return NextResponse.json(basePayload, {
     status: 200,
     headers: {
```
