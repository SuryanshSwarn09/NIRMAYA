# Codebase Technical Audit Report: frontend/Dockerfile

**Target File**: `frontend/Dockerfile`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / 3-Stage Next.js 15 Alpine Production Build  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/Dockerfile` (77 LOC) compiles the Next.js 15 standalone frontend in three Alpine stages (`deps`, `builder`, `runner`) under non-root `nextjs` (`UID 1001`, `GID 1001`) with an OCI healthcheck on `/api/health`. Cross-checking against [frontend/next.config.ts](file:///e:/nirmaya-side/frontend/next.config.ts#L54-L65), [docker-compose.yml](file:///e:/nirmaya-side/docker-compose.yml#L108-L134), and [docker-compose.edge.yml](file:///e:/nirmaya-side/docker-compose.edge.yml#L63-L94) uncovered **one S1 defect (`L32-37`)**: runs `RUN npm run build` (`L37`) without accepting `ARG NEXT_PUBLIC_API_URL` or `ARG NEXT_PUBLIC_ENVIRONMENT`, causing Next.js to permanently inline fallback `"http://localhost:8000"` into compiled client JavaScript chunks regardless of Compose runtime `environment:` values; plus **one S2 defect (`L19-20, L42-55`)**: omits `org.opencontainers.image.*` version labels (`VERSION` `1.2.0`) and runs `npm ci` caching without `--ignore-scripts` or cache cleanup in `deps`.

### Architectural Topology & Flow
```text
  node:20-alpine deps (`L14-20`)     ──▶ npm ci (package-lock.json SHA-512)
  node:20-alpine builder (`L25-37`)  ──▶ npm run build (NO ARG NEXT_PUBLIC_API_URL -> bakes localhost:8000!)
  node:20-alpine runner (`L42-77`)   ──▶ UID 1001 (nextjs) -> node server.js (:3000)
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Frontend container build registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Dependencies & Standalone Build (`L14-37`)**:
   - Installs `libc6-compat`, runs `npm ci` in Stage 1, copies `node_modules` and source into Stage 2, disables Next telemetry, and traces `.next/standalone`.
2. **Hardened Runtime (`L42-77`)**:
   - Installs `curl`, creates `nextjs:nodejs` (`1001`), copies `.next/standalone` & `.next/static`, switches `USER nextjs`, configures `/api/health` healthcheck, and launches `node server.js`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Build-Time Environment Injection for Static Client Bundles
- **Requirement**: In Next.js static/hybrid standalone builds, `NEXT_PUBLIC_*` environment variables are substituted inline during `npm run build` and therefore MUST be declared via `ARG` / `ENV` inside the `builder` stage (`docker-compose.yml` build args or empty same-origin relative path).
- **Implementation State**: `L25-37` declares only `NEXT_TELEMETRY_DISABLED=1` and `NODE_ENV=production`, omitting `ARG NEXT_PUBLIC_API_URL=""` so production and edge Docker images bake `"http://localhost:8000"` into client fetches.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-FDF-01` | **S1** | `[CFG]` | `frontend/Dockerfile:32-37` | Runs `npm run build` (`L37`) without `ARG NEXT_PUBLIC_API_URL`, permanently baking `"http://localhost:8000"` into client JS bundles and breaking browser API calls behind Docker/Caddy in prod & edge deployments. |
| `CFG-FDF-02` | **S2** | `[CFG]` | `frontend/Dockerfile:19-20,42-55` | Omits OCI `org.opencontainers.image.*` metadata (`1.2.0` vs `v0.4.0` compose tags) and omits `--ignore-scripts` / `npm cache clean --force` in build stages. |
| `CFG-FDF-03` | **S3** | `[CFG]` | `frontend/Dockerfile:14,25,42,51` | Pins floating `node:20-alpine` tags without SHA-256 digests and installs `curl` (`L51`) purely for healthchecks rather than using native Node `fetch`. |
| `CFG-FDF-04` | **S4** | `[SEC]` | `frontend/Dockerfile:42-76` | Clean 3-stage standalone tracing running unprivileged as `nextjs` (CIS 4.1 `UID 1001`) with telemetry disabled. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Expose Build-Time `NEXT_PUBLIC_API_URL` Defaulting Same-Origin & Add OCI Labels (`CFG-FDF-01`, `CFG-FDF-02`)
```diff
--- a/frontend/Dockerfile
+++ b/frontend/Dockerfile
@@ -30,9 +30,13 @@
 COPY . .
 
 # Disable telemetry and set production build environment
+ARG NEXT_PUBLIC_API_URL=""
+ARG NEXT_PUBLIC_ENVIRONMENT="production"
+ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
+ENV NEXT_PUBLIC_ENVIRONMENT=$NEXT_PUBLIC_ENVIRONMENT
 ENV NEXT_TELEMETRY_DISABLED=1
 ENV NODE_ENV=production
 
 # Compile standalone traced server bundle and static chunks
 RUN npm run build
@@ -42,6 +46,8 @@
 FROM node:20-alpine AS runner
 WORKDIR /app
+LABEL org.opencontainers.image.title="nirmaya-frontend" \
+      org.opencontainers.image.version="1.2.0"
```
