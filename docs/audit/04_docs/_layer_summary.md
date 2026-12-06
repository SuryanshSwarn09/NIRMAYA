# Phase 4 Layer Summary: Documentation, Planning & Governance (`04_docs`)

> **Phase Scope**: `ROOT`, `.gsd/`, `docs/` (`academic/`, `faq/`, `journey/`, `reports/`, `standards/`, `vision/`), `frontend/README.md`  
> **Coverage**: **209 / 209 Documentation Files Audited (100% of `04_docs`)** across 16 Execution Batches (`B4-01` – `B4-16`)  
> **Excluded / Binary Cataloged Only**: `1` DOCX binary (`docs/reports/nirmaya-vs-apollo-aarogyasetu-comparative-analysis.docx`)  
> **Severity Aggregate (`B4-01`–`B4-16`)**: **S0 = 0** | **S1 = 0** | **S2 = 111** | **S3 = 209** | **S4 = 209** | **Total = 529 Findings**

---

## 1. Executive Synthesis

Phase 4 completed an exhaustive, empirically verified audit of all 209 documentation, academic research, architecture standard, planning template, release note, and daily/weekly journey files across `e:\nirmaya-side` (batches `B4-01` through `B4-16`).

At a structural level, the documentation set captures an unusually thorough chronicle of NIRMAYA's 95-day build across HL7 FHIR R4, ABDM M1–M3, DPDP Act 2023 Sec 9, LGD `ltree` governance, Docker Compose orchestration, and the IEEE Transactions manuscript. Cross-checking every claim directly against implemented Python/TypeScript code, SQLAlchemy/Alembic schemas, `package.json`/`requirements.txt`, and `git tag -l` surfaced **five systemic documentation drift patterns**:

1. **Hardcoded Local Workstation `file:///` URIs (`S2` across Months 1–5 logs, FAQ, reports & templates)**:
   - Over 300 internal markdown links across daily logs (`day-19` through `day-95`), weekly reviews, `RELEASE_NOTES_v1.2.0.md`, and `nirmaya-system-audit-and-license-compliance.md` embed local Windows paths (`file:///e:/nirmaya-side/...`), which break cleanly on hosted GitBook and GitHub viewers (`check_summary.py` only inspects `SUMMARY.md` links, masking inline body `file:///` breakage).
2. **Legacy `Supabase Auth / Storage`, `Kubernetes / Nginx`, & `GitHub Actions` Ghost References (`S2` in root, vision, Month 1–4, & FDBS docs)**:
   - Early architecture documents (`docs/ARCHITECTURE.md`, `docs/vision/*`, `interim-project-report-month-1.md`, `master-engineering-roadmap-days-1-80.md`, `month-4/overview.md`, `journey/overview.md`) continue citing Supabase JWT/S3 presigned URLs, Kubernetes/Swarm, Nginx, `.github/` CI workflows, and `LAB_TECHNICIAN` enums—none of which exist in the implemented repository (which uses local HS256 PyJWT tokens, Docker Compose + Caddy TLS 1.3, and `UserRole.LAB`).
3. **UI Route & Dashboard Mount Mismatches (`S2` across Days 76–80, Week 18 Retro, Demo Script, & README)**:
   - `day-76.md`–`day-80.md`, `master-engineering-roadmap-days-1-80.md`, and `nirmaya-interactive-demo-script.md` consistently state that academic/benchmark/demo/audit/release cards (`AcademicMonographViewerCard`, `PerformanceBenchmarkCard`, `InteractiveDemoSandboxCard`, `SystemAuditLicenseCard`, `ProductionReleaseCard`) are mounted in `/doctor`, whereas codebase grep proves all five mount inside `frontend/src/app/admin/page.tsx`.
   - `RELEASE_NOTES_v1.1.0.md`, `day-90.md`, and `week-18-retrospective.md` cite nonexistent routes (`/patient/dpi-portal`, `/patient/family`) and nonexistent module paths (`lgd_service`, `break_glass_service`, `audit_service`, `multi_guardian_service`, `express_opd_service`, `components/common/AccessibilityBar`).
4. **SBOM, License, Cryptographic & Mathematical Contradictions (`S2` across Academic Paper, SBOM, & Reports)**:
   - `nirmaya-sbom-cyclonedx.json` and `nirmaya-system-audit-and-license-compliance.md` diverge substantially from `frontend/package.json` (`react 19.0.0` vs `19.1.0`, `lucide-react`, `tailwind-merge`, missing `recharts`/`framer-motion`/`qrcode`/`ux4g-web-components`) and `backend/requirements.txt` (5 unlisted PyPI packages included; 6 installed omitted).
   - `nirmaya-vs-apollo-aarogyasetu-comparative-analysis.md` states `"MIT / AGPL"` (`L374`), contradicting the 0%-copyleft legal certification, and announces `10` dimensions while scoring `7` radar axes.
   - `nirmaya_ieee_manuscript.tex`, `nirmaya-ieee-research-paper.md`, and `day-94.md` sum Table VI's 6 cryptographic stage latencies (`3.20+0.94+0.45+2.10+3.65+0.76`) to **`7.14 ms`** instead of **`11.10 ms`**, and `day-76.md` claims **`17,130` words** for a **`3,835`-word** monograph.
   - Argon2id iteration/lane parameters and `sqlite+aiosqlite` encryption status drift repeatedly (`iterations=2, lanes=2` unencrypted driver vs documented `t=3/4` and `"encrypted SQLite"`).
5. **Pytest Filename Drift, Unproduced Deliverables & Synthetic Telemetry (`S2`/`S3`)**:
   - Multiple reviews (`day-25`, `day-60`, `day-65`, `week-13-review`, `week-14-review`, `day-92`) cite wrong test module filenames (`test_emergency_sms_dispatch`, `test_lab_panic_alerts.py`, `test_security_audit.py`) or test counts, while Week 16/Month 5 overviews retain unbuilt `.pdf` / video / Week 20 items, and `benchmark_service.py` / `release_service.py` simulated latencies are presented as live cluster runs.

---

## 2. Batch & Subsystem Coverage Matrix

| Batch | Focus Area | Files Audited | S0 | S1 | S2 | S3 | S4 | Total |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B4-01`** | GSD Defect Audit, Roadmap, Examples & Milestones (`.gsd/*`) | 9 | 0 | 0 | 4 | 9 | 9 | 22 |
| **`B4-02`** | GSD Scaffolding Templates Part 1 (`.gsd/templates/*`) | 10 | 0 | 0 | 0 | 10 | 10 | 20 |
| **`B4-03`** | GSD Scaffolding Templates Part 2 (`.gsd/templates/*` Complete) | 14 | 0 | 0 | 0 | 14 | 14 | 28 |
| **`B4-04`** | Root Docs, Release Notes & Core GitBook Anchors (`README` – `SUMMARY`) | 8 | 0 | 0 | 8 | 8 | 8 | 24 |
| **`B4-05`** | Academic Manuscript, Design, FAQ & Early Month-1 Docs | 11 | 0 | 0 | 5 | 11 | 11 | 27 |
| **`B4-06`** | Month-1 Daily Journey Logs Part 1 (`day-11` – `day-6`) | 15 | 0 | 0 | 2 | 15 | 15 | 32 |
| **`B4-07`** | Month-1 Remaining Days, Reviews & Finale (`day-7` – `week-4`) | 15 | 0 | 0 | 7 | 15 | 15 | 37 |
| **`B4-08`** | Month-2 Daily Journey Logs Part 1 (`day-21` – `day-35`) | 15 | 0 | 0 | 2 | 15 | 15 | 32 |
| **`B4-09`** | Month-2 Remaining Days, Reviews & Finale (`day-36` – `week-8`) | 15 | 0 | 0 | 8 | 15 | 15 | 38 |
| **`B4-10`** | Month-3 Daily Journey Logs Part 1 (`day-41` – `day-55`) | 15 | 0 | 0 | 8 | 15 | 15 | 38 |
| **`B4-11`** | Month-3 Remaining Days, Reviews & Finale (`day-56` – `week-9`) | 15 | 0 | 0 | 11 | 15 | 15 | 41 |
| **`B4-12`** | Month-4 Daily Journey Logs Part 1 (`day-61` – `day-75`) | 15 | 0 | 0 | 13 | 15 | 15 | 43 |
| **`B4-13`** | Month-4 Remaining Daily Logs (`day-76` – `day-90`) | 15 | 0 | 0 | 15 | 15 | 15 | 45 |
| **`B4-14`** | Month-4 Reviews & Month-5 Journey Completion (`month-4-retro` – `journey/overview`) | 18 | 0 | 0 | 13 | 18 | 18 | 49 |
| **`B4-15`** | Technical Reports & SBOM Audits (`docs/reports/*`, excl. DOCX) | 11 | 0 | 0 | 10 | 11 | 11 | 32 |
| **`B4-16`** | Standards, Vision & Frontend README (`docs/standards/*` – `frontend/README.md`) | 8 | 0 | 0 | 5 | 8 | 8 | 21 |
| **PHASE 4 TOTAL (`04_docs`)** | **`B4-01` – `B4-16`** | **209** | **0** | **0** | **111** | **209** | **209** | **529** |

---

## 3. Prioritized Remediation Roadmap (`04_docs`)

Every `S2` finding above carries a ready-to-apply unified diff patch inside its respective `*.report.md` file under `audit/04_docs/`:

1. **Priority P1 — Fix Broken Repository URIs & Nonexistent Symbols (`S2`)**:
   - Batch-rewrite all `file:///e:/nirmaya-side/...` workstation links across `docs/journey/*`, `docs/reports/*`, `docs/faq/*`, `RELEASE_NOTES_v1.2.0.md`, and `.gsd/*` into relative paths; remove exposed local `.venv` interpreter paths and personal email headers (`suryanshswarn@gmail.com`).
   - Update nonexistent file/module/route citations (`day-25`, `day-60`, `day-65`, `day-90`, `week-13-review`, `week-14-review`, `week-18-retrospective`, `RELEASE_NOTES_v1.1.0.md`, `frontend/README.md`) and point `day-76..80` + `nirmaya-interactive-demo-script.md` to `/admin` instead of `/doctor`.
2. **Priority P1 — Reconcile Quantitative & Licensing Claims (`S2`)**:
   - Fix Table VI pipeline sum (`11.10 ms` vs `7.14 ms`) across `nirmaya_ieee_manuscript.tex`, `nirmaya-ieee-research-paper.md`, and `day-94.md`; fix `gunter_hie_2014` BibTeX year/key (`2005`); update `day-76.md` word count (`3,835` words); and remove `"MIT / AGPL"` from `nirmaya-vs-apollo-aarogyasetu-comparative-analysis.md`.
   - Regenerate `docs/reports/nirmaya-sbom-cyclonedx.json` and `nirmaya-system-audit-and-license-compliance.md` directly from `backend/requirements.txt` and `frontend/package.json`.
3. **Priority P2 — Remove Ghost Stack References & Qualify Simulated Telemetry (`S2`/`S3`)**:
   - Replace `Supabase Auth/Storage`, `Kubernetes`, `Nginx`, `.github/` CI, and `encrypted SQLite` overclaims with verified local HS256 JWT, `Docker Compose + Caddy`, and `sqlite+aiosqlite` descriptions; clarify simulated/in-memory provenance across SLA/benchmark tables and redact raw TeX math where GitBook Markdown expects Unicode/KaTeX compliance.

---

## 4. Phase Transition Status

- **Phase 4 (`04_docs`) Status**: **100% COMPLETE** (209 / 209 source/doc files + `_layer_summary.md`).
- **Next Active Phase**: **Phase 5 (`05_ai_skills`) — Batch B5-01** (`.agent/skills/*` & `.agents/skills/*`).
