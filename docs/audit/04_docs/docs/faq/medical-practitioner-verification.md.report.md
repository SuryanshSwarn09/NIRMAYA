# Codebase Technical Audit Report: docs/faq/medical-practitioner-verification.md

**Target File**: `docs/faq/medical-practitioner-verification.md`  
**Subsystem**: Phase 4 Docs / Clinician Licensing & HPR Trust Pipeline FAQ  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/faq/medical-practitioner-verification.md` (174 LOC) explains NIRMAYA's intended 5-layer clinician verification architecture spanning JWT RBAC guards (`require_doctor`), `DoctorProfile` NMC/State Medical Council unique registration columns, `@hpr.abdm` pattern constraints, contextual FastAPI dependencies, and FHIR `Practitioner` + SHA-256 signing. One **S2 portability & security-guarantee drift defect** exists:
1. **Workstation `file:///` Links & Unqualified Sandbox HPR Attestation (`L62, L147, L150, L158`)**: `L62` and `L147` embed Windows machine URIs (`file:///e:/nirmaya-side/backend/app/models/doctor.py` and `.../medication_request.py`) that fail outside the author's machine. Meanwhile, `L150` and `L158` assert live ABDM HPR sandbox directory cross-referencing and strict post-signature immutability, whereas Phase 2/3 audits revealed simulated catch-fallback HPR verification (`HprOnboardingCard`), cross-clinician IDORs (`medication_requests.py`), and client-forged credentials (`/register`).

Minor **S3** debt arises from embedding personal author email (`L5`) and duplicating inline Python schema/dependency snippets (`L53-56, L83-91`) that can silently drift from `backend/app/schemas/doctor.py`.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md:172 ──▶ docs/faq/medical-practitioner-verification.md (`L1-174`)
                            ├── 5-Layer Pipeline Diagram (`L20-37`)
                            ├── Layers 1..5 Breakdown (`L43-150`): file:/// links at L62, L147
                            └── Threat Matrix (`L154-162`): claims HPR directory check & cross-doctor block
```

### Imports and Exports
- **Code Links Broken Externally**: `backend/app/models/doctor.py` (`L62`), `backend/app/models/medication_request.py` (`L147`) via `file:///e:/nirmaya-side/...`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **5-Layer Physician Verification Walkthrough (lines 1–174)**:
   - Details bearer-token `UserRole.DOCTOR` enforcement (`L43-56`), PostgreSQL uniqueness on `registration_number` (`L60-72`), `@hpr.abdm` regex validation (`L76-93`), route-level dependency guards (`L97-108`), FHIR `Practitioner` + SHA-256 signing (`L111-150`), and the 5-row Threat Matrix (`L154-162`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Repo-Relative Source Links & Honest Sandbox Verification Boundaries
- **Requirement**: Convert `file:///e:/nirmaya-side/...` URIs (`L62, L147`) to GitBook/GitHub-compatible relative paths (`../../backend/app/models/...`) and note that `@hpr.abdm` lookup uses simulated sandbox directories rather than live NHA HPR production APIs (and remains subject to Phase 2/3 RBAC remediation).
- **Implementation State**: `L62, L147` hardcodes Windows URIs, and `L158` implies external ABDM HPR cross-referencing.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-FAQ-DOCV-F01` | **S2** | `[DOC]` | `docs/faq/medical-practitioner-verification.md:62,147,158` | Embeds local `file:///e:/nirmaya-side/...` links (`L62, L147`) and claims live ABDM HPR cross-referencing (`L158`) without noting simulated sandbox behavior or pending RBAC hardening. |
| `DOC-FAQ-DOCV-F02` | **S3** | `[DOC]` | `docs/faq/medical-practitioner-verification.md:5,53-56,83-91` | Embeds personal email (`L5`) and raw pasted Python schema excerpts (`L83-91`) without automatic sync against `backend/app/schemas/doctor.py`. |
| `DOC-FAQ-DOCV-F03` | **S4** | `[DOC]` | `docs/faq/medical-practitioner-verification.md:18-37,115-144` | Clean 5-layer trust boundary diagram and valid FHIR R4 `Practitioner` JSON example matching NMC Act 2019 context. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace Local `file:///` URIs & Clarify Simulated HPR Sandbox Lookup (`DOC-FAQ-DOCV-F01`)
```diff
--- a/docs/faq/medical-practitioner-verification.md
+++ b/docs/faq/medical-practitioner-verification.md
@@ -59,7 +59,7 @@
 
 ### Layer 2: Statutory Medical Council Licensing & Registration
 
-A user with the `DOCTOR` role cannot practice without an associated [DoctorProfile](file:///e:/nirmaya-side/backend/app/models/doctor.py) record containing statutory credentials:
+A user with the `DOCTOR` role cannot practice without an associated [`DoctorProfile`](../../backend/app/models/doctor.py) record containing statutory credentials:
@@ -144,7 +144,7 @@
    ```
 
 2. **Deterministic SHA-256 Digital Signatures:**  
-   - Every e-prescription ([MedicationRequest](file:///e:/nirmaya-side/backend/app/models/medication_request.py)) and SOAP note undergoes electronic signing before transmission.
+   - Every e-prescription ([`MedicationRequest`](../../backend/app/models/medication_request.py)) and SOAP note undergoes electronic signing before transmission.
@@ -155,5 +155,5 @@
 
 | Threat Scenario | Attack Vector | NIRMAYA Countermeasure |
 |---|---|---|
-| **Imposter Practitioner** | User registers as a doctor using fabricated credentials | Unique constraints on `registration_number` and format validation on `hpr_id` cross-referenced with ABDM sandbox directory. |
+| **Imposter Practitioner** | User registers as a doctor using fabricated credentials | Unique DB constraints on `registration_number` and regex validation on `hpr_id`, backed by simulated ABDM sandbox lookup (live NHA HPR API attestation pending production onboarding). |
```
