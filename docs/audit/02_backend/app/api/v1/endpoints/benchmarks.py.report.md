# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/benchmarks.py`
- **Subsystem**: Performance Benchmarks & SLA Verification
- **Component**: Micro-benchmarking, Telemetry Export & Live Benchmark Runner Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Performance Tester / DevOps Client / Attacker]
                        │
  ┌─────────────────────┼─────────────────────┐
  ▼ (GET /summary)      ▼ (POST /run)         ▼ (GET /export)
[get_benchmark_...]   [run_live_benchmarks] [export_benchmark_...]
  │ (NO AUTH)           │ (UNAUTH DOS VECTOR) │ (NO AUTH EXPORT)
  ▼                     ▼                     ▼
[benchmark_service.   [benchmark_service.   [benchmark_service.
 get_summary()]        run_benchmarks()]     export_benchmarks()]
```

### Imports & Exports
- **Imports**: `typing`, `fastapi` (`APIRouter`, `HTTPException`, `Query`, `Response`, `status`), schemas from `app.schemas.benchmark`, `benchmark_service` from `app.services.benchmark_service`, `get_container_security_headers` from `app.core.container_security`.
- **Exports**: `router: APIRouter(prefix="/benchmarks")`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at root with tags `["Performance Benchmarks & SLAs"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/benchmarks.py` delivers system performance profiling and SLA compliance scoring:
1. `GET /benchmarks/summary`: Aggregates latency percentiles, throughput metrics, and SLA status across database, cache, crypto, and messaging.
2. `GET /benchmarks/suites` & `/suites/{subsystem}`: Catalogs calibrated baseline metrics for individual subsystems.
3. `POST /benchmarks/run`: Executes on-demand micro-benchmarks with caller-defined iteration counts and concurrency levels.
4. `GET /benchmarks/export`: Exports benchmark suites in JSON, CSV, or IEEE Markdown formats.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated Live Benchmark Execution (Asynchronous DoS Hazard)**:
   Lines 69-74 define `POST /benchmarks/run`. It accepts `request: BenchmarkRunRequest` without any authentication (`Depends(get_current_user)`). Any anonymous user can submit requests specifying hundreds of concurrent worker tasks and thousands of iterations. This forces the server into high-concurrency CPU and database load loops, starving production clinical traffic.
2. **Unauthenticated Hardware and Telemetry Disclosure**:
   `GET /summary` and `GET /export` expose host environment telemetry, server core counts, memory metrics, and latency performance curves without access control.
3. **Manual Security Header Injection**:
   Every route function manually mutates `response.headers` using `get_container_security_headers()`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-BNCH-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/benchmarks.py:69` | `run_live_benchmarks` is completely unauthenticated, enabling arbitrary remote callers to trigger high-concurrency micro-benchmarks and cause Denial of Service. |
| `BE-BNCH-EP-F02` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/benchmarks.py:24,82` | Benchmark summary and export endpoints disclose host hardware and architectural performance metrics to anonymous callers. |
| `BE-BNCH-EP-F03` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/benchmarks.py:26,39,52,71,87` | Redundant per-route loop injecting container security headers instead of middleware. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-BNCH-EP-P01`: Restrict Benchmark Execution to Administrators

```diff
--- a/backend/app/api/v1/endpoints/benchmarks.py
+++ b/backend/app/api/v1/endpoints/benchmarks.py
@@ -1,4 +1,6 @@
 from typing import Any, Dict, List
-from fastapi import APIRouter, HTTPException, Query, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.schemas.benchmark import (
@@ -69,3 +71,7 @@ async def get_suite_by_subsystem(subsystem: BenchmarkSubsystemEnum, response: Re
-async def run_live_benchmarks(request: BenchmarkRunRequest, response: Response) -> BenchmarkSuiteReport:
+async def run_live_benchmarks(
+    request: BenchmarkRunRequest,
+    response: Response,
+    current_user: User = Depends(get_current_user),
+) -> BenchmarkSuiteReport:
     """Trigger live execution of requested subsystem benchmarks and return aggregated performance report."""
+    if not getattr(current_user, "is_superuser", False) and getattr(current_user, "role", "") != "ADMIN":
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin authorization required to run benchmarks")
```
