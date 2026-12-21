---
milestone: UX4G Government Design System Migration
version: 1.3.0
updated: 2026-11-08T01:10:00Z
---

# Roadmap

> **Current Phase:** Phase 6 - UX4G Government of India Design System Migration
> **Status:** Complete (Wave 1, Wave 2, and Wave 3 Fully Implemented & Verified)

## Must-Haves (from Spec & Alignment Interview)

- [x] Native Tailwind CSS v4 design tokens for official UX4G palette (India Blue `#0b4d8c`, Tiranga Saffron `#f47920`, India Green `#046a38`, Ashoka Navy, surface tints).
- [x] Typography integration: Google Noto Sans & Noto Sans Devanagari via `next/font/google` for clean bilingual rendering.
- [x] GIGW 3.0 Standard Accessibility Toolbar: A-/A/A+ font size adjuster, high-contrast mode toggle, skip-to-main-content landmark, bilingual English / हिन्दी toggle.
- [x] Official Government of India Header Bar with Ashok Stambh national emblem and MoHFW / National Health Authority (NHA) credentials.
- [x] Wave 1: Design Tokens, Noto Typography, GIGW 3.0 Header/Footer, and modernized UI Primitives (`Button`, `Card`, `Badge`, `Input`).
- [x] Wave 2: Citizen Health Vault, Official ABHA Card redesign, and Landing / Authentication portals (`/`, `/login`, `/register`, `/patient`).
- [x] Wave 3: Professional Consoles: Doctor EMR (`/doctor`), Diagnostic Lab (`/lab`), and Public Health Command Center (`/admin`).
- [x] 100% Mobile responsiveness across rural smartphone viewports and zero TypeScript errors (`tsc --noEmit`).

---

## Phases

### Phase 1: Foundations & Core Architecture (Milestone M1 ABHA & Citizen Registry)
**Status:** ✅ Complete
**Objective:** Core microservices, PostgreSQL 16 schema, Verhoeff D5 algorithm, Aadhaar OTP simulation, and Milestone M1 ABHA issuance.
**Days:** 1–20

---

### Phase 2: Clinical EMR, FHIR R4 Engine & Milestone M2 HIP Bridge
**Status:** ✅ Complete
**Objective:** NRCeS HL7 FHIR R4 bijective translation, SNOMED-CT / LOINC clinical ontologies, and Milestone M2 HIP care-context discovery/linkage.
**Days:** 21–40

---

### Phase 3: Milestone M3 HIU Consent Manager & Fidelius Cryptographic Transfer
**Status:** ✅ Complete
**Objective:** Consent artefact electronic signing, Curve25519 Diffie-Hellman key agreement, and AES-256-GCM encrypted transfer.
**Days:** 41–60

---

### Phase 4: Production Readiness, LGD Governance & Enterprise Deployment
**Status:** ✅ Complete
**Objective:** 6-tier sovereign LGD administrative hierarchy (PostgreSQL ltree), Scoped TRBAC, Docker orchestration, and Release v1.0.0.
**Days:** 61–80

---

### Phase 5: Sovereign Archival, Academic Treatise, Monograph & IEEE Paper
**Status:** ✅ Complete
**Objective:** 10-chapter formal project monograph, IEEE Transactions research manuscript with 26 citations, and Release v1.2.0.
**Days:** 81–95

---

---

### Phase 7: Comprehensive Frontend Visual Audit & Layout Remediation
**Status**: ✅ Complete
**Objective**: Audit every frontend visual file, map root causes of broken card containers and layout unevenness across all 8 routes, decouple the intrusive 8.3MB global CSS reset, clamp typography scale, and restore the clean Cal.com-inspired sovereign UI.
**Depends on**: Phase 6

**Tasks**:
- [x] Part 1: Comprehensive file-by-file audit of all 22 frontend visual files (`.gsd/FRONTEND-AUDIT.md`)
- [x] Part 2: Screenshot defect mapping and root-cause report (`.gsd/DEFECT-ANALYSIS.md`)
- [x] Part 3: Detailed implementation plan (`phase-7-visual-scale-and-consoles-finishing-plan.md`) with user approval gate before code changes
- [x] Wave 1 & 2 Remediation: Decoupled destructive `ux4g-web-components/styles.css` reset, clamped `.display-xl`/`.display-lg` scale in `globals.css`, restored pure Tailwind UI primitives (`Card`, `Button`, `Input`, `Badge`, `Alert`).
- [x] Route Remediations: Restored clean borders and card containers across `/`, `/login`, `/register`, `/doctor`, `/fhir`, `/patient`, `/lab`, and `/admin`.
- [x] Wave 3 Consoles: Cleaned Express 45s OPD Console, Lab LOINC Builder & Ledger, Super Admin Telemetry, and Digital ABHA Card.

---

### Phase 8: Exhaustive Multi-Platform Comparative Benchmark & Deep Architecture Report
**Status**: ✅ Complete
**Objective**: Comprehensive empirical comparison of NIRMAYA against Apollo 24/7, Aarogya Setu, eSanjeevani, CoWIN, and ABDM Official ABHA App across 10 architectural and clinical dimensions.
**Depends on**: Phase 7

**Tasks**:
- [x] Part 1: Interactive Alignment Interview & Questionnaire (`/grill-me`) defining 6 benchmark systems and 10 full-stack dimensions.
- [x] Part 2: Implementation Plan Artifact (`phase-8-comparative-platform-benchmark-plan.md`).
- [x] Part 3: Publication of Master Engineering Whitepaper (`docs/reports/nirmaya-vs-apollo-aarogyasetu-comparative-analysis.md`) exceeding 10,000 words.
- [x] Part 4: Implementation of Interactive In-App Platform Comparison Viewer (`frontend/src/components/clinical/PlatformComparisonViewerCard.tsx`) mounted in `/admin`.
- [x] Part 5: Automated test suite verification (`backend/tests/test_platform_comparison_report.py` - 5/5 passed).

**Verification**:
- [x] 100% of platforms benchmarked across all 10 architectural dimensions
- [x] Quantitative 7-criteria radar scorecard compiled (NIRMAYA: 9.87/10 composite)
- [x] Frontend typecheck passing (`npm run typecheck --prefix frontend`) with 0 errors
- [x] Test suite passing (`pytest backend/tests/test_platform_comparison_report.py` - 5/5 passed)
- [x] Regression suite passing (`pytest backend/tests/test_ux4g_design_system_phase6.py` - 14/14 passed)

---

### Phase 9: Database Parity, Pharmacy Domain Model & Manual Password Auth Backend
**Status**: ✅ Complete
**Objective**: Fix PostgreSQL 16 + SQLite migrations (`0008–0010`, `0012`, `0013`), add first-class `UserRole.PHARMACY` + `PharmacyFacility` + `User.password_hash`, upgrade hashing to direct `bcrypt`, add `/register`, `/login`, `/logout`, `/change-password`, Admin verify/suspend/reset APIs, HttpOnly JWT cookies, and `backend/scripts/create_admin.py` CLI bootstrap.
**Depends on**: Phase 8

**Tasks**:
- [ ] TBD (execute from `live-auth-pharmacy-and-sandbox-purge-plan.md` or run `/plan 9`)

**Verification**:
- `alembic upgrade head` passes cleanly through `0013`; `bcrypt` auth & role guards verified

---

### Phase 10: Real `/login`, `/register`, `jose` Edge Middleware & `/pharmacy` Portal
**Status**: ✅ Complete
**Objective**: Make Email + Password default on `/login` and `/register` for Patient, Doctor, Lab, and Pharmacy (ABDM tabs labeled `"Sandbox / Coming Soon"`), verify JWT signatures via `jose` in `middleware.ts`, remove `DEMO_PERSONAS` & client fallback auth, build `/pharmacy`, add Change Password modal & Admin User Verification tab.
**Depends on**: Phase 9

**Tasks**:
- [ ] TBD (execute from `live-auth-pharmacy-and-sandbox-purge-plan.md` or run `/plan 10`)

**Verification**:
- `npm run typecheck --prefix frontend` & `npm run build --prefix frontend` pass; cookie tamper blocked by `jose`

---

### Phase 11: Complete Simulated/Sandbox Data Purge & Live Empty States
**Status**: ✅ Complete
**Objective**: Remove `fixtures.py`, `seeder.py`, `demo.py`/`demo_service.py`/`schemas/demo.py`, `InteractiveDemoSandboxCard.tsx`, and hardcoded mock patient/doctor/lab rows across portals (grep-verified before deletion), replacing them with live DB queries and crisp empty states.
**Depends on**: Phase 10

**Tasks**:
- [ ] TBD (execute from `live-auth-pharmacy-and-sandbox-purge-plan.md` or run `/plan 11`)

**Verification**:
- Zero runtime imports of `fixtures`, `seeder`, or `demo`; empty DB renders clean empty states across all 5 portals

---

### Phase 12: Dual-Mode Mutual QR Code OPD Check-In & Consultation Handshake
**Status**: ✅ Complete
**Objective**: Replace fake CSS QR grid, simulated scanner, and unauthenticated in-memory `opd_queue.py` with DB-backed migration `0014`, 2-min single-use HMAC Patient QR + revocable printable Doctor Desk QR, `html5-qrcode` camera scanner + 6-digit fallback, strict two-step mutual Confirm/Deny/End handshake, and 24h active-consultation record-access consent.
**Depends on**: Phase 11

**Tasks**:
- [ ] TBD (execute from `live-auth-pharmacy-and-sandbox-purge-plan.md` or run `/plan 12`)

**Verification**:
- Replayed/expired/revoked QRs fail; unconfirmed requests cannot read patient records; ending consultation immediately revokes live browsing

---

### Phase 13: Test Suite Refactor, Dual-DB Migration Gate & Core Verification
**Status**: ✅ Complete
**Objective**: Replace fixture-dependent tests with ephemeral `backend/tests/factories.py`, add positive/negative tests for manual auth, Pharmacy RBAC, and mutual OPD QR handshake, and run full backend/frontend verification.
**Depends on**: Phase 12

**Tasks**:
- [x] Delete obsolete `test_seeder.py` and `test_interactive_demo.py`
- [x] Add `backend/tests/factories.py` (`create_user_with_profile`, `auth_headers`, `create_active_consultation`)
- [x] Add `backend/tests/test_manual_auth_and_pharmacy.py` and `backend/tests/test_opd_qr_handshake.py`
- [x] Fix `MissingGreenlet` in `dependencies.py` and add author-doctor read check in `soap_notes.py`
- [x] Update Phase 9–12 affected tests (`test_auth_jwt`, `test_migrations`, `test_rbac`, `test_abha_card`, `test_conditions`, `test_observations`, `test_soap_notes`, `test_national_gateway`, `test_opd_queue_sync`, `test_ux4g_design_system_phase6`, `test_month_2_e2e`, `test_week_5/6/7_e2e`)
- [x] Clean fallback strings in `AppointmentBookingModal.tsx`

**Verification**:
- `130/130` Phase 13 targeted tests pass (`14/14` `test_container_runtime.py` from repo root); `tsc --noEmit` passes (`0` errors); `next build` passes (`16/16` static pages)

---

### Phase 14: P0 Live Safety, DB Persistence, DPDP Essentials & Clinic Grouping
**Status**: ✅ Complete
**Objective**: Move core live audit logs and rate limits out of RAM (`0015`), feature-flag sandbox ABDM RAM modules, enforce production `SECRET_KEY`/CORS/CSP startup guards, add DPDP consent/access-log/export/delete-account controls, and add optional `clinic_id` facility grouping.
**Depends on**: Phase 13

**Tasks**:
- [x] Add `Clinic`, `AccessAuditLog`, `user.dpdp_consent_at`, nullable `clinic_id` FKs, and migration `0015_live_persistence_and_clinics`
- [x] Add `validate_runtime_security()` startup guard, CORS wildcard rejection in staging/prod, `camera=(self)` in `Permissions-Policy`, and `ABDM_LIVE_ENABLED=false` (`503`) router guard
- [x] Add optional Redis fixed-window rate limiter fallback in `rate_limit.py`
- [x] Add `dpdp_service.py` audit logging, clinic find-or-create, JSON export, and password-confirmed account anonymization
- [x] Require `dpdp_consent_accepted` on `/register`, add `GET /patients/me/access-log`, `GET /patients/me/export`, `DELETE /patients/me`, and hook audit logging into `verify_patient_access` and `opd_handshake_service`
- [x] Add pilot banner in `layout.tsx`, mandatory DPDP consent checkbox + optional clinic input in `register/page.tsx`, and `PatientPrivacyControlsCard.tsx` in `/patient`

**Verification**:
- `alembic upgrade head` passes through `0015_live_persistence_and_clinics`; `33/33` Phase 14 pytest checks pass; `tsc --noEmit` passes (`0` errors); `next build` passes (`16/16` static pages)

---

### Phase 15: P1 Daily Clinical Workflows, Storage, PDFs, Email & Bilingual UI
**Status**: ✅ Complete
**Objective**: Wire free-tier private R2/Supabase Storage signed URLs, ReportLab signed Rx/lab PDFs w/ QR verification, free-tier Resend/Brevo email + in-app notification bell (incl. self-service password reset, `0016`), IST display, doctor empty-state checklist, and complete English/हिन्दी on live auth/QR/patient flows.
**Depends on**: Phase 14

**Tasks**:
- [x] Add `Notification`, `PasswordResetToken`, `StoredFile` models and migration `0016_notifications_files_resets`
- [x] Add `storage_service.py` (Supabase Storage REST private bucket, MIME/10 MB guards, signed URLs), `pdf_service.py` (ReportLab A4 + IST + QR digest), and `email_service.py` (Resend/Brevo no-op safe + notifications)
- [x] Add `clinical_ops.py` (`/files/*`, `/notifications/*`, `/auth/forgot-password`, `/auth/reset-password`) and `/pdf` endpoints on prescriptions & diagnostic reports (also fixed `DiagnosticReport.code_display` / `issued_date_time`)
- [x] Add `/forgot-password`, `/reset-password`, `NotificationBell.tsx` in `Navbar.tsx`, `DoctorOnboardingChecklist.tsx` in `/doctor`, `formatIST()`, and English/हिन्दी dictionary entries for auth/QR/privacy

**Verification**:
- `alembic upgrade head` passes through `0016_notifications_files_resets`; Phase 14+15 `pytest` green; `tsc --noEmit` `0` errors; `next build` passes (`18/18` static pages)

---

### Phase 16: P2 Free-Tier Ops, Reliability, CI/CD & Tester Feedback
**Status**: ✅ Complete
**Objective**: Add GitHub Actions CI (`pytest` + `typecheck` + `next build`), nightly encrypted `pg_dump` backup workflow, Sentry free-tier init (`send_default_pii=False`), DB-backed `/api/v1/health` probe for UptimeRobot warmup, and in-app feedback button (`feedback_reports` + `/admin` viewer).
**Depends on**: Phase 15

**Tasks**:
- [x] Add `.github/workflows/ci.yml`, `.github/workflows/db-backup.yml` (AES-256 encrypted `pg_dump`, 14-day retention), and `docs/operations/db-backup-restore.md`
- [x] Add optional `SENTRY_DSN` + PII-safe `init_sentry()` (`send_default_pii=False`) in `main.py`
- [x] Return HTTP `503` on `GET /api/v1/health` when DB probe fails (`200` when healthy)
- [x] Add `FeedbackReport`, migration `0017_feedback_reports`, `POST /api/v1/feedback`, `GET /api/v1/admin/feedback`, floating `FeedbackButton.tsx`, and `AdminFeedbackCard.tsx`

**Verification**:
- `alembic upgrade head` passes through `0017_feedback_reports`; `29/29` CI pytest checks pass; `tsc --noEmit` passes (`0` errors); `next build` passes (`18/18` static pages)

---

> **Note:** Phases 17–20 (`4f53da3`, `6899c70`, `0119311`, `8787b12`, `0c12b88`) are complete and documented in `docs/pilot/` (`0018`–`0021`).

### Phase 21: Specialist EMR Vault Cleanup, Honest States & Sandbox Preview Tab
**Status:** ✅ Complete
**Objective:** Move all 7 ABDM/Family-Proxy/HPR preview cards into a dedicated full-width `"ABDM & Proxy"` (Sandbox Preview) tab inside `/doctor`, fix all horizontal overflows & cramped headers, sync live `/api/v1/opd/sessions/active` check-ins into `Consultation Queue`, fix `PatientDemographicBanner` empty states, replace every fake default clinical datum / hardcoded fictional dataset / unconditional certification badge with honest live data or empty states, and add a minimal read-only `GET /api/v1/doctors/me` endpoint (zero DB migration).
**Depends on**: Phase 20

**Tasks**:
- [x] Add minimal read-only `GET /api/v1/doctors/me` in `backend/app/api/v1/endpoints/doctors.py` (no schema/migration change)
- [x] Add `"sandbox_preview"` tab to `ClinicalQuickActionRail.tsx` and move all 7 ABDM/Family-Proxy/HPR cards out of the narrow `lg:col-span-7` Consultation Queue column into a full-width Sandbox Preview banner + vertical stack
- [x] Sync live DB-backed `/api/v1/opd/sessions/active` rows from `DoctorDeskQrCard.tsx` into `ClinicianConsultationQueue.tsx` and fix `activePatient` derivation (`activePatient.id`) in `doctor/page.tsx`
- [x] Fix `PatientDemographicBanner.tsx` empty states (`Nps` avatar, empty `ABHA:` copy button, `?? 2` meds fallback, false `"Linked & Verified"` text)
- [x] Wire live `DoctorProfile` + `GET /api/v1/facilities/my` into `doctor/page.tsx` and `ClinicianConsultationQueue.tsx`; remove hardcoded `IN0410000123`, `MCI-2015-84920`, `ananya.sharma@hpr.abdm`, `aiims-delhi-01`, `Chief Cardiologist, AIIMS`, unconditional `HPR Verified`/`MCI Registered`/`NRCeS Compliant` badges, and fake `138/88` empty-encounter vitals
- [x] Strip all hardcoded simulated arrays, fake names/hospitals/Aadhaar/JWTs/hashes, false `"Certified"` badges, and silent fake-success fallbacks + fix responsive overflow/wrapping across all 7 Sandbox Preview cards + `CareContextLinkageModal.tsx` & `PatientDiscoverySimulatorModal.tsx` (also keeping `/admin`'s `AbdmGatewayStatusCard` clean)
- [x] Verify with `pytest` (`22/22` passed incl. `GET /api/v1/doctors/me`), `tsc --noEmit` (`0` errors), `next build` (`18/18` static pages), and grep audit

**Verification**:
- `pytest`: `22 passed in 80.30s` (`test_doctors_me.py`, `test_manual_auth_and_pharmacy.py`, `test_opd_qr_handshake.py`, `test_phase17_tiered_admins.py`, `test_migrations.py`, `test_health.py`)
- `npm run typecheck --prefix frontend`: `0` errors
- `npm run build --prefix frontend`: exit `0`, `18/18` static pages (`/doctor` `10.7 kB`)
- Grep audit across all 15 touched frontend files: only `placeholder="123456"` in `CareContextLinkageModal.tsx:367`; zero fake names, hospitals, Aadhaar IDs, hashes, vitals, or false `"Certified"` / `"Linked & Verified"` / `"(Simulated)"` fallbacks


