---
updated: 2026-12-21T12:27:00Z
---

# Project State

## Current Position

**Milestone:** Live Pilot Transition — Post-Phase 20 Frontend Honesty & Layout Remediation
**Phase:** Phase 21 Complete
**Status:** ✅ Phase 21 Complete (Committed locally; awaiting push approval)
**Plan:** [phase-21-implementation-plan.md](file:///C:/Users/surya/.gemini/antigravity/brain/1cab1eca-738c-4666-9a55-0ea34d7dc53e/phase-21-implementation-plan.md)

## Last Action

Completed Phase 21: added read-only `GET /api/v1/doctors/me`, moved all 7 ABDM/Family-Proxy/HPR cards to the full-width `ABDM & Proxy` (Sandbox) tab, synced live OPD check-ins into `Consultation Queue`, fixed `PatientDemographicBanner` empty states, stripped all hardcoded simulated values/badges/fallbacks, and verified (`pytest 22/22`, `tsc 0`, `next build 18/18`, grep audit).

## Next Steps

1. Review `phase-21-walkthrough.md` and approve pushing Phase 21 to `origin/main`.
2. Optionally tackle follow-up cleanup for `BreakTheGlassModal.tsx`, `SoapNoteEditor.tsx`, and `PacsViewerModal.tsx`.

## Active Decisions

| Decision | Choice | Made | Affects |
| :--- | :--- | :--- | :--- |
| Comparative Benchmark Platforms | NIRMAYA, Apollo 24/7, Aarogya Setu, eSanjeevani, CoWIN, ABDM ABHA App | Phase 8 Alignment | Documentation, In-App UI |
| Engineering Discipline | **Strict Minimal Necessary LOC / Zero AI Slop** — inspect callers/tests before writing or deleting; surgical diffs only; zero dead code or speculative wrappers | Pilot Planning | Phases 9–16 |
| Auth & Sandbox Purge | Real Email+Password default (Patient/Doctor/Lab/Pharmacy), `bcrypt` + HttpOnly JWT + `jose` Edge, instant active (`"Unverified"` badge), CLI Admin, complete demo/fixture purge | `/grill-me` Q1–Q7 | Phases 9–13 |
| OPD QR Handshake | Dual-mode DB-backed (`0014`): 2-min single-use Patient QR + revocable printable Doctor Desk QR, `html5-qrcode` + 6-digit fallback, queue + two-step Confirm/Deny/End, 24h consent window | `/grill-me` QR Q1–Q5 | Phases 12–13 |
| Free-Tier Prod Stack | \$0 free tier: Vercel + Render/Koyeb + Neon/Supabase Postgres 16 + optional Upstash Redis + R2/Supabase Storage + Resend/Brevo + Sentry + UptimeRobot + nightly encrypted `pg_dump` | `/grill-me` Prod Q1–Q8 | Phases 14–16 |

## Blockers

None. All waves implemented and validated.

## Concerns

None. All high-density clinical interactions (SOAP documentation, LOINC pathology tables, LGD command center choropleths) maintain crisp ergonomics and zero regressions.

## Session Context

Phase 6 successfully completed to establish NIRMAYA as an official sovereign Digital Public Infrastructure (DPI) platform compliant with MeitY/NeGD UX4G Design System and GIGW 3.0 accessibility standards.
