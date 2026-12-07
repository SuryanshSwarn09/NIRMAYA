# Codebase Technical Audit Report: docker-compose.yml

**Target File**: `docker-compose.yml`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Production Multi-Service Container Orchestration  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docker-compose.yml` (161 LOC) defines the full 5-service production stack (`postgres:16-alpine`, `redis:7-alpine`, `backend`, `frontend`, `caddy:2-alpine`) linked via `nirmaya-net`. Cross-checking against [frontend/next.config.ts](file:///e:/nirmaya-side/frontend/next.config.ts#L54-L65) and [frontend/Dockerfile](file:///e:/nirmaya-side/frontend/Dockerfile#L36-L38) identified **one S1 defect (`L40, L60, L66, L87-89, L122`)**: ships default production credentials (`nirmaya_secure_pass_2026`, `nirmaya_redis_pass_2026`, `nirmaya_production_super_secret_jwt_key_2026_xyz` `L40, L60, L88-89`), sets `NEXT_PUBLIC_API_URL` only at runtime after Stage 2 image compilation, and omits `BACKEND_API_URL=http://backend:8000` causing Next.js internal SSR proxy rewrites to bypass Docker DNS; plus **one S2 defect (`L78, L112`)**: pins stale `v0.4.0` image tags (`VERSION` is `1.2.0`) and omits memory/CPU resource limits across all 5 containers.

### Architectural Topology & Flow
```text
  nirmaya-net (bridge)
   ├── postgres:16-alpine & redis:7-alpine (hardcoded fallback passwords L40, L60)
   ├── backend: nirmaya-backend:v0.4.0 (hardcoded SECRET_KEY fallback L89, WEB_CONCURRENCY=4)
   ├── frontend: nirmaya-frontend:v0.4.0 (no BACKEND_API_URL, runtime NEXT_PUBLIC_API_URL)
   └── caddy:2-alpine (80, 443, 443/udp -> ./Caddyfile)
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root production Compose topology registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Stateful Infrastructure (`L33-70`)**:
   - Provisions PostgreSQL 16 Alpine (`nirmaya_postgres_data`) and Redis 7 Alpine AOF persistence (`nirmaya_redis_data`) with healthchecks before booting app containers.
2. **Application & Proxy Tier (`L74-161`)**:
   - Builds and orchestrates FastAPI (`WEB_CONCURRENCY=4`), Next.js standalone (`PORT=3000`), and Caddy 2 TLS 1.3 / HTTP/3 ingress (`./Caddyfile:ro`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Mandatory Production Secret Injection & Internal Docker Proxy Wiring
- **Requirement**: Production Compose definitions must reject missing `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, and `SECRET_KEY` (`:?` required syntax) rather than silently deploying default repo credentials, and supply `BACKEND_API_URL=http://backend:8000` for Next.js SSR routing.
- **Implementation State**: `L40, L60, L87-89` use `:-` default secrets, `L122` omits `BACKEND_API_URL`, `L78, L112` carry `v0.4.0`, and `L66` exposes Redis password via CLI flag (`-a`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-DCY-01` | **S1** | `[CFG]` | `docker-compose.yml:40,60,87-89,122` | Embeds hardcoded fallback DB/Redis/JWT production secrets (`:-nirmaya_*` `L40, L60, L88-89`) and omits `BACKEND_API_URL=http://backend:8000` on `frontend` (`L118-123`). |
| `CFG-DCY-02` | **S2** | `[CFG]` | `docker-compose.yml:78,112,122` | Uses stale `v0.4.0` image tags (`VERSION` is `1.2.0`), lacks `deploy.resources.limits` cgroup caps, and provides `NEXT_PUBLIC_API_URL` too late for Stage 2 Next.js compilation. |
| `CFG-DCY-03` | **S3** | `[CFG]` | `docker-compose.yml:1,66,99` | Uses deprecated top-level `version: '3.8'` (`L1`), passes Redis password via process argv `-a` (`L66`), and probes `/api/v1/health` (`L99`). |
| `CFG-DCY-04` | **S4** | `[REL]` | `docker-compose.yml:14-70,138-161` | Clean 5-service Alpine isolation with AOF Redis, HTTP/3 UDP `443`, named persistent volumes, and strict `service_healthy` startup ordering. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Required Secrets (`:?`), Wire `BACKEND_API_URL`, & Sync `v1.2.0` Tags (`CFG-DCY-01`, `CFG-DCY-02`)
```diff
--- a/docker-compose.yml
+++ b/docker-compose.yml
@@ -37,7 +37,7 @@
     environment:
       POSTGRES_DB: ${POSTGRES_DB:-nirmaya}
       POSTGRES_USER: ${POSTGRES_USER:-nirmaya_user}
-      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-nirmaya_secure_pass_2026}
+      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}
       PGDATA: /var/lib/postgresql/data/pgdata
@@ -57,7 +57,7 @@
   redis:
     image: redis:7-alpine
     container_name: nirmaya-redis
     restart: unless-stopped
-    command: ["redis-server", "--appendonly", "yes", "--requirepass", "${REDIS_PASSWORD:-nirmaya_redis_pass_2026}"]
+    command: ["redis-server", "--appendonly", "yes", "--requirepass", "${REDIS_PASSWORD:?Set REDIS_PASSWORD}"]
@@ -75,7 +75,7 @@
   backend:
     build:
       context: ./backend
       dockerfile: Dockerfile
-    image: nirmaya-backend:v0.4.0
+    image: nirmaya-backend:v1.2.0
@@ -85,10 +85,10 @@
     environment:
-      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER:-nirmaya_user}:${POSTGRES_PASSWORD:-nirmaya_secure_pass_2026}@postgres:5432/${POSTGRES_DB:-nirmaya}
-      REDIS_URL: redis://:${REDIS_PASSWORD:-nirmaya_redis_pass_2026}@redis:6379/0
-      SECRET_KEY: ${SECRET_KEY:-nirmaya_production_super_secret_jwt_key_2026_xyz}
+      DATABASE_URL: postgresql+asyncpg://${POSTGRES_USER:-nirmaya_user}:${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB:-nirmaya}
+      REDIS_URL: redis://:${REDIS_PASSWORD:?Set REDIS_PASSWORD}@redis:6379/0
+      SECRET_KEY: ${SECRET_KEY:?Set SECRET_KEY}
@@ -109,7 +109,7 @@
   frontend:
     build:
       context: ./frontend
       dockerfile: Dockerfile
-    image: nirmaya-frontend:v0.4.0
+    image: nirmaya-frontend:v1.2.0
@@ -119,6 +119,7 @@
       NODE_ENV: production
       PORT: 3000
       HOSTNAME: "0.0.0.0"
+      BACKEND_API_URL: http://backend:8000
       NEXT_PUBLIC_API_URL: ${NEXT_PUBLIC_API_URL:-https://api.nirmaya.health}
```
