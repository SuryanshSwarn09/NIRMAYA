# Codebase Technical Audit Report: backend/tests/test_aadhaar_otp_auth.py

**Target File**: `backend/tests/test_aadhaar_otp_auth.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / UIDAI Aadhaar e-KYC & OTP Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_aadhaar_otp_auth.py` (274 LOC, `7` test functions, all `PASSED` in Batch B6-02 `pytest` run) tests Verhoeff check-digit validation, OTP session attempts/TTL expiry, and `/api/v1/auth/aadhaar/*` routes. Full inspection and AST checking identified **one S2 test hygiene defect (`L27-67, L101, L145, L193, L248`)**: the `aadhaar_test_env` fixture clears `app.dependency_overrides` with `.clear()` outside `try/finally`, directly mutates private `manager._sessions[txn_id]` state, and locks assertions to static mock OTP `"123456"` and synthetic identity `"Arun Kumar Patel"`.

### Architectural Topology & Flow
```text
  aadhaar_test_env (L38-67: SQLite + app.dependency_overrides[get_db])
   ├── Unit tests (L73-155): Verhoeff D5, SessionManager lifecycle, 3-attempt lock, 300s TTL
   └── API tests (L161-274): /otp/generate -> /otp/verify -> /sync-patient (passwordless User)
```

### Imports and Exports
- **Imports**: `asyncio`, `timedelta`, `datetime`, `timezone`, `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `Base`, `get_db`, `app`, `AadhaarOtpSessionManager`, `generate_verhoeff`, `validate_verhoeff`, `generate_aadhaar_otp` *(unused `L27`)*, `verify_aadhaar_otp` *(unused `L27`)*, `User`, `UserRole`, `create_access_token` (`L1-36`).
- **Exports**: `aadhaar_test_env` fixture (`L38`) and 7 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Verhoeff & OTP Session Unit Tests (`L73-155`)**:
   - Exercises Verhoeff checksum generation/tamper detection (`L73-91`), OTP verification (`L94-118`), 3-attempt lockout (`L121-138`), and 300s expiry via backdated `created_at` (`L141-155`).
2. **Aadhaar API Integration Tests (`L161-274`)**:
   - Tests `/api/v1/auth/aadhaar/otp/generate` (valid + invalid Verhoeff `422`), `/otp/verify`, and `/sync-patient` updating a seeded `User` row (`L161-274`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Scoped Fixture Cleanup, Public Interfaces & Non-Static OTP Verification
- **Requirement**: Fixtures must wrap `dependency_overrides` and SQLite engine teardown in `try/finally` using `.pop(get_db, None)` rather than global `.clear()`, avoid mutating private `_sessions` fields, and verify dynamically generated OTPs from the session manager rather than hardcoding `"123456"`.
- **Implementation State**:
  - `L62-66` runs `app.dependency_overrides.clear()` and `engine.dispose()` without `try/finally`.
  - `L145` directly mutates `manager._sessions[txn_id]["created_at"]`.
  - `L101, L193, L248` rely on fixed sandbox OTP `"123456"` and `L115, L256` assert synthetic `"Arun Kumar Patel"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-AADHAAR-01` | **S2** | `[TST]` | `backend/tests/test_aadhaar_otp_auth.py:58-67,101,145,193,248` | Uses `app.dependency_overrides.clear()` without `try/finally`, mutates private `manager._sessions` internals (`L145`), and hardcodes static `"123456"` mock OTP instead of reading the generated challenge. |
| `TST-AADHAAR-02` | **S3** | `[MAINT]` | `backend/tests/test_aadhaar_otp_auth.py:27-28,178` | Unused imports `generate_aadhaar_otp` and `verify_aadhaar_otp` (`L27-28`); `HTTP_422` validation triggers Starlette deprecation warning during `/otp/generate`. |
| `TST-AADHAAR-03` | **S4** | `[SEC]` | `backend/tests/test_aadhaar_otp_auth.py:73-274` | Full 7/7 pass covering Verhoeff D5 tamper checks, OTP brute-force lockout after 3 invalid tries, TTL expiry, and DB profile sync. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused Imports & Enforce `try/finally` Fixture Scoped Cleanup (`TST-AADHAAR-01`)
```diff
--- a/backend/tests/test_aadhaar_otp_auth.py
+++ b/backend/tests/test_aadhaar_otp_auth.py
@@ -24,8 +24,6 @@
 from app.services.aadhaar_otp import (
     AadhaarOtpSessionManager,
     generate_verhoeff,
     validate_verhoeff,
-    generate_aadhaar_otp,
-    verify_aadhaar_otp,
 )
 from app.models.user import User
@@ -56,14 +54,15 @@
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
