# Phase 10 — Real `/login`, `/register`, `jose` Edge Middleware & `/pharmacy` Portal

## Overview & Goal
Replaced client-side demo persona logins with real email + password authentication flows across all four pilot roles (**Patient, Doctor, Lab, Pharmacy**), enforced cryptographic JWT verification inside Next.js Edge Middleware using `jose`, and launched the dedicated `/pharmacy` portal.

## Real Commit(s)
- `2eb4b65` (2026-12-16) — `feat(phases-9-11): real bcrypt auth, pharmacy role/portal, jose Edge, sandbox purge (+ phase-12 opd schema)`

## Key Deliverables & Files Changed
- **Auth Context & Edge Middleware:** `frontend/src/context/AuthContext.tsx`, `frontend/src/middleware.ts` (`jose` HS256 verification), `frontend/package.json` / `frontend/package-lock.json`
- **Live Login & Registration UI:** `frontend/src/app/register/page.tsx`, `frontend/src/components/gateway/UniversalNationalGatewayCard.tsx`, `frontend/src/components/gateway/index.ts`, `frontend/src/components/patient/PatientPasswordlessAuthCard.tsx`
  - Email + Password set as the primary live flow; ABDM / DigiLocker / Aadhaar tabs clearly kept as `"Sandbox / Coming Soon"`.
- **Pharmacy Portal:** `frontend/src/app/pharmacy/page.tsx` (lookup prescriptions & record dispensations)
- **Account Security & Admin Controls:** `frontend/src/components/common/ChangePasswordModal.tsx`, `frontend/src/components/admin/AdminUsersTableCard.tsx`, `frontend/src/app/admin/page.tsx`

## Database Migration
- None (builds directly on Phase 9 migrations `0012` & `0013`).

## Security / Privacy / DPDP Impact
- Removed `DEMO_PERSONAS` and client-side fallback authentication bypasses.
- Edge Middleware verifies JWT signature before granting access to `/patient`, `/doctor`, `/lab`, `/pharmacy`, and `/admin`.
- Added self-service password change modal and Admin user verification/suspension/reset UI.

## Verification & Live Status
- Verified via `tsc --noEmit`, Next.js production build, and live Vercel/Render deployment.
- **Status:** Complete & deployed live.

[← Phase 9](phase-09.md) · [Live Pilot Hub](README.md) · [Next: Phase 11 →](phase-11.md)
