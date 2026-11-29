# Codebase Technical Audit Report: api/v1/endpoints/legacy_his.py

**Target File**: `backend/app/api/v1/endpoints/legacy_his.py`  
**Subsystem**: Backend API / PostgreSQL FDW & Legacy HIS Federation  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/legacy_his.py` provides the REST API layer for PostgreSQL Foreign Data Wrapper (`postgres_fdw`) integration and SQL/MED read-only federation across external legacy Hospital Information Systems (HIS). It supports registering and testing foreign database connections, searching patients across federated tables, fetching longitudinal FHIR R4 timelines, importing legacy records, and generating `CREATE SERVER` / `USER MAPPING` DDL scripts. **All 9 routes in this router completely lack authentication or role authorization (`get_current_user` is absent)**. Anonymous attackers can register arbitrary external database endpoints and perform connectivity probes (SSRF / port scanning), exfiltrate federated patient demographics and clinical histories, and extract database administrator SQL/MED DDL topology. Moreover, `import_legacy_record` computes an in-memory provenance SHA-256 digest and claims import success without persisting any resources to PostgreSQL.

### Architectural Topology & Flow
```
                        [Hospital DBA / Attacker / Clinician]
                                          │
                                          ▼
                 FastAPI Router (`legacy_his.py`, ZERO AUTHENTICATION)
                                          │
         ┌────────────────────────────────┼────────────────────────────────┐
         ▼                                ▼                                ▼
[Foreign Server Config / SSRF]   [Federated PHI Queries]          [Import & DBA DDL]
 - `GET /servers`                 - `GET /patients`                - `POST /import/fhir`
 - `POST /servers` (Add DB Host)  - `GET /patients/{id}`             (In-memory hash only)
 - `POST /servers/test` (Ping)    - `GET /patients/{id}/timeline`  - `GET /ddl` (SQL/MED DDL)
         │                                │                        - `GET /telemetry`
         └────────────────────────────────┼────────────────────────────────┘
                                          │ (Per-handler security header loop)
                                          ▼
                                `legacy_his_service`
                                          │
                        Federated HIS Adapters / In-Memory Store
```

### Imports and Exports
- **External Imports**: `typing.Any`, `typing.Dict`, `typing.List`, `typing.Optional`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.Response`, `fastapi.status`, `pydantic.BaseModel`, `pydantic.Field` (plus inline `import hashlib` at line 190).
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.legacy_his.FederatedPatientView`, `FederationEngineTelemetry`, `FederationQueryRequest`, `FederationQueryResponse`, `LegacyConnectionConfig`, `ServerHealthCheckResult`, `SqlMedDdlResponse`
  - `app.services.legacy_his_service.legacy_his_service`
- **Exposed Routes**:
  - `GET /servers` -> `list_foreign_servers`
  - `POST /servers/test` -> `test_foreign_server`
  - `POST /servers` -> `register_foreign_server`
  - `GET /patients` -> `search_federated_patients`
  - `GET /patients/{patient_id}` -> `get_federated_patient`
  - `GET /patients/{patient_id}/timeline` -> `get_federated_patient_timeline`
  - `POST /import/fhir` -> `import_legacy_record`
  - `GET /telemetry` -> `get_federation_telemetry`
  - `GET /ddl` -> `generate_sql_med_ddl`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Inline Request/Response Schemas (lines 25–43)**:
   - Defines `ServerTestRequest`, `ImportFhirRequest`, and `ImportFhirResponse` inline inside the router module rather than `app.schemas.legacy_his`.

2. **Foreign Database Registration & Connectivity Probing (`list_foreign_servers`, `register_foreign_server`, `test_foreign_server`)**:
   - `list_foreign_servers` (lines 45–56): Returns configured external hospital database entries via `legacy_his_service.list_servers()`.
   - `register_foreign_server` (lines 76–90): Accepts a `LegacyConnectionConfig` specifying database engine, host, port, and credentials, registering it without verifying caller privileges.
   - `test_foreign_server` (lines 59–74): Triggers connectivity and version latency checks against a registered `server_id` without authentication.

3. **Federated Patient Search & Clinical Timelines (`search_federated_patients`, `get_federated_patient`, `get_federated_patient_timeline`)**:
   - `search_federated_patients` (lines 92–119): Searches federated records by name, phone, ABHA, or Medical Record Number (`mrn`) using offset/limit pagination.
   - `get_federated_patient` (lines 121–142) & `get_federated_patient_timeline` (lines 144–165): Both invoke `legacy_his_service.get_patient_timeline(patient_id)`, returning full patient demographics, encounter counts, labs, and prescriptions anonymously.

4. **Legacy Import & SQL/MED DDL Export (`import_legacy_record`, `get_federation_telemetry`, `generate_sql_med_ddl`)**:
   - `import_legacy_record` (lines 167–203): Fetches the legacy timeline, counts resources (`1 + total_encounters + total_observations + total_prescriptions`), hashes the metadata string using inline `import hashlib` (lines 190–193), and returns `imported=True` without calling any PostgreSQL `AsyncSession` persistence logic.
   - `get_federation_telemetry` (lines 205–217) and `generate_sql_med_ddl` (lines 219–237): Return cache hit telemetry and generate SQL/MED `CREATE SERVER` and `USER MAPPING` DDL strings unauthenticated.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Infrastructure Server Registration & SSRF Prevention
- **Requirement**: Managing external database connectors (`CREATE SERVER`, connection hosts, ports, credentials) and executing outbound network pings must require System Administrator privileges and egress host allowlisting to prevent SSRF and internal subnet reconnaissance.
- **Implementation State**: `register_foreign_server` (lines 76–90) and `test_foreign_server` (lines 59–74) execute unauthenticated. An attacker can register internal network hosts or arbitrary PostgreSQL/MySQL endpoints and trigger connection tests.

### 2. Invariant: Federated Clinical Data Confidentiality
- **Requirement**: Searching across hospital Medical Record Numbers (MRNs), phone numbers, ABHAs, and retrieving longitudinal encounters, LOINC lab results, and prescriptions must require authenticated clinician or patient authorization.
- **Implementation State**: Lines 92–165 contain no `Depends(get_current_user)` dependency, turning federated legacy hospital databases into an unauthenticated public search index.

### 3. Invariant: Transactional Import Persistence Guarantee
- **Requirement**: An API returning `"imported": true` with `"Successfully federated and imported ... clinical resources"` and a cryptographic provenance hash must execute an atomic database write (`AsyncSession` commit) before acknowledging persistence.
- **Implementation State**: `import_legacy_record` (lines 174–202) injects no database session (`get_db` is absent) and calls no persistence service; it merely hashes strings (`import:{patient_id}:{mrn_no}:{total_resources}`) and fabricates a successful import response.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-LHIS-EP-F01` | **S1** | `[SEC]` | `legacy_his.py:59-90` | `register_foreign_server` and `test_foreign_server` lack authentication, allowing anonymous attackers to register arbitrary external DB hosts and trigger connectivity probes (SSRF / port scanning). |
| `BE-LHIS-EP-F02` | **S1** | `[SEC]` | `legacy_his.py:92-165` | `search_federated_patients`, `get_federated_patient`, and `get_federated_patient_timeline` completely omit authentication, exposing legacy hospital patient PII, MRNs, and clinical histories to public scraping. |
| `BE-LHIS-EP-F03` | **S1** | `[SEC]` | `legacy_his.py:167-203` | `import_legacy_record` lacks authentication, permitting unauthenticated callers to invoke vault ingestion workflows without clinical or administrative authorization. |
| `BE-LHIS-EP-F04` | **S2** | `[SEC]` | `legacy_his.py:45-56,205-237` | `list_foreign_servers`, `get_federation_telemetry`, and `generate_sql_med_ddl` are unauthenticated, leaking external HIS server listings, federation telemetry, and PostgreSQL `CREATE SERVER` / `USER MAPPING` DDL topology. |
| `BE-LHIS-EP-F05` | **S2** | `[QUAL]` | `legacy_his.py:181-202` | `import_legacy_record` calculates a synthetic provenance SHA-256 hash and claims successful vault import without injecting a database session or persisting any FHIR resources. |
| `BE-LHIS-EP-F06` | **S3** | `[QUAL]` | `legacy_his.py:25-43,54,70,87,108,132,155,178,190,214,231` | Ad-hoc Pydantic schemas in endpoint file, redundant duplicate timeline lookups in `get_federated_patient` vs `/timeline`, inline `import hashlib` inside async handler, and 9x duplicated security header loops. |
| `BE-LHIS-EP-F07` | **S4** | `[DOC]` | `legacy_his.py:1-4` | Missing documentation on `postgres_fdw` credential isolation (`pg_user_mappings` access restrictions) and read-only enforcement guarantees. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Administrator & Clinician Authentication Across Legacy HIS Router (`BE-LHIS-EP-F01`, `BE-LHIS-EP-F02`, `BE-LHIS-EP-F03`, `BE-LHIS-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/legacy_his.py
+++ b/backend/app/api/v1/endpoints/legacy_his.py
@@ -4,9 +4,12 @@ Legacy Hospital Information System (HIS) Read-Only Federation.
 """
 
 from typing import Any, Dict, List, Optional
-from fastapi import APIRouter, HTTPException, Query, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
 from pydantic import BaseModel, Field
 
+from app.core.dependencies import get_current_user, require_roles
+from app.models.enums import UserRole
+from app.models.user import User
 from app.core.container_security import get_container_security_headers
 from app.schemas.legacy_his import (
     FederatedPatientView,
@@ -19,7 +22,10 @@ from app.schemas.legacy_his import (
 )
 from app.services.legacy_his_service import legacy_his_service
 
-router = APIRouter()
+router = APIRouter(
+    dependencies=[Depends(require_roles([UserRole.ADMIN, UserRole.DOCTOR]))],
+    responses={403: {"description": "Clinical or administrative privileges required"}},
+)
 
@@ -64,7 +70,8 @@ router = APIRouter()
 async def test_foreign_server(
-    request: ServerTestRequest, response: Response
+    request: ServerTestRequest,
+    response: Response,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
 ) -> ServerHealthCheckResult:
@@ -82,7 +89,8 @@ async def test_foreign_server(
 async def register_foreign_server(
-    config: LegacyConnectionConfig, response: Response
+    config: LegacyConnectionConfig,
+    response: Response,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
 ) -> LegacyConnectionConfig:
@@ -225,6 +233,7 @@ async def get_federation_telemetry(response: Response) -> FederationEngineTeleme
 async def generate_sql_med_ddl(
     response: Response,
     server_id: str = Query(..., description="Registered legacy server ID"),
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
 ) -> SqlMedDdlResponse:
```

### Patch 2: Avoid Misleading Import Success & Hoist Hashlib Import (`BE-LHIS-EP-F05`)
```diff
--- a/backend/app/api/v1/endpoints/legacy_his.py
+++ b/backend/app/api/v1/endpoints/legacy_his.py
@@ -1,6 +1,7 @@
 """FastAPI REST router for PostgreSQL Foreign Data Wrapper (postgres_fdw) and
 
 Legacy Hospital Information System (HIS) Read-Only Federation.
 """
 
+import hashlib
 from typing import Any, Dict, List, Optional
 from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
@@ -188,15 +189,14 @@ async def import_legacy_record(
     # 1 patient + encounters + observations + prescriptions
     total_resources = 1 + view.total_encounters + view.total_observations + view.total_prescriptions
-    import hashlib
     prov_hash = hashlib.sha256(
         f"import:{view.patient_id}:{view.mrn_no}:{total_resources}".encode()
     ).hexdigest()
 
+    raise HTTPException(
+        status_code=status.HTTP_501_NOT_IMPLEMENTED,
+        detail="Persistent FHIR vault import transaction is not yet wired to PostgreSQL AsyncSession",
+    )
```
