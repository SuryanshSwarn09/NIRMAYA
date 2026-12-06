# Codebase Technical Audit Report: backend/tests/test_abdm_m2_discovery.py

**Target File**: `backend/tests/test_abdm_m2_discovery.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM M2 Care-Context Discovery Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_m2_discovery.py` (444 LOC, `10` test functions, `10/10 PASSED` in Batch B6-02 `pytest` run) tests Levenshtein similarity, honorific normalization, composite patient scoring, and M2 discovery routes (`/v0.5/care-contexts/discover` and `/api/v1/abdm/discovery/simulate`). Inspection uncovered **one S2 defect (`L59-88, L365-384`)**: `discovery_test_env` leaves `app.dependency_overrides.clear()` outside `try/finally`, does not reset the shared `webhook_audit_store` singleton (`L365-367`), and calls `/api/v1/abdm/discovery/simulate` without authentication headers (`L381`).

### Architectural Topology & Flow
```text
  discovery_test_env (L59-88: SQLite + get_db override, NO webhook_audit_store.clear())
   ├── Fuzzy Match Engine (L175-332): Levenshtein, honorifics, composite score
   └── API Discovery Endpoints (L335-444): /v0.5/care-contexts/discover, /simulate (unauth), ambiguity 1441
```

### Imports and Exports
- **Imports**: `asyncio`, `date`, `datetime`, `timezone`, `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `Base`, `get_db`, `app`, `User`, `PatientProfile`, `Encounter`, `UserRole`, `Gender`, `GatewayPatientDiscoveryRequest` *(unused `L32`)*, `PatientDiscoverySimulateRequest` *(unused `L32`)*, `calculate_gender_similarity`, `calculate_name_similarity`, `calculate_yob_similarity`, `discover_patient_with_care_contexts`, `levenshtein_distance`, `levenshtein_ratio`, `resolve_patient_care_contexts` *(unused `L38`)*, `score_candidate_match`, `simulate_patient_discovery` *(unused `L38`)*, `strip_honorifics`, `webhook_audit_store` (`L1-56`).
- **Exports**: `discovery_test_env` fixture (`L59`) and 10 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Matching Algorithm Tests (`L175-332`)**:
   - Validates Levenshtein distance/ratio (`L175-183`), Indian honorific stripping (`Dr./Shri/Smt`, `L186-192`), fuzzy name scoring (`L195-204`), YOB/gender tolerances (`L207-220`), deterministic ABHA match (`L224-260`), and DB care-context attachment (`L299-332`).
2. **Webhook & Simulation Endpoint Tests (`L335-444`)**:
   - Exercises `/v0.5/care-contexts/discover` `202` callback capture via `webhook_audit_store` (`L335-367`), `/api/v1/abdm/discovery/simulate` (`L371-394`), and ambiguous `1441` multi-candidate rejection (`L398-444`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Global Singleton Reset & Protected Discovery Simulation
- **Requirement**: Tests reading `webhook_audit_store` must reset it before/after execution, clean `app.dependency_overrides` with `try/finally`, and avoid institutionalizing unauthenticated simulation endpoints.
- **Implementation State**: `L59-88` omits `webhook_audit_store.clear()` and `try/finally`; `L381` calls `/api/v1/abdm/discovery/simulate` unauthenticated (`200 OK`). AST inspection also confirmed `4` unused imports (`L32, L38`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-M2D-01` | **S2** | `[TST]` | `backend/tests/test_abdm_m2_discovery.py:59-88,365-384` | Omits `webhook_audit_store.clear()` in `discovery_test_env` causing cross-test state leakage (`L365`), uses `.clear()` outside `try/finally` (`L82-88`), and invokes `/api/v1/abdm/discovery/simulate` unauthenticated (`L381`). |
| `TST-ABDM-M2D-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_m2_discovery.py:32-38,137-139` | 4 unused schema/service imports (`GatewayPatientDiscoveryRequest`, `PatientDiscoverySimulateRequest`, `resolve_patient_care_contexts`, `simulate_patient_discovery`) plus extraneous blank lines (`L137-139`). |
| `TST-ABDM-M2D-03` | **S4** | `[ARCH]` | `backend/tests/test_abdm_m2_discovery.py:175-444` | Thoroughly exercises deterministic + fuzzy matching and NHA error code `1441` ambiguity defense (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports, Reset `webhook_audit_store`, & Scope `try/finally` Teardown (`TST-ABDM-M2D-01`)
```diff
--- a/backend/tests/test_abdm_m2_discovery.py
+++ b/backend/tests/test_abdm_m2_discovery.py
@@ -30,18 +30,11 @@
 from app.models.patient import PatientProfile
 from app.models.clinical import Encounter
 from app.models.enums import UserRole, Gender
-from app.schemas.abdm_m2 import (
-    GatewayPatientDiscoveryRequest,
-    PatientDiscoverySimulateRequest,
-)
 from app.services.abdm_discovery import (
     calculate_gender_similarity,
     calculate_name_similarity,
     calculate_yob_similarity,
     discover_patient_with_care_contexts,
     levenshtein_distance,
     levenshtein_ratio,
-    resolve_patient_care_contexts,
     score_candidate_match,
-    simulate_patient_discovery,
     strip_honorifics,
 )
@@ -57,6 +50,7 @@
 @pytest_asyncio.fixture
 async def discovery_test_env():
     """Provide isolated SQLite async engine and HTTPX client for M2 discovery tests."""
+    webhook_audit_store.clear()
     engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
     session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
@@ -78,13 +72,14 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        webhook_audit_store.clear()
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
