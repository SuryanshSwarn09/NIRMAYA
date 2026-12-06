# Codebase Technical Audit Report: backend/tests/test_rbac.py

**Target File**: `backend/tests/test_rbac.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / RoleChecker Guards & Patient Access Ownership Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_rbac.py` (247 LOC, `7` test functions, `7/7 PASSED` in Batch B6-06 `pytest` run) exercises `RoleChecker`, `require_role`, preconfigured guards (`require_patient`, `require_doctor`, `require_lab`, `require_admin`, `require_clinical_staff`), `verify_patient_access`, and `verify_patient_modification_access`. Inspection identified **one S2 defect (`L25-38, L191-198`)**: `async_db_session` (`L25-38`) calls `drop_all` and `await engine.dispose()` outside `try/finally` (leaking engine pools on assertion failure), and `test_verify_patient_access_ownership_and_roles` (`L191-198`) explicitly codifies blanket read authorization allowing ANY `DOCTOR` or `LAB` user to read ANY arbitrary patient profile (`pat-profile-001`) with no established care/encounter/consent relationship, plus **one S3 maintainability note (`L110-157`)**: omits tests verifying `is_active=False` or `is_verified=False` rejection in RBAC guards (`0` unused imports).

### Architectural Topology & Flow
```text
  async_db_session (L25-38, drop_all/dispose outside try/finally)
   ├── RoleChecker & Guards (L46-157): RoleChecker, admin override, 403 PermissionDeniedException
   └── Patient Access Ownership (L164-247): Blanket Doctor/Lab read pass (L191-198), strict owner/admin modify
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, RBAC dependencies (`RoleChecker`, `require_*`, `verify_patient_*`), custom exceptions, `Base`, `BloodGroup`, `Gender`, `UserRole`, `PatientProfile`, `User` (`L3-21`).
- **Exports**: `7` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **RoleChecker & Preconfigured Guards (`L46-157`)**:
   - Validates `RoleChecker` initialization, role matching, `ADMIN` superuser pass-through, `403 FORBIDDEN` exceptions, and all 5 helper dependencies (`require_patient`..`require_clinical_staff`).
2. **Ownership & Modification Enforcement (`L164-247`)**:
   - Seeds 5 multi-role users in SQLite and verifies `verify_patient_access` blocks foreign patients (`403`) while allowing arbitrary `DOCTOR`/`LAB`/`ADMIN`, and confirms `verify_patient_modification_access` blocks doctors (`403`) while allowing only owner/admin.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown & Relationship-Scoped Clinical Access
- **Requirement**: Async test fixtures must wrap teardown (`drop_all`, `engine.dispose()`) in `try/finally`; clinical read access (`verify_patient_access`) should require an active encounter, delegation, or consent linkage rather than universal read access across all clinicians/labs (`L191-198`).
- **Implementation State**: `L36-38` sits outside `try/finally`, `L191-198` verifies any unassociated `doc`/`lab` reading `"pat-profile-001"`, and `0` unused imports are present.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-RBAC-01` | **S2** | `[TST]` | `backend/tests/test_rbac.py:25-38,191-198` | `async_db_session` runs `drop_all` and `engine.dispose()` outside `try/finally` (`L36-38`); `L191-198` explicitly codifies blanket cross-tenant read access for any `DOCTOR` or `LAB` user without care-relationship scoping. |
| `TST-RBAC-02` | **S3** | `[COMP]` | `backend/tests/test_rbac.py:110-157` | Omits negative unit coverage for inactive (`is_active=False`) user account rejection across `RoleChecker` and resource ownership guards (`0` unused imports). |
| `TST-RBAC-03` | **S4** | `[SEC]` | `backend/tests/test_rbac.py:46-157,209-247` | Thorough verification of `RoleChecker` superuser behavior, 403 `FORBIDDEN` exception envelopes, and strict write separation (`verify_patient_modification_access` blocks non-owner clinicians; `7/7 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce `try/finally` Cleanup in `async_db_session` (`TST-RBAC-01`)
```diff
--- a/backend/tests/test_rbac.py
+++ b/backend/tests/test_rbac.py
@@ -30,9 +30,11 @@
     async with engine.begin() as conn:
         await conn.run_sync(Base.metadata.create_all)
 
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
