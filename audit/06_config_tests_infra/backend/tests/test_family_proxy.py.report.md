# Codebase Technical Audit Report: backend/tests/test_family_proxy.py

**Target File**: `backend/tests/test_family_proxy.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Family Proxy & Dependent Management Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_family_proxy.py` (434 LOC, `25` test functions, `25/25 PASSED` in Batch B6-04 `pytest` run) tests proxy schemas, Zero-Contamination (`guardian != dependent`), DPDP Sec 9 consent attestation, age-of-majority (`< 18`), `APPOINTMENTS_ONLY` scoping, `/api/v1/patients/proxy/*` endpoints, and architecture documentation assertions. Inspection identified **one S2 defect (`L74-81, L130, L277-393`)**: API integration tests call all 9 `/api/v1/patients/proxy/*` endpoints completely unauthenticated via `conftest.client`, permanently mutating the live `family_proxy_service` singleton (`POST /relationships` at `L309` and `POST /revoke` on `rel-proxy-senior-002` at `L360`) with **no `autouse` reset fixture**, while touching private `_relationships` (`L75-81`) and hardcoding `"2000-01-01"` DOB (`L130`).

### Architectural Topology & Flow
```text
  FamilyProxyService unit instances (L72-270) vs shared family_proxy_service (L277-393, NO reset fixture)
   ├── Invariant Unit Tests (L72-270): self-proxy block, DPDP Sec 9, age <18, revoke, access scopes
   ├── Unauthenticated API Tests (L277-393): /relationships, /dependents, POST /revoke (mutates seed)
   └── Doc Presence Tests (L399-434): docs/reports/nirmaya-family-proxy-access-architecture.md & week-17.md
```

### Imports and Exports
- **Imports**: `os`, `date` *(unused `L2`)*, `datetime`, `timezone`, `pytest`, `AsyncClient`, `ValidationError`, `FamilyProxyCreateRequest`..`VerificationAuthorityEnum` (`ProxyAuditLogItem` *(unused `L7`)*), `FamilyProxyService`, `family_proxy_service` *(unused `L16`)* (`L1-16`).
- **Exports**: `25` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Zero-Contamination & Proxy Scope Rules (`L23-270`)**:
   - Validates enum bounds, blocks self-proxy (`pat-same-01`), mandates `guardian_consent_attestation=True`, rejects adults (`2000-01-01`) under `CHILD_MINOR`, revokes active proxies updating audit logs, and limits `APPOINTMENTS_ONLY` from `VIEW_CLINICAL_NOTES`.
2. **Proxy API & Doc Checks (`L277-434`)**:
   - Exercises GET/POST/revoke/audit/authorize-action routes unauthenticated (`L277-393`) and asserts documentation files exist relative to `__file__` (`L399-434`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Isolated Proxy Singleton State & Authenticated Delegation Controls
- **Requirement**: Integration tests invoking mutating `/api/v1/patients/proxy/*` routes must restore singleton state before/after tests (`try/finally` or `autouse`), validate caller ownership/authentication (`401`/`403`), and drop unused imports (`3` found).
- **Implementation State**: `L309` creates `"rel-proxy-..."` and `L360` permanently revokes seeded `"rel-proxy-senior-002"` on global `family_proxy_service` without any reset fixture; all `9` API tests send zero auth headers; `date`, `ProxyAuditLogItem`, and `family_proxy_service` (`L2, L7, L16`) are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-PROXY-01` | **S2** | `[TST]` | `backend/tests/test_family_proxy.py:75-81,130,277-393` | Missing `autouse` reset leaves `POST /relationships` (`L309`) & `POST /revoke` (`L360`) mutations on live `family_proxy_service`, executes all 9 proxy endpoints unauthenticated, accesses private `_relationships`, and hardcodes `"2000-01-01"` DOB (`L130`). |
| `TST-PROXY-02` | **S3** | `[MAINT]` | `backend/tests/test_family_proxy.py:2,7,16` | 3 unused imports (`date` `L2`, `ProxyAuditLogItem` `L7`, `family_proxy_service` `L16`). |
| `TST-PROXY-03` | **S4** | `[SEC]` | `backend/tests/test_family_proxy.py:87-270,399-434` | Rigorous unit verification of self-proxy Zero-Contamination, DPDP Sec 9 consent, minor age limits, `APPOINTMENTS_ONLY` denial, and `__file__`-anchored docs checks (`25/25 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 3 Unused Imports & Add `autouse` `family_proxy_service` Snapshot Reset (`TST-PROXY-01`, `TST-PROXY-02`)
```diff
--- a/backend/tests/test_family_proxy.py
+++ b/backend/tests/test_family_proxy.py
@@ -1,19 +1,29 @@
 import os
-from datetime import date, datetime, timezone
+import copy
+from datetime import datetime, timezone
 import pytest
 from httpx import AsyncClient
 from pydantic import ValidationError
 
 from app.schemas.family_proxy import (
     FamilyProxyCreateRequest,
     FamilyProxyResponse,
     ProxyAccessScopeEnum,
-    ProxyAuditLogItem,
     ProxyRelationshipStatusEnum,
     RelationshipTypeEnum,
     VerificationAuthorityEnum,
 )
 from app.services.family_proxy_service import FamilyProxyService, family_proxy_service
 
 
+@pytest.fixture(autouse=True)
+def restore_family_proxy_singleton():
+    """Snapshot and restore global family_proxy_service between tests."""
+    saved_rels = copy.deepcopy(family_proxy_service._relationships)
+    saved_logs = copy.deepcopy(family_proxy_service._audit_logs)
+    yield
+    family_proxy_service._relationships = saved_rels
+    family_proxy_service._audit_logs = saved_logs
+
+
 # =============================================================================
```
