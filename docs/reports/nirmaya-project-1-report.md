# “NIRMAYA: Networked Interoperable Records Medical Assets & Your Archives”

**A**

**Project 1 Report**

***Submitted by***

**Suryansh Swarn** — 231250110359

**Rishu Sah** — 231250110325

**Sanchay** — 231250110333

**Sachin Kumar** — 231250110331

***In partial fulfilment for the award of the degree of***

**BACHELOR OF TECHNOLOGY**

**IN INFORMATION TECHNOLOGY**

**At**

**BENGAL COLLEGE OF ENGINEERING AND TECHNOLOGY**

**UNDER THE GUIDANCE OF**

**DR. SANTANU MODAK, HOD IT**

![BCET Logo](images/image1.jpeg)

---

## Acknowledgements

First and foremost, we would like to express our earnest gratitude and heartfelt indebtedness to our supervisor, **DR. SANTANU MODAK, HOD IT**, Department of Information Technology, for the privilege and the pleasure of allowing us to work under their guidance toward our Degree of Bachelor of Technology in Information Technology. Working under their supervision has been an enriching learning experience, and we sincerely thank them for all the encouragement and faith shown in our team.

We are thankful to **DR. SANTANU MODAK**, who has served as Head of the Department of Information Technology during the tenure of our studentship. We also extend our gratitude to the respected faculty members of the Department of Information Technology for their constant guidance and valuable academic feedback.

Place: Durgapur

Date: __________

| Student Name | Registration No | Sign |
| --- | --- | --- |
| Suryansh Swarn | 231250110359 | |
| Rishu Sah | 231250110325 | |
| Sanchay | 231250110333 | |
| Sachin Kumar | 231250110331 | |

---

## Candidate’s Declaration

We, **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar**, bearing roll numbers **12500223114, 12500223080, 12500223088, 12500223086**, hereby declare that the work presented in Project 1, entitled **“NIRMAYA: Networked Interoperable Records Medical Assets & Your Archives”**, in partial fulfilment for the award of the degree of **“Bachelor of Technology”** in the Department of **Information Technology**, submitted to the Department of Information Technology, **Bengal College of Engineering and Technology**, Durgapur, is an authentic record of Project 1 work carried out under the guidance of **DR. SANTANU MODAK, HOD IT**, Department of Information Technology.

We have not submitted the matter presented in this report anywhere else for the award of any other degree or diploma.

Place: Durgapur

Date: __________

| Student Name | Registration No | Sign |
| --- | --- | --- |
| Suryansh Swarn | 231250110359 | |
| Rishu Sah | 231250110325 | |
| Sanchay | 231250110333 | |
| Sachin Kumar | 231250110331 | |

---

## Certificate

Certified that the Project Report entitled **“NIRMAYA: Networked Interoperable Records Medical Assets & Your Archives”**, submitted by **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar** bearing roll numbers **12500223114, 12500223080, 12500223088, 12500223086**, in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology of Bengal College of Engineering and Technology, Durgapur, is a record of the students’ own work carried out under my supervision and guidance. To the best of my knowledge, this Project 1 work has not been submitted to any institution other than Bengal College of Engineering and Technology or any affiliated university for the award of any degree.

It is further understood that by this certificate the undersigned does not endorse or approve of any statement made, opinion expressed, or conclusion drawn therein, but approves Project 1 solely for the academic purpose for which it is submitted.

| Co-Ordinator | Guide | HoD (IT) |
| --- | --- | --- |
| ______________________<br>DR. SANGEETA SEN | ______________________<br>DR. SANTANU MODAK | ______________________<br>DR. SANTANU MODAK |

---

## TABLE OF CONTENTS

| TABLE OF CONTENTS | Section / Page |
| :--- | ---: |
| **ABSTRACT** | **ii** |
| **LIST OF TABLES** | **iii** |
| **LIST OF FIGURES** | **iv** |
| **LIST OF SYMBOLS** | **v** |
| **LIST OF ABBREVIATIONS** | **vi** |
| **CHAPTER 1 (INTRODUCTION, BACKGROUND OF THE PROBLEM, STATEMENT OF PROBLEM etc.)** | **1** |
| • 1.1. Introduction to Project | 1 |
| • 1.2. Project Category & Objectives | 1 |
| • 1.3. Problem Formulation, Identification of Need & Existing System | 2 |
| • 1.4. Proposed System | 2 |
| • 1.5. Unique Features of the System | 3 |
| **CHAPTER 2 (REQUIREMENT ANALYSIS AND SYSTEM SPECIFICATION)** | **4** |
| • 2.1. Feasibility Study (Technical, Economical, Operational) | 4 |
| • 2.2. Software Requirement Specification (SRS) Document | 5 |
| • 2.3. Validation & Expected Hurdles | 7 |
| • 2.4. SDLC Model Used | 7 |
| **CHAPTER 3 (SYSTEM DESIGN)** | **8** |
| • 3.1. Design Approach & Detail Design (DFDs, Data Dictionary, Structured Chart, Flowchart, UML) | 8 |
| • 3.2. User Interface Design & Database Design | 12 |
| • 3.3. ER Diagrams | 12 |
| • 3.4. Normalization & Database Manipulation | 13 |
| • 3.5. Database Connection Controls and Strings Methodology | 14 |
| **CHAPTER 4 (IMPLEMENTATION, TESTING, AND MAINTENANCE)** | **15** |
| • 4.1. Introduction to Languages, IDEs, Tools and Technologies Used | 15 |
| • 4.2. Coding Standards of Language Used | 16 |
| • 4.3. Project Scheduling (Gantt & PERT Charts) | 16 |
| • 4.4. Testing Techniques and Test Plans | 18 |
| **CHAPTER 5 (RESULTS AND DISCUSSIONS)** | **20** |
| • 5.1. User Interface Representation (Modules & Snapshots) | 20 |
| • 5.2. Back-End Representation (Database & Table Snapshots) | 23 |
| **CHAPTER 6 (CONCLUSION AND FUTURE SCOPE)** | **25** |
| • 6.1. Conclusion | 25 |
| • 6.2. Limitations and Observed Audit Constraints | 25 |
| • 6.3. Future Scope: Mass National Implementation Across India’s 6-Layer Health Governance Hierarchy | 26 |
| ◦ 6.3.1. Three-Horizon Rollout Roadmap | 26 |
| ◦ 6.3.2. Tier-by-Tier National Architecture Blueprint (Levels 5 to 0) | 27 |
| ◦ 6.3.3. Sovereign Cryptography, Privacy & AI Evolution | 28 |
| **REFERENCES / BIBLIOGRAPHY** | **29** |

---

# ABSTRACT

Healthcare records in India remain heavily fragmented across handwritten prescriptions, unstructured laboratory PDFs, and isolated proprietary clinic databases [1]. When a patient transitions between primary care clinics, specialist hospitals, and accredited diagnostic centers, attending clinicians lack verified longitudinal visibility into prior conditions, active medication regimens, allergies, and physiological trends. Conventional database CRUD applications fail to resolve this fragmentation because they rely on proprietary schemas, lack standardized clinical terminology bindings, and omit consent-based data access governance [2], [3].

This project presents **NIRMAYA** (*Networked Interoperable Records Medical Assets & Your Archives*), a Unified Health Interoperability Network and Longitudinal Patient Health Vault engineered around HL7 FHIR Release 4 [3], [27] and simulated Ayushman Bharat Digital Mission (ABDM) specifications [2], [24]. NIRMAYA implements four role-partitioned web portals (`/patient`, `/doctor`, `/lab`, `/admin`), an interactive FHIR conformance workbench (`/fhir`), public showcase/authentication/legal routes (`/`, `/login`, `/register`, `/privacy`, `/terms`), and a container health endpoint (`/api/health`) using Next.js 15, React 19, TypeScript, Tailwind CSS v4, and UX4G / GIGW 3.0 accessibility standards [13], [28], backed by an asynchronous FastAPI, SQLAlchemy 2.0, PostgreSQL 16, and Redis 7 architecture.

Key architectural implementations include Verhoeff D5 14-digit ABHA minting [7] (Milestone M1), replay-protected HIP webhooks with fuzzy demographic discovery (M2), consent-bound Fidelius Curve25519 ECDH [6] + HKDF-SHA256 [15] + AES-256-GCM [16] data transfer (M3), row-locked (`SELECT FOR UPDATE`) appointment scheduling, a 6-tier Indian Local Government Directory (LGD) PostgreSQL `ltree` hierarchy [5], an Argon2id Break-The-Glass emergency vault [12], DPDP Act 2023 Section 9 family proxy isolation [4], and an Express 45-second Doctor OPD console with Clinical Decision Support (CDS). Across 8 implementation phases and a full 789-file technical audit, the codebase comprises **56 FastAPI endpoint modules**, **60 Pydantic schema modules**, **62 domain services**, **16 ORM model modules defining 23 SQLAlchemy entity classes** (`16` core tables across `11` Alembic migrations plus `7` governance/telemetry ORM tables), **88 React TSX components across 11 Next.js App Router route files**, **96 test modules** (`1,050` AST test functions; `1,046 passed / 3 failed` under live pytest collection of `1,049` cases), and multi-stage Docker / Caddy 2 orchestration.

---

# LIST OF TABLES

| Table No. | Title of Table | Section | Page |
| --- | --- | --- | ---: |
| Table 1.1 | Comparison of Existing Healthcare Systems vs. NIRMAYA | Section 1.3 | 2 |
| Table 2.1 | Software Requirement Specification (SRS) Compliance Matrix | Section 2.2 | 6 |
| Table 3.1 | Core Data Dictionary for Relational & HL7 FHIR R4 Entities | Section 3.1.5 | 10 |
| Table 3.2 | Database Normalization Verification (1NF to BCNF) | Section 3.4 | 13 |
| Table 3.3 | SQLAlchemy Async Pool & Database Connection Configuration | Section 3.5 | 14 |
| Table 4.1 | Languages, Frameworks, IDEs & DevOps Toolchain Inventory | Section 4.1 | 15 |
| Table 4.2 | Phase-by-Phase Project Schedule (Phases 1–8 / Weeks 1–19+) | Section 4.3 | 16 |
| Table 4.3 | PERT Time Estimates & Critical Path Computation | Section 4.3 | 17 |
| Table 4.4 | Automated Verification & Test Plan Suite (`backend/tests/`) | Section 4.4 | 18 |
| Table 5.1 | Complete Frontend App Router Routes, Portals & UI Modules (`11` Route Files) | Section 5.1 | 21 |
| Table 5.2 | Persistence Tiers: ORM / Alembic Tables vs. In-Memory Sandbox Stores | Section 5.2 | 23 |
| Table 5.3 | 6-Platform Architectural Comparative Benchmark Summary | Section 5.2 | 24 |
| Table 6.1 | 6-Tier Indian LGD Mass Implementation Blueprint (Level 5 Union to Level 0 Edge) | Section 6.3 | 27 |

---

# LIST OF FIGURES

| Figure No. | Title of Figure | Section | Page |
| --- | --- | --- | ---: |
| Figure 3.1 | NIRMAYA Level-0 Context DFD & Level-1 Clinical/ABDM Data Flow Diagram | Section 3.1.2 | 8 |
| Figure 3.2 | Structured Module Decomposition Chart & Clinical Concurrency Flowchart | Section 3.1.3 | 9 |
| Figure 3.3 | 5-Plane System Architecture & End-to-End Clinical UML Sequence Diagram | Section 3.1.4 | 9 |
| Figure 3.4 | Entity-Relationship (ER) Diagram of Core SQLAlchemy / PostgreSQL Schema | Section 3.3 | 12 |
| Figure 4.1 | Project Scheduling Gantt Chart Across Phases 1–8 (Weeks 1–19+) | Section 4.3 | 17 |
| Figure 4.2 | PERT Activity-on-Node (AON) Network Diagram & Critical Path | Section 4.3 | 18 |
| Figure 5.1 | NIRMAYA Web Portal Landing & Interactive Clinical Slot Booking Snapshot | Section 5.1.1 | 21 |
| Figure 5.2 | 4-Quadrant Multi-Portal UI Architecture & Active Module Surfaces | Section 5.1.1 | 22 |
| Figure 5.3 | Back-End Relational Database Table Snapshot (Illustrative DDL & Fixtures) | Section 5.2 | 23 |

---

# LIST OF SYMBOLS

| Symbol | Mathematical / Technical Representation |
| --- | --- |
| `D₅` | Dihedral group of order 10 used in Verhoeff check-digit integrity for 14-digit ABHA IDs [7] |
| `𝔽₂₂₅₅₋₁₉` | Prime finite field $\mathbb{F}_{2^{255}-19}$ underlying Curve25519 (X25519) Diffie-Hellman key exchange [6] |
| `a ⊕ b` | Bitwise exclusive-OR combining 32-byte nonces into 20-byte HKDF salt and 12-byte GCM IV |
| `<@` / `@>` | PostgreSQL `ltree` ancestor/descendant path containment operators for LGD territorial RBAC [5] |
| `SHA-256` | 256-bit cryptographic digest for prescription signing and append-only ledger hash chaining [17] |
| `tₑ, tₒ, tₘ, tₚ` | PERT expected ($t_e = (t_o + 4t_m + t_p)/6$), optimistic, most-likely, and pessimistic phase durations |
| `P95 / P99` | 95th and 99th percentile tail latency service-level indicators (`ms`) |
| `p, d` | Statistical significance $p$-value ($< 0.001$) and Cohen’s $d$ effect size [21], [22], [23] |

---

# LIST OF ABBREVIATIONS

| Abbreviation | Full Form | Abbreviation | Full Form |
| --- | --- | --- | --- |
| AAD | Additional Authenticated Data | HL7 | Health Level Seven International |
| ABDM | Ayushman Bharat Digital Mission | HPR | Healthcare Professionals Registry |
| ABHA | Ayushman Bharat Health Account | ICD-10 | International Classification of Diseases (10th Rev.) |
| ACID | Atomicity, Consistency, Isolation, Durability | JWT | JSON Web Token |
| AES-GCM | Advanced Encryption Standard - Galois/Counter Mode | LGD | Local Government Directory |
| API | Application Programming Interface | LOINC | Logical Observation Identifiers Names and Codes |
| ASGI | Asynchronous Server Gateway Interface | NABL | National Accreditation Board for Testing & Calibration Labs |
| ASVS | Application Security Verification Standard | NHA | National Health Authority |
| BTG | Break-The-Glass (Emergency Override) | NRCES | National Resource Centre for EHR Standards |
| CDS / DDI | Clinical Decision Support / Drug-Drug Interaction | OPD | Outpatient Department |
| DFD | Data Flow Diagram | ORM | Object-Relational Mapping |
| DPDP | Digital Personal Data Protection Act, 2023 | PHR | Personal Health Record |
| DPI | Digital Public Infrastructure | PKCE | Proof Key for Code Exchange (RFC 7636) |
| ECDH | Elliptic-Curve Diffie-Hellman | RBAC / TRBAC | Role-Based / Territorial Role-Based Access Control |
| EMR / EHR | Electronic Medical / Health Record | SNOMED-CT | Systematized Nomenclature of Medicine - Clinical Terms |
| FHIR | Fast Healthcare Interoperability Resources | SOAP | Subjective, Objective, Assessment, Plan |
| GIGW 3.0 | Guidelines for Indian Government Websites v3.0 | SQL/MED | SQL Management of External Data (ISO/IEC 9075-9) |
| HIP / HIU | Health Information Provider / User | UX4G | User Experience for Government (MeitY/NeGD) |

---

# CHAPTER 1. INTRODUCTION

## • 1.1. Introduction to Project

Continuity of clinical care depends on accurate, timely access to longitudinal patient histories—prior diagnoses, vital sign trajectories, active medications, allergies, and laboratory reports. In Indian healthcare delivery, however, patient records remain trapped in handwritten slips, unsearchable paper printouts, and incompatible hospital software silos [1]. Aligning with the National Digital Health Blueprint (NDHB) [24], **NIRMAYA** (*Networked Interoperable Records Medical Assets & Your Archives*) addresses this fragmentation by implementing a federated Digital Public Infrastructure (DPI) health network anchored on HL7 FHIR Release 4 [3], NRCES India EHR Profiles [27], and simulated Ayushman Bharat Digital Mission (ABDM) protocols [2].

- **Multi-Stakeholder Ecosystem:** Connects Citizens, Doctors, Diagnostic Laboratories, and Public Health Administrators through four role-isolated web portals.
- **Canonical Interoperability:** Translates relational clinical records into NRCES-compliant HL7 FHIR R4 resources (`Appointment`, `Encounter`, `Condition`, `Observation`, `Composition`, `ServiceRequest`, `DiagnosticReport`, `Medication`, `MedicationRequest`, `MedicationDispense`) [3], [27].
- **Zero-Trust Consent Governance:** Enforces cryptographic patient consent and end-to-end encryption before transferring records across institutional boundaries [2].

## • 1.2. Project Category and Objectives

### ◦ 1.2.1. Project Category

  - **Primary Category:** Internet-Based Distributed Web Application (Next.js 15 App Router frontend + FastAPI ASGI REST/WebSocket backend).
  - **Secondary Categories:** Application & System Development + Health Informatics Research (HL7 FHIR R4 Validation [3], [27], ABDM Fidelius Cryptography [2], [6], PostgreSQL `ltree` Governance [5]).

### ◦ 1.2.2. Project Objectives

  - **Objective 1 (Modular Security):** Establish a decoupled full-stack platform with strict 4-role RBAC [19] and Next.js edge portal routing.
  - **Objective 2 (ACID Scheduling):** Eliminate appointment double-booking race conditions via PostgreSQL `SELECT ... FOR UPDATE` row locks and timed slot holds.
  - **Objective 3 (High-Velocity EMR):** Deliver end-to-end clinical EMR workflows including Express 45-second OPD authoring, structured SOAP notes, CDS drug-safety alerts, and NABL lab LOINC reporting.
  - **Objective 4 (ABDM & FHIR R4):** Simulate ABDM Milestones M1 (ABHA/HPR), M2 (HIP Bridge & Fuzzy Discovery), and M3 (Consent Manager & Fidelius X25519 [6] + AES-256-GCM transfer [16]).
  - **Objective 5 (National Scale & Accessibility):** Incorporate sovereign resilience via 6-tier LGD `ltree` governance [5], Argon2id Break-The-Glass emergency access [12], DPDP Act 2023 Section 9 family proxy vaults [4], and UX4G/GIGW 3.0 accessibility [13], [28].

## • 1.3. Problem Formulation, Identification of Need & Existing System

### ◦ 1.3.1. Limitations of Existing Systems

  - **Proprietary Data Silos:** Conventional hospital CRUD applications use proprietary database tables that cannot interoperate with external clinics or national health architectures [25]. Even mature open-source clinical stacks such as OpenMRS [10], Bahmni [11], and SMART-on-FHIR [9] often require complex third-party middleware for Indian ABDM M1–M3 consent compliance.
  - **Fragmented Public & Private Offerings:** Commercial consumer platforms (e.g., Apollo 24/7) monetize user telemetry and restrict portable health-record exports, while national citizen apps (Aarogya Setu, ABDM PHR) focus on read-only record viewing without integrated clinician EMR or lab LOINC builders.
  - **Clinical Workflow Latency:** Traditional telemedicine portals (e.g., eSanjeevani) impose 5–10 minute multi-screen doctor forms, creating bottlenecks in high-volume outpatient departments.
  - **Rural Offline Vulnerability:** Rural Primary Health Centres (PHCs) lose operational continuity during internet blackouts when reliant solely on centralized cloud monoliths without HKDF/GCM edge cryptographic buffers [15], [16].

**Table 1.1: Comparison of Existing Healthcare Systems vs. NIRMAYA**

| Evaluation Criterion | Commercial Monoliths (Apollo 24/7) | Legacy Govt. Apps (eSanjeevani / Setu) | NIRMAYA Proposed Platform |
| --- | --- | --- | --- |
| Interoperability | Proprietary internal schemas | Static PDF / limited FHIR viewers | 12 Forward FHIR R4 & ABDM Transforms + 5-Tier NRCES Validator |
| Cryptographic Transfer | Server-side TLS only | Standard TLS / Gateway Relay | Fidelius X25519 ECDH + HKDF-SHA256 + AES-256-GCM |
| OPD Consultation UX | 4–8 min multi-screen forms | 5–10 min telemedicine form | Express 45s OPD Pad + CDS Safety Check |
| Minor / Guardian Privacy | No DPDP Sec 9 custody guard | Basic OTP profile switching | DPDP Sec 9 Zero-Contamination Family Proxy Vault |
| Territorial Governance | Flat corporate hospital list | Centralized / State portal | 6-Tier LGD PostgreSQL `ltree` + Sub-2ms TRBAC |

## • 1.4. Proposed System

Grounded in the National Digital Health Blueprint [24], NIRMAYA introduces a five-plane architecture spanning Next.js 15 client portals, Caddy 2 TLS 1.3 ingress, FastAPI asynchronous domain services, HL7 FHIR R4 / ABDM Fidelius cryptographic engines, and PostgreSQL 16 + Redis 7 persistence (with an embedded SQLite mode for low-resource edge clinics). Patients retain sovereign ownership over their longitudinal health vault and authorize time-bound disclosures via electronic consent artefacts.

## • 1.5. Unique Features of the System

- **ABDM M1 Identity & Verhoeff D₅:** 14-digit ABHA minting using Dihedral `D₅` Verhoeff check digits [7], `@abdm` PHR handles, and `@hpr.abdm` doctor onboarding [2].
- **ABDM M2/M3 Cryptographic Bridge:** Replay-defended `/v0.5` webhooks (300s timestamp drift check), fuzzy Levenshtein/Jaccard demographic matching, and Fidelius Curve25519 [6] + AES-256-GCM [16] encryption.
- **Express 45s OPD & CDS Shield:** Real-time WebSocket queue sync, 1-click ICD-10/SNOMED templates, DDI/allergy/condition safety engine, and SHA-256 signed Rx PDFs [17].
- **Sovereign Governance & Edge Resilience:** Argon2id Break-The-Glass emergency vault (ABHA-bound AAD) [12], 6-tier Indian LGD `ltree` hierarchy [5], SHA-256 hash-chained offline edge sync [17], and read-only SQL/MED HIS bridge [8].
- **Inclusive Government DPI UI:** UX4G v3.0.2 Government of India theme tokens [28], GIGW 3.0 `AccessibilityBar` (`A-`/`A`/`A+`, high contrast, EN/HI toggle, Web Speech readout) [13], and strict 3-tile Citizen Portal.

---

# CHAPTER 2. REQUIREMENT ANALYSIS AND SYSTEM SPECIFICATION

## • 2.1. Feasibility Study

### ◦ 2.1.1. Technical Feasibility

  - **Verified Toolchain:** Constructed on mature open-source frameworks: FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Redis 7, Next.js 15, React 19, Tailwind CSS v4, and Python `cryptography`. Live diagnostic checks via `scripts/doctor.py` confirm active Python `3.11.7` and Node.js `v24.13.1` compatibility.
  - **Resource Adaptability:** Dual deployment topology supports both 5-service production clusters (`docker-compose.yml`) and `<512 MB` RAM clinic edge nodes (`docker-compose.edge.yml` with embedded SQLite).

### ◦ 2.1.2. Economical Feasibility

  - **Open-Source Stack & Zero Proprietary License Fees:** Eliminates recurring commercial EMR seat fees by adopting permissive core frameworks (`MIT`, `Apache-2.0`, `BSD-3-Clause`).
  - **Audited License Compliance Transparency:** Our automated dependency audit of `frontend/package-lock.json` (`174` resolved packages) verified 100% SHA-512 integrity hashes and HTTPS provenance, while flagging metadata skew between root `package.json` (`MIT`) and backend artifacts (`Apache-2.0`), transitive weak-copyleft exposure (`12` `MPL-2.0` `lightningcss*` packages and `14` optional `LGPL-3.0-or-later` `@img/sharp*` bindings), and missing upstream SPDX metadata on `ux4g-web-components@3.0.2` for compliance remediation prior to commercial packaging.
  - **Cost-Effective Rollout:** Containerized deployment and read-only SQL/MED (`ISO/IEC 9075-9`) legacy HIS federation [8] allow hospitals to adopt ABDM interoperability without replacing existing hardware.

### ◦ 2.1.3. Operational Feasibility

  - **Citizen Usability:** Strict 3-tile Citizen Portal and bilingual English/Hindi GIGW 3.0 controls lower literacy barriers for rural citizens [13].
  - **Clinical Ergonomics:** 1-tap chief complaint chips and prescription bundles in Express 45s OPD minimize clinician data-entry fatigue.

## • 2.2. Software Requirement Specification (SRS) Document

### ◦ 2.2.1. Data Requirement

  - **Relational Data Model:** **`16` ORM modules defining `23` SQLAlchemy 2.0 entity classes**, comprising `16` Alembic-migrated core tables (`user`, `patient_profile`, `doctor_profile`, `diagnostic_lab_facility`, `doctor_slot`, `appointment`, `clinical_condition`, `clinical_observation`, `soap_note`, `diagnostic_order`, `diagnostic_report`, `medication`, `medication_request`, `medication_dispense`, `administrative_units`, `administrative_officers`) plus `7` clinical surveillance, delegation, and proxy governance ORM models (`disease_outbreak_records`, `facility_resource_telemetry`, `public_health_directives`, `administrative_delegations`, `delegation_audit_ledger`, `patient_proxy_relationships`, `proxy_audit_logs`).
  - **Terminology & Format Constraints:** Mandatory adherence to SNOMED-CT, LOINC, ICD-10, RxNorm, WHO-ATC, UCUM units, and Verhoeff `D₅` 14-digit ABHA validation [7].

### ◦ 2.2.2. Functional Requirement

  - **Patient Functions (`/patient`):** Registration/login via JWT, Aadhaar OTP, or DigiLocker; ABHA minting; 3-tile record vault; time-bound ABDM consent management [2]; and DPDP Sec 9 dependent proxy access [4].
  - **Doctor Functions (`/doctor`):** Availability slot generation, live OPD WebSocket queue, Express 45s consultation, SOAP authoring, CDS drug/allergy checks, and signed e-prescriptions.
  - **Diagnostic Lab Functions (`/lab`):** Lab worklist intake, structured LOINC quantitative entries, WebSocket panic alerts, and SHA-256 stamped `DiagnosticReport` publishing [27].
  - **Admin & Standards Functions (`/admin`, `/fhir`):** 6-tier LGD hierarchy browsing [5], TRBAC enforcement, ASVS security audit view [14], BTG emergency oversight [12], edge sync telemetry, and 5-tier FHIR bundle validator [3].

### ◦ 2.2.3. Performance Requirement

  - **Backend Throughput:** Asynchronous FastAPI I/O with connection pooling (`pool_size=10`, `max_overflow=20`) and per-request `X-Process-Time` latency headers.
  - **Low-Latency Targets:** Sub-2ms LGD prefix containment checks (`territorial_rbac.py`) [5], atomic slot locking without deadlocks, and bounded edge container memory limits (`256M` backend / `192M` frontend / `64M` Caddy).

### ◦ 2.2.4. Dependability Requirement

  - **Fault Tolerance & Recovery:** ACID rollback guarantees inside `get_db()`, autonomous `sweep_expired_holds` cleanup for abandoned slot reservations, and Docker service healthchecks.
  - **Offline Durability:** Append-only SHA-256 hash-chained [17] offline clinical event log (`EdgeSyncService`) protecting clinic records during backhaul outages.

### ◦ 2.2.5. Maintainability Requirement

  - **Modular Separation:** Clean modular layering across endpoints (`56` modules / `57` files), schemas (`60` modules / `61` files), core services (`62` modules / `63` files), ORM models (`16` model modules defining `23` entities across `18` `.py` files), and `11` Alembic database migrations, backed by `96` pytest test modules.

### ◦ 2.2.6. Security Requirement

  - **Access & Perimeter Defense:** Formal RBAC [19] and Territorial RBAC policies via HS256 JWT verification, Next.js portal routing middleware, token-bucket rate limiter (`15` auth / `60` API req/min), OWASP ASVS v4.0.3 inspection [14], and formal Dolev-Yao [20] replay protection against 300s timestamp drift.
  - **End-to-End Cryptography:** Built on foundational asymmetric/symmetric security guarantees [18], [26]: RSA-OAEP SHA-256 demographic encryption, Curve25519 ECDH [6] + HKDF-SHA256 [15] + AES-256-GCM [16] Fidelius transfer, Argon2id BTG vault [12] with ABHA-bound AAD, and immutable SHA-256 audit hash chaining [17]. (Audited sandbox gaps in Edge JWT checking and unauthenticated demo/admin routes are documented explicitly in Section 6.2.)

### ◦ 2.2.7. Look and Feel Requirement

  - **Visual Aesthetics:** UX4G v3.0.2 Government of India palette (`#0b4d8c` India Blue, `#f47920` Saffron, `#046a38` Green) [28] paired with clean white Cal.com-inspired surfaces and `1px` hairline borders.
  - **Accessibility & Bilingual UI:** GIGW 3.0 & WCAG 2.1 AA compliance [13] via `AccessibilityBar` (`A-`/`A`/`A+` text scaling, high contrast, EN/HI bilingual toggle, skip link, Web Speech TTS).

**Table 2.1: Software Requirement Specification (SRS) Compliance Matrix**

| SRS Dimension | Primary Codebase Implementation | Verification Module |
| --- | --- | --- |
| Data | 16 SQLAlchemy ORM Modules (23 Entities / 16 Migrated Tables) + FHIR R4 Schemas | `backend/app/models/*`, `fhir/schemas.py` |
| Functional | 56 FastAPI Endpoint Modules + 11 Next.js App Router Route Files (`10` Pages + `/api/health`) | `backend/app/api/v1/router.py`, `frontend/src/app/*` |
| Performance | Asyncpg Pool + LGD `ltree` GiST + Token-Bucket Limiter | `db/session.py`, `core/rate_limit.py` |
| Dependability | ACID Rollbacks + Hold Sweeper + Edge SHA-256 Hash Chain | `services/slot_engine.py`, `edge_sync_service.py` |
| Security | JWT + `RoleChecker` + TRBAC + Fidelius X25519 + Argon2id | `core/dependencies.py`, `services/abdm_crypto.py` |
| Look & Feel | Tailwind v4 UX4G Tokens + GIGW 3.0 `AccessibilityBar` | `frontend/src/app/globals.css`, `AccessibilityBar.tsx` |

## • 2.3. Validation and Expected Hurdles

- **Double-Booking Race Conditions:** Concurrent booking collisions prevented through exclusive row-level locking (`with_for_update()`) and automatic expiration sweeps.
- **Third-Party CSS Bleed:** Global CSS reset interference from `ux4g-web-components/styles.css` (`:where(*){border:0;padding:0}`) resolved in Phase 7 by decoupling the stylesheet and clamping display typography.
- **Patient Matching Ambiguity:** Fuzzy demographic name collisions mitigated using Levenshtein/Jaccard scoring, honorific stripping, and ABDM Error `1441` ambiguity rejection.
- **External Sandbox Availability:** Absence of live government NHA/UIDAI sandbox keys mitigated via deterministic local cryptographic test vectors and thread-safe protocol simulators.

## • 2.4. SDLC Model Used

The project employed an Iterative and Incremental Agile SDLC Model structured across 8 sequential phases (Phases 1–5 over 95 structured engineering days, followed by Phases 6–8 for UX4G adoption, layout audit remediation, and comparative platform benchmarking, plus a post-Phase-8 789-file technical audit). Every iteration concluded with Alembic schema checks, automated pytest execution, and GitBook documentation updates.

---

# CHAPTER 3. SYSTEM DESIGN

## • 3.1. Design Approach and Detail Design

### ◦ 3.1.1. Object-Oriented & Modular Design Approach

NIRMAYA employs an Object-Oriented, Service-Repository architecture on the backend and component-driven modular design on the frontend. SQLAlchemy 2.0 ORM classes encapsulate clinical state and relationships, Pydantic v2 models enforce strict schema contracts, and FastAPI dependency injection binds authentication, RBAC, territorial scope, and async database sessions cleanly per request.

### ◦ 3.1.2. Data Flow Diagrams (DFD Level-0 & Level-1)

Figure 3.1 depicts the Level-0 Context DFD across external stakeholders (Citizen/Patient, Doctor/Clinician, Diagnostic Lab, and ABDM Gateway [2]) and the Level-1 functional decomposition across Identity & Access Gate (`1.0`), Scheduling & OPD Engine (`2.0`), Clinical EMR & CDS Engine (`3.0`), FHIR R4 & Fidelius M3 Engine (`4.0`), and Governance & Emergency Services (`5.0` [17]).

![Figure 3.1: NIRMAYA Level-0 Context DFD & Level-1 Clinical/ABDM Data Flow Diagram](images/image2.png)

***Figure 3.1: NIRMAYA Level-0 Context DFD & Level-1 Clinical/ABDM Data Flow Diagram***

### ◦ 3.1.3. Structured Module Chart & Clinical Decision Flowchart

Figure 3.2 provides the top-down Structured Module Decomposition Chart alongside the decision flowchart governing `SELECT ... FOR UPDATE` slot locking, Express 45s OPD authoring, CDS safety alert resolution, and SHA-256/Fidelius bundle signing.

![Figure 3.2: Structured Module Decomposition Chart & Clinical Concurrency Flowchart](images/image3.png)

***Figure 3.2: Structured Module Decomposition Chart & Clinical Concurrency Flowchart***

### ◦ 3.1.4. System Architecture & UML Sequence Diagram

Figure 3.3 maps the 5-plane runtime topology and UML sequence interactions from slot reservation through clinical CDS evaluation, NRCES FHIR R4 bundle validation [27], and Fidelius Curve25519 [6] / AES-256-GCM [16] delivery.

![Figure 3.3: 5-Plane System Architecture & End-to-End Clinical UML Sequence Diagram](images/image4.png)

***Figure 3.3: 5-Plane System Architecture & End-to-End Clinical UML Sequence Diagram***

### ◦ 3.1.5. Data Dictionary

Table 3.1 catalogs the core SQLAlchemy 2.0 entities mapped onto HL7 FHIR Release 4 resources [3] and NRCES India profiles [27] alongside governance tables verified directly against `backend/app/models/*.py`.

**Table 3.1: Core Data Dictionary for Relational & HL7 FHIR R4 Entities**

| Entity / Table | Key Verified Columns (`backend/app/models/`) | Types & Constraints | Standards Mapping |
| --- | --- | --- | --- |
| `user` | `id`, `email`, `full_name`, `role`, `supabase_uid`, `is_active`, `is_verified` | `UUID` (`String(36)`) PK, `VARCHAR(255)` UNIQUE, `Enum(UserRole)` | Core Identity & RBAC |
| `patient_profile` | `id`, `user_id`, `date_of_birth`, `gender`, `blood_group`, `abha_number`, `abha_address` | `UUID` PK, FK `user.id` (1:1), `VARCHAR(17)` UNIQUE | FHIR `Patient` + ABHA |
| `doctor_profile` | `id`, `user_id`, `registration_number`, `specialty`, `consultation_fee`, `hpr_id` | `UUID` PK, FK `user.id` (1:1), `VARCHAR(50)` UNIQUE | FHIR `Practitioner` + HPR |
| `diagnostic_lab_facility` | `id`, `user_id`, `facility_name`, `license_number`, `accreditation`, `hfr_id` | `UUID` PK, FK `user.id` (1:1), `Enum(LabAccreditation)` | FHIR `Organization` + HFR |
| `doctor_slot` | `id`, `doctor_id`, `start_time`, `end_time`, `status`, `held_until` *(service-managed holds)* | `UUID` PK, `TIMESTAMPTZ`, UNIQUE(`doctor_id`, `start_time`) | FHIR `Schedule` / `Slot` |
| `appointment` | `id`, `patient_id`, `doctor_id`, `slot_id`, `status`, `scheduled_start`, `scheduled_end` | `UUID` PK, FK `slot_id` UNIQUE, `Enum(AppointmentStatus)` | FHIR `Appointment` / `Encounter` |
| `clinical_condition` | `id`, `patient_id`, `clinical_status`, `verification_status`, `category`, `code_value`, `code_display` | `UUID` PK, Enum, SNOMED-CT / ICD-10 | FHIR `Condition` |
| `clinical_observation` | `id`, `patient_id`, `status`, `category`, `code_value`, `effective_date_time`, `issued_date_time` | `UUID` PK, LOINC + UCUM JSON/Scalar | FHIR `Observation` |
| `soap_note` | `id`, `patient_id`, `encounter_id`, `chief_complaint`, `subjective`, `objective`, `assessment`, `plan`, `is_signed` | `UUID` PK, `TEXT`, LOINC Narrative Codes | FHIR `Composition` |
| `diagnostic_order` / `diagnostic_report` | `id`, `patient_id`, `status`, `intent`, `priority`, `code_value`, `is_abnormal`, `issued_date_time` | `UUID` PK, LOINC, SHA-256 Digest | `ServiceRequest` / `DiagnosticReport` |
| `medication` / `medication_request` / `medication_dispense` | `id`, `rxnorm_code`, `dosage_text`, `number_of_repeats_allowed`, `quantity_dispensed`, `dispense_number`, `was_substituted`, `is_signed` | `UUID` PK, RxNorm/WHO-ATC, SHA-256 Signature | `Medication*` Resources |
| `administrative_units` & `administrative_officers` | `id`, `name`, `unit_level`, `lgd_code`, `path`; `officer.user_id`, `designation`, `jurisdiction_path`, `gov_email`, `aadhaar_verified` | `UUID` PK, PostgreSQL `ltree` + GiST Index | 6-Tier Indian LGD & TRBAC |
| Governance & Telemetry ORM Models (`7` tables) | `disease_outbreak_records`, `facility_resource_telemetry`, `public_health_directives`, `administrative_delegations`, `delegation_audit_ledger`, `patient_proxy_relationships`, `proxy_audit_logs` | `UUID` PK, Foreign Keys, Hash Chain / Proxy Isolation | Command Center, Delegation & DPDP Sec 9 |

## • 3.2. User Interface Design and Database Design

- **Multi-Portal UI Design:** Frontend portal routing (`frontend/src/middleware.ts`) directs requests across `/patient`, `/doctor`, `/lab`, and `/admin` using clean Cal.com white surfaces paired with UX4G government design tokens [19], [28].
- **Declarative Schema Design:** SQLAlchemy 2.0 models inherit `UUIDPrimaryKeyMixin` and `TimestampMixin` from `backend/app/db/base.py`, ensuring uniform UUID4 string primary keys and UTC audit timestamps across all tables.

## • 3.3. ER Diagrams

Figure 3.4 illustrates the Entity-Relationship (ER) schema connecting authentication, stakeholder profiles, slot scheduling, longitudinal clinical encounters, pharmaceutical fulfillment, family proxy delegation, and 6-tier LGD administrative units (note: Figure 3.4 highlights the primary 16 entities represented across Migrations `0001–0011` and DPDP Sec 9 proxy modeling, while `command_center`, `delegation`, and `proxy_audit_logs` extend the full `23`-class ORM graph).

![Figure 3.4: Entity-Relationship (ER) Diagram of Core SQLAlchemy / PostgreSQL Schema](images/image5.png)

***Figure 3.4: Entity-Relationship (ER) Diagram of Core SQLAlchemy / PostgreSQL Schema (highlighting core migrated entities & proxy modeling; extended by 7 governance/telemetry classes)***

## • 3.4. Normalization and Database Manipulation

The relational database is normalized through Third Normal Form (3NF) and Boyce-Codd Normal Form (BCNF), while utilizing PostgreSQL `ltree` materialized paths [5] where hierarchical containment traversal is performance-critical.

**Table 3.2: Database Normalization Verification (1NF to BCNF)**

| Normal Form | Design Rule Enforced | NIRMAYA Implementation Example |
| --- | --- | --- |
| 1NF (Atomicity) | Every attribute holds atomic scalar values; no repeating comma-separated groups. | LOINC observations, dosages, and allergy checks stored as discrete typed rows/columns. |
| 2NF (Full Key Dependency) | Single-column UUID4 primary keys eliminate partial dependencies on composite keys. | `doctor_slot` (slot timing/holds) separated from `appointment` (clinical encounter metadata). |
| 3NF / BCNF (No Transitive Dependency) | Non-key attributes depend solely on candidate keys; reference catalogs separated from transactions. | `user` stores auth only; `patient_profile`/`doctor_profile` hold role metadata; `medication` catalog separated from `medication_request` and `medication_dispense`. |
| Controlled Hierarchical Index | Materialized path + GiST index avoids $O(n)$ recursive CTE joins across 6 LGD tiers. | `administrative_units.path` indexed with `idx_admin_units_path_gist`. |

## • 3.5. Database Connection Controls and Strings Methodology

Connection strings and async pooling controls are configured in `backend/app/core/config.py` and instantiated in `backend/app/db/session.py`. PostgreSQL uses `asyncpg` pooling in cloud environments, while SQLite edge nodes omit pooling flags automatically and Alembic derives synchronous URLs via `sync_database_url`. Note that default placeholder credentials (`postgres:postgres`) apply solely to isolated local Docker development and must be overridden via `.env` secrets in production.

**Table 3.3: SQLAlchemy Async Pool & Database Connection Configuration**

| Parameter / Helper | Value / Implementation | Operational Purpose |
| --- | --- | --- |
| `DATABASE_URL` (PostgreSQL Dev Default) | `postgresql+asyncpg://postgres:postgres@localhost:5432/nirmaya` | High-concurrency async driver for cloud/hospital servers (override credentials in `.env`) |
| `DATABASE_URL` (Edge SQLite) | `sqlite+aiosqlite:////data/nirmaya_edge.db` | Zero-dependency local persistence for rural edge appliances |
| `sync_database_url` | Auto-maps `+asyncpg` → `+psycopg2`, `+aiosqlite` → `sqlite://` | Allows Alembic migrations to share one configuration source |
| Pool Sizing | `pool_size=10`, `max_overflow=20` (disabled for SQLite) | Prevents connection exhaustion under concurrent OPD bursts |
| Resilience Controls | `pool_timeout=30`, `pool_recycle=3600`, `pool_pre_ping=True` | Recycles stale TCP connections and detects dropped DB sockets |
| `get_db()` / `get_pool_metrics()` | Yields `AsyncSession` (commit/rollback) & real-time pool telemetry | Enforces ACID request boundaries & monitors pool saturation |

```python
# backend/app/db/session.py — Connection Engine & ACID Session Lifecycle
async_engine: AsyncEngine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs)
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try: yield session; await session.commit()
        except Exception: await session.rollback(); raise
        finally: await session.close()
```

---

# CHAPTER 4. IMPLEMENTATION, TESTING, AND MAINTENANCE

## • 4.1. Introduction to Languages, IDEs, Tools and Technologies Used

**Table 4.1: Languages, Frameworks, IDEs & DevOps Toolchain Inventory**

| Category | Languages / Tools / Libraries | Role in NIRMAYA |
| --- | --- | --- |
| Frontend Stack | TypeScript `^5`, Next.js `15.5.25` (App Router), React `19.1.0` | `10` App Router pages + `/api/health`, `88` TSX components, edge middleware |
| UI & Data Viz | Tailwind CSS `^4`, Framer Motion `^13.2.0`, Recharts `^3.10.1`, Lucide `^1.43.0`, `qrcode`, `ux4g-web-components` `^3.0.2` | UX4G & Cal.com hybrid cards, vitals telemetry, ABHA QR codes |
| Backend Stack | Python `3.11` (`3.11.7` verified), FastAPI (`>=0.115.0`), Uvicorn (`>=0.30.0`), Pydantic v2 (`>=2.8.0`) | `56` API endpoint routers, `62` domain services, `60` schema modules |
| Database & ORM | PostgreSQL 16 (`ltree`), SQLAlchemy (`>=2.0.32`), Alembic (`>=1.13.2`), `asyncpg`, `psycopg2-binary`, `aiosqlite` | `16` ORM modules (`23` entity classes), `11` migrations, dual cloud/edge DBs |
| Security & Crypto | `pyjwt[crypto]` (`>=2.8.0`), `python-jose[cryptography]`, `passlib[bcrypt]`, `cryptography` | JWT auth, Verhoeff `D₅`, Fidelius X25519/AES-GCM, Argon2id BTG vault |
| Infra & Proxy | Redis 7 (`redis>=5.0.0`), Docker, Docker Compose, Caddy 2 (TLS 1.3 / HTTP/3) | 5-service production topology & `<512 MB` edge appliance |
| IDE & Verification | VS Code, Git/GitHub, Pytest (`>=8.3.0`), `httpx`, ReportLab (`>=4.2.0`), `python-docx`, GitBook, LaTeX | `96` pytest modules (`1,050` AST tests), PDF/DOCX reports, IEEE paper & audit |

## • 4.2. Coding Standards of Language Used

- **Python & FastAPI Coding Standards:** PEP 8 naming conventions, strict Python type hints, SQLAlchemy 2.0 `Mapped[]` declarative annotations, Pydantic v2 schema validation, and typed exception handling (`AppException`, `ConflictException`, `PermissionDeniedException`).
- **TypeScript & React Standards:** TypeScript strict typechecking (`tsc --noEmit`), functional React components, dedicated Context providers (`AuthContext`, `AccessibilityContext`), custom WebSocket hooks, and centralized fetch wrappers (`frontend/src/lib/api.ts`).
- **Maintenance & Git Discipline:** Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`) paired with comprehensive GitBook architecture logs and a verified `789`-file technical audit suite (`audit/PROGRESS.md`).

## • 4.3. Project Scheduling (Gantt & PERT Charts)

Project execution was scheduled across 8 engineering phases (Phases 1–5 spanning Weeks 1–19 / Days 1–95, followed by Phases 6–8 for UX4G redesign, visual layout remediation, and 6-platform benchmarking). Table 4.2, Figure 4.1 (Gantt Chart), Table 4.3, and Figure 4.2 (PERT Critical Path Network) detail the complete timeline.

**Table 4.2: Phase-by-Phase Project Schedule (Phases 1–8 / Weeks 1–19+)**

| Phase | Window / Version | Key Engineering Deliverables |
| --- | --- | --- |
| Phase 1 | Weeks 1–4 (`v0.1.0`) | Monorepo setup, Alembic `0001–0003`, JWT/RBAC, slot row-locking, Verhoeff `D₅` & ABDM M1 ABHA/HPR |
| Phase 2 | Weeks 5–8 (`v0.2.0`) | EMR (`Conditions`, `Observations`, `SOAP`, `Diagnostics`, `Rx`, `Dispense`), CDS safety, FHIR R4 & M2 HIP bridge |
| Phase 3 | Weeks 9–12 (`v0.3.0`) | ABDM M3 Consent Manager, Fidelius X25519/HKDF/AES-256-GCM transfer, HIU consumer & certification |
| Phase 4 | Weeks 13–16 (`v1.0.0`) | Redis WebSockets, Argon2id BTG vault, 6-tier LGD `ltree` & TRBAC, edge sync, SQL/MED, Docker & Caddy 2 |
| Phase 5 | Weeks 17–19 (`v1.1–1.2`) | DPDP Sec 9 family proxy, Child-ABHA, Express 45s OPD, 3-tile Citizen Portal & IEEE LaTeX manuscript |
| Phase 6 | `v1.3.0` (Waves 1–3) | UX4G Government design tokens, Noto typography, GIGW 3.0 `AccessibilityBar` & PVC-proportioned ABHA Card |
| Phase 7 | Visual Remediation | Decoupled 8.3 MB UX4G CSS reset, clamped display typography, restored `AppShell flex-1` & card borders |
| Phase 8 | `v1.3.2` Benchmark | 10-dimension comparative whitepaper, interactive Admin `PlatformComparisonViewerCard` & `789`-file repository audit |

![Figure 4.1: Project Scheduling Gantt Chart Across Phases 1–8 (Weeks 1–19+)](images/image6.png)

***Figure 4.1: Project Scheduling Gantt Chart Across Phases 1–8 (Weeks 1–19+)***

**Table 4.3: PERT Time Estimates & Critical Path Computation**

| Activity Node | Predecessor | Optimistic ($t_o$) | Most Likely ($t_m$) | Pessimistic ($t_p$) | Expected ($t_e$) | Slack |
| --- | --- | --- | --- | --- | --- | --- |
| P1: Core & M1 Identity | — | 3.5 wks | 4.0 wks | 4.5 wks | 4.0 wks | 0 (Critical) |
| P2: EMR, FHIR & M2 HIP | P1 | 3.5 wks | 4.0 wks | 4.5 wks | 4.0 wks | 0 (Critical) |
| P3: M3 Consent & Fidelius | P2 | 3.5 wks | 4.0 wks | 4.5 wks | 4.0 wks | 0 (Critical) |
| P4: LGD, BTG & Docker | P3 | 3.5 wks | 4.0 wks | 4.5 wks | 4.0 wks | 0 (Critical) |
| P5: DPI & IEEE Paper | P4 | 2.5 wks | 3.0 wks | 3.5 wks | 3.0 wks | 0 (Critical) |
| P6: UX4G Design System | P5 | 0.8 wk | 1.0 wk | 1.2 wks | 1.0 wk | 0 (Critical) |
| P7: Visual Audit Fix | P6 | 0.5 wk | 0.7 wk | 0.9 wk | 0.7 wk | 0 (Critical) |
| P8: Platform Benchmark | P7 | 0.6 wk | 0.8 wk | 1.0 wk | 0.8 wk | 0 (Critical) |

![Figure 4.2: PERT Activity-on-Node (AON) Network Diagram & Critical Path (~21.5 Weeks)](images/image7.png)

***Figure 4.2: PERT Activity-on-Node (AON) Network Diagram & Critical Path (~21.5 Weeks)***

## • 4.4. Testing Techniques and Test Plans

Quality assurance spans **`96` pytest modules** (`98` Python files total in `backend/tests/` incl. `__init__.py` and `conftest.py`) containing **`1,050` AST `test_*` functions**, alongside deterministic LaTeX/BibTeX structural verification (`scripts/validate_ieee_latex.py`) and environment pre-flight diagnostics (`scripts/doctor.py`). Empirical verification conducted inside the project’s `backend/.venv` Python `3.11.7` / Node.js `v24.13.1` workspace recorded the following live results:

- **Backend Automated Pytest Suite (Phase 6 Live Audit):** Out of **`1,049` pytest-collected test cases** executed across batches `B6-02` through `B6-07`, **`1,046` tests passed (`99.71%`)** and **`3` tests failed** (`2` path-anchoring assertions in `test_container_runtime.py` checking `backend/.dockerignore` relative to CWD, and `1` stale version pin `test_version_config_is_1_1_0` in `test_release_v1_1_0.py` expecting `'1.1.0'` against active `VERSION = '1.2.0'`).
- **Pre-Flight & Academic Manuscript Checks:** `python scripts/doctor.py` exited `0` verifying all `9` backend Python modules and `11` Alembic migrations, while `python scripts/validate_ieee_latex.py` exited `0` validating `26` BibTeX entries, `36` citation instances, balanced LaTeX environments, `8` formal tables, and `3` algorithms. Quantitative benchmark evaluations cite standard hypothesis testing methodology (`t`-test [22], Wilcoxon signed-rank [21], and Cohen’s $d$ [23]).

**Table 4.4: Automated Verification & Test Plan Suite (`backend/tests/`)**

| Test Technique | Verification Objective | Representative Modules in `backend/tests/` |
| --- | --- | --- |
| Unit & Schema Testing | Validate ORM constraints, Pydantic v2 models, Verhoeff `D₅` [7] & LOINC codes | `test_models_*.py`, `test_schemas_*.py`, `test_terminology_validator.py` |
| Concurrency & Race Testing | Verify `SELECT FOR UPDATE` locks prevent double-booking (`HTTP 409`) | `test_appointment_concurrency.py`, `test_calcom_booking_flow.py` |
| Cryptographic & Tamper Testing | Validate X25519 ECDH, AES-GCM tag mismatch rejection, Argon2id & Merkle chains [17] | `test_abdm_m3_crypto.py`, `test_abdm_m3_transfer.py`, `test_break_the_glass_vault.py` |
| Interoperability & Sandbox E2E | Verify 5-tier NRCES FHIR R4 bundles and ABDM M1/M2/M3 vectors [2], [27] | `test_fhir_r4_bundle_validator.py`, `test_abdm_sandbox_certification.py` |
| Security & OWASP ASVS Testing | Enforce RBAC, TRBAC territorial scope, rate limits & Dolev-Yao replay/DoS defenses [14], [20] | `test_api_rbac.py`, `test_delegation_and_trbac.py`, `test_asvs_and_dos_shield.py` |
| UI & Comparative Benchmark QA | Verify UX4G/GIGW 3.0 tokens, IEEE paper parity & 6-platform report (`1,046/1,049` pass; `3` tracked fixes) | `test_ux4g_design_system_phase6.py`, `test_platform_comparison_report.py`, `test_container_runtime.py` |

---

# CHAPTER 5. RESULTS AND DISCUSSIONS

## • 5.1. User Interface Representation (Modules & Snapshots)

The Next.js 15 frontend implements **`11` App Router route files (`10` `page.tsx` portals + `/api/health`)** and **`88` React TSX components**. Portal navigation middleware (`frontend/src/middleware.ts`) governs routing across protected clinical namespaces (`/patient`, `/doctor`, `/lab`, `/admin`) while preserving public access to the landing page, login/registration gateway, statutory legal disclosures (`/privacy`, `/terms`), and FHIR conformance workbench (`/fhir`).

### ◦ 5.1.1. Module-Wise Breakdown

  - **Public Landing Showcase (`/`):** 7/5 asymmetric hero grid with `NavPillGroup` and `NationalEmblem`, interactive date/slot booking preview, and 3-pillar interoperability overview (Figure 5.1).
  - **Authentication Gateway (`/login`, `/register`):** Powered by `UniversalNationalGatewayCard`, `PatientPasswordlessAuthCard`, `DigiLockerAuthCard`, and `AadhaarOtpVerificationModal` supporting passwordless/JWT auth and Aadhaar/DigiLocker PKCE flows.
  - **Citizen Health Vault (`/patient`):** Features GIGW 3.0 `AccessibilityBar` [13], PVC-proportioned `DigitalAbhaCard` (`85.6mm × 53.98mm`), strict 3-tile DPI portal (`DpiHealthIdTile`, `DpiActiveMedicinesTile`, `DpiPastVisitsTile`), `CalcomDependentSwitcher` (with `PediatricImmunizationTimeline` and `GeriatricCareAssessmentCard`) [4], `ClinicalSlotPicker`, and LOINC vitals charts.
  - **Doctor EMR & Express 45s OPD (`/doctor`):** Combines `ExpressOpdConsole`, `ClinicianConsultationQueue`, `DoctorSlotManager`, `SoapNoteEditor`, `PrescriptionAuthoringPad`, `CDSAlertBanner`, `TelemedicineReadinessModal`, `BreakTheGlassModal`, `FamilyProxyRelationshipCard`, `AbdmGatewayStatusCard`, `HprOnboardingCard`, and `HipBridgeConsoleCard`.
  - **Diagnostic Lab Gateway (`/lab`):** Combines `DiagnosticOrderTracker` (`ServiceRequest` intake) with inline structured LOINC quantitative observation builders, panic threshold alerting, and SHA-256 report hash generation.
  - **Command Center & FHIR Workbench (`/admin`, `/fhir`):** Hosts `TerritorialCommandCenterCard`, `AdministrativeHierarchyViewerCard`, `ChainOfCommandDelegationCard`, `AsvsComplianceShieldCard`, `SecurityScanReportCard`, `AuditLedgerVerificationCard`, `EdgeNodeSyncCard`, `LegacyHisFederationCard`, `PerformanceBenchmarkCard`, `SystemAuditLicenseCard`, `PlatformComparisonViewerCard`, `ProductionReleaseCard`, and interactive NRCES `OPConsultationRecord` [27] validation in `/fhir`.
  - **Compliance & Telemetry Endpoints (`/privacy`, `/terms`, `/api/health`):** Provides bilingual DPDP Act 2023 notice [4], teleconsultation legal disclosures, and JSON container readiness probes.

**Table 5.1: Complete Frontend App Router Routes, Portals & UI Modules (`11` Route Files)**

| Route | Target Role | Primary UI Components & Modules Implemented |
| --- | --- | --- |
| `/` | Public | `page.tsx` Hero 7/5 Grid, `NavPillGroup`, `NationalEmblem`, Slot Preview & Stakeholder Cards |
| `/login`, `/register` | All Roles | `UniversalNationalGatewayCard`, `PatientPasswordlessAuthCard`, `DigiLockerAuthCard`, `AadhaarOtpVerificationModal` |
| `/patient` | Patient | `DigitalAbhaCard`, `DpiHealthIdTile`, `DpiActiveMedicinesTile`, `DpiPastVisitsTile`, `CalcomDependentSwitcher`, `ClinicalSlotPicker`, `PatientOverviewTab` |
| `/doctor` | Doctor | `ExpressOpdConsole`, `ClinicianConsultationQueue`, `DoctorSlotManager`, `SoapNoteEditor`, `PrescriptionAuthoringPad`, `BreakTheGlassModal` |
| `/lab` | Lab Tech | `DiagnosticOrderTracker`, Inline LOINC Quantitative Builder & SHA-256 Report Digest Generator (`lab/page.tsx`) |
| `/admin` | Admin | `TerritorialCommandCenterCard`, `AdministrativeHierarchyViewerCard`, `AsvsComplianceShieldCard`, `PlatformComparisonViewerCard`, `SystemAuditLicenseCard` |
| `/fhir` | All Roles | 5-Tier NRCES HL7 FHIR R4 Document Bundle Validator & Profile Inspector (`fhir/page.tsx`) |
| `/privacy`, `/terms` | Public | DPDP Act 2023 Privacy Policy Disclosure (`privacy/page.tsx`) & NMC Telehealth Terms (`terms/page.tsx`) |
| `/api/health` | Infra / Docker | Container Readiness JSON Probe Handler (`api/health/route.ts`) |

![Figure 5.1: NIRMAYA Web Portal Landing & Interactive Clinical Slot Booking Snapshot](images/image8.png)

***Figure 5.1: NIRMAYA Web Portal Landing & Interactive Clinical Slot Booking Snapshot***

*Snapshot Detail (Figure 5.1): Demonstrates the public Next.js landing page featuring verified HPR practitioner discovery, ABHA identity display, interactive date/time slot pills, and consent-bound booking triggers.*

![Figure 5.2: 4-Quadrant Multi-Portal UI Architecture & Active Module Surfaces (/patient, /doctor, /lab, /admin, /fhir)](images/image9.png)

***Figure 5.2: 4-Quadrant Multi-Portal UI Architecture & Active Module Surfaces (`/patient`, `/doctor`, `/lab`, `/admin`, `/fhir`)***

*Snapshot Detail (Figure 5.2): Summarizes the role-isolated UI panels across `/patient` (3-tile citizen view), `/doctor` (Express 45s OPD & CDS safety guard), `/lab` (LOINC pathology builder), and `/admin` & `/fhir` (6-tier LGD command center, security shields, and 6-platform comparison matrix).*

## • 5.2. Back-End Representation (Database & Table Snapshots)

The FastAPI backend exposes **`56` endpoint router modules** under `/api/v1`, `/v0.5` (ABDM Gateway callbacks), and `/ws` (WebSockets), supported by **`60` Pydantic schema modules** and **`62` domain services**. Relational persistence spans **`23` SQLAlchemy 2.0 ORM entity classes across `16` model modules** (`16` core tables provisioned through `11` Alembic migrations `0001–0011`), while ABDM sandbox protocol sessions, Curve25519 keys, and rate-limiter telemetry operate in process-local memory stores.

![Figure 5.3: Back-End Relational Database Table Snapshot (Illustrative DDL & Canonical Fixtures from fixtures.py)](images/image10.png)

***Figure 5.3: Back-End Relational Database Table Snapshot (Illustrative DDL & Canonical Fixtures from `backend/app/db/fixtures.py`; production schema assigns `UUID4` primary keys via `UUIDPrimaryKeyMixin`)***

*Database Snapshot Detail (Figure 5.3): Executed against SQLite DDL mirroring `backend/app/models/` and seeded with canonical fixtures from `backend/app/db/fixtures.py`—displaying `7` user accounts across `4` roles (`ADMIN`, `PATIENT`, `DOCTOR`, `LAB`), `3` `patient_profile` records with 14-digit ABHA numbers & `@abdm` handles, `2` `doctor_profile` records with medical council licenses & `@hpr.abdm` IDs, and `1` NABL-accredited `diagnostic_lab_facility` with its `IN-HR-HFR-001234` identifier (displayed with human-readable ID aliases in the snapshot graphic while runtime ORM models assign `UUID4` primary keys via `UUIDPrimaryKeyMixin`).*

**Table 5.2: Persistence Tiers: ORM / Alembic Tables vs. In-Memory Sandbox Stores**

| Persistence Layer | Tables / In-Memory Engines | Operational Responsibility |
| --- | --- | --- |
| Migrated Core SQL Tables (`16` Tables · Alembic `0001–0011`) | `user`, `patient_profile`, `doctor_profile`, `diagnostic_lab_facility`, `doctor_slot`, `appointment`, `clinical_condition`, `clinical_observation`, `soap_note`, `diagnostic_order`, `diagnostic_report`, `medication`, `medication_request`, `medication_dispense`, `administrative_units`, `administrative_officers` | ACID clinical storage, `SELECT FOR UPDATE` slot locks & 6-tier LGD `ltree` hierarchy |
| Additional Governance & Proxy ORM Models (`7` Classes) | `disease_outbreak_records`, `facility_resource_telemetry`, `public_health_directives`, `administrative_delegations`, `delegation_audit_ledger`, `patient_proxy_relationships`, `proxy_audit_logs` | Command-center epidemiological alerts, delegation ledger & DPDP Sec 9 custody auditing (awaiting migration `0012`) |
| In-Memory Sandbox Stores | `AadhaarSessionManager`, `AbdmLinkSessionManager`, `ConsentRegistryStore`, `CryptoSessionStore`, `TransferAuditStore`, `HIURequestStore`, `EdgeSyncService`, `LegacyHisFederationService` | Zero-dependency ABDM M1–M3 flows, Curve25519 handshakes & offline/FDW simulation |

Statistical comparative evaluations across Indian DPI platforms [2], [21], [22], [23] demonstrate how unified FHIR R4 semantics, cryptographic privacy, and rapid clinician workflows distinguish NIRMAYA from single-function registries and commercial cloud silos (Table 5.3; extended with Global EMR & `ltree`/crypto latency benchmarks in `nirmaya-comprehensive-comparative-analysis.md`).

**Table 5.3: 6-Platform Architectural Comparative Benchmark Summary**

| Platform | Architecture Archetype | Score (/10) | Key Differentiator |
| --- | --- | --- | --- |
| **NIRMAYA** | Federated Sovereign DPI Mesh | `9.87` | FHIR R4 + Fidelius E2EE + 45s OPD + LGD `ltree` + DPDP Sec 9 |
| ABDM ABHA App | Gateway-Mediated Reference PHR | `8.58` | Citizen PHR linkage only; no clinician EMR or lab workbench |
| CoWIN | Centralized Scaled Registry | `8.36` | Single-purpose immunization slot & QR credential registry |
| Aarogya Setu | Centralized Govt. Health Client | `7.42` | Read-only citizen health viewer; no offline PHC edge sync |
| eSanjeevani | Hub-and-Spoke Telemedicine | `6.86` | 5–10 min video consultation forms; limited computable FHIR |
| Apollo 24/7 | Commercial Cloud Monolith | `4.93` | Proprietary vendor lock-in & commercial tracking; low portability |

---

# CHAPTER 6. CONCLUSION AND FUTURE SCOPE

## • 6.1. Conclusion

NIRMAYA demonstrates how modern software engineering, formal healthcare standards [3], [27], and applied cryptography [6], [12], [16] unify fragmented medical records into a citizen-sovereign interoperability grid aligned with national health architecture goals [24], [25]. Through `12` forward HL7 FHIR R4 & ABDM transformations, ABDM M1–M3 protocol simulation [2], Fidelius Curve25519 + AES-256-GCM encryption, row-locked appointment scheduling, PostgreSQL `ltree` LGD governance [5], Argon2id Break-The-Glass emergency access, DPDP Act 2023 Section 9 family proxy vaults [4], and UX4G/GIGW 3.0 accessibility [13], [28], the platform establishes a clean blueprint ready for progressive production hardening and pilot evaluation.

## • 6.2. Limitations and Observed Audit Constraints

A complete `789`-file technical audit across the backend, frontend, documentation, and container configuration layers surfaced six concrete engineering constraints that guide Phase 2 production hardening:

- **Simulated External Gateways & Single-Worker RAM Stores:** ABDM M1–M3 gateways, DigiLocker KYC, Legacy HIS (`postgres_fdw`), RS-256/RSA key caches, DoS jails, and Edge Sync ledgers execute against in-memory Python stores (`Table 5.2`) rather than shared Redis/PostgreSQL multi-worker state or live NHA/UIDAI credentials.
- **Database Migration & Cascade Schema Constraints:** While all `11` Alembic migrations execute cleanly on development SQLite, migrations `0008–0010` currently pass integer literals (`"0"`/`"1"`) to `sa.Boolean()` `server_default` (requiring `sa.false()`/`sa.true()` fixes for fresh PostgreSQL provisioning), several clinical FKs apply `ondelete="CASCADE"` instead of statutory `RESTRICT` archival, and `7` governance/proxy ORM tables await follow-up Alembic revision `0012`.
- **Edge Security Perimeter & Developer Auth:** `core/security.py` uses salted SHA-256 hashing (`SECRET_KEY`) for local seeded developer accounts alongside HS256 JWTs, while `frontend/src/middleware.ts` checks client cookie existence rather than verifying signed JWT claims at the Edge; several admin/sandbox API routes also omit strict caller ownership checks.
- **License Metadata Consistency:** Root `package.json` declares `"MIT"` while backend services declare `"Apache-2.0"`, `frontend/package-lock.json` contains transitive `MPL-2.0` (`lightningcss*`), optional `LGPL-3.0-or-later` (`@img/sharp*`), and missing `ux4g-web-components` SPDX license tags requiring unified SBOM attribution.
- **CI Test Path Coupling (`3 / 1,049` Regressions):** `2` container tests in `test_container_runtime.py` depend on repo-root CWD instead of `Path(__file__).resolve().parents[2]`, and `test_release_v1_1_0.py` retains a pinned `'1.1.0'` assertion against active `VERSION = '1.2.0'`.
- **Bilingual Clinical Depth:** Clinical SNOMED-CT and LOINC concept descriptors remain in English per international standards [3], [27] while primary portal navigation supports English/Hindi switching.

## • 6.3. Future Scope: Mass National Implementation Across India’s 6-Layer Health Governance Hierarchy

Transitioning NIRMAYA from an audited single-cluster prototype into a sovereign Digital Public Infrastructure (DPI) spanning India’s **1.4 billion citizens** requires scaling across all six statutory tiers of the Ministry of Panchayati Raj Local Government Directory (`LGD`) (`36` States/UTs, `~100` Administrative Divisions, `785+` Districts, `6,000+` Sub-District/Block offices, and thousands of `Level 0` PHCs, labs, and solo clinics) [2], [5], [24].

### ◦ 6.3.1. Three-Horizon Rollout Roadmap (Prototype to 1.4B Citizen Federation)

- **Horizon 1 — Production Database, ORM & Security Hardening (Immediate Phase 2):** Patch Alembic migrations `0008–0010` to use SQLAlchemy `sa.false()`/`sa.true()` defaults for clean PostgreSQL 16 provisioning, add Alembic revision `0012` for the `7` governance and custody ORM tables (`Table 5.2`), enforce `ondelete="RESTRICT"` clinical retention rules, replace sandbox in-memory Python stores (`Table 5.2`) with Redis Sentinel + Multi-AZ PostgreSQL clusters, bind cryptographic JWT verification (`jose`) at Next.js Edge middleware, and remove unauthenticated demo routes from production builds.
- **Horizon 2 — State & District Command Center Pilots (`Levels 4, 2 & 0`):** Deploy regional PostgreSQL `ltree` read-replicas (`<@` GiST containment) [5] inside pilot State Health Directorates (`Level 4`) and District Chief Medical Officer (`Level 2`) war rooms, connect rural Primary Health Centres (`Level 0`) via `<512 MB` RAM offline SQLite edge appliances (`EdgeSyncService`), and bridge legacy hospital databases (`MySQL`, `Oracle`, `e-Hospital`) using read-only **ISO/IEC 9075-9 `SQL/MED` Foreign Data Wrappers** (`postgres_fdw`) [8] without disruptive ETL migrations.
- **Horizon 3 — Pan-India 6-Tier Federated Sovereign Mesh (`Levels 5 to 0`):** Interconnect Union (`MoHFW`/`NHA`), State, Divisional, District, Block, and Facility tiers with live NHA ABDM M1–M3 gateway certificates [2], UIDAI Aadhaar biometric e-KYC OTP for `@gov.in` / `@nic.in` officers, and HSM-backed chain-of-command transfer revocation (`delegation_service.py`) so administrative authority dynamically shifts whenever medical officers are reassigned.

### ◦ 6.3.2. Tier-by-Tier National Architecture Blueprint (Levels 5 to 0)

**Table 6.1: 6-Tier Indian LGD Mass Implementation Blueprint (Level 5 Union to Level 0 Edge)**

| Administrative Tier & Designation | Territorial Scope & Scale | Future National Capabilities & Hardening | Privacy, Security & SLA Guardrails |
| --- | --- | --- | --- |
| **Level 5: Union / National** (MoHFW, NHA, DGHS) | Countrywide (`india`; `1.4B` Citizens) | Macro ABHA adoption telemetry, IDSP epidemic forecasting, live NHA M1–M3 federated switch [2], root `ML-KEM` [29] key rotation policy | Dual-Plane privacy air-gap; $k$-anonymized ($k \ge 10$) [30] macro heatmaps; zero individual chart access |
| **Level 4: State / Union Territory** (Health Secretary, State ABDM Director) | `36` States/UTs (`india.<state_lgd>`) | State-partitioned PostgreSQL `ltree` shards, NHM bed/budget allocation analytics, HFR facility accreditation workflows, State HSM key custody | Strict state tenant isolation; downward-only authority delegation ledger (`delegation_service.py`) |
| **Level 3: Administrative Division** (Divisional Commissioner, RDDHS) | `~100` Regional Divisions (`4–8` Districts each) | Automated cross-district ICU bed, ventilator, oxygen reserve, and blood-bank rebalancing triggered when utilization exceeds `> 85%` (`command_center_service.py`) | Aggregate census telemetry only; append-only SHA-256 directive & dispatch Merkle logs [17] |
| **Level 2: District / Zilla** (DM / Collector, CMO, DHO) | `785+` Districts (`india.<state>.<district>`) | Master facility & practitioner license enforcement, sub-`2 ms` district outbreak heatmaps, instant access handover on officer transfer | PostgreSQL `ltree` GiST containment [5]; Aadhaar MFA + OWASP ASVS L2 controls [14] |
| **Level 1: Sub-District / Block** (SDM, BMO, THO) | `6,000+` Blocks / Taluks (`india.<state>.<dist>.<block>`) | PHC/CHC maternal immunization & cold-chain surveillance, rapid lab panic-alert dispatch, local rural outbreak containment tracking | Block-scoped TRBAC (`P_in <= P_out`) [19]; DPDP Act 2023 Sec 9 custody verification [4] |
| **Level 0: Edge Facility & Solo Clinic** (PHCs, CHCs, Hospitals, Labs, Practitioners) | `28,000+` PHCs & Private Clinics | Bhashini AI voice-to-SOAP across `22` scheduled languages, inbound `from_fhir_*` R4 bundle ingestion, `SMART-on-FHIR` plugins [9], offline SQLite sync & `SQL/MED` FDW [8] | Fidelius `X25519` [6] + `AES-256-GCM` [16] E2EE, Argon2id emergency BTG [12], Verhoeff `D₅` checks [7] |

### ◦ 6.3.3. Sovereign Cryptography, Privacy & AI Evolution

#### Dual-Plane Privacy Air-Gap with k-Anonymity & DPDP Act 2023 Enforcement

While aggregate epidemiological indices flow upward from `Level 0` facilities through Block (`Level 1`), District (`Level 2`), Division (`Level 3`), State (`Level 4`), and Union (`Level 5`) command centers, future mass deployments will enforce strict disclosure-control thresholds ($k$-anonymity with $k \ge 10$ minimum cell suppression) [30]. This prevents demographic re-identification in sparsely populated rural blocks while preserving the architectural air-gap separating aggregate resource telemetry from confidential HL7 FHIR R4 patient charts under the DPDP Act 2023 [4].

#### Post-Quantum Hybrid Key Encapsulation (FIPS 203 ML-KEM + X25519)

Because longitudinal medical records remain sensitive across a citizen’s entire lifetime, future releases will wrap NIRMAYA’s Fidelius Curve25519 key agreement [6] and HKDF-SHA256 derivation pipeline [15] inside a hybrid post-quantum encapsulation layer compliant with **NIST FIPS 203 (`ML-KEM-768`)** [29]. Combining classical X25519 with lattice-based ML-KEM neutralizes "harvest-now, decrypt-later" threats against encrypted ABDM health information transfers across public networks [20].

#### Vernacular Bhashini AI & Bidirectional Clinical Interoperability

To eliminate urban-rural digital barriers across high-throughput `Level 0` clinics [1], future iterations will embed **Bhashini AI** multilingual speech-to-SOAP transcription supporting `22` Indian Eighth Schedule languages directly inside the Express `45s` OPD pad, paired with bidirectional `from_fhir_*` FHIR R4 resource parsers [3], [27] and extensible `SMART-on-FHIR` [9] decision-support plugins across state hospital networks.

---

# REFERENCES / BIBLIOGRAPHY

[1] V. Patel et al., "Assuring health coverage for all in India," *The Lancet*, vol. 386, no. 10011, pp. 2422–2435, 2015, doi: 10.1016/S0140-6736(15)00955-1.

[2] National Health Authority (NHA), "Ayushman Bharat Digital Mission (ABDM) Health Information Exchange & Consent Manager (HIE-CM) Technical Specifications v0.5," Ministry of Health and Family Welfare, Govt. of India, Tech. Rep. ABDM-TS-05, Nov. 2023.

[3] Health Level Seven International, "Health Level Seven (HL7) Fast Healthcare Interoperability Resources (FHIR) Release 4," ANSI/HL7 Standard R4, 2020. [Online]. Available: https://hl7.org/fhir/R4/

[4] Ministry of Law and Justice, Govt. of India, "The Digital Personal Data Protection Act, 2023," *The Gazette of India*, Extraordinary, Part II, Sec. 1, no. 22, pp. 1–21, Aug. 2023.

[5] O. Bartunov and T. Sigaev, "Hierarchical Data Processing in PostgreSQL Using the ltree Extension," PostgreSQL Global Development Group Technical Reports, 2002.

[6] D. J. Bernstein, "Curve25519: New Diffie-Hellman Speed Records," in *Proc. 9th Int. Conf. Theory Pract. Public-Key Cryptography (PKC 2006)*, Springer-Verlag, pp. 207–228, 2006, doi: 10.1007/11745853_14.

[7] J. Verhoeff, "Error Detecting Decimal Codes," *Mathematical Centre Tracts*, vol. 29, pp. 1–97, Mathematisch Centrum, Amsterdam, 1969.

[8] ISO/IEC, "Information technology -- Database languages -- SQL -- Part 9: Management of External Data (SQL/MED)," ISO/IEC 9075-9:2016, 2016.

[9] J. C. Mandel, D. A. Kreda, K. D. Mandl, I. S. Kohane, and R. B. Ramoni, "SMART on FHIR: A standards-based, interoperable apps platform for electronic health records," *J. Am. Med. Informatics Assoc. (JAMIA)*, vol. 23, no. 5, pp. 899–908, 2016, doi: 10.1093/jamia/ocv189.

[10] C. J. Seebregts et al., "The OpenMRS system: Collaborating to support medical care and research in developing countries," *Int. J. Med. Informatics*, vol. 78, no. 11, pp. 717–729, 2009, doi: 10.1016/j.ijmedinf.2009.06.002.

[11] ThoughtWorks Inc., "Bahmni: An Open-Source Electronic Medical Record and Hospital Management System for Low-Resource Environments," Bahmni Coalition, 2022.

[12] A. Biryukov, D. Dinu, and D. Khovratovich, "Argon2: New Generation of Memory-Hard Functions for Password Hashing and Other Applications," in *Proc. IEEE European Symp. Security and Privacy (EuroS&P)*, pp. 292–302, 2016, doi: 10.1109/EuroSP.2016.31.

[13] Ministry of Electronics and Information Technology (MeitY), "Guidelines for Indian Government Websites (GIGW 3.0): Quality Framework for Digital Public Services," NIC, Govt. of India, Rep. GIGW-2023-V3, 2023.

[14] J. Manico, D. Cuthbert, and A. van der Stock, "OWASP Application Security Verification Standard (ASVS) Version 4.0.3," OWASP Foundation, 2021.

[15] H. Krawczyk and P. Eronen, "HMAC-based Extract-and-Expand Key Derivation Function (HKDF)," IETF RFC 5869, 2010, doi: 10.17487/RFC5869.

[16] M. Dworkin, "Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC," NIST Special Publication SP 800-38D, 2007, doi: 10.6028/NIST.SP.800-38D.

[17] R. C. Merkle, "A Digital Signature Based on a Conventional Encryption Function," in *Proc. CRYPTO ’87*, Springer-Verlag, pp. 369–378, 1987, doi: 10.1007/3-540-48184-2_32.

[18] W. Diffie and M. E. Hellman, "New Directions in Cryptography," *IEEE Trans. Inf. Theory*, vol. 22, no. 6, pp. 644–654, 1976, doi: 10.1109/TIT.1976.1055638.

[19] R. S. Sandhu, E. J. Coyne, H. L. Feinstein, and C. E. Youman, "Role-based access control models," *IEEE Computer*, vol. 29, no. 2, pp. 38–47, 1996, doi: 10.1109/2.485845.

[20] D. Dolev and A. C. Yao, "On the security of public key protocols," *IEEE Trans. Inf. Theory*, vol. 29, no. 2, pp. 198–208, 1983, doi: 10.1109/TIT.1983.1056650.

[21] F. Wilcoxon, "Individual Comparisons by Ranking Methods," *Biometrics Bulletin*, vol. 1, no. 6, pp. 80–83, 1945, doi: 10.2307/3001968.

[22] Student [W. S. Gosset], "The Probable Error of a Mean," *Biometrika*, vol. 6, no. 1, pp. 1–25, 1908, doi: 10.1093/biomet/6.1.1.

[23] J. Cohen, *Statistical Power Analysis for the Behavioral Sciences*, 2nd ed. Hillsdale, NJ, USA: Lawrence Erlbaum Associates, 1988.

[24] Ministry of Health and Family Welfare, Govt. of India, "National Digital Health Blueprint (NDHB)," MoHFW, 2019.

[25] T. D. Gunter and N. P. Terry, "The Emergence of National Electronic Health Record Architectures in the United States and Australia: Models, Costs, and Questions," *J. Med. Internet Res.*, vol. 7, no. 1, e3, 2005, doi: 10.2196/jmir.7.1.e3.

[26] O. Goldreich, *Foundations of Cryptography: Volume 2, Basic Applications*. Cambridge, UK: Cambridge University Press, 2004, doi: 10.1017/CBO9780511721656.

[27] National Resource Centre for EHR Standards (NRCES), "FHIR Implementation Guide for ABDM India Profiles," C-DAC Pune / MoHFW, 2023. [Online]. Available: https://nrces.in/ndhm/fhir/r4/

[28] National Informatics Centre / NeGD, "UX4G: User Experience for Government Design System v3.0.2," MeitY, Govt. of India, 2024.

[29] National Institute of Standards and Technology (NIST), "Module-Lattice-Based Key-Encapsulation Mechanism Standard," Federal Information Processing Standards Publication (FIPS PUB) 203, Aug. 2024, doi: 10.6028/NIST.FIPS.203.

[30] L. Sweeney, "k-anonymity: a model for protecting privacy," *Int. J. Uncertainty, Fuzziness Knowledge-Based Syst.*, vol. 10, no. 5, pp. 557–570, Oct. 2002, doi: 10.1142/S0218488502001648.
