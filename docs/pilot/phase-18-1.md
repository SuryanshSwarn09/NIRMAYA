# Phase 18.1 — Per-Doctor Custom Repeat Rx Templates

## Overview & Goal
Extended Phase 18 so every specialist (pediatrician, neurosurgeon, cardiologist, general physician) can **create, edit, and delete** private, database-backed single-drug Repeat Rx templates synced across devices — including free-text specialty medicines outside the 17 built-in presets.

## Real Commit(s)
- `0119311` (2026-12-20) — `feat(phase-18.1): add DB-backed per-doctor custom repeat Rx templates` (`9 files changed, 738 insertions(+), 28 deletions(-)`)

## Key Deliverables & Files Changed
- **Model & Export:** `backend/app/models/rx_template.py` (`DoctorRxTemplate`), `backend/app/models/__init__.py`
- **API Endpoints:** `backend/app/api/v1/endpoints/rx_templates.py` mounted at `/api/v1/rx-templates` in `backend/app/api/v1/router.py` (avoids colliding with `/doctors/{doctor_id}`):
  - `GET /api/v1/rx-templates`
  - `POST /api/v1/rx-templates`
  - `PATCH /api/v1/rx-templates/{template_id}`
  - `DELETE /api/v1/rx-templates/{template_id}`
- **Frontend UI:**
  - `frontend/src/components/clinical/DoctorRxTemplatesBar.tsx` (**My Custom Repeat Rx Templates** with Edit/Delete/Save Current Form/Custom Drug + **Starter Defaults** with Copy-to-Customize)
  - `frontend/src/components/clinical/PrescriptionAuthoringPad.tsx` (replaces static chip strip with `<DoctorRxTemplatesBar />`)
- **Tests:** `backend/tests/test_phase18_1_rx_templates.py`, `backend/tests/test_migrations.py`

## Database Migration
- **`2026_12_20_0019_doctor_rx_templates.py` (`0019`):** Created `doctor_rx_templates` table with `doctor_id` FK (`ON DELETE CASCADE`) and index.

## Security / Privacy / DPDP Impact
- Strictly private per doctor: another doctor receives `404` on PATCH/DELETE and never sees foreign templates in GET.
- Non-doctor roles (`patient`, `lab`, `pharmacy`, `hospital_admin`, `district_admin`) receive `403`.

## Verification & Live Status
- `6/6` tests passed (`test_phase18_1_rx_templates.py`, `test_migrations.py`, `test_phase18_india_rx.py`); `tsc --noEmit` `0` errors; `next build` `18/18` static pages.
- **Status:** Complete, pushed, migrated on Supabase (`0019`), and deployed live.

[← Phase 18](phase-18.md) · [Live Pilot Hub](README.md) · [Next: Phase 19 →](phase-19.md)
