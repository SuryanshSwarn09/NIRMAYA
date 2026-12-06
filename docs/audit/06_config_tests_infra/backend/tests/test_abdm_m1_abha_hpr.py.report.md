# Codebase Technical Audit Report: backend/tests/test_abdm_m1_abha_hpr.py

**Target File**: `backend/tests/test_abdm_m1_abha_hpr.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM M1 ABHA & HPR Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_m1_abha_hpr.py` (267 LOC, `5` test functions, `5/5 PASSED` in Batch B6-02 `pytest` run) tests 14-digit Verhoeff ABHA generation, ABHA minting (`/api/v1/abdm/m1/abha/create`), PHR handle reservation, and clinician HPR onboarding (`/hpr/onboard`). Inspection revealed **one S2 fixture & test-assurance defect (`L34-61, L217-267`)**: `issuance_test_env` cleans `app.dependency_overrides` with `.clear()` outside `try/finally`, while integration assertions codify local self-attested `hpr_verified=True` and synthetic `14-digit` ABHA issuance without gateway mTLS mocks or IDOR cross-user negative tests.

### Architectural Topology & Flow
```text
  issuance_test_env (L34-61: SQLite + app.dependency_overrides[get_db])
   ├── L67-76: generate_raw_14_digit_abha & validate_verhoeff
   ├── L80-213: POST /abha/create, GET /phr/check, POST /phr/link (409 collision)
   └── L217-267: POST /hpr/onboard & duplicate HPR rejection (409)
```

### Imports and Exports
- **Imports**: `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `Base`, `get_db`, `app`, `validate_verhoeff`, `generate_raw_14_digit_abha`, `User`, `PatientProfile`, `DoctorProfile`, `UserRole`, `Gender`, `create_access_token` (`L1-31`).
- **Exports**: `issuance_test_env` fixture (`L34`) and 5 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **ABHA Minting & PHR Handle Flow (`L67-213`)**:
   - Verifies 14-digit ABHA formatting (`XX-XXXX-XXXX-XXXX`) and Verhoeff checksum validity (`L67-76`), minting via `/api/v1/abdm/m1/abha/create` (`L80-124`), handle availability checks (`L128-145`), and duplicate PHR `409` rejection (`L149-213`).
2. **HPR Onboarding Flow (`L217-267`)**:
   - Seeds an unverified doctor user and asserts `POST /api/v1/abdm/m1/hpr/onboard` marks `status == "verified"` and `hpr_id == "ananya.sharma@hpr.abdm"` and blocks duplicate claims (`L217-267`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fixture Scoped Teardown & Cross-Tenant Negative Coverage
- **Requirement**: Integration fixtures must isolate `app.dependency_overrides.pop(get_db, None)` inside `try/finally`, and issuance endpoints must include negative IDOR tests verifying one user cannot overwrite another patient's/doctor's ABHA/PHR/HPR profile.
- **Implementation State**: `L52-61` lacks `try/finally` and uses `.clear()`, while all 5 tests only invoke endpoints on the seeded user's own account without cross-tenant negative assertions.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-M1-01` | **S2** | `[TST]` | `backend/tests/test_abdm_m1_abha_hpr.py:51-61,246-253` | Uses `app.dependency_overrides.clear()` outside `try/finally` (`L56-61`), asserts self-attested `hpr_verified=True` without external HPR registry verification mock (`L246-253`), and lacks cross-user IDOR negative assertions on `/abha/create` & `/phr/link`. |
| `TST-ABDM-M1-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_m1_abha_hpr.py:34-61,95-242` | Duplicates boilerplate SQLite async engine setup across ABDM M1 test modules and embeds static synthetic ABHA/HPR handles. |
| `TST-ABDM-M1-03` | **S4** | `[SEC]` | `backend/tests/test_abdm_m1_abha_hpr.py:67-267` | Validates Verhoeff D5 invariant on minted ABHAs and `409` uniqueness enforcement on PHR handles and HPR IDs (`5/5 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wrap Fixture Override & Engine Teardown in `try/finally` (`TST-ABDM-M1-01`)
```diff
--- a/backend/tests/test_abdm_m1_abha_hpr.py
+++ b/backend/tests/test_abdm_m1_abha_hpr.py
@@ -49,15 +49,15 @@
                 raise
 
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-
-    async with engine.begin() as conn:
-        await conn.run_sync(Base.metadata.drop_all)
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        async with engine.begin() as conn:
+            await conn.run_sync(Base.metadata.drop_all)
+        await engine.dispose()
```
