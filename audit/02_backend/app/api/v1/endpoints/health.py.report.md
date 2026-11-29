# Codebase Technical Audit Report: api/v1/endpoints/health.py

**Target File**: `backend/app/api/v1/endpoints/health.py`  
**Subsystem**: Backend API / System Health Check & Interoperability Telemetry  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/health.py` implements the `GET /health` system readiness and healthcare interoperability telemetry endpoint. It measures ASGI process uptime, performs a 2.0-second timeout-protected database probe via `check_db_health()`, determines active database driver metadata, and formats HL7 FHIR / ABDM readiness status inside `APIResponse[SystemHealthResponse]`. While lightweight and timeout-safe, the endpoint exhibits medium-risk operational and security flaws: raw database connection exception strings (`str(exc)`) are serialized directly into the unauthenticated JSON response (`DatabaseHealth.error`), risking disclosure of internal DB hosts, ports, and credentials errors; detailed environment/version/driver/pool configuration is publicly exposed without authentication; and when the primary database is unreachable (`overall_status == "degraded"`), the endpoint still returns HTTP `200 OK` with `success=True`, breaking container orchestrator and load-balancer readiness circuit-breaking.

### Architectural Topology & Flow
```
                    [Load Balancer / Kubernetes / Public Client]
                                         │
                                         ▼
                           FastAPI Route (`GET /health`)
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 │ `asyncio.wait_for(check_db_health(), 2.0s)`   │
                 └───────────────────────┬───────────────────────┘
                                         │
         ┌───────────────────────────────┴───────────────────────────────┐
         ▼                                                               ▼
[DB Healthy]                                                    [Timeout / Exception]
  - `overall_status = "healthy"`                                  - `overall_status = "degraded"`
  - Populates driver/pool metadata                                - Leaks raw `str(exc)` error
         │                                                               │
         └───────────────────────────────┬───────────────────────────────┘
                                         ▼
             Returns HTTP 200 OK (`success=True`, `SystemHealthResponse`)
```

### Imports and Exports
- **External Imports**: `asyncio`, `time`, `datetime.datetime`, `datetime.timezone`, `fastapi.APIRouter`, `fastapi.Request`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.config.settings`
  - `app.db.session.check_db_health`
  - `app.schemas.common.APIResponse`
  - `app.schemas.health.SystemHealthResponse`, `StandardsCompliance`, `DatabaseHealth`
- **Exposed Routes**:
  - `GET /health` -> `health_check`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Uptime & Correlation Extraction (lines 40–42)**:
   - Reads `start_time` from `request.app.state` (falling back to module initialization time `START_TIME`) to compute process uptime.
   - Extracts `request_id` injected by request correlation middleware from `request.state`.

2. **Database Health Probe (lines 45–60)**:
   - Invokes `check_db_health()` wrapped in `asyncio.wait_for(..., timeout=2.0)`.
   - On `asyncio.TimeoutError`, sets `status="unreachable"` with a generic timeout message.
   - On any other `Exception as exc`, catches it and stores `"error": str(exc)` inside `db_probe`.

3. **Driver Inspection & Schema Construction (lines 62–98)**:
   - Inspects substrings in `settings.DATABASE_URL` to tag driver as `"asyncpg"`, `"aiosqlite"`, or `"relational"`, and pulls `settings.DATABASE_POOL_SIZE`.
   - Builds `DatabaseHealth` including the raw `error` field.
   - Sets `overall_status` to `"healthy"` or `"degraded"`, yet unconditionally returns `APIResponse(success=True, ...)` with HTTP status code `200 OK` (line 25, lines 100–105).
   - Populates `StandardsCompliance` using `settings.FHIR_VERSION`, `settings.ABDM_SANDBOX_ENABLED`, and hardcoded `loinc_mapped=True`, `snomed_ct_ready=True`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Error Handling in Public Probes
- **Requirement**: Unauthenticated infrastructure health endpoints must never expose raw driver exception messages, internal IP addresses, port numbers, or authentication diagnostics in HTTP responses.
- **Implementation State**: Lines 54–60 capture arbitrary `Exception as exc` and embed `str(exc)` into `db_probe["error"]`, which is surfaced to callers at line 72 (`error=db_probe.get("error")`). During database outages, raw socket/asyncpg errors can expose internal network topology and PostgreSQL connection details.

### 2. Invariant: Readiness Probe HTTP Status Semantics
- **Requirement**: Container orchestrators (Docker `HEALTHCHECK`, Kubernetes `readinessProbe`, AWS ALB target groups) depend on non-2xx HTTP status codes (typically `503 Service Unavailable`) to drain traffic from unhealthy nodes when critical database dependencies fail.
- **Implementation State**: `health_check` declares static `status_code=status.HTTP_200_OK` (line 25) and explicitly returns `success=True` even when `db_status == "unreachable"` (lines 76–105). An unhealthy pod with a dead database continues returning HTTP `200 OK` and stays in the live load-balancing pool.

### 3. Invariant: Minimal Reconnaissance Surface on Public Endpoints
- **Requirement**: Detailed stack fingerprinting (application version, deployment environment name, database driver, pool sizes, sandbox mode status) should be restricted to authenticated admin observability routes rather than public health checks.
- **Implementation State**: Lines 62–98 disclose `settings.VERSION`, `settings.ENVIRONMENT`, database driver, `DATABASE_POOL_SIZE`, and `ABDM_SANDBOX_ENABLED` to any unauthenticated scanner.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-HLTH-EP-F01` | **S2** | `[SEC]` | `health.py:54-60,72` | Raw database exception string (`str(exc)`) is returned directly in unauthenticated `/health` response payload (`DatabaseHealth.error`), leaking internal DB hosts, ports, and driver failure strings. |
| `BE-HLTH-EP-F02` | **S2** | `[SEC]` | `health.py:62-98` | Unauthenticated `/health` endpoint leaks detailed infrastructure telemetry (`environment`, `version`, `driver`, `database_type`, `pool_size`, `abdm_sandbox`) enabling external attacker reconnaissance. |
| `BE-HLTH-EP-F03` | **S2** | `[QUAL]` | `health.py:25,76-105` | Returns HTTP `200 OK` and `success=True` even when `overall_status == "degraded"` and database is unreachable, breaking load-balancer and Kubernetes readiness circuit-breaking. |
| `BE-HLTH-EP-F04` | **S3** | `[QUAL]` | `health.py:91-96` | Hardcodes `loinc_mapped=True` and `snomed_ct_ready=True` statically in `StandardsCompliance` rather than querying live terminology dictionary state. |
| `BE-HLTH-EP-F05` | **S4** | `[DOC]` | `health.py:22-28` | Docstring lacks separation guidance between lightweight unauthenticated liveness probes and authenticated deep telemetry diagnostics. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Redact Raw DB Errors & Return HTTP 503 on Unhealthy Readiness (`BE-HLTH-EP-F01`, `BE-HLTH-EP-F03`)
```diff
--- a/backend/app/api/v1/endpoints/health.py
+++ b/backend/app/api/v1/endpoints/health.py
@@ -2,7 +2,8 @@
 
 import asyncio
 import time
-from fastapi import APIRouter, Request, status
+import logging
+from fastapi import APIRouter, Request, Response, status
 from datetime import datetime, timezone
 from app.core.config import settings
 from app.db.session import check_db_health
@@ -14,6 +15,7 @@ from app.schemas.health import (
 )
 
 router = APIRouter()
+logger = logging.getLogger(__name__)
 
 # Global process start timestamp for uptime calculation
 START_TIME = time.time()
@@ -26,7 +28,7 @@ START_TIME = time.time()
     tags=["Health & Telemetry"],
     summary="Verify cluster availability and healthcare standards compliance",
 )
-async def health_check(request: Request) -> APIResponse[SystemHealthResponse]:
+async def health_check(request: Request, response: Response) -> APIResponse[SystemHealthResponse]:
     """Execute deep health inspection.
 
     Validates:
@@ -52,11 +54,12 @@ async def health_check(request: Request) -> APIResponse[SystemHealthResponse]:
             "error": "Database probe timed out after 2.0s",
         }
     except Exception as exc:
+        logger.warning("Database health probe failed", exc_info=exc)
         db_probe = {
             "status": "unreachable",
             "latency_ms": None,
             "database_type": "unknown",
-            "error": str(exc),
+            "error": "Database probe failed",
         }
 
     driver_name = "asyncpg" if "asyncpg" in settings.DATABASE_URL else (
@@ -74,6 +77,9 @@ async def health_check(request: Request) -> APIResponse[SystemHealthResponse]:
     )
 
     overall_status = "healthy" if db_status == "healthy" else "degraded"
+    if overall_status != "healthy":
+        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
+
     message = (
         "NIRMAYA Health Interoperability Node is operational"
         if db_status == "healthy"
@@ -98,7 +104,7 @@ async def health_check(request: Request) -> APIResponse[SystemHealthResponse]:
     )
 
     return APIResponse[SystemHealthResponse](
-        success=True,
+        success=(overall_status == "healthy"),
         message=message,
         data=health_data,
         request_id=request_id,
```

### Patch 2: Gate Detailed Environment & Pool Configuration Behind Production Check (`BE-HLTH-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/health.py
+++ b/backend/app/api/v1/endpoints/health.py
@@ -68,11 +68,12 @@ async def health_check(request: Request, response: Response) -> APIResponse[Sys
     db_status = db_probe.get("status", "unreachable")
+    is_prod = settings.ENVIRONMENT == "production"
     database_health = DatabaseHealth(
         status=db_status,
-        driver=driver_name,
-        database_type=db_probe.get("database_type"),
+        driver="redacted" if is_prod else driver_name,
+        database_type="redacted" if is_prod else db_probe.get("database_type"),
         latency_ms=db_probe.get("latency_ms"),
         error=db_probe.get("error"),
-        pool_size=settings.DATABASE_POOL_SIZE if not settings.DATABASE_URL.startswith("sqlite") else None,
+        pool_size=None if is_prod else (settings.DATABASE_POOL_SIZE if not settings.DATABASE_URL.startswith("sqlite") else None),
     )
```
