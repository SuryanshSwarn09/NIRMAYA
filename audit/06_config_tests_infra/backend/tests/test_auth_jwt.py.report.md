# Codebase Technical Audit Report: backend/tests/test_auth_jwt.py

**Target File**: `backend/tests/test_auth_jwt.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Core JWT & Password Utility Unit Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_auth_jwt.py` (84 LOC, `6` test functions, `6/6 PASSED` in Batch B6-03 `pytest` run) validates JWT creation, claim extraction, `Bearer ` prefix normalization, expiry/signature/malformed errors, and password hashing helpers. Inspection identified **one S2 cryptographic expectation defect (`L76-84`)**: `test_password_hashing_and_verification` enforces `assert len(hashed) == 64  # SHA-256 hex string`, codifying unsalted raw SHA-256 password storage instead of salted adaptive KDF hashing (`bcrypt`/`Argon2id`) and non-deterministic salting.

### Architectural Topology & Flow
```text
  app.core.security
   ├── create_access_token / decode_access_token (L14-73): roundtrip, Bearer strip, 401 expiry/sig/malformed
   └── get_password_hash / verify_password (L76-84): expects 64-char raw SHA-256 hex output
```

### Imports and Exports
- **Imports**: `timedelta`, `pytest`, `AuthenticationException`, `create_access_token`, `decode_access_token`, `get_password_hash`, `verify_password` (`L3-11`).
- **Exports**: `6` tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **JWT Claims & Error Cases (`L14-73`)**:
   - Validates preservation of `sub`/`email`/`role`/`exp`/`iat`, `Bearer ` prefix tolerance, expired JWTs raising `TOKEN_EXPIRED` (`401`), wrong-secret signatures raising `INVALID_SIGNATURE` (`401`), and invalid strings raising `INVALID_TOKEN` (`401`).
2. **Password Hash Test (`L76-84`)**:
   - Checks `get_password_hash("SuperSecretClinicalPassword2026!")` outputs a 64-character hex string (`SHA-256`) and matches `verify_password`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Adaptive Salted Password Hashing & Token Claim Boundaries
- **Requirement**: Password-hashing tests should assert unique per-call salts (`get_password_hash(p) != get_password_hash(p)`) and KDF format (`$2b$`/`$argon2id$`) rather than unsalted deterministic 64-hex SHA-256 digests (`L81`).
- **Implementation State**: `L81` locks the suite to raw SHA-256 hex length (`64`). File has zero unused imports and zero network/DB side effects.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-JWT-01` | **S2** | `[TST]` | `backend/tests/test_auth_jwt.py:76-84` | `test_password_hashing_and_verification` asserts deterministic 64-char hex output (`len(hashed) == 64`), codifying unsalted SHA-256 password hashing instead of salted adaptive KDF verification (`bcrypt`/`Argon2id`). |
| `TST-JWT-02` | **S3** | `[MAINT]` | `backend/tests/test_auth_jwt.py:42-73` | Omits negative tests for missing `sub` claim, unsupported algorithms (`alg=none`), and future `nbf` claims. |
| `TST-JWT-03` | **S4** | `[SEC]` | `backend/tests/test_auth_jwt.py:14-73` | Clean, side-effect-free unit verification of JWT roundtrips and `401` error codes with zero unused imports (`6/6 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Assert Non-Deterministic Salting Alongside Password Hash Verification (`TST-JWT-01`)
```diff
--- a/backend/tests/test_auth_jwt.py
+++ b/backend/tests/test_auth_jwt.py
@@ -75,9 +75,11 @@
 
 def test_password_hashing_and_verification():
-    """Verify deterministic password hashing and verification helper."""
+    """Verify salted password hashing produces distinct hashes and verifies accurately."""
     password = "SuperSecretClinicalPassword2026!"
     hashed = get_password_hash(password)
+    hashed_second = get_password_hash(password)
     assert hashed != password
-    assert len(hashed) == 64  # SHA-256 hex string
+    assert hashed != hashed_second
+    assert hashed.startswith(("$2b$", "$2a$", "$argon2"))
 
     assert verify_password(password, hashed) is True
     assert verify_password("WrongPassword!", hashed) is False
```
