# Independent Branding Compliance & Live Brevo Email Setup

This operational reference tracks two important non-phase live updates completed alongside Phases 9–20 (zero secrets stored here).

---

## 1. State Emblem & Government of India Claim Removal (`46a4b37`)
- **Commit:** `46a4b37` (2026-12-18) — `fix(branding): remove NationalEmblem and GoI ownership claims app-wide` (`16 files changed, 74 insertions(+), 123 deletions(-)`)
- **Why:** Legal compliance (avoiding unauthorized display of the State Emblem of India / Ashoka Lion Capital or implying official Government of India / MoHFW / NHA ownership for an independent pilot).
- **What Changed:**
  - Permanently deleted `frontend/src/components/common/NationalEmblem.tsx`.
  - Replaced emblem and GoI masthead across `AccessibilityBar.tsx`, `Footer.tsx`, `page.tsx`, `login/page.tsx`, `register/page.tsx`, `forgot-password/page.tsx`, `reset-password/page.tsx`, `doctor/page.tsx`, `lab/page.tsx`, `admin/page.tsx`, `DigitalAbhaCard.tsx`, and `DpiHealthIdTile.tsx` with `BrandLogo` / `/logo.png` and `"Independent Pilot Project"` wording.
  - Updated `Navbar.tsx` status pill to `"Pilot Mode • FHIR R4 Ready"` and added explicit non-affiliation disclaimer in `Footer.tsx`.
  - Updated `AdministrativeHierarchyViewerCard.tsx` and assertions in `backend/tests/test_ux4g_design_system_phase6.py`.
  - Preserved accessibility toolbar controls (`English / हिन्दी`, `Text Size`, `High Contrast`, `Listen`, `104`) and ABHA/DigiLocker sandbox preview controls.
- **Verification:** `18/18` pytest passed (`test_ux4g_design_system_phase6.py`, `test_phase16_ops.py`), `tsc --noEmit` `0` errors, `next build` `18/18` static pages.

---

## 2. Live Brevo Free-Tier Transactional Email Activation (2026-12-21)
- **Why Brevo (no custom domain yet):** Resend's free sandbox sender only delivers to the account owner's email until a custom domain is verified, whereas Brevo's free tier allows verifying a single sender address and sending transactional emails to real pilot doctors, patients, and pharmacies (free tier).
- **Security Setup (Least Privilege):**
  - Created a **Restricted** Brevo API key granting **`Transactional email: All`** only (all SMS, WhatsApp, Campaigns, Contacts, Account, Webhooks, and other permissions set to `None`).
  - Sender email verified in Brevo **Settings → Senders, domains, IPs**.
- **Render Environment Variables Configured *(values kept strictly private in Render)*:**
  - `EMAIL_PROVIDER` = `brevo`
  - `EMAIL_API_KEY` = *(restricted Brevo API key — never commit or share)*
  - `EMAIL_FROM` = *(verified single sender email)*
  - `FRONTEND_URL` = `https://nirmaya-tau.vercel.app`
- **Live Triggers Wired (Zero Extra Code Changes):**
  - Self-service Password Reset (`backend/app/api/v1/endpoints/clinical_ops.py`)
  - Lab Report Ready → Patient & Ordering Doctor (`backend/app/api/v1/endpoints/diagnostics.py`)
  - Routed Prescription → Pharmacy (`backend/app/api/v1/endpoints/pharmacy_routing.py`)
- **Status:** Verified working live on Render (`Uvicorn running on http://0.0.0.0:10000`) via `/forgot-password` end-to-end test.

[← Phase 20](phase-20.md) · [Live Pilot Hub](README.md) · [DB Backup & Restore Runbook →](../operations/db-backup-restore.md)
