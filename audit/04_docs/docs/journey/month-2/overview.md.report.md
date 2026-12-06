# Codebase Technical Audit Report: docs/journey/month-2/overview.md

**Target File**: `docs/journey/month-2/overview.md`  
**Subsystem**: Phase 4 Docs / Month 2 Architecture Overview & Weekly Schedule  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-2/overview.md` (70 LOC) introduces Month 2 ("Clinical Data & Observational Engine"), summarizing the prior Month 1 milestone, weekly ASCII architecture roadmap, core clinical standards (SNOMED-CT, ICD-10, LOINC, FHIR R4, ABDM CareContexts), and target engineering KPIs. One **S2 severe roadmap & authentication architecture drift** defect exists:
1. **Stale Pre-Execution Weekly Syllabus & Unimplemented Supabase Claim (`L9, L16, L23-34, L40-46`)**: `L9` claims Month 1 delivered **`Supabase RBAC authentication`** (whereas NIRMAYA uses custom FastAPI JWT + PBKDF2/OTP auth with zero Supabase runtime integration). Furthermore, the entire ASCII diagram (`L23-34`) and roadmap table (`L40-46`) reflect an abandoned early Month-2 plan (**Week 6 = Vitals, Week 7 = SOAP/Labs, Week 8 = ABDM M2/`FIDELIUS`**) that directly contradicts actual delivered Months 2 and 3 (**Week 5** = Conditions/Vitals/SOAP/Labs, **Week 6** = Medications/e-Rx/CDS/Dispense, **Week 7** = Patient Vault/ABHA Card, **Week 8** = Clinician EMR/PACS, with ABDM M1–M3 & FIDELIUS delivered in Month 3).

**S3** issues cover raw `$\rightarrow$` TeX arrows (`L42`) and an overstated `"200+ (10+ commits/day)"` commit target (`L66`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-2/overview.md (`L1-70`)
                        ├── Auth Drift (`L9`): Claims Supabase RBAC authentication
                        ├── Schedule Drift (`L16, L23-46`): Maps W6-W8 to Vitals/SOAP/ABDM-M2 instead of Rx/Vault/EMR
                        └── Standards (`L49-70`): SNOMED-CT, ICD-10, LOINC, FHIR R4, Cal.com targets
```

### Imports and Exports
- **Month-2 Opener**: Month 2 overview page linked by `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Month 2 Architectural Vision & Weekly Plan (lines 1–70)**:
   - Frames Month 2's transition to clinical workflows (`L7-16`), draws an ASCII 4-week pipeline (`L18-34`), lists weekly deliverables (`L40-46`), enumerates 5 ontology URI specifications (`L51-60`), and sets commit/test/Alembic/release KPIs (`L64-70`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Overview Roadmap Must Synchronize with Delivered Month 2 Modules
- **Requirement**: Replace the stale `Supabase RBAC authentication` claim (`L9`) with native FastAPI JWT RBAC, and synchronize Weeks 5–8 (`L16, L23-46`) with actual Week 5–8 outcomes (while marking ABDM M1–M3 & `FIDELIUS` as Month 3 scope).
- **Implementation State**: `L9, L16, L23-46` retain an obsolete syllabus that conflicts with every retrospective (`week-5-review.md`–`week-8-review.md` and `month-2-retrospective.md`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-M2O-F01` | **S2** | `[DOC]` | `docs/journey/month-2/overview.md:9,16,23-34,40-46` | Claims Month 1 delivered non-existent `Supabase RBAC authentication` (`L9`) and maps Month 2 Weeks 6–8 to Observations, SOAP/Labs, and ABDM M2/`FIDELIUS` (`L16, L23-46`), contradicting actual delivered Weeks 5–8 (Observational Core, Medications/Pharmacy, Patient Vault, Clinician EMR/PACS) and Month 3 ABDM delivery. |
| `DOC-JRN-M2O-F02` | **S3** | `[DOC]` | `docs/journey/month-2/overview.md:42,66` | Uses raw TeX `$\rightarrow$` in markdown table (`L42`) and cites unattained `10+ commits/day (200+)` target (`L66`). |
| `DOC-JRN-M2O-F03` | **S4** | `[DOC]` | `docs/journey/month-2/overview.md:49-60,67-70` | Clear ontology URI summary (SNOMED-CT, ICD-10, LOINC, FHIR R4) and Alembic/Cal.com release targets (`v0.2.0`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align Authentication Architecture & Actual Week 5–8 Schedule (`DOC-JRN-M2O-F01`, `DOC-JRN-M2O-F02`)
```diff
--- a/docs/journey/month-2/overview.md
+++ b/docs/journey/month-2/overview.md
@@ -1,4 +1,4 @@
 # Month 2: Clinical Data & Observational Engine
 
-**Milestone Target:** Transition NIRMAYA from foundational scheduling and identity into a high-fidelity Clinical Information System (CIS) and Electronic Health Record (EHR) core. Month 2 implements longitudinal patient health records, SNOMED-CT / ICD-10 problem lists, LOINC observational telemetry, structured SOAP clinical notes, diagnostic lab requisitions, and ABDM Milestone 2 data exchange workflows.
+**Milestone Target:** Transition NIRMAYA from foundational scheduling and identity into a high-fidelity Clinical Information System (CIS) and Electronic Health Record (EHR) core. Month 2 implements longitudinal patient health records, SNOMED-CT / ICD-10 problem lists, LOINC observational telemetry, structured SOAP clinical notes, diagnostic lab requisitions, outpatient e-Prescriptions/pharmacy dispensing, patient ABHA vault, and clinician EMR workspace.
 
 ---
 
 ## 1. Month 2 Architectural Vision
 
-Month 1 successfully established the monorepo foundation, Supabase RBAC authentication, transactional appointment scheduling with ACID row-locking, and HL7 FHIR R4 Encounter bundle export (Milestone v0.1.0).
+Month 1 successfully established the monorepo foundation, native FastAPI JWT RBAC authentication, transactional appointment scheduling with ACID row-locking, and HL7 FHIR R4 Encounter bundle export (Milestone v0.1.0).
 
 Month 2 elevates NIRMAYA to handle the clinical core of healthcare delivery:
 - **Longitudinal Clinical Problem Lists:** Tracking patient medical conditions across acute, chronic, and resolved states with international standard ontologies (SNOMED-CT and ICD-10).
 - **Observational Telemetry Engine:** Ingestion, validation, and historical graphing of vital signs, biometric observations, and laboratory test panels mapped to LOINC codes.
 - **Structured SOAP Clinical Documentation:** Enabling clinicians to record Subjective, Objective, Assessment, and Plan notes with direct linkage to problem lists and diagnostic orders.
 - **Diagnostic Gateway & Lab Requisition:** Clinician-to-diagnostic center requisition workflows (`ServiceRequest`), accession tracking, and digital report delivery (`DiagnosticReport`).
-- **ABDM Milestone 2 Interoperability:** Secure patient health record discovery, consent artifact management, and encrypted data transfer protocols (`FIDELIUS` encryption) linking clinical encounters to Ayushman Bharat Health Accounts (ABHA).
+- **Medications, Patient Vault & Clinician EMR:** Normalized e-Prescribing (`MedicationRequest`), CDS DDI guardrails, pharmacy `MedicationDispense`, Patient ABHA/Vitals Vault, and Clinician EMR with PACS viewer (`FIDELIUS` and ABDM M1–M3 execute in Month 3).
 
 ```
 +-----------------------------------------------------------------------------------+
 |                           MONTH 2 CLINICAL DATA ENGINE                            |
 +-----------------------------------------------------------------------------------+
 |                                                                                   |
-|  [ Week 5: Problem Lists ]  --->  [ Week 6: Observations & Vitals ]               |
-|  * SNOMED-CT / ICD-10             * LOINC Coded Vitals (BP, HR, SpO2)             |
-|  * Condition Lifecycle            * Reference Ranges & Critical Flags             |
-|  * FHIR R4 Condition Engine       * FHIR R4 Observation Transformers              |
+|  [ Week 5: Observational Core ] -> [ Week 6: Medications & Pharmacy ]             |
+|  * Conditions, Vitals & SOAP      * RxNorm/WHO-ATC Formulary & e-Rx               |
+|  * Diagnostic Orders & Reports    * CDS Safety Engine & MedicationDispense        |
+|  * FHIR R4 Transformers           * Closed-Loop Outpatient Rx Workflow            |
 |                                                                                   |
-|  [ Week 7: SOAP & Labs ]   --->  [ Week 8: ABDM M2 & v0.2.0 ]                    |
-|  * Structured SOAP Notes          * Consent Request & Health Data Push/Pull       |
-|  * Lab Order Requisitions         * FIDELIUS E2E Encryption Engine                |
-|  * Diagnostic Reports             * Month 2 Full Verification & v0.2.0 Release    |
+|  [ Week 7: Patient Health Vault ] -> [ Week 8: Clinician EMR & v0.2.0 ]           |
+|  * Digital ABHA Card & HMAC QR    * Clinician Queue & SOAP Authoring Pad          |
+|  * Problem List & BP Recharts     * Formulary Search, PACS Viewer & v0.2.0        |
+|  * Telemed Pre-Flight Checks      * Month 2 Full Verification (256 tests)         |
 |                                                                                   |
 +-----------------------------------------------------------------------------------+
 ```
@@ -39,10 +39,10 @@
 
 | Week | Title & Focus | Days | Key Deliverables & Interoperability |
 |---|---|---|---|
-| **Week 5** | Clinical Problem Lists & Diagnostic Encounters | Days 21–25 | `ClinicalCondition` entity, SNOMED-CT / ICD-10 codings, status lifecycles (`active` $\rightarrow$ `resolved`), Alembic migration `0004_conditions_schema`, FHIR R4 `Condition` transformer, REST endpoints, and test suite. |
-| **Week 6** | Vital Signs, Clinical Observations & LOINC Panels | Days 26–30 | `ClinicalObservation` model, LOINC / SNOMED vitals engine (BP, HR, SpO2, BMI), value validation & flags, FHIR `Observation` schemas, and patient longitudinal telemetry. |
-| **Week 7** | Structured SOAP Clinical Notes & Lab Workflows | Days 31–35 | Subjective, Objective, Assessment, Plan (SOAP) clinical encounter documentation, chief complaints, lab requisition workflows (`ServiceRequest`), and diagnostic results. |
-| **Week 8** | ABDM Milestone 2 Interoperability & Month 2 Close | Days 36–40 | ABDM M2 consent artifact validation, CareContext discovery, encrypted data transfer (`FIDELIUS`), full-suite verification, and Milestone `v0.2.0` release. |
+| **Week 5** | Clinical Observational Data Engine | Days 21–25 | `ClinicalCondition`, `ClinicalObservation`, `SoapClinicalNote`, `DiagnosticOrder`/`DiagnosticReport`, migrations `0004`–`0007`, FHIR R4 transformers (`active` → `resolved`). |
+| **Week 6** | Medication Management & Pharmacy Fulfillment | Days 26–30 | Normalized formulary (`0008`), e-Rx `MedicationRequest` (`0009`), CDS safety engine, pharmacy `MedicationDispense` (`0010`), and UI alerts/modals. |
+| **Week 7** | Patient Self-Sovereign Health Vault | Days 31–35 | `/patient` vault refactor, Digital ABHA Card & HMAC QR verification, Problem List UI, Recharts BP telemetry, and Telemedicine readiness modal. |
+| **Week 8** | Clinician EMR Workspace & Month 2 Close | Days 36–40 | Clinician Queue, LOINC SOAP Authoring Pad, Formulary e-Rx search, PACS DICOM viewer, 256-test E2E suite, and Milestone `v0.2.0` release. |
```
