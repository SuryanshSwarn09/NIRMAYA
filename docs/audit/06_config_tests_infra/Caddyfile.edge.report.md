# Codebase Technical Audit Report: Caddyfile.edge

**Target File**: `Caddyfile.edge`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Edge Clinic Local Caddy Reverse Proxy Config  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`Caddyfile.edge` (29 LOC) routes offline clinic HTTP traffic (`:80`) to `backend:8000` and `frontend:3000`.

Inspection identified **one S2 routing & hardening defect (`L12–29`)**: exposes `/docs*` and `/openapi.json` (`L23`), omits `/v0.5/*` local bridge routes, and omits all HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).

### Architectural Topology & Flow
```text
  HTTP :80 ──▶ Caddyfile.edge (`L1-29`)
                 ├── /ws/* -> backend:8000
                 ├── /api/*, /docs*, /openapi.json -> backend:8000 (missing /v0.5/* & headers)
                 └── * -> frontend:3000
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root or backend deployment config registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Configuration Coverage (lines 1–29)**:
   - Disables Caddy admin & auto HTTPS (`L7-10`), enables Zstd/Gzip (`L13`), and proxies `/ws/*`, `/api/*`, and `*` (`L16-28`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Secret Hygiene, Service Wiring & Dependency Parity
- **Requirement**: Even offline edge gateways must enforce baseline framing/MIME security headers and avoid advertising Swagger endpoints.
- **Implementation State**: Verified via full file inspection and cross-checking against `app/core/config.py`, `app/main.py`, `docker-compose*.yml`, and backend AST imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-CADE-01` | **S2** | `[CFG]` | `Caddyfile.edge:12-28` | Omits security headers (`nosniff`, `DENY`, `Referrer-Policy`), exposes `/docs*` and `/openapi.json`, and omits `/v0.5/*` matching. |
| `CFG-CADE-02` | **S3** | `[CFG]` | `Caddyfile.edge:12,19` | Listens on all interfaces (`:80`) without LAN bind guidance or WebSocket `keepalive` tuning. |
| `CFG-CADE-03` | **S4** | `[CFG]` | `Caddyfile.edge:7-13` | Correctly configures `auto_https off` and Zstd/Gzip compression for offline LAN clinics. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add Security Headers & `/v0.5/*` Proxy Rule While Closing Public Docs Routes (`CFG-CADE-01`)
```diff
--- a/Caddyfile.edge
+++ b/Caddyfile.edge
@@ -14,2 +14,10 @@
 
+    header {
+        X-Content-Type-Options "nosniff"
+        X-Frame-Options "DENY"
+        Referrer-Policy "strict-origin-when-cross-origin"
+        -Server
+        -X-Powered-By
+    }
+
     # Route WebSockets to Edge Backend
@@ -22,3 +30,3 @@
     @api {
-        path /api/* /docs* /openapi.json
+        path /api/* /v0.5/*
     }
```
