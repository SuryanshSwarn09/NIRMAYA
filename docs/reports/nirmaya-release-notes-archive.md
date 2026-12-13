# NIRMAYA Production Release Notes Archive (`v1.0.0` – `v1.2.0`)

This consolidated GitBook archive summarizes all three major NIRMAYA release milestones (`v1.0.0`, `v1.1.0`, and `v1.2.0`) safely inside `./docs/reports/` while preserving the canonical root release artifacts (`RELEASE_NOTES_v1.0.0.md`, `RELEASE_NOTES_v1.1.0.md`, and `RELEASE_NOTES_v1.2.0.md`) for CI release tests.

> **Audit Reconciliation Note:** Milestone snapshots below reflect release-date telemetry (`Nov 1–14, 2026`). Subsequent full-repository audit verification (`789` tracked files) and updated live checks (`1,046 / 1,049` pytest cases across `96` test modules, active `VERSION = 1.2.0`) are documented in the [Technical Audit & Findings Hub](../audit/README.md) and [Project 1 Report](nirmaya-project-1-report.md).

---

## 1. Release `v1.2.0` — Academic Sovereign Archival & IEEE Capstone (`Day 95` / `Nov 14, 2026`)

- **Channel:** `PRODUCTION_MASTER / ACADEMIC_SOVEREIGN_ARCHIVAL`
- **Target Venue:** IEEE Transactions on Knowledge and Data Engineering (TKDE) / Services Computing
- **Key Deliverables:**
  - Camera-ready two-column LaTeX capstone manuscript (`docs/academic/latex/nirmaya_ieee_manuscript.tex`) validated with `scripts/validate_ieee_latex.py` (`8` formal tables, `3` cryptographic/clinical algorithms, `5` equations, `26` BibTeX entries) — mirrored in GitBook at [IEEE Capstone Research Manuscript Specification](../academic/nirmaya-ieee-research-paper.md).
  - Read-only monograph introspection endpoints (`/api/v1/monograph/manuscript/day95`, `/api/v1/monograph/citations/catalog`).
  - Paired empirical evaluation ($N = 10,000$ simulated trials, $p < 0.001$, Cohen’s $d \in [1.84, 3.85]$) and `<512 MB` low-RAM edge container envelope (`docker-compose.edge.yml`).

---

## 2. Release `v1.1.0` — National-Scale Digital Public Infrastructure (`Day 90` / `Nov 13, 2026`)

- **Channel:** `PRODUCTION_MASTER`
- **Milestone Scope:** Weeks `17–18` (`Days 81–90`) DPI & DPDP Act 2023 Compliance Release
- **Key Deliverables:**
  - **DPDP Act 2023 Sec 9 Family Proxy Health Vault:** Zero-contamination dependent proxy isolation, Verhoeff $D_5$ child-ABHA minting, pediatric immunization / geriatric workflow isolation, and dual-signature multi-guardian custody conflict freeze (`Algorithm 3`).
  - **Universal National Gateway & Express 45s OPD:** Multi-channel authentication gateway (`ABHA PKCE`, `HPR mTLS`, `OIDC`, `State API`), simulated `50,000 req/s` token-bucket rate shield, strict 3-tile Citizen Portal (`DpiHealthIdTile`, `DpiActiveMedicinesTile`, `DpiPastVisitsTile`), and keyboard-accelerated 45-second Doctor OPD console.
  - **UX4G & GIGW 3.0 Visual System (`Phase 6–7` Evolution):** Bilingual English/Hindi switcher, `A-/A/A+` typography scaling, high-contrast mode, Web Speech readout, and `PVC`-proportioned Digital ABHA Card.

---

## 3. Release `v1.0.0` — Sovereign Master (`Day 80` / `Nov 1, 2026`)

- **Channel:** `PRODUCTION_MASTER`
- **Full Archived Notes:** See the standalone GitBook mirror at [Master Production Release Notes (v1.0.0)](nirmaya-release-v1.0.0-master-notes.md).
- **Key Deliverables:**
  - **80-Day Clinical Foundation (`Months 1–4`):** FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Redis 7 monorepo, ACID `SELECT FOR UPDATE` scheduling locks, `12` forward HL7 FHIR R4 transformations & 5-tier NRCES Bundle validator, ABDM M1–M3 simulation + Fidelius `X25519` / `HKDF-SHA256` / `AES-256-GCM`, Argon2id Break-The-Glass emergency vault, `6`-tier LGD `ltree` + TRBAC governance, multi-stage Alpine Docker + Caddy 2 reverse proxy, and `SQL/MED` legacy HIS federation bridge.

---

## Cross-Links

- [Comprehensive Changelog](../CHANGELOG.md)
- [B.Tech Project 1 Report](nirmaya-project-1-report.md)
- [Engineering Journey (Months 1–5 Hub)](../journey/overview.md)
- [Technical Audit & Findings Hub (All 781 Audit Reports)](../audit/README.md)
