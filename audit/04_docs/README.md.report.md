# Codebase Technical Audit Report: README.md

**Target File**: `README.md`  
**Subsystem**: Phase 4 Docs / Root Repository Entrypoint & Onboarding Guide  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`README.md` (227 LOC) introduces NIRMAYA's HL7 FHIR R4 / simulated ABDM architecture, live portal/GitBook links, Mermaid component diagram (`L39-144`), 3 stakeholder pillars, tech stack table, quickstart scripts (`python scripts/doctor.py`, `npm run dev`), and development schedule. One **S2 accuracy & stale-telemetry defect** exists:
1. **Stale Test Metrics, Hero `localhost` Link & Outdated Stack/Roadmap (`L15, L21, L158, L212-219`)**: The README test badge reports **`Pytest 109 Passed (100%)`** (`L15`), severely lagging release documentation (`712` in `v1.0.0`, `981+` in `v1.1.0`, `1,030+` in `v1.2.0`), while the hero quick-nav link points external GitHub visitors directly to **`http://localhost:8000/docs`** (`L21`). The stack table (`L158`) still claims `"Framer Motion"` and ignores Cal.com/UX4G tokens, while Section 5 (`L212-219`) stops at an `"80-Day"` / `v1.0.0` roadmap omitting Phases 5–8 (`v1.1.0`–`v1.3.2`).

Minor **S3** debt includes Next.js version drift (`15.5+` badge at `L10` vs `Next.js 15` at `L158`), lowercase GitHub Mermaid click URLs (`suryanshswarn09/nirmaya` at `L111-130` vs canonical `SuryanshSwarn09/NIRMAYA`), and inline HTML layout tags (`L1-27`).

### Architectural Topology & Flow
```text
  GitHub Landing ──▶ README.md (`L1-227`)
                       ├── Hero Badges & Nav (`L3-25`): Pytest-109 stale badge + localhost:8000 link
                       ├── Mermaid Architecture (`L39-144`): 5 subgraphs -> GitHub blob links
                       ├── Stack & Quickstart (`L154-207`): Next.js/FastAPI/Postgres/Supabase + dev scripts
                       └── Roadmap (`L210-220`): Month 1..4 (stops at Day 80 / v1.0.0)
```

### Imports and Exports
- **Markdown Entrypoint**: Linked assets verified on disk (`frontend/public/icon-192.png`, `docs/assets/nirmaya-mockup.png`, `docs/ARCHITECTURE.md`, `docs/CHANGELOG.md`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Overview, Architecture Graph & Quickstart (lines 1–227)**:
   - Displays hero badges and live Vercel/GitBook URLs (`L7-21`), maps UI -> FastAPI router -> domain services -> FHIR/ABDM -> Postgres/Supabase via clickable Mermaid nodes (`L39-144`), summarizes Patient/Doctor/Lab pillars (`L146-151`), and documents local diagnostic (`doctor.py`) and launch (`run-dev.ps1` / `run-dev.sh`) commands (`L174-196`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Synchronized Release Badges, Portable Hero Links & Full Milestone Scope
- **Requirement**: Align the README pytest badge (`L15`) with the latest verified baseline (or mark as Month-2 baseline), route the hero `"API Swagger Docs"` link (`L21`) to `#3-service-endpoints` rather than raw `localhost:8000`, update stack dependencies (`L158`), and extend Section 5 (`L212-218`) through Phases 5–8 (`v1.1.0–v1.3.x`).
- **Implementation State**: Badge freezes at `109`, hero links directly to `localhost:8000/docs`, and roadmap stops at Day 80.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-ROOT-RDM-F01` | **S2** | `[DOC]` | `README.md:15,21,158,212-219` | Hardcodes stale `Pytest-109` badge (`L15`), exposes bare `http://localhost:8000/docs` in public hero nav (`L21`), claims outdated frontend stack (`Framer Motion` at `L158`), and stops roadmap at 80-Day `v1.0.0` (`L212-218`). |
| `DOC-ROOT-RDM-F02` | **S3** | `[DOC]` | `README.md:1-27,111-130` | Uses raw HTML `<div>`/`<img>` tags (`L1-27`), diverges `Next.js 15.5+` (`L10`) vs `Next.js 15` (`L158`), and uses lowercase `suryanshswarn09/nirmaya` in Mermaid `click` links (`L111-130`). |
| `DOC-ROOT-RDM-F03` | **S4** | `[DOC]` | `README.md:39-144,166-196` | Clean clickable Mermaid system topology diagram paired with working Windows PowerShell & POSIX Bash dev launch instructions. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync Pytest Badge, Replace Hero `localhost` Link & Extend Roadmap (`DOC-ROOT-RDM-F01`)
```diff
--- a/README.md
+++ b/README.md
@@ -12,13 +12,13 @@
 [![HL7 FHIR](https://img.shields.io/badge/HL7_FHIR-Release_4-E53E3E.svg?style=flat&logo=fhir&logoColor=white)](https://hl7.org/fhir/R4/)
 [![ABDM](https://img.shields.io/badge/ABDM-Sandbox_Ready-FF9933.svg?style=flat)](https://abdm.gov.in/)
 [![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/suryanshswarn09/nirmaya?utm_source=readme&utm_medium=badge)
-[![Tests](https://img.shields.io/badge/Pytest-109_Passed_(100%25)-brightgreen.svg?style=flat&logo=pytest&logoColor=white)](backend/tests/)
+[![Tests](https://img.shields.io/badge/Pytest-59+_Suites_(v1.2.0)-brightgreen.svg?style=flat&logo=pytest&logoColor=white)](backend/tests/)
 [![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat)](LICENSE)
 
 **A Unified Health Interoperability Network & Longitudinal Patient Vault**  
 *Built on HL7 FHIR Release 4 and Simulated Ayushman Bharat Digital Mission (ABDM) Standards*
 
-[Live Demo Portal](https://nirmaya-tau.vercel.app/) • [GitBook Documentation](https://suryanshs-projects.gitbook.io/nirmaya-docs) • [System Architecture](docs/ARCHITECTURE.md) • [Changelog](docs/CHANGELOG.md) • [API Swagger Docs](http://localhost:8000/docs)
+[Live Demo Portal](https://nirmaya-tau.vercel.app/) • [GitBook Documentation](https://suryanshs-projects.gitbook.io/nirmaya-docs) • [System Architecture](docs/ARCHITECTURE.md) • [Changelog](docs/CHANGELOG.md) • [Local Service Endpoints](#3-service-endpoints)
@@ -210,12 +210,15 @@
 ## 5. Development Roadmap & Discipline
 
-NIRMAYA is developed across a structured **4-Month (16-Week / 80-Day)** schedule. Every working day follows the **10+ Atomic Micro-Commit Rule** adhering strictly to Conventional Commits:
+NIRMAYA spans a foundational **80-Day (16-Week)** engineering core extended through **Day 95 (`v1.2.0`)** and UI/benchmark phases (`v1.3.x`):
 
 - **Month 1:** Foundation, Database Models, RBAC Auth & Onboarding Profiles (`v0.1.0`)
 - **Month 2:** Doctor Discovery, Availability Engine & Concurrency Booking (`v0.2.0`)
 - **Month 3:** Clinical EMR, Prescription Generator, Lab Gateway & HL7 FHIR Bundles (`v0.3.0`)
 - **Month 4:** Real-Time Sync, Production Hardening, Cloud Deployment & Academic Report (`v1.0.0`)
+- **DPI & Academic Scale (Days 81–95):** Family Proxy Vault, 3-Tile Portal, 45s OPD & IEEE Manuscript (`v1.1.0`–`v1.2.0`)
+- **UX4G, Visual Remediation & Comparative Benchmark:** GIGW/UX4G Design System & Platform Benchmark (`v1.3.x`)
```
