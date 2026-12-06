# Codebase Technical Audit Report: backend/tests/test_api_doctors.py

**Target File**: `backend/tests/test_api_doctors.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Doctor EMR API Integration Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_api_doctors.py` (430 LOC, `9` test functions, `9/9 PASSED` in Batch B6-03 `pytest` run) covers unauthenticated `401` enforcement, `PATIENT` `403` onboarding block, unique constraint `409` checks, paginated clinical filtering, and owner/admin `PUT`/`DELETE` guards. Inspection identified **one S2 defect (`L33-43, L402-430`)**: `doctor_api_client` lacks `try/finally` around `app.dependency_overrides.pop(get_db, None)` and `engine.dispose()`, while `L402-430` validates hard-deletion (`DELETE` followed by `404`) without asserting soft-archive protection when linked clinical encounters/prescriptions exist.

### Architectural Topology & Flow
```text
  doctor_api_client (L16-43: SQLite + get_db override, no try/finally)
   ├── Access & Onboarding Guards (L57-187): 401/403 checks, 409 unique user/reg/HPR conflicts
   ├── Lookup & Filtering (L191-350): by ID, by-hpr, by-reg, pagination/specialty/teleconsult/fee filters
   └── Mutation Guards (L354-430): owner + admin PUT/DELETE vs other-doctor 403
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `MedicalSpecialty`, `UserRole`, `User` (`L3-12`).
- **Exports**: `doctor_api_client` (`L16`), `auth_header_for` (`L46`), and `9` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Auth, Role & Conflict Validation (`L57-187`)**:
   - Confirms `401` across doctor routes, blocks `PATIENT` self-onboarding (`403`), verifies full onboarding (`201`), and asserts `409` for duplicate profiles, registration numbers, and `@hpr.abdm` IDs.
2. **Lookup, Query Filtering & Ownership (`L191-430`)**:
   - Resolves profiles by ID/HPR/registration (`404` on unknown), exercises pagination & search (`?specialty=`, `?teleconsult_only=`, `?max_fee=`, `?query=`), enforces non-owner `403`, permits owner/admin `PUT`, and validates hard-delete `200 -> 404` (`L402-430`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe DB Disposal & Clinical Referential Integrity
- **Requirement**: Test database overrides must tear down inside `try/finally`, and clinician deletion tests should validate FK preservation/soft-deactivation rather than asserting irreversible erasure.
- **Implementation State**: `L35-43` leaves `pop(get_db, None)` and `engine.dispose()` outside `try/finally`; `L424-430` expects permanent row removal (`404`); `0` unused imports present.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-APIDOC-01` | **S2** | `[TST]` | `backend/tests/test_api_doctors.py:33-43,402-430` | `doctor_api_client` teardown omits `try/finally` around `pop(get_db, None)` & `engine.dispose()`, and `test_delete_doctor_profile_ownership_guard` codifies hard deletion (`L424-430`) without linked-encounter integrity tests. |
| `TST-APIDOC-02` | **S3** | `[MAINT]` | `backend/tests/test_api_doctors.py:16-53` | Duplicates local SQLite engine fixture and `auth_header_for` helper present in sibling API suites. |
| `TST-APIDOC-03` | **S4** | `[SEC]` | `backend/tests/test_api_doctors.py:57-399` | Strong RBAC/uniqueness/query-filter matrix covering `401`, `403`, `409`, `404`, and zero unused imports (`9/9 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wrap `doctor_api_client` Teardown in `try/finally` (`TST-APIDOC-01`)
```diff
--- a/backend/tests/test_api_doctors.py
+++ b/backend/tests/test_api_doctors.py
@@ -32,12 +32,13 @@
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
-        yield ac, session_factory
-
-    app.dependency_overrides.pop(get_db, None)
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
+            yield ac, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
