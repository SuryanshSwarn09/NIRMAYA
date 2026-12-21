# Phase 14 — P0 Live Safety, DB Audit Logs, Clinics & DPDP Essentials

## Overview & Goal
Hardened production safety for real traffic by persisting record-access audit logs in PostgreSQL, introducing optional clinic facility grouping, enforcing fail-closed production startup guards (`SECRET_KEY` and `DEBUG`), gating RAM-backed ABDM sandbox routes behind a feature flag, and delivering patient-facing DPDP Act 2023 self-service rights.

## Real Commit(s)
- `15adeb7` (2026-12-17) — `feat(phase-14): add DB audit logs, clinics, prod guards, ABDM flag, and DPDP rights` (`29 files changed, 970 insertions(+), 58 deletions(-)`)

## Key Deliverables & Files Changed
- **Models & Service:**
  - `backend/app/models/clinic.py` (`Clinic`, `AccessAuditLog`)
  - Nullable `clinic_id` foreign keys added to `backend/app/models/doctor.py`, `lab.py`, `pharmacy.py`
  - `user.dpdp_consent_at` added in `backend/app/models/user.py`
  - `backend/app/services/dpdp_service.py` (`record_access_audit`, hashed IP helper, `find_or_create_clinic`, export & anonymization)
- **Production Guards & Rate Limiting:**
  - `backend/app/core/config.py` (`validate_runtime_security` refuses default/short `SECRET_KEY` or `DEBUG=True` in staging/production; `ABDM_LIVE_ENABLED` flag)
  - `backend/app/core/dependencies.py` (`require_abdm_live` guard returning `503` when disabled)
  - `backend/app/core/cors.py`, `backend/app/core/rate_limit.py`, `backend/app/main.py`, `backend/app/api/v1/router.py`
- **DPDP Endpoints & UI:**
  - `backend/app/api/v1/endpoints/auth.py`, `backend/app/api/v1/endpoints/patients.py`, `backend/app/services/opd_handshake_service.py`
  - `frontend/src/app/layout.tsx` (global pilot disclaimer banner: *"Not for medical emergencies. Call 108 / 112 for urgent care."*)
  - `frontend/src/app/register/page.tsx`, `frontend/src/app/patient/page.tsx`, `frontend/src/components/patient/PatientPrivacyControlsCard.tsx` (Who Viewed My Record, Export Data JSON, Delete/Anonymize Account)
- **Tests:** `backend/tests/test_phase14_dpdp_and_safety.py`

## Database Migration
- **`2026_12_16_0015_live_persistence_and_clinics.py` (`0015`):** Created `clinics` and `access_audit_logs`, added `user.dpdp_consent_at`, and added nullable `clinic_id` FKs to doctor, lab, and pharmacy tables.

## Security / Privacy / DPDP Impact
- Persistent DB-backed *"Who viewed my record"* audit trail using salted SHA-256 IP hashes.
- Explicit DPDP consent timestamp captured at signup, one-click data export, and password-confirmed account anonymization/erasure.
- RAM-backed ABDM M2/M3 sandbox routes safely gated behind `ABDM_LIVE_ENABLED=false` during pilot.

## Verification & Live Status
- `alembic upgrade head` passed through `0015_live_persistence_and_clinics`; `33/33` Phase 14 checks passed; `tsc --noEmit` `0` errors; `next build` `16/16` static pages.
- **Status:** Complete & deployed live.

[← Phase 13](phase-13.md) · [Live Pilot Hub](README.md) · [Next: Phase 15 →](phase-15.md)
