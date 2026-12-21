# Phase 17 — Tiered Hospital, Solo Private OPD & District Admin Hierarchy

## Overview & Goal
Implemented database-enforced multi-tier governance plugged into India's 6-layer LGD `jurisdiction_path`: **Solo Private OPD (max 1 doctor, self-admin) → Hospital / Nursing Home Admin → District Admin → Super Admin**, with delegated verification and strict zero-PHI admin boundaries.

## Real Commit(s)
- `4f53da3` (2026-12-20) — `feat(phase-17): add tiered hospital, solo OPD, and district admin hierarchy` (`22 files changed, 1646 insertions(+), 48 deletions(-)`)
- `c3dbc59` (2026-12-20) — `fix(ci): use batch_alter_table in migration 0018 and update test head`

## Key Deliverables & Files Changed
- **Models & Service:**
  - `backend/app/models/enums.py` (`UserRole.HOSPITAL_ADMIN`, `UserRole.DISTRICT_ADMIN`, `FacilityType`)
  - `backend/app/models/user.py` (`jurisdiction_path`)
  - `backend/app/models/clinic.py` (`facility_type`, `state_lgd_code`, `district_name`, `jurisdiction_path`, `admin_user_id`, `join_code`, `is_verified`)
  - `backend/app/services/facility_service.py` (36 LGD States/UTs + normalized district slugs, collision-safe `NIR-XXXX-XX` join codes, single-doctor OPD cap, solo-to-hospital upgrade)
- **API & Auth Guards:**
  - `backend/app/core/dependencies.py` (`require_any_admin`, `require_district_or_super_admin`)
  - `backend/app/api/v1/endpoints/facilities.py` (`/regions`, `/lookup`, `/my`, `/my/rotate-code`, `/my/upgrade`, `/`, `/{id}/verify`)
  - `backend/app/api/v1/endpoints/auth.py` (blocks `district_admin` self-reg; adds hospital signup, solo OPD auto-clinic, join-code attachment)
  - `backend/app/api/v1/endpoints/admin_users.py` (hospital/district scoping + `POST /admin/district-admins`)
  - `backend/app/api/v1/endpoints/administrative_hierarchy.py` (locked mutating routes with `require_admin`)
  - `backend/app/api/v1/router.py`, `backend/app/schemas/auth.py`, `backend/app/schemas/user.py`
- **Frontend UI:**
  - `frontend/src/middleware.ts`, `frontend/src/context/AuthContext.tsx`
  - `frontend/src/app/register/page.tsx` (**Hospital** tab, Doctor Solo OPD vs Join Hospital toggle, live join-code preview, 36 State/UT picker)
  - `frontend/src/app/admin/page.tsx`, `frontend/src/components/admin/FacilityManagementCard.tsx`, `frontend/src/components/admin/AdminUsersTableCard.tsx` (role-scoped console)
  - `frontend/src/app/doctor/page.tsx`, `frontend/src/components/clinical/DoctorMyClinicCard.tsx` (**My Clinic** tab + **Upgrade to Hospital**)
- **Tests:** `backend/tests/test_phase17_tiered_admins.py`, `backend/tests/test_migrations.py`

## Database Migration
- **`2026_12_20_0018_facility_and_district_admins.py` (`0018`):** Added `user.jurisdiction_path` and 7 nullable/defaulted columns + FK on `clinics` using `batch_alter_table` for SQLite & PostgreSQL parity.

## Security / Privacy / DPDP Impact
- **Zero PHI access** for `hospital_admin` and `district_admin` (`403` on patient records, SOAP notes, observations, and prescriptions).
- **Delegated chain of trust:** District/Super Admin verifies hospitals & solo OPDs; solo OPD doctors cannot self-verify; Hospital Admins can verify staff only after their hospital is verified.
- Cross-clinic and cross-district operations return `403`.

## Verification & Live Status
- `3/3` Phase 17 tests passed; `18/18` regression tests passed; `test_migrations.py` passed (`2/2` after `c3dbc59`); `tsc --noEmit` `0` errors; `next build` `18/18` static pages.
- **Status:** Complete, pushed, migrated on Supabase (`0018`), and deployed live.

[← Phase 16](phase-16.md) · [Live Pilot Hub](README.md) · [Next: Phase 18 →](phase-18.md)
