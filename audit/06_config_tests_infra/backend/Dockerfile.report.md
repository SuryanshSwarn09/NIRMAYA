# Codebase Technical Audit Report: backend/Dockerfile

**Target File**: `backend/Dockerfile`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Multi-Stage Alpine FastAPI Container Build  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/Dockerfile` (92 LOC) builds a two-stage `python:3.12-alpine` image running Uvicorn as non-root `nirmaya` (`10001:10001`).

Cross-checking against `VERSION`, `docker-compose.edge.yml`, and `backend/requirements.txt` found **one S2 multi-issue defect (`L31, L42, L80, L83`)**:
- Labels `org.opencontainers.image.version="0.4.0"` (`L42`) instead of `VERSION` (`1.2.0`).
- Drops privileges to UID `10001` (`L83`) without creating a `nirmaya`-owned `/data` mount directory (blocking edge `sqlite+aiosqlite:////data/nirmaya_edge.db` writes).
- Installs `requirements.txt` containing `pytest` test packages into production and runs healthcheck against `/api/v1/health` (`L80`), which returns `200 OK` even if the database is down.

### Architectural Topology & Flow
```text
  python:3.12-alpine builder (`L9-31`) ──▶ /opt/venv (includes pytest via requirements.txt)
  python:3.12-alpine runtime (`L37-92`) ──▶ UID 10001 -> /app/docker-entrypoint.sh -> uvicorn
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root or backend deployment config registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Configuration Coverage (lines 1–92)**:
   - Stage 1 (`L9-31`) compiles wheels into `/opt/venv`; Stage 2 (`L37-92`) installs `libpq`/`curl`/`tzdata`, adds `nirmaya` UID/GID `10001`, copies code, sets OCI healthcheck (`L79-80`), and runs `docker-entrypoint.sh` (`L89-92`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Secret Hygiene, Service Wiring & Dependency Parity
- **Requirement**: Container metadata must match `VERSION`, grant UID `10001` write access to `/data` when mounted, and stay free of test tooling.
- **Implementation State**: Verified via full file inspection and cross-checking against `app/core/config.py`, `app/main.py`, `docker-compose*.yml`, and backend AST imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-DKF-01` | **S2** | `[CFG]` | `backend/Dockerfile:31,42,55-83` | Hardcodes stale `0.4.0` image version (`L42` vs `VERSION` `1.2.0`), bundles `pytest` via `requirements.txt` (`L31`), and omits writable `/data` dir creation for non-root UID `10001` edge SQLite volumes. |
| `CFG-DKF-02` | **S3** | `[CFG]` | `backend/Dockerfile:9,37,49` | Uses unpinned floating `python:3.12-alpine` tags without digest pinning and bundles `curl` alongside Python runtime. |
| `CFG-DKF-03` | **S4** | `[CFG]` | `backend/Dockerfile:12-31,54-68,83` | Clean multi-stage Alpine build stripping compilers/headers, CIS 4.1 UID `10001` isolation, `PYTHONDONTWRITEBYTECODE=1`, and `TZ=Asia/Kolkata`. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync OCI Version to `1.2.0` & Provision UID `10001` `/data` Mount Ownership (`CFG-DKF-01`)
```diff
--- a/backend/Dockerfile
+++ b/backend/Dockerfile
@@ -41,3 +41,3 @@
       org.opencontainers.image.description="Unified Health Interoperability Network & Longitudinal Vault Backend" \
-      org.opencontainers.image.version="0.4.0" \
+      org.opencontainers.image.version="1.2.0" \
       org.opencontainers.image.licenses="Apache-2.0"
@@ -55,3 +55,4 @@
 RUN addgroup -g 10001 -S nirmaya && \
-    adduser -u 10001 -S -G nirmaya -h /app -s /sbin/nologin nirmaya
+    adduser -u 10001 -S -G nirmaya -h /app -s /sbin/nologin nirmaya && \
+    mkdir -p /data && chown nirmaya:nirmaya /data
 
```
