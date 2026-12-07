# Codebase Technical Audit Report: backend/tests/test_week_9_e2e_verification.py

**Target File**: `backend/tests/test_week_9_e2e_verification.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM Milestone 1 Onboarding, DigiLocker & Aadhaar OTP E2E Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_week_9_e2e_verification.py` (584 LOC, `7` test functions, `7/7 PASSED` in Batch B6-07 `pytest` run) tests ABDM M1 onboarding end-to-end: gateway status & RSA-2048 OAEP demographic round-trip, DigiLocker PKCE flow + `sync-patient/{id}`, Aadhaar Verhoeff $D_5$ validation + OTP + sync, 14-digit ABHA minting, `@abdm` PHR handle availability/collision/link, HPR doctor onboarding, and closed-loop multi-auth orchestration. Inspection identified **one S2 defect (`L52-80, L166-273, L418-568`)**: `week_9_e2e_env` (`L52-80`) runs `app.dependency_overrides.clear()` and `await engine.dispose()` outside `try/finally` with `override_get_db` lacking rollback on exception (`L69-71`), tests unauthenticated `/api/v1/abdm/crypto/public-key`, `/auth/digilocker/verify` (`"mock_verifier_xyz"` bypassed!), `/abdm/m1/aadhaar/generate-otp`, `/aadhaar/verify-otp` (`"123456"`), and `/phr/check-availability`, and validates syncing client-supplied verified demographic payloads (`L184-189, L266-272`) and unverified HPR self-onboarding (`L419-439`) directly into persistent tables, plus **one S3 maintainability defect (`L20-48`)**: `12` unused imports (`ABDMGatewayClient`, `AadhaarSessionManager`, 4 `abdm_issuance` functions, 6 `digilocker` symbols).

### Architectural Topology & Flow
```text
  week_9_e2e_env (L52-80, clear/dispose outside try/finally, no rollback)
   ├── RSA-2048 & DigiLocker (L99-200): /crypto/public-key, discarded PKCE mock_verifier_xyz (L175), sync-patient
   ├── Aadhaar Verhoeff & ABHA/PHR (L205-379): Static "123456" OTP, Verhoeff D5, reserved 'admin' handle, 400 collision
   └── HPR & Closed-Loop Sync (L384-584): /hpr/onboard verification & end-to-end persistence
```

### Imports and Exports
- **Imports**: `uuid`, `date`, `pytest`, `pytest_asyncio`, `ASGITransport`, `AsyncClient`, SQLAlchemy async, ABDM RSA client/crypto/models/enums/`aadhaar_otp`/`abdm_issuance`/`digilocker` (`L13-49`).
- **Exports**: `7` tests (`12` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Gateway Crypto, DigiLocker & Aadhaar OTP (`L99-273`)**:
   - Acquires RSA-2048 OAEP key, runs demographic encryption/decryption, walks DigiLocker PKCE (`code="sandbox_valid_code"`, `code_verifier="mock_verifier_xyz"`), computes Verhoeff check digits, submits OTP `"123456"`, and syncs claims into `PatientProfile`.
2. **ABHA Minting, PHR Handle & HPR (`L278-584`)**:
   - Mints 14-digit Verhoeff-valid ABHA IDs, blocks reserved handle `"admin"` and duplicate PHR links (`400`), onboards HPR doctor credentials, and executes full closed-loop registration.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Teardown, Server-Bound PKCE Verification & Cryptographic Attestation
- **Requirement**: `week_9_e2e_env` cleanup must sit in `try/finally` with `override_get_db` rollback; PKCE `/verify` must require the server-stored `code_verifier` challenge binding rather than accepting arbitrary `"mock_verifier_xyz"` strings; profile sync endpoints should verify server-side tokens rather than client-echoed `verified_data` JSON.
- **Implementation State**: `L79-80` omits `try/finally`, `L175` passes mismatched `"mock_verifier_xyz"` returning `200`, `L187`/`L269` trust client-supplied `verified_data`, and `12` imports sit unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-W9-01` | **S2** | `[TST]` | `backend/tests/test_week_9_e2e_verification.py:52-80,166-273,418-568` | `app.dependency_overrides.clear()` and `engine.dispose()` outside `try/finally` (`L79-80`); `override_get_db` omits rollback; PKCE endpoint accepts mismatched `"mock_verifier_xyz"` (`L175`) and `sync-patient` trusts client-supplied `verified_data`. |
| `TST-W9-02` | **S3** | `[MAINT]` | `backend/tests/test_week_9_e2e_verification.py:20-48` | `12` unused imports (`ABDMGatewayClient`, `AadhaarSessionManager`, `check_phr_availability`, `generate_14_digit_abha`, `link_phr_address`, `onboard_doctor_hpr`, `SIMULATED_EAADHAAR_XML`, `exchange_code_for_token`, `generate_authorization_url`, `generate_pkce_pair`, `parse_eaadhaar_xml`, `verify_digilocker_callback`). |
| `TST-W9-03` | **S4** | `[SEC]` | `backend/tests/test_week_9_e2e_verification.py:118-130,235-244,296-314` | Strong mathematical validation of Verhoeff $D_5$ check-digit invariance, transposition rejection, RSA-2048 OAEP round-trip, and PHR collision handling (`7/7 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 12 Unused Imports & Protect Fixture Teardown With `try/finally` (`TST-W9-01`, `TST-W9-02`)
```diff
--- a/backend/tests/test_week_9_e2e_verification.py
+++ b/backend/tests/test_week_9_e2e_verification.py
@@ -17,7 +17,6 @@
 from httpx import ASGITransport, AsyncClient
 from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
 
-from app.abdm.client import ABDMGatewayClient
 from app.abdm.security.rsa import ABDMRSAEncryptionManager
 from app.core.security import create_access_token
 from app.db.base import Base
@@ -28,25 +27,13 @@
 from app.models.patient import PatientProfile
 from app.models.user import User
 from app.services.aadhaar_otp import (
-    AadhaarSessionManager,
     generate_verhoeff,
     validate_verhoeff,
 )
 from app.services.abdm_issuance import (
     _generate_raw_14_digit_abha,
-    check_phr_availability,
-    generate_14_digit_abha,
-    link_phr_address,
-    onboard_doctor_hpr,
-)
-from app.services.digilocker import (
-    SIMULATED_EAADHAAR_XML,
-    exchange_code_for_token,
-    generate_authorization_url,
-    generate_pkce_pair,
-    parse_eaadhaar_xml,
-    verify_digilocker_callback,
 )
@@ -68,14 +55,18 @@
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
-    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
-        yield client, session_factory
-
-    app.dependency_overrides.clear()
-    await engine.dispose()
+    try:
+        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
+            yield client, session_factory
+    finally:
+        app.dependency_overrides.clear()
+        await engine.dispose()
```
