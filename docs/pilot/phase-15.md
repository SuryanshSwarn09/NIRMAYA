# Phase 15 — P1 Private Storage, PDFs, Email Reset, Notifications, IST & Hindi Keys

## Overview & Goal
Added daily clinical utilities suited for free-tier infrastructure: private object storage via signed URLs (Supabase Storage REST), ReportLab A4 signed prescription and lab report PDFs with IST timestamps and QR digest links, transactional email (Resend/Brevo) + self-service password reset, persistent in-app notification bell, IST formatting, doctor onboarding checklist, and bilingual English/हिन्दी dictionary entries.

## Real Commit(s)
- `6407e2d` (2026-12-17) — `feat(phase-15): add private storage, ReportLab PDFs, email reset, bell, IST, and Hindi keys` (`26 files changed, 1401 insertions(+), 18 deletions(-)`)

## Key Deliverables & Files Changed
- **Models & Services:**
  - `backend/app/models/clinical_ops.py` (`Notification`, `PasswordResetToken`, `StoredFile`)
  - `backend/app/services/storage_service.py` (private Supabase Storage upload & signed download URL wrapper via `httpx`; PDF/PNG/JPEG, 10 MB limit)
  - `backend/app/services/pdf_service.py` (ReportLab A4 generators for prescriptions & diagnostic reports with IST + verification QR)
  - `backend/app/services/email_service.py` (Resend/Brevo free-tier sender + `create_notification` helper)
- **API Endpoints:**
  - `backend/app/api/v1/endpoints/clinical_ops.py` (`/files/upload`, signed URLs, `/notifications`, `/forgot-password`, `/reset-password`)
  - `backend/app/api/v1/endpoints/diagnostics.py` (`/diagnostic-reports/{id}/pdf`)
  - `backend/app/api/v1/endpoints/medication_requests.py` (prescription PDF endpoint)
  - `backend/app/core/config.py`, `backend/app/api/v1/router.py`
- **Frontend UI:**
  - `frontend/src/app/forgot-password/page.tsx`, `frontend/src/app/reset-password/page.tsx`
  - `frontend/src/components/layout/NotificationBell.tsx` (wired in `Navbar.tsx`)
  - `frontend/src/components/clinical/DoctorOnboardingChecklist.tsx` (wired in `doctor/page.tsx`)
  - `frontend/src/lib/date.ts` (IST helper), `frontend/src/lib/i18n/dictionary.ts` (English/हिन्दी keys)
- **Tests:** `backend/tests/test_phase15_workflows.py`

## Database Migration
- **`2026_12_17_0016_notifications_files_resets.py` (`0016`):** Created `notifications`, `password_reset_tokens`, and `stored_files` tables.

## Security / Privacy / DPDP Impact
- Private object storage enforces MIME-type allowlist (`application/pdf`, `image/png`, `image/jpeg`), 10 MB cap, and short-lived signed download URLs.
- Password reset tokens stored hashed (`SHA-256`) and expire cleanly.
- Email helper gracefully no-ops when `EMAIL_API_KEY` is unset (later activated live via **Brevo** free tier — see [Branding & Brevo Email](branding-and-email.md)).

## Verification & Live Status
- `alembic upgrade head` passed through `0016_notifications_files_resets`; Phase 14+15 pytest green; `tsc --noEmit` `0` errors; `next build` `18/18` static pages.
- **Status:** Complete & deployed live (Brevo email live; Supabase Storage bucket optional/deferred until enabled).

[← Phase 14](phase-14.md) · [Live Pilot Hub](README.md) · [Next: Phase 16 →](phase-16.md)
