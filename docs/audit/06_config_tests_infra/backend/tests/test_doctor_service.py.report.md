# Codebase Technical Audit Report: backend/tests/test_doctor_service.py

**Target File**: `backend/tests/test_doctor_service.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Doctor EMR Service Unit Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_doctor_service.py` (357 LOC, `10` test functions, `10/10 PASSED` in Batch B6-04 `pytest` run) tests `app.services.doctor` CRUD helpers directly against async in-memory SQLite, covering validation errors (`400`, `404`, `409`), lookups by ID/user/registration/HPR, paginated clinical filtering, updates, and deletions. Inspection revealed **one S2 defect (`L24-37, L338-357`)**: `async_db_session` tears down `drop_all` and `await engine.dispose()` outside `try/finally`, and `test_delete_doctor_profile` validates hard-deletion erasure (`get_doctor_by_id` returns `None`) without testing relational preservation when encounters exist.

### Architectural Topology & Flow
```text
  async_db_session (L24-37: in-memory SQLite AsyncSession, no try/finally)
   └── app.services.doctor (L41-357): create (400/404/409), lookup x4, list filters, update (409), hard delete
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `AppException`, `EntityNotFoundException`, `Base`, `MedicalSpecialty`, `UserRole`, `User`, `DoctorProfileCreate`, `DoctorProfileUpdate`, `create_doctor_profile`, `delete_doctor_profile`, `get_doctor_by_hpr_id`, `get_doctor_by_id`, `get_doctor_by_registration_number`, `get_doctor_by_user_id`, `list_doctors`, `update_doctor_profile` (`L3-20`).
- **Exports**: `async_db_session` (`L24`) and `10` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Validation & Conflict Guards (`L41-168`)**:
   - Verifies successful doctor profile creation with eager user relation, `400 MISSING_USER_ID`, `404 NOT_FOUND` on unknown user, and `409` errors on duplicate user profiles, Medical Council registration numbers, and `@hpr.abdm` handles.
2. **Lookups, Clinical Filters & Mutations (`L172-357`)**:
   - Resolves profiles across 4 lookup keys, tests specialty/teleconsult/max-fee/search/pagination queries, verifies update collisions and `404` on unknown targets, and checks deletion followed by `404` on repeat delete (`L338-357`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exception-Safe DB Teardown & Non-Destructive Clinical Profile Deletion
- **Requirement**: Standalone async DB fixtures must wrap `yield` in `try/finally` around `drop_all`/`dispose`, and service deletion tests should verify historical clinical record preservation rather than expecting permanent row deletion (`None`).
- **Implementation State**: `L32-37` omits `try/finally`, `L349-357` expects hard deletion (`is None`), and `0` unused imports exist.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-DOCSVC-01` | **S2** | `[TST]` | `backend/tests/test_doctor_service.py:24-37,338-357` | `async_db_session` executes `drop_all` & `engine.dispose()` outside `try/finally`, and `test_delete_doctor_profile` codifies hard deletion erasure without active-consultation FK safety checks. |
| `TST-DOCSVC-02` | **S3** | `[MAINT]` | `backend/tests/test_doctor_service.py:136-168,210-263` | Repeats inline multi-doctor `User` + `DoctorProfileCreate` boilerplate across conflict and listing tests. |
| `TST-DOCSVC-03` | **S4** | `[ARCH]` | `backend/tests/test_doctor_service.py:41-335` | Thorough service-level coverage of all 4 unique constraints, lookup indices, query filters, and collision checks on updates with zero unused imports (`10/10 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `async_db_session` Drop/Dispose Lifecycle in `try/finally` (`TST-DOCSVC-01`)
```diff
--- a/backend/tests/test_doctor_service.py
+++ b/backend/tests/test_doctor_service.py
@@ -28,12 +28,13 @@
 
     async with engine.begin() as conn:
         await conn.run_sync(Base.metadata.create_all)
-
-    async with session_factory() as session:
-        yield session
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        async with session_factory() as session:
+            yield session
+    finally:
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
