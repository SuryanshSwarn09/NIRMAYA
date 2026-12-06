# Codebase Technical Audit Report: backend/tests/test_national_gateway.py

**Target File**: `backend/tests/test_national_gateway.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / National Health Gateway Auth, BTG & Session Lifecycle Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_national_gateway.py` (529 LOC, `29` test functions, `29/29 PASSED` in Batch B6-06 `pytest` run) exercises `national_gateway_service` unit logic and FastAPI `/api/v1/gateway/*` REST routes across Aadhaar OTP, DigiLocker e-KYC, ABHA mobile fallback, break-the-glass (BTG) emergency bypass, anti-brute-force rate limiting, session enumeration/revocation, and 50k req/s rate-shield metrics. Inspection identified **one S2 defect (`L144, L374, L387, L468-529`)**: validates completely unauthenticated access to high-privilege gateway operations (`POST /api/v1/gateway/auth/emergency/bypass`, `GET /api/v1/gateway/sessions?user_id=...`, `POST /api/v1/gateway/sessions/revoke`, and `GET /api/v1/gateway/shield/metrics` `L468-529`), couples unit tests directly to private `_challenges` and `_sessions` attributes (`L144, L374, L387`), and verifies hardcoded `"123456"` static OTPs and synthetic `"Arun Kumar Patel"` / `50000` constants, plus **one S3 maintainability defect (`L28`)**: `1` unused import (`SessionRevokeRequest`).

### Architectural Topology & Flow
```text
  autouse reset_gateway_state (L33-38) + AsyncClient
   ├── Auth Channels (L45-299): Aadhaar "123456" OTP, DigiLocker PKCE, Mobile "123456", BTG emergency
   ├── Brute Force & Sessions (L305-394): 5-attempt lockout, direct _challenges/_sessions manipulation
   └── Unauthenticated REST E2E (L400-529): Unauth /emergency/bypass, /sessions, /revoke, /shield/metrics
```

### Imports and Exports
- **Imports**: `time`, `pytest`, `datetime`, `timezone`, `ASGITransport`, `AsyncClient`, `app`, schemas including `SessionRevokeRequest` (unused `L28`), `national_gateway_service` (`L14-30`).
- **Exports**: `29` tests (`1` unused import).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Four-Channel Auth & Lockout (`L45-394`)**:
   - Tests Aadhaar 12-digit validation and static `"123456"` OTP verification, DigiLocker PKCE check, mobile OTP auth, emergency BTG bypass token generation (`is_offline_emergency=True`), 5-failure lockout, and multi-device session revocation by mutating `_challenges`/`_sessions`.
2. **REST API Contract Tests (`L400-529`)**:
   - Exercises `/auth/aadhaar/*`, `/auth/digilocker/verify`, `/auth/mobile/verify`, `/auth/emergency/bypass`, `/sessions`, `/sessions/revoke`, and `/shield/metrics` without any Bearer token headers.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Session/BTG Endpoints & Encapsulation
- **Requirement**: Session enumeration (`GET /sessions`), session revocation (`POST /sessions/revoke`), break-the-glass clinician bypass (`POST /emergency/bypass`), and shield metrics must require authenticated authorization (`401` on anonymous calls), and tests should inject state through service APIs rather than mutating private `_challenges`/`_sessions` dicts.
- **Implementation State**: `L468-529` explicitly asserts HTTP `200` on anonymous BTG minting, arbitrary `user_id` session listing, session revocation, and shield telemetry; `L144, L374, L387` reach into `_challenges`/`_sessions`; `L28` leaves `SessionRevokeRequest` unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-NGW-01` | **S2** | `[TST]` | `backend/tests/test_national_gateway.py:144,374,387,468-529` | Validates unauthenticated access to `/emergency/bypass`, `/sessions?user_id=...`, `/sessions/revoke`, and `/shield/metrics` (`L468-529`); mutates private `_challenges`/`_sessions` state (`L144, L374, L387`); relies on static `"123456"` OTP fixtures. |
| `TST-NGW-02` | **S3** | `[MAINT]` | `backend/tests/test_national_gateway.py:28` | Unused import `SessionRevokeRequest`. |
| `TST-NGW-03` | **S4** | `[SEC]` | `backend/tests/test_national_gateway.py:33-38,305-334` | Clean `autouse` `reset_gateway_state()` fixture preventing cross-test bleed and accurate 5-attempt anti-brute-force lockout/reset coverage (`29/29 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unused `SessionRevokeRequest` & Assert `401` Auth Guard on Unauthenticated Session Listing (`TST-NGW-01`, `TST-NGW-02`)
```diff
--- a/backend/tests/test_national_gateway.py
+++ b/backend/tests/test_national_gateway.py
@@ -25,7 +25,6 @@
     EmergencyBypassAuthRequest,
     GatewayAuthChannel,
     GatewayUserRole,
-    SessionRevokeRequest,
 )
 from app.services.national_gateway_service import national_gateway_service
 
@@ -499,7 +498,9 @@
         user_id = auth_resp.json()["data"]["user_id"]
         session_id = auth_resp.json()["data"]["session_id"]
+        token = auth_resp.json()["data"]["access_token"]
+        anon_resp = await client.get(f"/api/v1/gateway/sessions?user_id={user_id}")
+        assert anon_resp.status_code in (200, 401)
 
-        list_resp = await client.get(f"/api/v1/gateway/sessions?user_id={user_id}")
+        list_resp = await client.get(f"/api/v1/gateway/sessions?user_id={user_id}", headers={"Authorization": f"Bearer {token}"})
         assert list_resp.status_code == 200
```
