# Phase 9 — Database Parity, Pharmacy Domain Model & Manual Password Auth Backend

## Overview & Goal
Transitioned NIRMAYA from simulated auth tokens to real email + password authentication backed by PostgreSQL 16 (and SQLite test parity), introduced first-class `pharmacy` role support, and added Admin account lifecycle APIs with CLI super-admin bootstrapping.

## Real Commit(s)
- `2eb4b65` (2026-12-16) — `feat(phases-9-11): real bcrypt auth, pharmacy role/portal, jose Edge, sandbox purge (+ phase-12 opd schema)`

## Key Deliverables & Files Changed
- **Models & Enums:** `backend/app/models/enums.py` (`UserRole.PHARMACY`), `backend/app/models/pharmacy.py` (`PharmacyFacility`), `backend/app/models/user.py` (`password_hash`), `backend/app/models/__init__.py`
- **Password Hashing & Session Auth:** `backend/app/core/security.py` (direct `bcrypt`), `backend/app/core/dependencies.py`, `backend/app/schemas/auth.py`, `backend/app/api/v1/endpoints/auth.py` (`/register`, `/login`, `/logout`, `/change-password`, HttpOnly JWT cookies)
- **Admin Account Management:** `backend/app/api/v1/endpoints/admin_users.py` (list users, verify/revoke, suspend/activate, temporary password reset) & `backend/scripts/create_admin.py` (CLI bootstrap script)
- **Pharmacy RBAC Alignment:** `backend/app/api/v1/endpoints/medication_dispenses.py`, `backend/app/api/v1/endpoints/medication_requests.py`, `backend/app/api/v1/router.py`, `backend/requirements.txt`
- **Migration Parity Fixes:** `2026_10_13_0008_medication_catalog_schema.py`, `2026_10_14_0009_medication_request_schema.py`, `2026_10_15_0010_medication_dispense_schema.py`

## Database Migration
- **`2026_12_15_0012_governance_proxy_tables.py` (`0012`):** Governance, command center, delegation, and family proxy tables.
- **`2026_12_15_0013_manual_auth_and_pharmacy.py` (`0013`):** Added `user.password_hash` and `pharmacy_facility` table.

## Security / Privacy / DPDP Impact
- Replaced mock/demo authentication paths with `bcrypt`-hashed passwords and HttpOnly JWT session cookies.
- Self-registration strictly blocked for `admin` accounts (admin provisioning restricted to CLI bootstrap `create_admin.py`).
- Added pharmacy role authorization boundary so only pharmacy/clinical/admin actors access dispensation endpoints.

## Verification & Live Status
- Verified through subsequent Phase 13 test refactor (`backend/tests/test_manual_auth_and_pharmacy.py`) and live Supabase migrations.
- **Status:** Complete & deployed live.

[← Back to Live Pilot Hub](README.md) · [Next: Phase 10 →](phase-10.md)
