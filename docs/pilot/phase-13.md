# Phase 13 — Test Suite Refactor, Dual-DB Migration Gate & Core Verification

## Overview & Goal
Refactored backend tests away from deleted demo seeders onto ephemeral database factories, fixed PostgreSQL Alembic URL escaping and version-column truncation, and purged remaining mock clinical fallbacks (including fake panic lab alerts and simulated queue/audit blocks) from live UI components.

## Real Commit(s)
- `63007a4` (2026-12-16) — `fix(alembic): escape % in db url and widen alembic_version for Postgres`
- `bd23bc2` (2026-12-16) — `test(phase-13): refactor suites to ephemeral factories and verify auth/QR consent` (`24 files changed, 722 insertions(+), 419 deletions(-)`)
- `6d0969b` (2026-12-16) — `fix(pilot): purge live mock clinical fallbacks and relax v1.1.0 version check` (`15 files changed, 104 insertions(+), 347 deletions(-)`)

## Key Deliverables & Files Changed
- **PostgreSQL Migration Fix:** `backend/alembic/env.py` (escapes `%` as `%%` for ConfigParser and widens `alembic_version.version_num` beyond `VARCHAR(32)` for PostgreSQL)
- **Ephemeral Test Infrastructure:**
  - Added `backend/tests/factories.py`, `backend/tests/test_manual_auth_and_pharmacy.py`, and `backend/tests/test_opd_qr_handshake.py`
  - Deleted obsolete `backend/tests/test_seeder.py` and `backend/tests/test_interactive_demo.py`
  - Updated 14 existing suites (`test_abha_card`, `test_auth_jwt`, `test_conditions`, `test_migrations`, `test_month_2_e2e_verification`, `test_national_gateway`, `test_observations`, `test_opd_queue_sync`, `test_rbac`, `test_soap_notes`, `test_ux4g_design_system_phase6`, `test_week_5/6/7_e2e_verification`)
- **Backend Fixes Caught by Tests:**
  - `backend/app/core/dependencies.py` (`sa_inspect(current_user).unloaded` guard preventing `MissingGreenlet`)
  - `backend/app/api/v1/endpoints/soap_notes.py` (author doctor read access preserved for own SOAP notes)
- **Live Mock Fallback Purge (`6d0969b`, net `-243` LOC):**
  - Removed synthetic fallback data in `AuditLedgerVerificationCard.tsx`, `ClinicianConsultationQueue.tsx`, `ExpressOpdConsole.tsx`, `useClinicalNotificationsWebSocket.ts`, `CalcomDependentSwitcher.tsx`, `PatientOverviewTab.tsx`, `PatientRecordsTab.tsx`, `DigitalAbhaCard.tsx`, `HprOnboardingCard.tsx`, `PrescriptionAuthoringPad.tsx`, `SoapNoteEditor.tsx`, `AbhaCreationModal.tsx`, `PatientHeader.tsx`, `TelemedicineReadinessModal.tsx`, `AppointmentBookingModal.tsx`

## Database Migration
- None (fixed `alembic_version` column width inside `backend/alembic/env.py`).

## Security / Privacy / DPDP Impact
- Removed misleading simulated clinical fallbacks (including fake panic lab notifications and mock audit verification blocks) so real pilot clinicians only see genuine DB state.

## Verification & Live Status
- `130/130` Phase 13 targeted tests passed (`14/14` `test_container_runtime.py` from repo root); `tsc --noEmit` `0` errors; `next build` `16/16` static pages.
- **Status:** Complete & deployed live.

[← Phase 12](phase-12.md) · [Live Pilot Hub](README.md) · [Next: Phase 14 →](phase-14.md)
