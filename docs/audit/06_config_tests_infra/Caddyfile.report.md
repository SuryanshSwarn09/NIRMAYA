# Codebase Technical Audit Report: Caddyfile

**Target File**: `Caddyfile`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Production Caddy Reverse Proxy & TLS 1.3 Gateway  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`Caddyfile` (84 LOC) configures automated HTTPS (TLS 1.3 + HTTP/3 QUIC), security headers, WebSockets, API routing, and Next.js frontend proxying.

Cross-checking against [backend/app/main.py](file:///e:/nirmaya-side/backend/app/main.py#L40-L79) and `.env.production.example` revealed:
- **S1 (`CFG-CAD-01`)**: Explicitly exposes **`/docs*`, `/redoc*`, `/openapi.json`** in production (`L66`), enforces global `Permissions-Policy "camera=(), microphone=(), geolocation=()"` (`L41`, blocking WebRTC telemedicine media), and **omits `/v0.5/*`**, routing NHA ABDM Gateway webhooks (`main.py:73-76`) to `frontend:3000` (`404`).
- **S2 (`CFG-CAD-02`)**: Injects deprecated `X-XSS-Protection "1; mode=block"` (`L39`), omits `Content-Security-Policy`, and ignores `.env.production.example`'s `API_DOMAIN_NAME` (`api.nirmaya.health`).

### Architectural Topology & Flow
```text
  HTTPS :443 ({$DOMAIN_NAME}) ──▶ Caddyfile (`L1-84`)
                                    ├── /ws/* -> backend:8000 (keepalive 60s)
                                    ├── /api/*, /docs*, /redoc* -> backend:8000 (/v0.5/* MISSED!)
                                    └── * -> frontend:3000 (camera/mic blocked globally)
```

### Imports and Exports
- **Configuration / Infrastructure Artifact**: Root or backend deployment config registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Configuration Coverage (lines 1–84)**:
   - Disables admin API & enables HTTP/3 (`L13-19`), enforces TLS 1.3 ciphers (`L26-29`), configures Zstd/Gzip and security headers (`L32-44`), and routes `/ws/*`, `/api/*`, and frontend (`L49-83`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Secret Hygiene, Service Wiring & Dependency Parity
- **Requirement**: Production ingress must forward ABDM `/v0.5/*` webhooks to backend, avoid exposing unauthenticated API docs, and permit scoped camera/mic only if telemedicine is enabled.
- **Implementation State**: Verified via full file inspection and cross-checking against `app/core/config.py`, `app/main.py`, `docker-compose*.yml`, and backend AST imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-CAD-01` | **S1** | `[CFG]` | `Caddyfile:41,66-73` | Publicly proxies `/docs*`, `/redoc*`, `/openapi.json` (`L66`), globally disables `camera=(), microphone=()` (`L41`, breaking telemedicine), and omits `/v0.5/*` ABDM Gateway webhook routing (`main.py:73-76`). |
| `CFG-CAD-02` | **S2** | `[CFG]` | `Caddyfile:24,35-44` | Emits deprecated `X-XSS-Protection "1; mode=block"` (`L39`), omits `Content-Security-Policy`, and ignores `API_DOMAIN_NAME` host binding. |
| `CFG-CAD-03` | **S3** | `[CFG]` | `Caddyfile:55,71,81` | Explicit `header_up X-Forwarded-For {remote_host}` overrides Caddy's built-in trusted-proxy forwarding. |
| `CFG-CAD-04` | **S4** | `[CFG]` | `Caddyfile:26-32,42-43` | Enforces TLS 1.3 AEAD ciphers, Zstd/Gzip compression, and strips `Server`/`X-Powered-By` headers. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Route `/v0.5/*` Webhooks, Remove Public Docs Exposure, Scope Telemedicine Permissions, & Drop Legacy Header (`CFG-CAD-01, CFG-CAD-02`)
```diff
--- a/Caddyfile
+++ b/Caddyfile
@@ -38,5 +38,6 @@
         X-Frame-Options "DENY"
-        X-XSS-Protection "1; mode=block"
+        X-XSS-Protection "0"
         Referrer-Policy "strict-origin-when-cross-origin"
-        Permissions-Policy "camera=(), microphone=(), geolocation=()"
+        Permissions-Policy "camera=(self), microphone=(self), geolocation=()"
+        Content-Security-Policy "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'"
         -Server
@@ -65,3 +66,3 @@
     @api {
-        path /api/* /docs* /redoc* /openapi.json
+        path /api/* /v0.5/*
     }
```
