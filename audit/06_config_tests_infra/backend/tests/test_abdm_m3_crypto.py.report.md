# Codebase Technical Audit Report: backend/tests/test_abdm_m3_crypto.py

**Target File**: `backend/tests/test_abdm_m3_crypto.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / ABDM M3 ECDH & HKDF Key Exchange Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_abdm_m3_crypto.py` (462 LOC, `11` test functions, `11/11 PASSED` in Batch B6-02 `pytest` run) tests Curve25519 X25519 keygen, 32-byte nonce XOR entropy splitting (`20B salt` + `12B IV`), bidirectional ECDH+HKDF-SHA256 derivation, and gateway/API crypto endpoints. Inspection found **one S2 defect (`L330, L353, L386, L441-455`)**: `L353` asserts unauthenticated `/api/v1/abdm/m3/crypto/keys/generate` returns raw `"privateKey"` over HTTP, `L441-443` tests `/derive` unauthenticated, and `L330, L386, L455` hit `/v0.5/health-information/hip/request` & `/on-request` without `REQUEST-ID` / `TIMESTAMP` ABDM headers.

### Architectural Topology & Flow
```text
  clean_crypto_and_consent_stores (L44-51: crypto_session_store + consent_registry_store)
   ├── Fidelius Crypto Primitives (L54-275): Curve25519 ECDH, XOR split, HKDF-SHA256, invalid key/nonce rejection
   └── Gateway & Diagnostic APIs (L279-462): /hip/request, /hip/on-request, /keys/generate, /derive, /sessions
```

### Imports and Exports
- **Imports**: `base64`, `uuid`, `datetime`, `timezone`, `timedelta`, `pytest`, `AsyncClient`, `ASGITransport`, `app`, `AbdmCryptoService`, `CryptoSessionStore` *(unused `L21`)*, `crypto_session_store`, `consent_registry_store`, `ConsentRecordRepresentation`, `ConsentCareContextReference`, `HIRequestPayload`..`KeyUserInfo` *(6 unused `L33-40`)* (`L1-41`).
- **Exports**: `clean_crypto_and_consent_stores` (`L44`) and 11 tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **ECDH + HKDF-SHA256 Unit Suite (`L54-275`)**:
   - Verifies 32-byte key generation, XOR entropy commutativity, forward HIP and reverse HIU secret parity (`L121-155`), session establishment & TTL expiration (`L159-239`), and rejection of malformed keys/nonces (`L243-275`).
2. **Gateway & Diagnostic Crypto Endpoints (`L279-462`)**:
   - Exercises `/v0.5/health-information/hip/request` (`L290-335`), `/api/v1/abdm/m3/crypto/keys/generate` (`L350-355`), `/v0.5/health-information/hip/on-request` (`L367-412`), and `/derive` + `/sessions` (`L416-462`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Private Key Secrecy & Gateway Header Enforcement
- **Requirement**: Diagnostic test routes must not expose raw private key material unauthenticated, and gateway webhook test cases must validate required ABDM `REQUEST-ID` / `TIMESTAMP` headers.
- **Implementation State**: `L353` explicitly asserts `"privateKey"` is returned in HTTP JSON from `/api/v1/abdm/m3/crypto/keys/generate` with no auth header, and `/hip/request` (`L330, L455`) & `/hip/on-request` (`L386`) omit gateway headers. AST analysis also identified `7` unused imports (`L21, L33-40`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-ABDM-M3K-01` | **S2** | `[TST]` | `backend/tests/test_abdm_m3_crypto.py:330,353,386,441-455` | Asserts unauthenticated HTTP `/keys/generate` returns raw `"privateKey"` (`L353`), tests unauthenticated `/derive` oracle (`L441`), and omits ABDM `REQUEST-ID`/`TIMESTAMP` headers on `/hip/request` & `/on-request` (`L330, L386, L455`). |
| `TST-ABDM-M3K-02` | **S3** | `[MAINT]` | `backend/tests/test_abdm_m3_crypto.py:21,33-40` | 7 unused imports (`CryptoSessionStore` and 6 `abdm_m3_crypto` schema models) plus 3 repeated `AsyncClient` setups. |
| `TST-ABDM-M3K-03` | **S4** | `[SEC]` | `backend/tests/test_abdm_m3_crypto.py:54-275` | Cryptographically rigorous verification of Curve25519 X25519 bidirectional key agreement, XOR entropy salt/IV splitting, and corrupted key/nonce rejection (`11/11 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove 7 Unused Imports & Supply ABDM Headers on Webhook Tests (`TST-ABDM-M3K-01`)
```diff
--- a/backend/tests/test_abdm_m3_crypto.py
+++ b/backend/tests/test_abdm_m3_crypto.py
@@ -18,26 +18,12 @@
 from app.services.abdm_crypto import (
     AbdmCryptoService,
-    CryptoSessionStore,
     crypto_session_store,
 )
 from app.services.abdm_consent import (
     consent_registry_store,
 )
 from app.schemas.abdm_m3_consent import (
     ConsentRecordRepresentation,
     ConsentCareContextReference,
 )
-from app.schemas.abdm_m3_crypto import (
-    HIRequestPayload,
-    HIRequestDetail,
-    ConsentIdRef,
-    HIRequestDateRange,
-    KeyMaterial,
-    KeyUserInfo,
-)
```
