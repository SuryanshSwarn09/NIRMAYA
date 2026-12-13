# Roadmap & Micro-Commit Methodology

## 1. The 4-Month Disciplined Pacing

NIRMAYA is developed across a structured **4-month (16-week / 80-working-day)** timeline. To maintain technical rigor and continuous documentation, progress is neither rushed nor deferred:

```
[ Month 1: Foundation, Schemas & RBAC Auth ] -> Milestone v0.1.0
                 |
[ Month 2: Discovery, Scheduling Engine & Dashboards ] -> Milestone v0.2.0
                 |
[ Month 3: Clinical EMR, Lab Gateway & HL7 FHIR Interoperability ] -> Milestone v0.3.0
                 |
[ Month 4: Polish, Security Hardening, Deployment & Academic Presentation ] -> Release v1.0.0
```

---

## 2. The 10+ Daily Atomic Micro-Commit Protocol

A core engineering principle of this project is the **10+ Micro-Commit Daily Standard**:
1. **Granular Breakdown:** Every working day's scope is sliced into at least 10 discrete, verifiable micro-commits.
2. **Conventional Commits:** Each commit follows the standardized specification (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`).
3. **No Monolithic Dumps:** Code is committed and pushed continuously as each unit of work (config, schema, endpoint, test, doc) is completed.
4. **GitBook Synchronization:** The development journey, design decisions, and architectural rationales are synchronized in real-time with GitBook via markdown files.

---

## 3. Milestone Hierarchy

- **v0.1.0 (Month 1):** Clean monorepo, robust database models, Alembic migrations, Supabase RBAC authentication, and multi-role onboarding.
- **v0.2.0 (Month 2):** Doctor search and discovery engine, calendar availability algorithms, race-condition safe appointment booking, and role-specific dashboards.
- **v0.3.0 (Month 3):** Provider consultation workspace, prescription PDF generator, diagnostic lab report ingest, longitudinal patient vault, HL7 FHIR R4 Bundle export, and simulated ABHA registration.
- **v1.0.0 (Month 4):** Real-time WebSockets, WCAG 2.1 AA accessibility audit, rate-limiting security headers, production containerization (Docker), live cloud deployment, and full academic project report.

---

## 4. Complete 95-Day Engineering Archive (Months 1–5)

All **Month 1–5 overviews, weekly plans, retrospectives, and Days 1–95 daily engineering logs** live directly below so you can browse any milestone in one click without cluttering the GitBook sidebar.

### Month 1: Foundation, Schemas & Authentication

- **Primary Overview:** [Month 1: Foundation, Schemas & Authentication](month-1/overview.md)
- **Retrospective:** [Month 1 Comprehensive Retrospective: Foundation, Schemas, RBAC & Encounters](month-1/month-1-retrospective.md)

<details>
<summary><strong>Month 1 Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — 32 pages</summary>

- [Architecture Audit & System Refinements](month-1/architecture-audit.md)
- [Cal.com-Inspired Modern SaaS UI Transformation](month-1/calcom-design-system-migration.md)
- [NIRMAYA Platform: Week 1 & Week 2 Executive Audit & Retrospective Report](month-1/week-1-2-executive-audit.md)
- [NIRMAYA Platform: Weeks 1–3 Comprehensive Codebase Audit & Milestone Report](month-1/week-1-3-codebase-audit.md)
- [Week 1 Retrospective: Project Inception & Production Foundation](month-1/week-1-review.md)
- [Week 1: Monorepo Setup & UI Foundation](month-1/week-1.md)
- [Week 2 Retrospective: Relational Modeling, Migrations & Patient Vault API](month-1/week-2-review.md)
- [Week 2: Database Models & Patient Vault](month-1/week-2.md)
- [Week 3 Retrospective: Identity, Clinical Portals & Security Hardening](month-1/week-3-review.md)
- [Week 3: Authentication, Supabase Integration & RBAC Security](month-1/week-3.md)
- [Week 4 Retrospective: Clinical Encounters, Scheduling & Release v0.1.0](month-1/week-4-review.md)
- [Week 4: Clinical Encounters, Scheduling & Month 1 Close (Release v0.1.0)](month-1/week-4.md)
- [Day 1: Monorepo Scaffold & FastAPI Init](month-1/day-1.md)
- [Day 2: Tailwind CSS v4 & Clinical Design Tokens](month-1/day-2.md)
- [Day 3: FastAPI Core Settings, Telemetry & Pydantic Base](month-1/day-3.md)
- [Day 4: Unified Clinical Layout & Navigation Shell](month-1/day-4.md)
- [Day 5: System Architecture Specification, Diagnostics & Local Orchestration](month-1/day-5.md)
- [Day 6: SQLAlchemy 2.0 Async Engine, Connection Pooling & Alembic Scaffold](month-1/day-6.md)
- [Day 7: Core Relational Entities: User, Role & Patient Profile with ABHA](month-1/day-7.md)
- [Day 8: Provider & Diagnostic Entities: DoctorProfile (HPR) & DiagnosticLabFacility (HFR)](month-1/day-8.md)
- [Day 9: Initial Alembic Migrations, Database Indexes & Synthetic Clinical Fixtures](month-1/day-9.md)
- [Day 10: Patient Vault Profile CRUD API, Integration Tests & Week 2 Close](month-1/day-10.md)
- [Day 11: Authentication, Supabase Auth Integration & JWT Session Middleware](month-1/day-11.md)
- [Day 12: Role-Based Access Control (RBAC) & Security Guards](month-1/day-12.md)
- [Day 13: Doctor EMR Directory & Clinical Provider Endpoints](month-1/day-13.md)
- [Day 14: Frontend Auth Integration, Session Persistence & Clinical Portals](month-1/day-14.md)
- [Day 15: Security Hardening, Rate Limiting, Diagnostic Gateway & Week 3 Close](month-1/day-15.md)
- [Day 16: Appointment Scheduling Data Models & Slot Generation Engine](month-1/day-16.md)
- [Day 17: Slot Booking Concurrency, ACID Row-Level Locking & Held Slot Lifecycle](month-1/day-17.md)
- [Day 18: HL7 FHIR Encounter Transformers & ABDM Consent Linkage](month-1/day-18.md)
- [Day 19: Cal.com Slot Picker UI Integration & Clinical Booking Flow](month-1/day-19.md)
- [Day 20: Month 1 Retrospective, Full Clinical Verification & Official Release v0.1.0](month-1/day-20.md)

</details>

### Month 2: Clinical Data & Observational Engine

- **Primary Overview:** [Month 2: Clinical Data & Observational Engine](month-2/overview.md)
- **Retrospective:** [Month 2 Comprehensive Retrospective: Clinical Data, Observational Engine & Clinician EMR Workspace](month-2/month-2-retrospective.md)

<details>
<summary><strong>Month 2 Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — 28 pages</summary>

- [Week 5 Retrospective: Clinical Problem Lists, Vitals Telemetry, SOAP Notes & Diagnostic Loop](month-2/week-5-review.md)
- [Week 5: Clinical Problem Lists & Diagnostic Encounters](month-2/week-5.md)
- [Week 6 Retrospective: Medication Catalog, e-Prescriptions, CDS Engine & Pharmacy Dispense](month-2/week-6-review.md)
- [Week 6: Medication Management, e-Prescriptions & Pharmacy Integration](month-2/week-6.md)
- [Week 7 Retrospective: Patient Self-Sovereign Health Vault, ABHA ID Generator, Problem List & Vitals Telemetry](month-2/week-7-review.md)
- [Week 7: Patient Portal Frontend, ABHA Card & Telemedicine](month-2/week-7.md)
- [Week 8 Retrospective: Clinician EMR Workspace, SOAP UX, PACS Viewer & Release v0.2.0](month-2/week-8-review.md)
- [Week 8: Doctor EMR Workspace, SOAP UX & Release v0.2.0](month-2/week-8.md)
- [Day 21: Milestone 05-01: Clinical Condition & Problem List Schemas](month-2/day-21.md)
- [Day 22: Milestone 05-02: Vital Signs, Clinical Observations & LOINC Panels](month-2/day-22.md)
- [Day 23: Milestone 05-03: Structured SOAP Clinical Notes & Encounter Documentation](month-2/day-23.md)
- [Day 24: Milestone 05-04: Diagnostic Lab Orders & Results (Service Requisitions & DiagnosticReport)](month-2/day-24.md)
- [Day 25: Milestone 05-05: Week 5 End-to-End Clinical Verification, Frontend Integration & Executive Review](month-2/day-25.md)
- [Day 26: Milestone 06-01: Medication Catalog & Formulary Engine](month-2/day-26.md)
- [Day 27: Milestone 06-02: e-Prescription Authoring & HL7 FHIR R4 MedicationRequest Engine](month-2/day-27.md)
- [Day 28: Milestone 06-03: Drug-Drug Interaction (DDI) & Clinical Safety Engine](month-2/day-28.md)
- [Day 29: Milestone 06-04: Pharmacy Dispense & Fulfillment Lifecycle](month-2/day-29.md)
- [Day 30: Milestone 06-05: Multi-Role E2E Closed-Loop Verification & Week 6 Close](month-2/day-30.md)
- [Day 31: Milestone 07-01: Patient Portal App Shell & Modular Layout Refactor](month-2/day-31.md)
- [Day 32: Milestone 07-02: Interactive Digital ABHA ID Card Generator & QR Verification](month-2/day-32.md)
- [Day 33: Milestone 07-03: Problem List & Active Conditions UI](month-2/day-33.md)
- [Day 34: Milestone 07-04: Vitals Telemetry & Observational Charts](month-2/day-34.md)
- [Day 35: Milestone 07-05: E2E Patient Portal Verification & Week 7 Close](month-2/day-35.md)
- [Day 36: Milestone 08-01: Clinician Queue & Consultation Workspace](month-2/day-36.md)
- [Day 37: Milestone 08-02: Structured SOAP Note Authoring Pad](month-2/day-37.md)
- [Day 38: Milestone 08-03: Integrated Prescription Authoring & Search](month-2/day-38.md)
- [Day 39: Milestone 08-04: Lab Order Requisition & PACS Viewer](month-2/day-39.md)
- [Day 40: Milestone 08-05: Full Month 2 Audit & Milestone Release v0.2.0](month-2/day-40.md)

</details>

### Month 3: ABDM Milestones & Health Information Exchange

- **Primary Overview:** [Month 3: ABDM Milestones & Health Information Exchange](month-3/overview.md)
- **Retrospective:** [Month 3 Comprehensive Retrospective: ABDM Federation & Interoperability Gateway](month-3/month-3-retrospective.md)

<details>
<summary><strong>Month 3 Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — 28 pages</summary>

- [Week 9 Retrospective: ABDM Milestone 1 - ABHA Issuance, Multi-Auth Verification & Release v0.3.0-alpha.w9](month-3/week-9-review.md)
- [Week 9: ABDM Milestone 1 - ABHA Creation & Verification](month-3/week-9.md)
- [Week 10 Retrospective: ABDM Milestone 2 - HIP Discovery, Care Contexts, Record Linkage & Release v0.3.0-alpha.w10](month-3/week-10-review.md)
- [Week 10: ABDM Milestone 2 - HIP Discovery & Care Contexts](month-3/week-10.md)
- [Week 11 Retrospective & ABDM Milestone 3 Audit: Health Information Exchange & Consent Management](month-3/week-11-review.md)
- [Week 11: ABDM Milestone 3 - Consent Manager & HIE-CM Gateway](month-3/week-11.md)
- [Week 12 Retrospective & Interoperability Gateway Audit: FHIR R4 Validation, Sandbox Certification & Security Hardening](month-3/week-12-review.md)
- [Week 12: FHIR R4 Bundle Validator, M3 Audit & Release v0.3.0](month-3/week-12.md)
- [Day 41: Milestone 09-01: ABDM Gateway Session Client & RSA Public Key Manager](month-3/day-41.md)
- [Day 42: Milestone 09-02: DigiLocker OAuth 2.0 & e-Aadhaar Verification Service](month-3/day-42.md)
- [Day 43: Milestone 09-03: Direct Aadhaar Demographic OTP Verification & Unified Profile Sync](month-3/day-43.md)
- [Day 44: Milestone 09-04: 14-Digit ABHA Generation, @abdm PHR Handle Reservation & HPR Doctor Onboarding](month-3/day-44.md)
- [Day 45: Milestone 09-05: ABDM Milestone 1 Comprehensive Audit, Multi-Auth Verification & Alpha Release v0.3.0-alpha.w9](month-3/day-45.md)
- [Day 46: Milestone 10-01 - Unified DigiLocker & Aadhaar OTP Passwordless Patient Gateway](month-3/day-46.md)
- [Day 47: Milestone 10-02 - HIP Bridge Service & Webhook Ingest](month-3/day-47.md)
- [Day 48: Milestone 10-03 - ABDM M2 Patient Discovery & Fuzzy Demographic Matcher](month-3/day-48.md)
- [Day 49: Milestone 10-04 - ABDM M2 Care Context Linkage & OTP Verification](month-3/day-49.md)
- [Day 50: Milestone 10-05 - ABDM Milestone 2 Integration Audit & Review](month-3/day-50.md)
- [Day 51: ABDM Milestone 3 Consent Notification & Artefact Ingestion](month-3/day-51.md)
- [Day 52: Diffie-Hellman Key Exchange & HKDF-SHA256 Derivation](month-3/day-52.md)
- [Day 53: Encrypted Health Data Transfer Pipeline (AES-256-GCM & FHIR Document Bundle Push)](month-3/day-53.md)
- [Day 54: Health Information User (HIU) Data Consumer Engine (Decryption, FHIR Parsing & Longitudinal View)](month-3/day-54.md)
- [Day 55: Milestone 11-05 - ABDM Milestone 3 Integration Audit & Week 11 Close](month-3/day-55.md)
- [Day 56: Milestone 12-01 - HL7 FHIR R4 Document Bundle JSON Schema Validator & NRCES Profile Enforcement](month-3/day-56.md)
- [Day 57: Milestone 12-02 - Medical Ontology Binding Audit & Terminology Validator Engine](month-3/day-57.md)
- [Day 58: Milestone 12-03 - ABDM Official Sandbox E2E Certification & Regression Test Harness](month-3/day-58.md)
- [Day 59: Milestone 12-04 - Consent Revocation, Expired Consent & Security Penetration Testing Engine](month-3/day-59.md)
- [Day 60: Milestone 12-05 - Month 3 Retrospective, Documentation Finalization & Milestone Release v0.3.0](month-3/day-60.md)

</details>

### Month 4: Production Hardening, Cloud Deployment & Academic Thesis

- **Primary Overview:** [Month 4: Production Hardening, Cloud Deployment & Academic Thesis](month-4/overview.md)
- **Retrospective:** [Month 4 Comprehensive Retrospective: Production Hardening, Capstone Monograph & Master Release v1.0.0](month-4/month-4-retrospective.md)
- **Retrospective:** [Week 18 Retrospective & Phase 5 DPI Synthesis: Release v1.1.0](month-4/week-18-retrospective.md)

<details>
<summary><strong>Month 4 Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — 38 pages</summary>

- [Week 13 Review & Retrospective: Real-Time Telemetry, OPD Live Sync, Lab Panics, Zero-Knowledge BTG Vault & Cryptographic Audit](month-4/week-13-review.md)
- [Week 13: WebSockets & Distributed Audit Logging](month-4/week-13.md)
- [Week 14 Review & Retrospective: Security Hardening, OWASP ASVS Level 2, Indian LGD Administrative Hierarchy, Chain of Command & Public Health Command Center](month-4/week-14-review.md)
- [Week 14: Security Hardening, Indian LGD Administrative Hierarchy & Zero-Trust Governance](month-4/week-14.md)
- [Week 15: Docker Containerization & Cloud Deployment](month-4/week-15.md)
- [Week 16: Academic Project Monograph & Final Release v1.0.0](month-4/week-16.md)
- [Week 17: Dependent & Family Health Proxy and Zero-Contamination Architecture](month-4/week-17.md)
- [Week 18: Universal National Health Gateway, CoWIN/DigiLocker 3-Tile Citizen Portal, Express Doctor OPD and DPI Accessibility Suite](month-4/week-18.md)
- [Day 61: Milestone 13-01 - Distributed WebSockets & Redis Pub/Sub Architecture](month-4/day-61.md)
- [Day 62: Milestone 13-02 - Live Clinician Consultation Queue Synchronization](month-4/day-62.md)
- [Day 63: Milestone 13-03 - Real-Time Critical Clinical Notifications & Lab Alerts](month-4/day-63.md)
- [Day 64: Milestone 13-04 - Zero-Knowledge Break-The-Glass Emergency Vault & Argon2id Keys](month-4/day-64.md)
- [Day 65: Milestone 13-05 - Cryptographic Audit Hash-Chaining, Emergency Contact Dispatch & High-Concurrency Benchmark](month-4/day-65.md)
- [Day 66: Milestone 14-01 - Static Application Security Testing (SAST), Automated Vulnerability Scanning & PostgreSQL Connection Optimization](month-4/day-66.md)
- [Day 67: Milestone 14-02 - OWASP ASVS Level 2 Compliance Audit, Automated SQLi/XSS Defensive Fuzzing & Distributed DoS Rate-Limiting Shield](month-4/day-67.md)
- [Day 68: Milestone 14-03 - Indian Local Government Directory (LGD) 6-Tier Administrative Hierarchy Schema, PostgreSQL `ltree` Migration & Sub-2ms Territorial Indexing](month-4/day-68.md)
- [Day 69: Milestone 14-04 - Chain-of-Command Administrative Provisioning Service, Official `@gov.in` Aadhaar MFA & Scoped Territorial RBAC](month-4/day-69.md)
- [Day 70: Milestone 14-05 - District & State Public Health Command Center, Territorial Disease Outbreak Heatmap, ICU Bed Telemetry & Week 14 Review](month-4/day-70.md)
- [Day 71: Multi-Stage Minimal Alpine Dockerfile Builds for FastAPI Backend & Non-Root Security Context](month-4/day-71.md)
- [Day 72: Next.js 15 Standalone Output Optimization & Minimal Frontend Docker Containerization](month-4/day-72.md)
- [Day 73: Production Docker Compose Multi-Service Orchestration Topology & Caddy TLS 1.3 Reverse Proxy](month-4/day-73.md)
- [Day 74: Dual-Mode Edge Node Appliance Packaging & Local-First Encrypted SQLite Sync Engine](month-4/day-74.md)
- [Day 75: PostgreSQL Foreign Data Wrapper (`postgres_fdw`) & Legacy HIS Read-Only Federation Adapter](month-4/day-75.md)
- [Day 76: Academic Project Monograph & Engineering Thesis Compilation](month-4/day-76.md)
- [Day 77: Interoperability, ACID Concurrency & High-Throughput Performance Benchmarks](month-4/day-77.md)
- [Day 78: High-Definition Demo, Presentation Suite & Interactive Sandbox](month-4/day-78.md)
- [Day 79: Final System Audit, License Compliance & Documentation Sign-off](month-4/day-79.md)
- [Day 80: Production Master Launch & Master Release v1.0.0](month-4/day-80.md)
- [Day 81: Dependent & Family Health Proxy Schema & Zero-Contamination Architecture](month-4/day-81.md)
- [Day 82: ABDM Child ABHA Linkage & Verified Demographic Proxy Binding](month-4/day-82.md)
- [Day 83: Guardian Access Delegation Protocols & Consent Artifact Interceptor](month-4/day-83.md)
- [Day 84: Pediatric and Geriatric Workflow Isolation with Cal.com Dependent Switcher](month-4/day-84.md)
- [Day 85: Multi-Guardian Concurrency and Conflict Resolution Engine](month-4/day-85.md)
- [Day 86: Universal High-Density National Health Gateway & Multi-Channel Authentication](month-4/day-86.md)
- [Day 87: Strict CoWIN/DigiLocker 3-Tile Citizen Portal (/patient)](month-4/day-87.md)
- [Day 88: Express 45-Second Doctor Consultation Mode (/doctor)](month-4/day-88.md)
- [Day 89: Indian DPI Accessibility Suite, Bilingual Hindi/English Switcher & Visual Control Strip](month-4/day-89.md)
- [Day 90: Master Production Certification, 90-Day Engineering Monograph & Release v1.1.0](month-4/day-90.md)

</details>

### Month 5: IEEE Capstone Research Manuscript, Empirical Significance & Academic Publication

- **Primary Overview:** [Month 5: IEEE Capstone Research Manuscript, Empirical Significance & Academic Publication](month-5/overview.md)

<details>
<summary><strong>Month 5 Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — 5 pages</summary>

- [Day 91: IEEE Capstone Research Manuscript: Abstract, Introduction, 6 Scientific Contributions & Table I Related Works Survey](month-5/day-91.md)
- [Day 92: Threat Model, Dual-Plane Air-Gap Topology, Mathematical Formulations & Algorithms 1 & 2](month-5/day-92.md)
- [Day 93: Family Health Proxy Logic, Algorithm 3, Trace Table II & Notation Table III](month-5/day-93.md)
- [Day 94: Experimental Testbed, Empirical System Benchmarks & Statistical Significance Testing](month-5/day-94.md)
- [Day 95: Complete BibTeX Citation Database, Section V Conclusion, Future Directions & LaTeX Validation](month-5/day-95.md)

</details>
