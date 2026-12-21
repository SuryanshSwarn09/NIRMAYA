# Phase 20 — Versioned DPDP Consent, Honest Pilot Legal Notices & Mobile Polish

## Overview & Goal
Completed the free-tier pilot hardening pass by recording the exact DPDP privacy notice version (`v1.0-2026-12`) accepted at registration, updating `/privacy` and `/terms` to reflect honest independent pilot status and zero-PHI admin boundaries, aligning emergency helpline numbers (`108 / 112`), and polishing narrow-screen (`360px`) layouts.

## Real Commit(s)
- `0c12b88` (2026-12-21) — `feat(phase-20): add versioned DPDP consent, pilot legal updates, and mobile polish` (`14 files changed, 160 insertions(+), 22 deletions(-)`)

## Key Deliverables & Files Changed
- **Versioned DPDP Consent:**
  - `backend/app/models/user.py` (`dpdp_consent_version VARCHAR(24)`)
  - `backend/app/schemas/user.py`, `backend/app/schemas/auth.py`, `backend/app/api/v1/endpoints/auth.py` (`CURRENT_DPDP_POLICY_VERSION = "v1.0-2026-12"`)
  - `frontend/src/context/AuthContext.tsx`, `frontend/src/app/register/page.tsx`
- **Legal Pages Alignment:**
  - `frontend/src/app/privacy/page.tsx` (replaced premature `"ABDM M1-M3 Certified"` badge with `"Pilot Mode • ABDM-Ready"`, added **Section 06 — Facility & District Admin Data-Sharing Boundary**, relabeled independent pilot Grievance Officer contact)
  - `frontend/src/app/terms/page.tsx` (updated to `v1.0-2026-12`, aligned helpline `"1075 / 112"` → `"108 / 112"`, added non-clinical Admin Hierarchy scope bullet)
- **Surgical Mobile Polish (`360px`):**
  - `frontend/src/components/clinical/DoctorDeskQrCard.tsx` (stacked room input/button, constrained QR SVG, wrapped Print/Revoke)
  - `frontend/src/components/clinical/PrescriptionAuthoringPad.tsx` (`flex-wrap` header buttons & stacked modal footer)
  - `frontend/src/components/patient/PatientNavTabs.tsx` (`whitespace-nowrap min-w-max` inside horizontal scroll strip)
- **Tests:** `backend/tests/test_phase20_dpdp_pilot.py`, `backend/tests/test_migrations.py`

## Database Migration
- **`2026_12_21_0021_dpdp_consent_version.py` (`0021`):** Added nullable `user.dpdp_consent_version` (`String(24)`) via `batch_alter_table`.

## Security / Privacy / DPDP Impact
- Every new signup records **both** consent timestamp (`dpdp_consent_at`) and exact policy version (`dpdp_consent_version`), rejecting registrations without consent (`422`).
- Publicly documents the exact zero-PHI boundary enforced for Hospital Admins and District Admins.

## Verification & Live Status
- `8/8` tests passed (`test_phase20_dpdp_pilot.py`, `test_migrations.py`, `test_phase14_dpdp_and_safety.py`); `tsc --noEmit` `0` errors; `next build` `18/18` static pages.
- **Status:** Complete, pushed, migrated on Supabase (`0021`), and deployed live.

[← Phase 19](phase-19.md) · [Live Pilot Hub](README.md) · [Branding & Brevo Email →](branding-and-email.md)
