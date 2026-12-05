# Codebase Technical Audit Report: src/app/terms/page.tsx

**Target File**: `frontend/src/app/terms/page.tsx`  
**Subsystem**: Frontend App Router / Platform Terms of Service & Clinical Software Charter  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/terms/page.tsx` (186 LOC) is a clean Next.js Server Component rendering NIRMAYA's Terms of Service (`TermsAndConditionsPage`), exporting static `metadata` and outlining NMC Telemedicine Practice Guidelines alignment, HPR/HFR provider responsibilities under the Drugs and Cosmetics Act 1940 & IT Act 2000 Section 5, medical practice disclaimer, emergency hotline escalation (`1075 / 112`), and Indian governing law (New Delhi jurisdiction). No security or runtime defects exist; 8 imported UI/icon symbols are unused and should be pruned.

### Architectural Topology & Flow
```text
  [ /terms ] (RSC Server Component)
       └── TermsAndConditionsPage
              ├── Return Link (/) + Statutory Header
              ├── Medical Practice Disclaimer Callout
              ├── Sections 01..06 (Acceptance, HPR, NABL/SHA-256, Acceptable Use, Liability, Law)
              └── Footer Cross-Link (/privacy)
```

### Imports and Exports
- **External Imports**: `React`, `next/link`, 8 icons from `lucide-react` (`FileText`, `Stethoscope`, `ShieldAlert`, `CheckCircle2` unused).
- **Internal Imports**: `@/components/ui` (`Badge` used; `Button`, `Card`, `CardTitle`, `CardDescription` unused).
- **Exposed Exports**: `metadata`, `export default function TermsAndConditionsPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Metadata & Critical Disclaimer (lines 15–71)**:
   - Configures document metadata and renders an amber alert emphasizing that NIRMAYA facilitates interoperable records exchange and scheduling rather than providing medical advice or clinical diagnoses.
2. **Governance & Jurisdiction Clauses (lines 73–186)**:
   - Details HPR clinician responsibilities, HFR/NABL laboratory integrity commitments (SHA-256 chain of custody), acceptable-use limits against unauthorized API scanning, emergency `1075 / 112` escalation, and `/privacy` footer link.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Zero Dead Barrel Imports in Legal Server Routes
- **Requirement**: Static documentation routes should only import rendered symbols so barrel bundles (`@/components/ui`) do not drag unnecessary component modules into SSR compilation graphs.
- **Implementation State**: Lines 3–13 import `Button`, `Card`, `CardTitle`, `CardDescription`, `FileText`, `Stethoscope`, `ShieldAlert`, and `CheckCircle2`, none of which appear in JSX.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-TERMS-F01` | **S3** | `[QUAL]` | `terms/page.tsx:3-13` | Imports 8 unused symbols (`Button`, `Card`, `CardTitle`, `CardDescription`, `FileText`, `Stethoscope`, `ShieldAlert`, `CheckCircle2`). |
| `FE-APP-TERMS-F02` | **S4** | `[DOC]` | `terms/page.tsx:56-171` | Thorough clinical liability disclaimer (NMC guidelines, Drugs and Cosmetics Act Schedule L-1/H/H1, IT Act Sec 5, helpline `1075 / 112`) with hardcoded `October 24, 2026` effective date. |

---

## Layer E: Unapplied Unified Diff Patches

*No S0–S2 defects identified; S3 cleanup prescription:* prune unused `Button, Card, CardTitle, CardDescription` on line 3 and `FileText, Stethoscope, ShieldAlert, CheckCircle2` on lines 5–9.
