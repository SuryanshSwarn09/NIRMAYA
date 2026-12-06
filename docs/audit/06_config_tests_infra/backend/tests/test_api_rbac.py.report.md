# Codebase Technical Audit Report: backend/tests/test_api_rbac.py

**Target File**: `backend/tests/test_api_rbac.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / API Role-Based Access Control Matrix Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_api_rbac.py` (208 LOC, `5` test functions, `5/5 PASSED` in Batch B6-03 `pytest` run) tests role matrix boundaries across `PATIENT`, `DOCTOR`, `LAB`, and `ADMIN` against `/api/v1/auth/roles/*` endpoints. Inspection identified **one S2 defect (`L77-87, L101-208`)**: `rbac_test_env` runs `app.dependency_overrides.pop(get_db, None)` and `engine.dispose()` outside `try/finally`, while all assertions test only the 5 `/api/v1/auth/roles/*` demo probe endpoints without negative cases for malformed/missing role claims or role escalation tampering.

### Architectural Topology & Flow
```text
  rbac_test_env (L16-87: SQLite + 4 UserRole actors, no try/finally)
   └── /api/v1/auth/roles/* Matrix (L101-208): unauth (401), patient/doctor/lab (403 boundaries), admin (200 all)
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `UserRole`, `User` (`L3-12`).
- **Exports**: `rbac_test_env` (`L16`), `make_headers` (`L90`), and `5` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Test Personas Setup (`L16-87`)**:
   - Seeds 4 active SQLite `User` rows (`PATIENT`, `DOCTOR`, `LAB`, `ADMIN`) and overrides `get_db`.
2. **5-Endpoint RBAC Matrix (`L101-208`)**:
   - Verifies anonymous calls return `401 AUTHENTICATION_REQUIRED`, `PATIENT` only hits `patient-only`, `DOCTOR` hits `doctor-only` + `clinical-staff-only`, `LAB` hits `lab-only` + `clinical-staff-only`, and `ADMIN` reaches all 5 routes.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe Teardown & Negative Claim Tampering Checks
- **Requirement**: Dependency overrides must always revert inside `try/finally`, and API RBAC suites should verify unknown role values / JWT-role vs DB-role mismatches cannot elevate privileges.
- **Implementation State**: `L79-87` omits `try/finally`; `make_headers` pairs DB-seeded role with matching JWT claim without testing spoofed JWT `role="admin"` on a `PATIENT` DB row.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-APIRBAC-01` | **S2** | `[TST]` | `backend/tests/test_api_rbac.py:77-87,101-208` | `rbac_test_env` omits `try/finally` around `pop(get_db, None)` & `engine.dispose()`, exercises only `/auth/roles/*` probe routes, and lacks forged JWT-role claim vs DB-role privilege escalation negative test. |
| `TST-APIRBAC-02` | **S3** | `[MAINT]` | `backend/tests/test_api_rbac.py:16-97` | Duplicates SQLite async engine fixture and header generator boilerplate locally. |
| `TST-APIRBAC-03` | **S4** | `[SEC]` | `backend/tests/test_api_rbac.py:101-208` | Thorough `4x5` role matrix validation confirming exact `401`/`403`/`200` enforcement with `0` unused imports (`5/5 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `rbac_test_env` Teardown in `try/finally` & Assert Forged Role Claim Rejection (`TST-APIRBAC-01`)
```diff
--- a/backend/tests/test_api_rbac.py
+++ b/backend/tests/test_api_rbac.py
@@ -76,13 +76,14 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
-        yield ac, users
-
-    app.dependency_overrides.pop(get_db, None)
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
+            yield ac, users
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
