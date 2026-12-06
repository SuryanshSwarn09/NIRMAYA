# Codebase Technical Audit Report: backend/tests/test_abha_card.py

**Target File**: `backend/tests/test_abha_card.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Digital ABHA ID Card & QR Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abha_card.py` (303 LOC, `5` test functions, `5/5 PASSED` in Batch B6-02 `pytest` run) tests Digital ABHA Card claim generation, mobile number masking, tamper-evident QR verification, malformed JSON defense, and cross-patient authorization (`403 Forbidden`). Inspection identified **one S2 defect (`L36-46, L112, L298-303`)**: `abha_test_client` omits `try/finally` around `app.dependency_overrides.pop(get_db, None)` and `engine.dispose()`, `L112` codifies symmetric `"SHA256:"` QR signing, and `L298-303` asserts any unlinked `DOCTOR` user can pull arbitrary patient ABHA cards (`200 OK`) without encounter/consent scoping or `401` unauthenticated checks.

### Architectural Topology & Flow
```text
  abha_test_client (L19-46: SQLite + app.dependency_overrides[get_db])
   ├── ABHA Card Claims & Masking (L60-120): GET /api/v1/patients/{id}/abha-card
   ├── QR Verification & Tamper Reject (L123-243): POST /api/v1/patients/verify-abha-qr
   └── Isolation Check (L246-303): Patient B -> 403, unrelated Doctor -> 200
```

### Imports and Exports
- **Imports**: `json`, `date`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `create_access_token`, `Base`, `get_db`, `app`, `BloodGroup`, `Gender`, `UserRole`, `PatientProfile`, `User` (`L1-15`).
- **Exports**: `abha_test_client` (`L19`), `auth_header_for` (`L49`), and 5 tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **ABHA Card & Signed QR Generation (`L60-120`)**:
   - Seeds `User` + `PatientProfile` in SQLite, fetches `/api/v1/patients/pat-arun-01/abha-card`, asserts masked phone (`*`), `"SHA256:"` signature prefix, and QR JSON fields (`hidn`, `hid`, `name`).
2. **QR Verification & Access Isolation (`L123-303`)**:
   - Verifies untampered QR payload (`is_valid=True`), detects modified `"name"` (`is_valid=False`), rejects invalid JSON gracefully (`L218-243`), confirms patient-B receives `403` on patient-A's card (`L291-295`), and verifies doctor `200` access (`L298-303`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Engine Teardown & Negative Auth / Asymmetric QR Assertions
- **Requirement**: DB fixtures must wrap `yield` in `try/finally` so `pop(get_db, None)` and `engine.dispose()` always run, and auth/QR tests should include unauthenticated (`401`) negative assertions rather than asserting un-encountered doctor global read (`L298-303`).
- **Implementation State**: Zero unused imports were detected; `L38-46` omits `try/finally`, `L112` expects `"SHA256:"` symmetric HMAC signing, and `L290-303` omits a `401` anonymous caller test while granting any doctor `200 OK` on an unrelated patient's ABHA card.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABHA-01` | **S2** | `[TST]` | `backend/tests/test_abha_card.py:36-46,112,298-303` | Omitted `try/finally` around `pop(get_db, None)` & `engine.dispose()`, codifies symmetric `"SHA256:"` prefix signature (`L112`), omits `401` unauthenticated test, and asserts arbitrary un-consented `DOCTOR` can read any patient's ABHA card (`L298-303`). |
| `TST-ABHA-02` | **S3** | `[MAINT]` | `backend/tests/test_abha_card.py:19-46,64-89` | Repeats SQLite async fixture boilerplate locally instead of using `conftest.py` isolated DB support. |
| `TST-ABHA-03` | **S4** | `[SEC]` | `backend/tests/test_abha_card.py:123-295` | Effectively verifies QR JSON tamper rejection (`Impostor Attacker`), malformed input handling, phone masking, and cross-patient `403` isolation with zero unused imports (`5/5 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard Fixture Override & SQLite Disposal in `try/finally` + Verify Anonymous `401` Rejection (`TST-ABHA-01`)
```diff
--- a/backend/tests/test_abha_card.py
+++ b/backend/tests/test_abha_card.py
@@ -35,14 +35,15 @@
 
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
@@ -287,6 +288,10 @@
         session.add_all([patient_user_a, patient_a, patient_user_b, patient_b, doctor_user])
         await session.commit()
 
+    # Unauthenticated caller -> 401 Unauthorized
+    res_anon = await client.get("/api/v1/patients/pat-a/abha-card")
+    assert res_anon.status_code == 401
+
     # Patient B tries to access Patient A's card -> 403 Forbidden
     res_unauth = await client.get(
```
