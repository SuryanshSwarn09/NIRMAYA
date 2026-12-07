# Codebase Technical Audit Report: docker-compose.edge.yml

**Target File**: `docker-compose.edge.yml`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Low-RAM Dual-Mode Clinic Edge Appliance Stack  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docker-compose.edge.yml` (123 LOC) orchestrates a 3-container constrained edge clinic deployment (`backend`, `frontend`, `caddy`) targeting `< 512 MB` RAM (`256M + 192M + 64M`) backed by embedded SQLite (`sqlite+aiosqlite:////data/nirmaya_edge.db`). Cross-checking against [frontend/next.config.ts](file:///e:/nirmaya-side/frontend/next.config.ts#L54-L65), [frontend/Dockerfile](file:///e:/nirmaya-side/frontend/Dockerfile#L36-L38), and [backend/Dockerfile](file:///e:/nirmaya-side/backend/Dockerfile) revealed **one S1 defect (`L39, L77`)**: embeds a hardcoded fallback signing secret `nirmaya_edge_clinic_secret_key_2026_xyz` (`L39`) and sets `NEXT_PUBLIC_API_URL: http://localhost:8000/api/v1` (`L77`) on `frontend` while exposing no host port `8000` and omitting `BACKEND_API_URL=http://backend:8000`, which triggers a double `/api/v1/api/v1/:path*` rewrite loop targeting container loopback `localhost:8000` in `next.config.ts`; plus **one S2 defect (`L30, L67, L77`)**: pins stale `v0.4.0` image tags (`VERSION` is `1.2.0`), passes `NEXT_PUBLIC_API_URL` at runtime after build-time bundling, and conflicts with UID `10001` lacking `/data` ownership in `backend/Dockerfile`.

### Architectural Topology & Flow
```text
  nirmaya-edge-net (bridge)
   ├── caddy:2-alpine (ports 80/443, limit 64M, ./Caddyfile.edge)
   ├── backend: nirmaya-backend:v0.4.0 (SQLite /data, limit 256M, WEB_CONCURRENCY=1)
   └── frontend: nirmaya-frontend:v0.4.0 (limit 192M, NEXT_PUBLIC_API_URL=localhost:8000/api/v1 BUG)
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root Compose stack registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Edge Backend & SQLite Volume (`L26-58`)**:
   - Launches single-worker FastAPI under `256M` memory cap reading/writing `edge_data:/data` with `NIRMAYA_EDGE_MODE=1` and `AUTO_SYNC_INTERVAL_SECONDS=300`.
2. **Edge Frontend & Local Caddy (`L63-123`)**:
   - Mounts `Caddyfile.edge` under a `64M` limit routing requests across `frontend` (`192M`) and `backend` (`256M`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Secret-Free Compose Defaults & Valid Container DNS Routing
- **Requirement**: Compose templates must fail fast if `SECRET_KEY` is unset (`${SECRET_KEY:?SECRET_KEY required}`) rather than defaulting to a public repo string, and SSR rewrites in `frontend` must target `BACKEND_API_URL=http://backend:8000` over Docker bridge DNS.
- **Implementation State**: `L39` embeds `nirmaya_edge_clinic_secret_key_2026_xyz`; `L77` assigns `http://localhost:8000/api/v1` (breaking both SSR proxy destination and path prefixing in `next.config.ts:55-63`); `L30, L67` carry `v0.4.0`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-DCE-01` | **S1** | `[CFG]` | `docker-compose.edge.yml:39,77` | Hardcoded fallback `SECRET_KEY` (`L39`) and loopback/double-prefix `NEXT_PUBLIC_API_URL: http://localhost:8000/api/v1` (`L77`) without `BACKEND_API_URL=http://backend:8000`, breaking SSR API rewrites in `next.config.ts`. |
| `CFG-DCE-02` | **S2** | `[CFG]` | `docker-compose.edge.yml:30,67,77` | Stale `v0.4.0` image tags (`VERSION` is `1.2.0`), runtime `NEXT_PUBLIC_*` env ignored by Stage 2 build, and missing UID `10001` writable `/data` directory setup. |
| `CFG-DCE-03` | **S3** | `[CFG]` | `docker-compose.edge.yml:1,54` | Deprecated Compose top-level `version: '3.8'` (`L1`) and healthcheck probing `/api/v1/health` (`L54`) which returns `200` on degraded DB. |
| `CFG-DCE-04` | **S4** | `[REL]` | `docker-compose.edge.yml:11-58,84-118` | Tight `< 512 MB` total cgroup resource caps (`256M + 192M + 64M`), persistent volumes, and dependency-gated `service_healthy` orchestration. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Require Explicit `SECRET_KEY`, Fix `BACKEND_API_URL` Container DNS, & Bump Tag Version (`CFG-DCE-01`, `CFG-DCE-02`)
```diff
--- a/docker-compose.edge.yml
+++ b/docker-compose.edge.yml
@@ -27,7 +27,7 @@
   backend:
     build:
       context: ./backend
       dockerfile: Dockerfile
-    image: nirmaya-backend:v0.4.0
+    image: nirmaya-backend:v1.2.0
     container_name: nirmaya-edge-backend
     restart: unless-stopped
     environment:
@@ -36,7 +36,7 @@
       NIRMAYA_CONTAINER: "1"
       NIRMAYA_EDGE_MODE: "1"
       NIRMAYA_NODE_ID: ${NIRMAYA_NODE_ID:-EDGE-PHC-BIHAR-042}
-      SECRET_KEY: ${SECRET_KEY:-nirmaya_edge_clinic_secret_key_2026_xyz}
+      SECRET_KEY: ${SECRET_KEY:?Set SECRET_KEY in environment}
       WEB_CONCURRENCY: 1
       UPLINK_URL: ${UPLINK_URL:-https://api.nirmaya.health}
       AUTO_SYNC_INTERVAL_SECONDS: ${AUTO_SYNC_INTERVAL_SECONDS:-300}
@@ -64,7 +64,7 @@
   frontend:
     build:
       context: ./frontend
       dockerfile: Dockerfile
-    image: nirmaya-frontend:v0.4.0
+    image: nirmaya-frontend:v1.2.0
     container_name: nirmaya-edge-frontend
     restart: unless-stopped
     depends_on:
@@ -74,7 +74,8 @@
       NODE_ENV: production
       PORT: 3000
       HOSTNAME: "0.0.0.0"
-      NEXT_PUBLIC_API_URL: http://localhost:8000/api/v1
+      BACKEND_API_URL: http://backend:8000
+      NEXT_PUBLIC_API_URL: ${NEXT_PUBLIC_API_URL:-}
       NIRMAYA_CONTAINER: "1"
       NIRMAYA_EDGE_MODE: "1"
```
