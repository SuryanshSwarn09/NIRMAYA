# Phase 12 — Dual-Mode Mutual QR OPD Check-In & Consultation Handshake

## Overview & Goal
Replaced the placeholder CSS QR grid, simulated scanner, and in-memory queue with a database-backed, mutually confirmed **Doctor ↔ Patient QR OPD Check-In** handshake that gates doctor access to patient records inside an active consultation window.

## Real Commit(s)
- `2eb4b65` (2026-12-16) — schema & model (`2026_12_15_0014_opd_qr_handshake.py`, `backend/app/models/opd_session.py`)
- `e9dd550` (2026-12-16) — `feat(phase-12): dual-mode mutual QR OPD check-in, camera scanner, and consent window` (`19 files changed, 1233 insertions(+), 135 deletions(-)`)

## Key Deliverables & Files Changed
- **Backend Models & Service:**
  - `backend/app/models/opd_session.py` (`OpdDeskQrToken`, `PatientQrNonce`, `OpdCheckInSession`)
  - `backend/app/services/opd_handshake_service.py` (2-minute single-use HMAC Patient QR + revocable printable Doctor Desk QR + mutual confirm/deny/end lifecycle + `has_active_consultation` consent window)
  - `backend/app/api/v1/endpoints/opd_handshake.py` (mounted at `/api/v1/opd` in `backend/app/api/v1/router.py`)
- **Record-Access Consent Enforcement:**
  - `backend/app/core/dependencies.py` (`verify_patient_access` requires an active QR-confirmed consultation for doctors)
  - `backend/app/api/v1/endpoints/conditions.py`, `observations.py`, `soap_notes.py`, `medication_requests.py`, `auth.py`
- **Frontend QR Components & Camera Permissions:**
  - `frontend/src/components/clinical/DoctorDeskQrCard.tsx`
  - `frontend/src/components/patient/PatientOpdCheckInCard.tsx`
  - `frontend/src/components/common/QrCameraScanner.tsx` (`html5-qrcode` camera scanner + 6-digit fallback code)
  - `frontend/src/components/patient/DpiQrCheckInModal.tsx`, `frontend/src/components/patient/AbhaQrVerificationModal.tsx`
  - `frontend/src/app/doctor/page.tsx`, `frontend/src/app/patient/page.tsx`, `frontend/next.config.ts` (`Permissions-Policy: camera=(self)`)

## Database Migration
- **`2026_12_15_0014_opd_qr_handshake.py` (`0014`):** Created DB-backed tables for OPD desk QR tokens, patient single-use QR nonces, and mutual check-in sessions.

## Security / Privacy / DPDP Impact
- Two-step mutual **Confirm / Deny / End** handshake prevents unauthorized doctors from pulling arbitrary patient charts without active in-person consent.
- Single-use short-lived patient QR nonces (2 minutes) and revocable doctor desk QR tokens mitigate replay/screenshot reuse.
- Camera permission strictly scoped via `Permissions-Policy: camera=(self)`.

## Verification & Live Status
- Verified via `backend/tests/test_opd_qr_handshake.py` (added in Phase 13), `tsc --noEmit`, and `next build`.
- **Status:** Complete & deployed live.

[← Phase 11](phase-11.md) · [Live Pilot Hub](README.md) · [Next: Phase 13 →](phase-13.md)
