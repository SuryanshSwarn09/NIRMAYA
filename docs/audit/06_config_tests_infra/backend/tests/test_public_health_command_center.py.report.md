# Codebase Technical Audit Report: backend/tests/test_public_health_command_center.py

**Target File**: `backend/tests/test_public_health_command_center.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Public Health Command Center & TRBAC Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_public_health_command_center.py` (412 LOC, `13` test functions, `13/13 PASSED` in Batch B6-06 `pytest` run) tests `command_center_service` regional LGD aggregations (`india.27.492`), sub-2ms SLA benchmark timing, outbreak heatmap filtering, ICU admission diversion (`> 85%`), workforce roster ratios, directive issuance, `verify_command_center_access` TRBAC boundaries, `/api/v1/admin/command-center/*` REST endpoints, and SQLAlchemy persistence for 3 command-center ORM models. Inspection identified **one S2 defect (`L166-195, L231-303, L310-412`)**: lacks an `autouse` reset fixture around `command_center_service` mutations (`L169, L287`), calls `/api/v1/admin/command-center/*` endpoints (including `POST /directives`) without any JWT Bearer authentication (`L231-303`) while testing an unauthenticated spoofable `x-officer-jurisdiction` header (`L299`), and invokes `await engine.dispose()` (`L412`) outside `try/finally`, plus **one S3 maintainability defect (`L23-24`)**: `2` unused imports (`app_models`, `is_territorial_access_allowed`).

### Architectural Topology & Flow
```text
  command_center_service (no autouse reset) + custom client fixture (L223-228)
   ├── Service Telemetry & TRBAC (L47-217): Pune LGD overview, 50-iter <2ms SLA, outbreaks, ICU, directives
   ├── Unauth /admin/command-center REST (L223-303): Overview, outbreaks, icu-beds, workforce, POST directives
   └── SQLAlchemy Model Persistence (L309-412): Outbreak, FacilityTelemetry, Directive (dispose outside finally)
```

### Imports and Exports
- **Imports**: `datetime` family, `time`, `uuid`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, DB/models/schemas/TRBAC/`command_center_service` (`L15-40`).
- **Exports**: `13` tests (`2` unused imports by AST: `app_models` `L23`, `is_territorial_access_allowed` `L24`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Telemetry & TRBAC Rules (`L47-217`)**:
   - Asserts seeded Pune (`india.27.492`) active case (`210`) & ICU capacity (`172`) math, benchmarks 50 consecutive queries under 2ms, validates downward-only LGD TRBAC rules, and issues directives across districts.
2. **REST Endpoints & ORM Storage (`L223-412`)**:
   - Exercises `/api/v1/admin/command-center/*` endpoints without Bearer JWTs, verifies `403` when spoofable `x-officer-jurisdiction` violates territory boundaries, and persists all 3 command-center SQLAlchemy tables in SQLite.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Admin Governance, Singleton Isolation & Pool Cleanup
- **Requirement**: `/api/v1/admin/command-center/*` endpoints should verify signed JWT admin/officer identity rather than trusting bare `x-officer-jurisdiction` request headers; tests mutating `command_center_service` require an `autouse` cleanup fixture; async SQLite engines must dispose in `finally`.
- **Implementation State**: `L232-302` asserts `200`/`201` on completely unauthenticated admin command-center calls and relies solely on a client header `x-officer-jurisdiction` (`L299`); `L412` places `engine.dispose()` outside `try/finally`; `L24` leaves `is_territorial_access_allowed` unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-PHCC-01` | **S2** | `[TST]` | `backend/tests/test_public_health_command_center.py:166-195,231-303,412` | Lacks `autouse` reset fixture around `command_center_service` directive state; calls `/api/v1/admin/command-center/*` (including `POST /directives`) without JWT authentication while testing spoofable `x-officer-jurisdiction` (`L299`); calls `engine.dispose()` outside `try/finally` (`L412`). |
| `TST-PHCC-02` | **S3** | `[MAINT]` | `backend/tests/test_public_health_command_center.py:23-24` | `2` unused imports (`app_models`, `is_territorial_access_allowed`). |
| `TST-PHCC-03` | **S4** | `[SEC]` | `backend/tests/test_public_health_command_center.py:200-217,310-411` | Clean validation of downward LGD TRBAC boundary containment (`india.27.492` vs `india.27`/`india.27.493`) and SQLAlchemy persistence across all 3 command-center models (`13/13 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Import & Guard `engine.dispose()` Inside `try/finally` (`TST-PHCC-01`, `TST-PHCC-02`)
```diff
--- a/backend/tests/test_public_health_command_center.py
+++ b/backend/tests/test_public_health_command_center.py
@@ -21,7 +21,7 @@
 from httpx import ASGITransport, AsyncClient
 from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
 
 from app import models as app_models  # noqa: F401
-from app.core.territorial_rbac import is_territorial_access_allowed, verify_command_center_access
+from app.core.territorial_rbac import verify_command_center_access
 from app.db.base import Base
@@ -322,7 +322,8 @@
     async with engine.begin() as conn:
         await conn.run_sync(Base.metadata.create_all)
 
-    async with session_factory() as session:
+    try:
+      async with session_factory() as session:
         now = datetime.now(timezone.utc)
@@ -409,4 +410,5 @@
         assert res_d.issuing_officer_id == user.id
         assert res_d.is_active is True
 
-    await engine.dispose()
+    finally:
+        await engine.dispose()
```
