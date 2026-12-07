# Codebase Technical Audit Report: backend/tests/test_week_10_e2e_verification.py

**Target File**: `backend/tests/test_week_10_e2e_verification.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM Milestone 2 HIP Bridge E2E Verification  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_week_10_e2e_verification.py` (508 LOC, `6` test functions, `6/6 PASSED` in Batch B6-07 `pytest` run) tests ABDM M2 webhook ingest and +/-300s clock drift/UUID replay guards (`/v0.5/users/auth/init`), patient discovery fuzzy matching (`/v0.5/care-contexts/discover`, `/api/v1/abdm/m2/bridge/discovery/simulate`), CareContext linking (`/v0.5/links/link/init`, `/confirm`), 3-strikes brute-force OTP lockout & TTL expiration, and M2 compliance reporting (`/api/v1/abdm/m2/bridge/audit`). Inspection identified **one S2 defect (`L65-168, L175-508`)**: `week_10_e2e_env` (`L65-168`) calls `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally` with `override_get_db` lacking rollback on exception (`L157-159`), omits an `autouse` fixture resetting `link_session_manager` / `webhook_audit_store` singletons across tests, validates unauthenticated M2 simulation/audit endpoints (`L232, L326, L488`) and webhook `/v0.5/*` routes lacking mTLS/gateway signature verification, and asserts sandbox `otp_sandbox_hint` exposure (`L338`) plus hardcoded OTPs (`"123456"`, `"654321"`, `"999888"`), plus **one S3 maintainability defect (`L18, L38-56`)**: `11` unused imports.

### Architectural Topology & Flow
```text
  week_10_e2e_env (L65-168, clear/dispose outside try/finally, shared link_session_manager)
   ├── Webhooks & Discovery (L175-281): /v0.5/* unauth ingest, +/-300s clock drift, honorific matching
   ├── Link Init & 3-Strikes OTP (L287-477): Phone masking + otp_sandbox_hint (L338) & 3-attempt lock
   └── Audit Compliance Report (L483-508): Unauth GET /api/v1/abdm/m2/bridge/audit -> ABDM_M2_CERTIFIED
```

### Imports and Exports
- **Imports**: `date`, `datetime`, `timedelta`, `timezone`, `uuid`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, DB/models/enums/`abdm_m2_bridge` schemas (`10` symbols, `7` unused)/`abdm_discovery`/`abdm_hip_bridge` (`3` unused)/`abdm_linkage` (`L11-62`).
- **Exports**: `6` tests (`11` unused imports: `settings`, `GatewayAuthInitQuery`, `GatewayAuthInitRequest`, `GatewayCareContextRef`, `GatewayLinkInitRequest`, `GatewayLinkPatient`, `GatewayPatientDiscoveryRequest`, `PatientDiscoveryQuery`, `get_bridge_status`, `validate_gateway_headers`, `webhook_audit_store`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Webhook Guards & Patient Matching (`L175-281`)**:
   - Seeds doctor/patient/appointment/order records, tests valid `/v0.5/users/auth/init` (`202`), rejects stale timestamps (`> 300s`) and invalid `REQUEST-ID` UUIDs (`400`), and verifies token-set name similarity after honorific removal.
2. **CareContext Linkage & M2 Certification (`L287-508`)**:
   - Exercises phone masking (`+91 ******3210`), `otp_sandbox_hint` leakage (`L338`), 3-strike brute-force session lockout, TTL expiration, and `/api/v1/abdm/m2/bridge/audit` summary verification.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown, Secret-Free Responses & Gateway Auth
- **Requirement**: DB override cleanup and engine disposal must reside in `try/finally`; link endpoints must never assert or rely on plaintext `otp_sandbox_hint` disclosure; ABDM M2 simulation/audit and `/v0.5/*` routes require authentication and gateway signature validation.
- **Implementation State**: `L167-168` executes outside `try/finally`, `L157-159` skips `rollback`, `L338` asserts non-null `otp_sandbox_hint`, `L232/326/488` run unauthenticated, and `11` imports sit unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-W10-01` | **S2** | `[TST]` | `backend/tests/test_week_10_e2e_verification.py:65-168,232-508` | `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally` (`L167-168`); lacks singleton cleanup for `link_session_manager`; validates unauthenticated bridge simulation/audit routes and `otp_sandbox_hint` secret leakage (`L338`). |
| `TST-W10-02` | **S3** | `[MAINT]` | `backend/tests/test_week_10_e2e_verification.py:18,38-56` | `11` unused imports (`settings`, `GatewayAuthInitQuery`, `GatewayAuthInitRequest`, `GatewayCareContextRef`, `GatewayLinkInitRequest`, `GatewayLinkPatient`, `GatewayPatientDiscoveryRequest`, `PatientDiscoveryQuery`, `get_bridge_status`, `validate_gateway_headers`, `webhook_audit_store`). |
| `TST-W10-03` | **S4** | `[SEC]` | `backend/tests/test_week_10_e2e_verification.py:175-221,425-477` | Solid verification of +/-300s clock-drift replay defense, UUID request-ID enforcement, 3-strikes OTP lockout, and TTL expiry rejections (`6/6 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 11 Unused Imports & Protect Teardown With `try/finally` (`TST-W10-01`, `TST-W10-02`)
```diff
--- a/backend/tests/test_week_10_e2e_verification.py
+++ b/backend/tests/test_week_10_e2e_verification.py
@@ -15,7 +15,6 @@
 from httpx import ASGITransport, AsyncClient
 from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
 
-from app.core.config import settings
 from app.db.base import Base
 from app.db.session import get_db
 from app.main import app
@@ -35,27 +34,15 @@
 from app.schemas.abdm_m2_bridge import (
     CareContextRepresentation,
-    GatewayAuthInitQuery,
-    GatewayAuthInitRequest,
-    GatewayCareContextRef,
     GatewayLinkConfirmConfirmation,
     GatewayLinkConfirmRequest,
-    GatewayLinkInitRequest,
-    GatewayLinkPatient,
-    GatewayPatientDiscoveryRequest,
-    PatientDiscoveryQuery,
 )
 from app.services.abdm_discovery import (
     calculate_name_similarity,
     remove_honorifics,
 )
 from app.services.abdm_hip_bridge import (
     generate_m2_audit_report,
-    get_bridge_status,
-    validate_gateway_headers,
-    webhook_audit_store,
 )
@@ -156,14 +143,18 @@
     async def override_get_db():
         async with session_factory() as session:
-            yield session
+            try:
+                yield session
+                await session.commit()
+            except Exception:
+                await session.rollback()
+                raise
 
     app.dependency_overrides[get_db] = override_get_db
 
     transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.clear()
+        await engine.dispose()
```
