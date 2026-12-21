# Phase 16 — P2 Free-Tier CI/CD, Encrypted Backups, Sentry, Health Probe & Feedback

## Overview & Goal
Established zero-cost operational reliability: automated GitHub Actions CI (`pytest`, `tsc`, `next build`), AES-256 encrypted nightly PostgreSQL backups, PII-safe Sentry initialization, DB-backed `/api/v1/health` (`200`/`503` + `HEAD` support for UptimeRobot), and an in-app pilot tester feedback widget backed by PostgreSQL.

## Real Commit(s)
- `c8f2d64` (2026-12-17) — `feat(phase-16): add CI, encrypted backups, Sentry init, 503 health probe, and feedback` (`19 files changed, 557 insertions(+), 16 deletions(-)`)
- `852ee60` (2026-12-18) — `fix(ci): use ENVIRONMENT=development, PYTHONPATH=backend, and pytest.ini`
- `172f962` (2026-12-18) — `fix(health): support HEAD /api/v1/health for UptimeRobot probes`

## Key Deliverables & Files Changed
- **GitHub Actions Workflows & Ops Docs:**
  - `.github/workflows/ci.yml` (runs backend pytest + frontend `typecheck` & `build` on every push)
  - `.github/workflows/db-backup.yml` (nightly encrypted `pg_dump` artifact with 14-day retention)
  - `docs/operations/db-backup-restore.md` (restore runbook — linked from [Live Pilot Hub](README.md))
- **Health Probe & Observability:**
  - `backend/app/api/v1/endpoints/health.py` (`GET` and `HEAD /api/v1/health` returning `200` when DB healthy, `503` when unreachable)
  - `backend/app/main.py`, `backend/app/core/config.py` (optional Sentry SDK init with `send_default_pii=False`)
- **In-App Pilot Feedback:**
  - `backend/app/models/clinical_ops.py` (`FeedbackReport`), `backend/app/api/v1/endpoints/clinical_ops.py`
  - `frontend/src/components/common/FeedbackButton.tsx` (wired in `layout.tsx`), `frontend/src/components/admin/AdminFeedbackCard.tsx` (wired in `admin/page.tsx`)
- **Tests:** `backend/tests/test_phase16_ops.py`, `backend/tests/test_health.py`

## Database Migration
- **`2026_12_17_0017_feedback_reports.py` (`0017`):** Created `feedback_reports` table for pilot bug reports and suggestions.

## Security / Privacy / DPDP Impact
- Sentry initialized strictly with `send_default_pii=False` so patient identifiers are never shipped to error telemetry.
- Nightly database backups encrypted with AES-256 via GitHub secret passphrase before artifact upload.
- Feedback admin viewer restricted strictly to administrators.

## Verification & Live Status
- GitHub Actions CI green (`#2`, `#3`); `Encrypted Nightly DB Backup #1` ran green; UptimeRobot monitoring `https://nirmaya-iekr.onrender.com/api/v1/health` via `HEAD` turned **Up**.
- **Status:** Complete & deployed live.

[← Phase 15](phase-15.md) · [Live Pilot Hub](README.md) · [Next: Phase 17 →](phase-17.md)
