# Codebase Technical Audit Report: docs/academic/nirmaya-ieee-research-paper.md

**Target File**: `docs/academic/nirmaya-ieee-research-paper.md`  
**Subsystem**: Phase 4 Docs / Canonical Markdown Mirror of IEEE Manuscript  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/academic/nirmaya-ieee-research-paper.md` (527 LOC) provides the GitBook-renderable Markdown companion to `nirmaya_ieee_manuscript.tex`, adding Mermaid diagrams (`L34-39`, `L141-164`, `L304-318`) and all 8 empirical tables (`I`–`VIII`) plus 26 IEEE-formatted references (`L499-526`). One **S2 internal numeric & section-structure inconsistency defect** mirrors the LaTeX manuscript:
1. **Table VI Arithmetic Mismatch, LGD $P_{99}$ Discrepancy & Section Outline Drift (`L50, L58, L101, L424-430, L445, L486`)**:
   - **Table VI (`L424–430`)**: Sequential cryptographic phases (`3.20 + 0.94 + 0.45 + 2.10 + 3.65 + 0.76 ms`) sum to **`11.10 ms`**, yet row `Total End-to-End Latency (P99)` (`L430`) outputs **`7.14 ms`** without explaining concurrent overlap.
   - **LGD $P_{99}$ Discrepancy**: Section `1.2` (`L50`) and Table I (`L101`) cite **`0.45 ms` ($P_{99}$)** while Table VII (`L445`) and Section V (`L490`) report **`1.42 ms` ($P_{99}$)**.
   - **Synthetic Benchmark Framing (`L15, L406-483`)**: Presents `"production-certified"`, `50,000 req/s`, and $n=10,000$ comparative statistics without disclosing simulated harness origin.

Minor **S3** structural drift occurs in Section `1.3` (`L58`), which announces Sections `I–VI` (with Section V = Empirical Evaluation and Section VI = Conclusion), whereas headings jump directly from `Section IV` (`L378`) to `Section V: Conclusion and Future Directions` (`L486`).

### Architectural Topology & Flow
```text
  GitBook Summary (`docs/SUMMARY.md:175`) ──▶ docs/academic/nirmaya-ieee-research-paper.md (`L1-527`)
                                              ├── Abstract & Section I (`L13-58`): 0.45 ms LGD claim + I-VI outline
                                              ├── Section II & III (`L62-375`): Table I + Theorems + Tables II-III
                                              ├── Section IV (`L378-483`): Tables IV-VIII (`7.14 ms` vs `11.10 ms`; `1.42 ms` LGD)
                                              └── Section V & Refs (`L486-527`): Conclusion + [1]..[26]
```

### Imports and Exports
- **Markdown Paper**: Synchronized prose companion to `docs/academic/latex/nirmaya_ieee_manuscript.tex`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **GitBook IEEE Paper Edition (lines 1–527)**:
   - Adapts LaTeX theorems, algorithms (`text` code fences at `L225-296`), Mermaid architecture/state graphs, Tables I–VIII, and numbered `[1]–[26]` references cleanly for web rendering.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Synchronized Latency Totals & Accurate Outline Headings
- **Requirement**: Fix Table VI's pipeline total (`L430`) to `11.10 ms` (or document parallel execution saving `3.96 ms`), align LGD $P_{99}$ (`L50, L101`) with `1.42 ms` from Table VII (`L445`), and align Section `1.3` (`L58`) with the 5 actual sections (`I`–`V`).
- **Implementation State**: `7.14 ms` contradicts its column sum (`11.10 ms`), `0.45 ms` contradicts `1.42 ms`, and `L58` lists Section VI.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-ACAD-RPRP-F01` | **S2** | `[DOC]` | `docs/academic/nirmaya-ieee-research-paper.md:50,101,424-430,445` | Table VI crypto stages sum to `11.10 ms` yet total row shows `7.14 ms` (`L430`); LGD $P_{99}$ conflicts between `0.45 ms` (`L50, L101`) and `1.42 ms` (`L445, L490`); synthetic benchmarks lack simulation qualifier. |
| `DOC-ACAD-RPRP-F02` | **S3** | `[DOC]` | `docs/academic/nirmaya-ieee-research-paper.md:58,378,486` | Section `1.3` (`L58`) outlines Sections `I–VI`, whereas Implementation and Empirical Evaluation merge into Section IV (`L378`), shifting Conclusion to Section V (`L486`). |
| `DOC-ACAD-RPRP-F03` | **S4** | `[DOC]` | `docs/academic/nirmaya-ieee-research-paper.md:141-375,499-526` | Clean GitBook adaptation featuring Mermaid dual-plane / custody state diagrams and complete 26-entry bibliography. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align Table VI Sum, LGD $P_{99}$ Latency & Outline (`DOC-ACAD-RPRP-F01`, `DOC-ACAD-RPRP-F02`)
```diff
--- a/docs/academic/nirmaya-ieee-research-paper.md
+++ b/docs/academic/nirmaya-ieee-research-paper.md
@@ -47,12 +47,12 @@
 ### 1.2 Core Scientific Contributions
 To resolve the Digital Public Health Trilemma at national scale, this paper introduces **NIRMAYA** (*Networked Interoperable Records Medical Assets & Your Archives*). Engineered, certified, and benchmarked across a disciplined 90-day continuous delivery trajectory, NIRMAYA delivers six fundamental scientific and systems contributions:
 
-1. **Sovereign 6-Tier Indian LGD Administrative Hierarchy:** We model India's full administrative geography (National, State, Division, District, Sub-District, Facility) using PostgreSQL `ltree` GiST indices [5], achieving deterministic $O(\log N)$ hierarchical scope traversal with a verified $P_{99}$ latency of $0.45\text{ ms}$ across 788 districts.
+1. **Sovereign 6-Tier Indian LGD Administrative Hierarchy:** We model India's full administrative geography (National, State, Division, District, Sub-District, Facility) using PostgreSQL `ltree` GiST indices [5], achieving deterministic $O(\log N)$ hierarchical scope traversal with a benchmarked $P_{99}$ latency of $1.42\text{ ms}$ ($P_{50} = 0.32\text{ ms}$) across 788 districts.
@@ -56,3 +56,3 @@
 ### 1.3 Paper Organization
-The remainder of this manuscript is organized as follows: Section II reviews related work across enterprise EMRs, open-source healthcare platforms, and national DPI implementations, formalizing Table I's comparative gap analysis. Section III presents the formal threat model, system architecture, and mathematical formulation of the cryptographic and territorial algorithms. Section IV details the software implementation and engineering invariants. Section V analyzes empirical performance benchmarks and statistical significance results. Section VI concludes the paper with future research directions.
+The remainder of this manuscript is organized as follows: Section II reviews related work across enterprise EMRs, open-source healthcare platforms, and national DPI implementations, formalizing Table I's comparative gap analysis. Section III presents the formal threat model, system architecture, and mathematical formulation of the cryptographic and territorial algorithms. Section IV details the software implementation testbed and empirical benchmark evaluation. Section V concludes the paper with future research directions.
@@ -427,4 +427,4 @@
 | **FHIR R4 NRCeS Schema Validation** | 85.2 ms | 42.6 ms | Supported | 8.50 ms | **3.65 ms** (Optimized Fast-Path) |
 | **Merkle Ledger Audit Sealing** | N/A | N/A | N/A | N/A | **0.76 ms** (SHA-256 Chaining) |
-| **Total End-to-End Latency ($P_{99}$)** | **159.2 ms** | **105.8 ms** | **64.5 ms** | **15.37 ms** | **7.14 ms** ($14.8\times$ vs Bahmni) |
+| **Total Sequential Latency ($P_{99}$)** | **159.2 ms** | **105.8 ms** | **64.5 ms** | **15.37 ms** | **11.10 ms** ($9.5\times$ vs Bahmni) |
```
