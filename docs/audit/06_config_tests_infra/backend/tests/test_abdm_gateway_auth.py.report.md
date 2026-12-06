# Codebase Technical Audit Report: backend/tests/test_abdm_gateway_auth.py

**Target File**: `backend/tests/test_abdm_gateway_auth.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM Gateway Auth & RSA Crypto Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_gateway_auth.py` (223 LOC, `5` test functions, `5/5 PASSED` in Batch B6-02 `pytest` run) tests RSA-2048 OAEP encryption/decryption, gateway JWT caching, and `/api/v1/abdm/*` cryptographic utility endpoints. Inspection uncovered **one S2 defect (`L28-56, L112, L194-197`)**: `test_api_abdm_crypto_encrypt_decrypt_endpoints` omits auth headers when calling `/api/v1/abdm/crypto/encrypt-demographics` (`L194-197`, codifying an unauthenticated encryption oracle), asserts `sbx_jwt_` mock tokens (`L112`), and cleans up `app.dependency_overrides` with global `.clear()` outside `try/finally` (`L51-56`).

### Architectural Topology & Flow
```text
  abdm_test_env (L28-56: SQLite + app.dependency_overrides[get_db])
   ├── Crypto/Client Unit Tests (L68-120): AbdmCryptoManager RSA-OAEP & gateway token cache
   └── Gateway Endpoints (L126-223): /status, /public-key, /encrypt-demographics (unauth), /decrypt-demographics (Bearer)
```

### Imports and Exports
- **Imports**: `json`, `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `AsyncSession`, `async_sessionmaker`, `create_async_engine`, `settings` *(unused `L18`)*, `Base`, `get_db`, `app`, `AbdmCryptoManager`, `abdm_gateway_client`, `User`, `UserRole`, `create_access_token` (`L1-25`).
- **Exports**: `abdm_test_env` fixture (`L28`) and 5 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **RSA & Token Lifecycle Unit Tests (`L68-120`)**:
   - Exercises RSA-2048 encrypt/decrypt JSON roundtrip (`L68-82`), rejects invalid ciphertext (`L86-93`), and confirms `abdm_gateway_client` returns and reuses cached tokens (`L97-120`).
2. **Gateway Crypto REST Tests (`L126-223`)**:
   - Seeds a `DOCTOR` user (`L165-177`), reads `/status` and `/public-key` (`L135-156`), calls `/encrypt-demographics` unauthenticated (`L194-197`), and calls `/decrypt-demographics` with `Bearer` auth (`L205-210`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Crypto Oracle Coverage & Isolated Fixture Teardown
- **Requirement**: Encryption test endpoints must assert authentication enforcement (rejecting unauthenticated calls with `401`/`403` and passing with `Authorization: Bearer`) and isolate `app.dependency_overrides` inside `try/finally`.
- **Implementation State**: `L194-197` expects `200` on unauthenticated `POST /api/v1/abdm/crypto/encrypt-demographics`, locking in the missing-auth vulnerability while `L51-56` leaves teardown vulnerable to leaked overrides on early failure.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-GW-01` | **S2** | `[TST]` | `backend/tests/test_abdm_gateway_auth.py:47-56,112,194-197` | Tests `/api/v1/abdm/crypto/encrypt-demographics` unauthenticated expecting `200` (`L194-197`), asserts synthetic `"sbx_jwt_"` token (`L112`), and clears `app.dependency_overrides` with `.clear()` outside `try/finally`. |
| `TST-ABDM-GW-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_gateway_auth.py:18` | Unused `settings` import at `L18`. |
| `TST-ABDM-GW-03` | **S4** | `[SEC]` | `backend/tests/test_abdm_gateway_auth.py:68-156` | Verifies RSA-2048 SPKI PEM export, OAEP encryption/decryption integrity, malformed ciphertext rejection, and token caching across all 5 test cases. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Drop Unused `settings`, Scope Fixture Teardown, & Assert Auth on Crypto Endpoints (`TST-ABDM-GW-01`)
```diff
--- a/backend/tests/test_abdm_gateway_auth.py
+++ b/backend/tests/test_abdm_gateway_auth.py
@@ -15,7 +15,6 @@
 from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
 
-from app.core.config import settings
 from app.db.base import Base
 from app.db.session import get_db
 from app.main import app
@@ -45,15 +44,15 @@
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
@@ -191,8 +190,10 @@
     # Step 1: Doctor encrypts sensitive demographic block
     demo_payload = {"aadhaar": "999988887777", "name": "Priya Patel", "gender": "F", "yob": "1992"}
+    unauth_resp = await client.post("/api/v1/abdm/crypto/encrypt-demographics", json=demo_payload)
+    assert unauth_resp.status_code in (401, 403)
     enc_resp = await client.post(
         "/api/v1/abdm/crypto/encrypt-demographics",
+        headers={"Authorization": f"Bearer {doc_token}"},
         json=demo_payload,
     )
     assert enc_resp.status_code == 200
```
