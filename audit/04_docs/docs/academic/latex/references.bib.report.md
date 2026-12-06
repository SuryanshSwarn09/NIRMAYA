# Codebase Technical Audit Report: docs/academic/latex/references.bib

**Target File**: `docs/academic/latex/references.bib`  
**Subsystem**: Phase 4 Docs / IEEE Manuscript BibTeX Database (`26` Entries)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/academic/latex/references.bib` (251 LOC) provides the 26 BibTeX entries cited in `nirmaya_ieee_manuscript.tex`. One **S2 citation-key & entry-type correctness defect** exists:
1. **Misdated Citation Key `gunter_hie_2014` (`L233-242`) & Non-Standard `@standard` Type (`L21-27`)**: Entry `gunter_hie_2014` (`L233`) specifies `year = {2005}`, `volume = {7}`, `pages = {e3}`, and DOI `10.2196/jmir.7.1.e3`—creating a 9-year discrepancy between its BibTeX key (`2014`) and the actual 2005 JMIR article. Meanwhile, `@standard{hl7_fhir_r4` (`L21`) uses an unrecognized BibTeX entry type under standard `IEEEtran.bst` (which expects `@misc` or `@manual`).

Minor **S3** bibliographic hygiene issues include truncated `and others` author lists (`patel_opd_congestion` at `L2`, `seebregts_openmrs` at `L88`) and classifying the OWASP ASVS specification (`L123`) as `@inproceedings` instead of `@techreport`/`@manual`.

### Architectural Topology & Flow
```text
  nirmaya_ieee_manuscript.tex ──▶ \bibliography{references} (`L1-251`, 26 keys)
                                     ├── Primary Journals & Proceedings (13 entries, DOI-backed)
                                     ├── Standards & Gov Reports (10 entries: NHA, FHIR, DPDP, ISO, GIGW, RFC, NIST)
                                     └── Statistical & Crypto Monographs (3 books: Cohen, Goldreich, Verhoeff)
```

### Imports and Exports
- **BibTeX Catalog**: Linked by `nirmaya_ieee_manuscript.tex:548` and validated by `scripts/validate_ieee_latex.py`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **26-Entry Scholarly Reference Registry (lines 1–251)**:
   - Supplies primary peer-reviewed and standards metadata spanning Lancet India OPD data (`patel_opd_congestion`), NHA ABDM specs (`nha_abdm_2023`), HL7 FHIR R4, DPDP Act 2023, PostgreSQL `ltree`, Curve25519, Verhoeff $D_5$, ISO SQL/MED, SMART on FHIR, OpenMRS/Bahmni, Argon2, GIGW 3.0, OWASP ASVS, HKDF, AES-GCM, Merkle trees, Diffie-Hellman, Sandhu RBAC, Dolev-Yao, Wilcoxon, Student, Cohen, NDHB, JMIR HIE (`gunter_hie_2014`), and Goldreich.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Exact Citation-Key Year Accuracy & IEEEtran Entry Types
- **Requirement**: Rename `gunter_hie_2014` (`L233`) to `gunter_hie_2005` (updating its single citation site in `nirmaya_ieee_manuscript.tex:77`) so citation keys never misstate publication dates, and convert `@standard{hl7_fhir_r4` (`L21`) to `@misc` / `@manual` for clean `IEEEtran.bst` compilation without fallback warnings.
- **Implementation State**: `L233` pairs `_2014` with `year = {2005}`, and `L21` uses `@standard`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-ACAD-BIB-F01` | **S2** | `[DOC]` | `docs/academic/latex/references.bib:21,233-242` | Citation key `gunter_hie_2014` (`L233`) contradicts `year = {2005}` (`L240`, JMIR Vol. 7), and `@standard` (`L21`) is unsupported by standard `IEEEtran.bst`. |
| `DOC-ACAD-BIB-F02` | **S3** | `[DOC]` | `docs/academic/latex/references.bib:2,88,123` | Uses `and others` instead of full co-author lists (`L2, L88`) and types OWASP ASVS (`L123`) as `@inproceedings` instead of `@manual`/`@techreport`. |
| `DOC-ACAD-BIB-F03` | **S4** | `[DOC]` | `docs/academic/latex/references.bib:1-251` | Real, verifiable DOIs and statutory citations matching primary cryptography, database, and Indian health policy literature. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align `gunter_hie_2005` Year Key & Replace `@standard` with `@manual` (`DOC-ACAD-BIB-F01`)
```diff
--- a/docs/academic/latex/references.bib
+++ b/docs/academic/latex/references.bib
@@ -18,7 +18,7 @@
   month       = {Nov}
 }
 
-@standard{hl7_fhir_r4,
+@manual{hl7_fhir_r4,
   title        = {Health Level Seven ({HL7}) Fast Healthcare Interoperability Resources ({FHIR}) Release 4},
   organization = {Health Level Seven International},
   number       = {ANSI/HL7 Standard R4},
@@ -230,7 +230,7 @@
   url         = {https://www.nhp.gov.in/nhpfiles/ndhb.pdf}
 }
 
-@article{gunter_hie_2014,
+@article{gunter_hie_2005,
   author  = {Tracy D. Gunter and Nicolas P. Terry},
   title   = {The Emergence of National Electronic Health Record Architectures in the {United States} and {Australia}: Models, Costs, and Questions},
   journal = {J. Med. Internet Res.},
```
