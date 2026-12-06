# Codebase Technical Audit Report: docs/journey/month-2/day-32.md

**Target File**: `docs/journey/month-2/day-32.md`  
**Subsystem**: Phase 4 Docs / Day 32 Digital ABHA Card & QR Verification Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-2/day-32.md` (115 LOC) logs Milestone `07-02` (`October 23, 2026`, 8 micro-commits), delivering `abha_card.py` (`GET /{patient_id}/abha-card`, `POST /verify-abha-qr` using canonical claims + HMAC-SHA256 + `hmac.compare_digest`), `qr.ts`, `DigitalAbhaCard.tsx`, `AbhaCardExportModal.tsx` (CR80 `85.6mm x 54mm` print sheet), `AbhaQrVerificationModal.tsx`, `test_abha_card.py` (`5` tests), and `233/233` passing tests (`63.69s`). No S0–S2 doc blockers exist; minor **S3** security & hygiene debt includes local tree root `e:\nirmaya-side\` (`L36`), personal email (`L114`), unhashed step `8` (`L13`), and presenting symmetric HMAC-SHA256 QR verification (`L72-80`) without Phase 2/3's PKI interoperability & offline JSON bypass caveats.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md:60 ──▶ docs/journey/month-2/day-32.md (`L1-115`)
                           ├── Architecture Tree (`L35-53`, root e:\nirmaya-side\)
                           ├── HMAC-SHA256 Protocol (`L57-80`): claims + compare_digest
                           └── CR80 Print/UX & Tests (`L84-115`): 5 tests, 233/233 pytest
```

### Imports and Exports
- **Journey Entry**: Historical Milestone `07-02` log linked by `docs/SUMMARY.md:60`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Digital ABHA Card & Cryptographic QR Workflow (lines 1–115)**:
   - Maps backend signer & verifier files plus frontend SVG/PNG QR generators (`L36-52`), specifies the 10-field canonical payload and `hmac.compare_digest` check (`L59-80`), details 3D CSS flip & CR80 print layout (`L86-92`), and logs 5 new `test_abha_card.py` passes totaling `233` (`L98-115`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Sanitize Repo Paths & Qualify Symmetric QR Trust Assumptions
- **Requirement**: Replace `e:\nirmaya-side\` (`L36`) with `<repo>/`, strip personal email (`L114`), render Equation `L73` cleanly, and cross-link Phase 2's symmetric-HMAC interoperability note (`abha_card.py`) and Phase 3's client QR key-check bypass finding (`AbhaQrVerificationModal.tsx`).
- **Implementation State**: `L36` leaks Windows directory, `L114` exposes personal email, and `L72-80` omits PKI vs symmetric caveats.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D32-F01` | **S3** | `[DOC]` | `docs/journey/month-2/day-32.md:13,36,72-80,114` | Exposes workstation root `e:\nirmaya-side\` (`L36`) and personal email (`L114`), omits commit SHA (`L13`), and omits symmetric-HMAC vs PKI caveats (`L72-80`). |
| `DOC-JRN-D32-F02` | **S4** | `[DOC]` | `docs/journey/month-2/day-32.md:59-112` | Clear canonical ABHA claim inventory, CR80 geometry specs, and verified `233/233` pytest output. |

---

## Layer E: Unapplied Unified Diff Patches

None required (no S0–S2 findings).
