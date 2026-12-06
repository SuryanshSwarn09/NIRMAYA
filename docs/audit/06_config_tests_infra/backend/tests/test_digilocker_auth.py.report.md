# Codebase Technical Audit Report: backend/tests/test_digilocker_auth.py

**Target File**: `backend/tests/test_digilocker_auth.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / DigiLocker OAuth 2.0 PKCE & e-Aadhaar Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_digilocker_auth.py` (247 LOC, `9` test functions, `9/9 PASSED` in Batch B6-04 `pytest` run) tests RFC 7636 PKCE challenge synthesis, e-Aadhaar XML parsing, simulated callback token exchange, and `/api/v1/auth/digilocker/*` endpoints. Inspection flagged **one S2 defect (`L61-68, L88, L129, L149-183`)**: `digilocker_test_env` runs `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally`, while API tests codify unauthenticated `GET /authorize-url` & `POST /verify` trusting client-supplied `"mock_"` codes, hardcoded `"Arun Kumar Patel"` simulation data, and unverified PKCE `code_verifier` binding.

### Architectural Topology & Flow
```text
  digilocker_test_env (L41-68: in-memory SQLite + get_db override, .clear() outside try/finally)
   ├── PKCE & XML Parser Tests (L71-145): S256 challenge, XML demographics, malformed XML AppException
   └── Endpoints (L149-247): GET /authorize-url (unauth), POST /verify (unauth), POST /sync-patient/{id} (Bearer)
```

### Imports and Exports
- **Imports**: `base64`, `hashlib`, `uuid`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `settings`, `AppException`, `create_access_token`, `Base`, `get_db`, `app`, `Gender`, `UserRole`, `PatientProfile`, `User`, `SIMULATED_EAADHAAR_XML`, `exchange_code_for_token`, `generate_authorization_url`, `generate_pkce_pair`, `parse_eaadhaar_xml`, `verify_digilocker_callback` (`L13-37`).
- **Exports**: `digilocker_test_env` (`L41`) and `9` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **PKCE & e-Aadhaar XML Tests (`L71-145`)**:
   - Verifies unpadded `S256` challenge matches `base64url(sha256(verifier))`, URL parameters match `settings.DIGILOCKER_CLIENT_ID`, parses `SIMULATED_EAADHAAR_XML`, rejects corrupt XML, and exercises simulated callback return (`DL-IND-98472109`).
2. **DigiLocker REST Endpoints (`L149-247`)**:
   - Exercises `/authorize-url` and `/verify` unauthenticated (`L152, L172`), then posts verified payload to authenticated `/sync-patient/{patient_id}` confirming DB gender/city/state/pincode persistence (`L227-247`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown, Stateful PKCE Verification & Cryptographic Identity Proofs
- **Requirement**: Test database overrides must pop cleanly inside `try/finally`, PKCE verification tests should validate real server-side verifier binding against `state` rather than trusting unauthenticated mock callbacks, and `sync-patient` should assert `403` against cross-patient tampering.
- **Implementation State**: `L67-68` uses `.clear()` outside `try/finally`, `L172` & `L219` hit `POST /verify` unauthenticated with arbitrary `"mock_*"` verifiers expecting `verified=True`, and `0` unused imports exist.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-DIGI-01` | **S2** | `[TST]` | `backend/tests/test_digilocker_auth.py:61-68,129,149-183,219` | Uses `app.dependency_overrides.clear()` outside `try/finally` (`L67-68`), verifies unauthenticated `/verify` accepting mock codes & arbitrary `code_verifier` (`L172, L219`), and skips cross-tenant `403` IDOR tests on `/sync-patient/{id}`. |
| `TST-DIGI-02` | **S3** | `[MAINT]` | `backend/tests/test_digilocker_auth.py:101-145` | Relies on static hardcoded `"Arun Kumar Patel"` / `"560034"` simulated UIDAI claims across tests. |
| `TST-DIGI-03` | **S4** | `[SEC]` | `backend/tests/test_digilocker_auth.py:71-122,186-247` | Accurately validates RFC 7636 `S256` base64url challenge computation, XML parser failure handling, DB profile updates, and `0` unused imports (`9/9 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Isolate `pop(get_db, None)` & `engine.dispose()` Inside `try/finally` (`TST-DIGI-01`)
```diff
--- a/backend/tests/test_digilocker_auth.py
+++ b/backend/tests/test_digilocker_auth.py
@@ -61,11 +61,12 @@
     app.dependency_overrides[get_db] = override_get_db
-
-    transport = ASGITransport(app=app)
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        transport = ASGITransport(app=app)
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        await engine.dispose()
```
