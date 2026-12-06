# Codebase Technical Audit Report: backend/tests/test_patient_unified_auth.py

**Target File**: `backend/tests/test_patient_unified_auth.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Passwordless Patient Auth & Auto-ABHA Minting Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_patient_unified_auth.py` (234 LOC, `5` test functions, `5/5 PASSED` in Batch B6-06 `pytest` run) tests `/api/v1/auth/patient/login-or-register` and `/api/v1/auth/patient/mobile-fallback-login`, checking automatic Verhoeff-valid 14-digit ABHA minting, idempotent re-login demographic updates, `remember_me` TTL switching (`86400s` vs `2592000s`), and invalid OTP `401` rejection. Inspection identified **one S2 defect (`L28-55, L79-234`)**: `patient_auth_test_env` (`L28-55`) calls `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally` (`L54-55`), and the tests validate unverified client-supplied identity payloads auto-registering accounts and minting `2,592,000s` (30-day) JWTs without gateway cryptographic proof or `429` throttling assertions, plus **one S3 maintainability note (`L44-46, L199`)**: `override_get_db` lacks exception rollback (`L44-46`) and `mobile-fallback-login` relies on static `"123456"` OTP (`0` unused imports).

### Architectural Topology & Flow
```text
  patient_auth_test_env (L28-55, clear/dispose outside try/finally)
   ├── Auto-Registration & ABHA Minting (L59-160): POST /login-or-register + Verhoeff D5 validation
   ├── Session TTL Toggle (L163-189): 86400s vs 2592000s remember_me check
   └── Mobile Fallback Auth (L192-234): Static "123456" OTP OK & "999999" 401
```

### Imports and Exports
- **Imports**: `uuid`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `Base`, `get_db`, `app`, `Gender`, `UserRole`, `PatientProfile`, `User`, `validate_verhoeff` (`L12-24`).
- **Exports**: `5` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Unified Passwordless Login/Register (`L59-189`)**:
   - Posts synthetic Aadhaar OTP/DigiLocker demographic claims, checks `validate_verhoeff` on generated `91-...` ABHA numbers, asserts profile updates on duplicate login, and compares `expires_in_seconds` (`86400` vs `2592000`).
2. **Mobile Fallback Flow (`L192-234`)**:
   - Exercises `/mobile-fallback-login` with `"123456"` (first login creates profile, second retrieves existing user) and asserts `401` for `"999999"`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe DB Fixture Teardown & Anti-Spoofing Gateway Proof
- **Requirement**: `app.dependency_overrides.clear()` and `engine.dispose()` must live in `try/finally`; `override_get_db` should include `try/except/rollback` matching application session behavior; passwordless patient registration endpoints should verify server-side gateway proof or rate limits rather than blindly trusting client-supplied `"source": "aadhaar_otp"` claims.
- **Implementation State**: `L54-55` runs outside `try/finally`, `L79-147` posts unsigned identity JSON directly to `/login-or-register` without gateway proof or rate-limit negative tests, and `0` unused imports exist.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-PAUTH-01` | **S2** | `[TST]` | `backend/tests/test_patient_unified_auth.py:28-55,79-220` | `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally` (`L54-55`); validates unverified client demographic claims auto-minting 30-day (`2,592,000s`) JWTs without server-side gateway attestation or rate-limit assertions. |
| `TST-PAUTH-02` | **S3** | `[MAINT]` | `backend/tests/test_patient_unified_auth.py:44-46,199` | `override_get_db` omits exception rollback (`L44-46`), and mobile fallback relies on hardcoded sandbox OTP `"123456"` (`L199`; `0` unused imports). |
| `TST-PAUTH-03` | **S4** | `[SEC]` | `backend/tests/test_patient_unified_auth.py:90-100,222-234` | Strong verification of Verhoeff D5 mathematical check-digit compliance on minted ABHA numbers and clean `401` invalid OTP rejection (`5/5 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce `try/finally` Teardown & Exception Rollback in Fixture (`TST-PAUTH-01`, `TST-PAUTH-02`)
```diff
--- a/backend/tests/test_patient_unified_auth.py
+++ b/backend/tests/test_patient_unified_auth.py
@@ -42,14 +42,18 @@
     async with engine.begin() as conn:
         await conn.run_sync(Base.metadata.create_all)
 
     async def override_get_db():
         async with session_factory() as session:
-            yield session
+            try:
+                yield session
+                await session.commit()
+            except Exception:
+                await session.rollback()
+                raise
 
     app.dependency_overrides[get_db] = override_get_db
 
     transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://test") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        async with AsyncClient(transport=transport, base_url="http://test") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.clear()
+        await engine.dispose()
```
