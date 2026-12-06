# Codebase Technical Audit Report: docs/academic/latex/nirmaya_ieee_manuscript.tex

**Target File**: `docs/academic/latex/nirmaya_ieee_manuscript.tex`  
**Subsystem**: Phase 4 Docs / Camera-Ready IEEE Transactions LaTeX Manuscript  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/academic/latex/nirmaya_ieee_manuscript.tex` (551 LOC) typesets the two-column `IEEEtran` capstone research manuscript across Introduction (`Section I`), Related Work (`Section II`), Threat Model / Dual-Plane / 3-Tier Multi-Tenancy / Math Formulations / 3 Algorithms / Trace & Notation Tables (`Section III`), Empirical Evaluation (`Section IV`), and Conclusion (`Section V`). One **S2 internal mathematical & metric consistency defect** exists:
1. **Table VI Latency Sum Contradiction, LGD $P_{99}$ Mismatch & Unqualified Harness Claims (`L30, L62, L390-391, L459-466, L488, L520-535`)**:
   - In **Table VI (`L459–466`)**, the sequential crypto pipeline stages (`3.20 + 0.94 + 0.45 + 2.10 + 3.65 + 0.76 ms`) sum to **`11.10 ms`**, yet row `Total End-to-End Pipeline Latency (P99)` (`L466`) reports **`7.14 ms`** (`3.96 ms` below component sum without parallelization notes).
   - **LGD Traversal $P_{99}$ Contradiction**: Intro contribution #1 (`L62`) and Table I (`L121`) state **`0.45 ms` ($P_{99}$)**, whereas Table VII (`L488`) and Section V Conclusion (`L543`) state **`1.42 ms` ($P_{99}$)** (nearly $3.2\times$ apart).
   - **Testbed & Baseline Contradictions**: `L30` claims `"production-certified ... 981-test ... 100% compliance with OWASP ASVS Level 2"` while ignoring Phase 2/3 findings on `main`; Table IV (`L390–391`) specifies `4x 8 vCPU AMD EPYC` / `Intel Celeron N5105` whereas `RELEASE_NOTES_v1.2.0:66` claims `64 vCPU` / `Raspberry Pi 4`; and synthetic benchmark generator metrics (`benchmark_service.py`, `monograph_service.py`) are reported without simulation/harness caveats.

Minor **S3** structural drift occurs in Paper Organization (`L71`), which promises `Section IV` (Implementation), `Section V` (Evaluation), and `Section VI` (Conclusion), whereas actual `\section{}` headers merge Implementation and Evaluation into `Section IV` (`L398`) and label Conclusion as `Section V` (`L539`).

### Architectural Topology & Flow
```text
  nirmaya_ieee_manuscript.tex (`L1-551`)
    ├── Frontmatter & Abstract (`L1-37`): IEEEtran twocolumn, 981 tests, ASVS claim
    ├── Section I & II (`L39-136`): Trilemma + Contributions (`0.45 ms` LGD) + Table I
    ├── Section III (`L138-396`): Theorems + Algs 1-3 + Proxy FSM + Tables II-III
    ├── Section IV (`L398-537`): Testbed + Table V (50k) + Table VI (`7.14 ms` vs `11.10 ms`) + Table VII (`1.42 ms`) + Table VIII
    └── Section V (`L539-551`): Conclusion (promised as Section VI in L71)
```

### Imports and Exports
- **LaTeX Dependencies**: `cite`, `amsmath`, `amssymb`, `amsfonts`, `algorithmic`, `algorithm`, `graphicx`, `booktabs`, `multirow`, `url`, `tabularx`, `microtype`, bibliography `references`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **IEEE Transactions Two-Column Manuscript (lines 1–551)**:
   - Typesets abstract and 10 IEEE keywords (`L29–35`), frames the Digital Public Health Trilemma and 3-Tier Solo Doctor spectrum (`L48–178`), formalizes Verhoeff $D_5$, Curve25519, HKDF-SHA256, AES-GCM, and Merkle audit equations (`L191–228`), includes 3 pseudocode algorithms (`L234–345`), tabulates experimental performance across Tables IV–VIII (`L386–535`), and closes with post-quantum ML-KEM / SMART-on-FHIR directions (`L545–548`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Quantitative Parity Across Abstract, Intro, Tables & Section Roadmap
- **Requirement**: Reconcile Table VI (`L459–466`) latency sum (`11.10 ms` sequential sum vs `7.14 ms` pipelined/non-blocking total), synchronize LGD `ltree` $P_{99}$ across `L62`, `L121`, `L488`, and `L543` (`1.42 ms` vs `0.45 ms`), fix Section Organization (`L71`) to match the 5 sections present (`I`–`V`), and label test-harness vs live clinical baselines honestly.
- **Implementation State**: Component sum equals `11.10 ms` vs printed `7.14 ms`, LGD $P_{99}$ conflicts (`0.45 ms` vs `1.42 ms`), and `L71` promises a nonexistent Section VI.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-ACAD-TEX-F01` | **S2** | `[DOC]` | `docs/academic/latex/nirmaya_ieee_manuscript.tex:62,121,459-466,488` | Table VI pipeline phases sum to `11.10 ms` yet total row prints `7.14 ms` (`L466`); Intro/Table I report LGD $P_{99} = 0.45\text{ ms}$ (`L62, L121`) while Table VII/Conclusion report `1.42 ms` (`L488, L543`); unqualified synthetic/testbed benchmarks. |
| `DOC-ACAD-TEX-F02` | **S3** | `[DOC]` | `docs/academic/latex/nirmaya_ieee_manuscript.tex:21,71,398,539` | Section outline (`L71`) describes Sections I–VI while Section IV & V were merged (`L398`), leaving Conclusion at Section V (`L539`); personal email embedded in `\thanks` (`L21`). |
| `DOC-ACAD-TEX-F03` | **S4** | `[DOC]` | `docs/academic/latex/nirmaya_ieee_manuscript.tex:1-551` | Complete `IEEEtran` LaTeX formatting with rigorous notation tables (`Tables II–III`), typeset algorithms (`Algorithms 1–3`), and `references.bib` linkage. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reconcile Table VI Pipeline Sum, LGD $P_{99}$ Latency & Section Outline (`DOC-ACAD-TEX-F01`, `DOC-ACAD-TEX-F02`)
```diff
--- a/docs/academic/latex/nirmaya_ieee_manuscript.tex
+++ b/docs/academic/latex/nirmaya_ieee_manuscript.tex
@@ -59,7 +59,7 @@
 To resolve the Digital Public Health Trilemma at national scale, this paper introduces \textbf{NIRMAYA} (\emph{Networked Interoperable Records Medical Assets \& Your Archives}). Engineered, certified, and benchmarked across a disciplined 90-day continuous delivery trajectory, NIRMAYA delivers six fundamental scientific and systems contributions:
 
 \begin{enumerate}
-    \item \textbf{Sovereign 6-Tier Indian LGD Administrative Hierarchy:} We model India's full administrative geography (National, State, Division, District, Sub-District, Facility) using PostgreSQL \texttt{ltree} GiST indices~\cite{bartunov_ltree}, achieving deterministic $O(\log N)$ hierarchical scope traversal with a verified $P_{99}$ latency of $0.45\text{ ms}$ across 788 districts.
+    \item \textbf{Sovereign 6-Tier Indian LGD Administrative Hierarchy:} We model India's full administrative geography (National, State, Division, District, Sub-District, Facility) using PostgreSQL \texttt{ltree} GiST indices~\cite{bartunov_ltree}, achieving deterministic $O(\log N)$ hierarchical scope traversal with a benchmarked $P_{99}$ latency of $1.42\text{ ms}$ ($P_{50} = 0.32\text{ ms}$) across 788 districts.
@@ -69,7 +69,7 @@
 
 \subsection{Paper Organization}
-The remainder of this manuscript is organized as follows: Section~II reviews related work across enterprise EMRs, open-source healthcare platforms, and national DPI implementations, formalizing Table~I's comparative gap analysis. Section~III presents the formal threat model, system architecture, and mathematical formulation of the cryptographic and territorial algorithms. Section~IV details the software implementation and engineering invariants. Section~V analyzes empirical performance benchmarks and statistical significance results. Section~VI concludes the paper with future research directions.
+The remainder of this manuscript is organized as follows: Section~II reviews related work across enterprise EMRs, open-source healthcare platforms, and national DPI implementations, formalizing Table~I's comparative gap analysis. Section~III presents the formal threat model, system architecture, and mathematical formulation of the cryptographic and territorial algorithms. Section~IV details the software implementation testbed and empirical benchmark evaluation. Section~V concludes the paper with future research directions.
@@ -463,7 +463,7 @@
 FHIR R4 NRCeS Schema Validation & 85.2 ms & 42.6 ms & Supported & 8.50 ms & \textbf{3.65 ms} (Optimized Fast-Path) \\
 Merkle Ledger Audit Sealing & N/A & N/A & N/A & N/A & \textbf{0.76 ms} (SHA-256 Chaining) \\
 \midrule
-\textbf{Total End-to-End Pipeline Latency ($P_{99}$)} & \textbf{159.2 ms} & \textbf{105.8 ms} & \textbf{64.5 ms} & \textbf{15.37 ms} & \textbf{7.14 ms} ($14.8\times$ vs Bahmni) \\
+\textbf{Total Sequential Pipeline Latency ($P_{99}$)} & \textbf{159.2 ms} & \textbf{105.8 ms} & \textbf{64.5 ms} & \textbf{15.37 ms} & \textbf{11.10 ms} ($9.5\times$ vs Bahmni) \\
 \bottomrule
```
