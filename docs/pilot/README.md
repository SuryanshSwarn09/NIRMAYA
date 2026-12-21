# Live Pilot Rollout Hub (Phases 9–20)

This hub indexes the complete transition of **NIRMAYA** from a sandbox/demo prototype into a live, **₹0 free-tier** clinical pilot running on Vercel, Render, Supabase PostgreSQL (`0021_dpdp_consent_version (head)`), GitHub Actions CI, UptimeRobot, and Brevo transactional email.

> Keeping these 14 pages linked from this single hub keeps the GitBook left sidebar clean and focused.

---

## Phase Index

| Phase | Title | Key Commit(s) | Migration | Status |
| :--- | :--- | :--- | :--- | :--- |
| **[Phase 9](phase-09.md)** | Database Parity, Pharmacy Model & Manual Password Auth Backend | `2eb4b65` | `0012`, `0013` | Live |
| **[Phase 10](phase-10.md)** | Real `/login`, `/register`, `jose` Edge Middleware & `/pharmacy` Portal | `2eb4b65` | *(0012–0013)* | Live |
| **[Phase 11](phase-11.md)** | Simulated / Sandbox Data Purge & Live Empty States | `2eb4b65` | — | Live |
| **[Phase 12](phase-12.md)** | Dual-Mode Mutual QR OPD Check-In & Consultation Handshake | `2eb4b65`, `e9dd550` | `0014` | Live |
| **[Phase 13](phase-13.md)** | Test Suite Refactor, Dual-DB Migration Gate & Mock Fallback Purge | `63007a4`, `bd23bc2`, `6d0969b` | — | Live |
| **[Phase 14](phase-14.md)** | P0 Live Safety, DB Audit Logs, Clinics & DPDP Essentials | `15adeb7` | `0015` | Live |
| **[Phase 15](phase-15.md)** | P1 Private Storage, ReportLab PDFs, Email Reset, Bell, IST & Hindi | `6407e2d` | `0016` | Live |
| **[Phase 16](phase-16.md)** | P2 CI/CD, Encrypted Backups, Sentry, `503`/`HEAD` Probe & Feedback | `c8f2d64`, `852ee60`, `172f962` | `0017` | Live |
| **[Phase 17](phase-17.md)** | Tiered Hospital, Solo Private OPD & District Admin Hierarchy | `4f53da3`, `c3dbc59` | `0018` | Live |
| **[Phase 18](phase-18.md)** | India-Ready Clinical Core (Formulary & Bilingual EN/हिन्दी Rx) | `6899c70` | — | Live |
| **[Phase 18.1](phase-18-1.md)** | Per-Doctor Custom Repeat Rx Templates (Private DB CRUD) | `0119311` | `0019` | Live |
| **[Phase 19](phase-19.md)** | Closed-Loop Lab Notifications & Pharmacy Rx Routing | `8787b12` | `0020` | Live |
| **[Phase 20](phase-20.md)** | Versioned DPDP Consent, Honest Pilot Legal Notices & Mobile Polish | `0c12b88` | `0021` | Live |

---

## Related Operations & Compliance Guides
- **[Independent Branding Removal & Live Brevo Email Setup](branding-and-email.md)** — State Emblem / GoI claim removal (`46a4b37`) and restricted-key Brevo email activation.
- **[Encrypted Database Backup & Restore Runbook](../operations/db-backup-restore.md)** — Nightly AES-256 `pg_dump` backup & restore instructions.
- **[Comprehensive Changelog](../CHANGELOG.md)** — Full chronological development log including Phases 9–20.
