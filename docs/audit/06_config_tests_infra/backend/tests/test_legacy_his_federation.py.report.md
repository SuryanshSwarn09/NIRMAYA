# Codebase Technical Audit Report: backend/tests/test_legacy_his_federation.py

**Target File**: `backend/tests/test_legacy_his_federation.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / SQL-MED Legacy HIS Federation Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_legacy_his_federation.py` (295 LOC, `16` test functions, `16/16 PASSED` in Batch B6-05 `pytest` run) tests `LegacyHisFederationService`: legacy server registration, AST read-only query enforcement, PostgreSQL FDW/SQL-MED DDL generation, federated patient/timeline search, LOINC/FHIR normalization, SHA provenance hashing, query caching, and REST endpoints (`/api/v1/his/*`). Inspection identified **one S2 defect (`L26-28, L157-294`)**: creates an unclosed module-level `TestClient(app)` (`L28`) skipping Starlette lifespan/socket teardown, invokes unauthenticated PHI/SSRF/mutation endpoints (`/servers/test`, `/patients/{id}/timeline`, `/ddl`, `/import/fhir` `L254-294`) against the global `legacy_his_service` singleton with no reset fixture, and inspects private attributes (`_patients_db`, `_observations_db`, `_encounters_db`, `_prescriptions_db`, `_cache_hits`), plus **one S3 maintainability defect (`L10, L18`)**: `3` unused imports (`FhirResourceTypeEnum`, `LegacyPatientRecord`, `legacy_his_service`).

### Architectural Topology & Flow
```text
  Unclosed TestClient(app) (L28) + LegacyHisFederationService (fresh_service vs global singleton)
   ├── Read-Only AST & DDL Tests (L36-111): Blocks INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE/EXEC/GRANT
   ├── FHIR Mapping & Private Internals (L114-251): Reads _patients_db/_cache_hits directly
   └── Unauthenticated API Route Calls (L254-295): /his/servers, /servers/test, /patients, /ddl, /import/fhir
```

### Imports and Exports
- **Imports**: `pytest`, `TestClient`, `app`, `FhirResourceTypeEnum` (unused), `LegacyPatientRecord` (unused), `LegacySystemTypeEnum`, `SqlMedServerRegistrationRequest`, `LegacyHisFederationService`, `legacy_his_service` (unused) (`L1-25`).
- **Exports**: `16` tests (`3` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **FDW Validation & Federated Mapping (`L36-251`)**:
   - Uses a `fresh_service` fixture (`L31-33`) to verify mutating SQL blocking, PostgreSQL `CREATE SERVER` / `IMPORT FOREIGN SCHEMA` DDL output, MRN/name search, LOINC mapping, provenance hashes, and cache hit counters via private `_cache_hits`.
2. **REST Endpoint Integration (`L254-295`)**:
   - Sends unauthenticated requests via module-level `client` to `/api/v1/his/servers`, `/servers/test`, `/patients`, `/patients/{id}/timeline`, `/ddl`, and `/import/fhir`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Resource Lifecycle Management, Auth Enforcement & Public Interfaces
- **Requirement**: Tests should use context-managed `TestClient` (or shared `conftest.client`), avoid mutating unsandboxed singletons without teardown, reject anonymous access (`401`) on clinical federation routes, and assert public APIs rather than private `_`-prefixed dicts.
- **Implementation State**: `L28` opens `TestClient(app)` globally without `__enter__`/`close()`, `L254-294` mutates global `legacy_his_service` unauthenticated, `L157-233` accesses private `_patients_db`..`_cache_hits`, and `L10`/`L18` retain `3` unused imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-HIS-01` | **S2** | `[TST]` | `backend/tests/test_legacy_his_federation.py:26-28,157-294` | Unclosed module-level `TestClient(app)` (`L28`); tests unauthenticated PHI/SSRF/import endpoints against global `legacy_his_service` (`L254-294`) with no cleanup; couples to private `_patients_db`/`_cache_hits` attributes (`L157-233`). |
| `TST-HIS-02` | **S3** | `[MAINT]` | `backend/tests/test_legacy_his_federation.py:10,18` | `3` unused imports (`FhirResourceTypeEnum`, `LegacyPatientRecord`, `legacy_his_service`). |
| `TST-HIS-03` | **S4** | `[SEC]` | `backend/tests/test_legacy_his_federation.py:67-111,203-218` | Solid AST read-only query guard suite confirming mutation/DDL statement rejection and deterministic FHIR provenance hashing (`16/16 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Scope `TestClient` Inside Generator Fixture (`TST-HIS-01`, `TST-HIS-02`)
```diff
--- a/backend/tests/test_legacy_his_federation.py
+++ b/backend/tests/test_legacy_his_federation.py
@@ -7,26 +7,25 @@
 from app.main import app
 from app.schemas.legacy_his import (
-    FhirResourceTypeEnum,
-    LegacyPatientRecord,
     LegacySystemTypeEnum,
     SqlMedServerRegistrationRequest,
 )
 from app.services.legacy_his_service import (
     LegacyHisFederationService,
-    legacy_his_service,
 )
 
 
-# Pre-initialize test client
-client = TestClient(app)
-
-
 @pytest.fixture
 def fresh_service():
     return LegacyHisFederationService()
+
+
+@pytest.fixture
+def api_client():
+    with TestClient(app) as tc:
+        yield tc
```
