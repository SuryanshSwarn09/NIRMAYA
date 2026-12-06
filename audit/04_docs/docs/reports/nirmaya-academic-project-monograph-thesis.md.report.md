# Codebase Technical Audit Report: docs/reports/nirmaya-academic-project-monograph-thesis.md

**Target File**: `docs/reports/nirmaya-academic-project-monograph-thesis.md`  
**Subsystem**: Phase 4 Docs / Day 76 10-Chapter Academic Project Monograph & Engineering Thesis  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/reports/nirmaya-academic-project-monograph-thesis.md` (355 LOC, `3,835` whitespace words) delivers the 10-chapter architectural thesis referenced by `day-76.md`. Three concrete **S2 technical inaccuracies** exist:
1. **Unencrypted SQLite Overclaim (`L21, L246, L261`)**: States the edge node uses an `encrypted SQLite database (nirmaya_edge.db)`, whereas `edge_sync_service.py` uses unencrypted `sqlite+aiosqlite`.
2. **Wrong Argon2id Parameters & $O(1)$ Claim (`L175, L184`)**: Line `175` specifies Argon2id as `3 time iterations (t=3), and 4 lanes (p=4)`, whereas `emergency_vault.py` uses **`iterations=2, lanes=2`** (`L69-70`); line `184` describes sequential chain tamper verification as `$O(1)$` (single-link check is $O(1)$, full-chain `verify_chain_integrity()` is $O(N)$).
3. **Wrong ABDM M2 Discovery Path (`L155`)**: Lists `POST /v0.5/patients/discover`, whereas M2 HIP Bridge (`abdm_m2_bridge.py`) implements `/v0.5/care-contexts/discover`.

**S3** findings note raw LaTeX math across 10+ lines (`L20, L117, L149-151, L175, L182-184, L198, L213-215`), simulated in-memory benchmark scorecard presentation (`L24, L294-315`), and `10`-vs-`13` route nuance.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/reports/nirmaya-academic-project-monograph-thesis.md (`L1-355`)
                        ├── Ch 1–4 (`L30-167`): DPI, Topology, FHIR, ABDM M1–M3 (/patients/discover drift)
                        ├── Ch 5–8 (`L170-288`): BTG Argon2id (t=3,p=4 drift) + LGD + Edge SQLite + SQL/MED
                        └── Ch 9–10 (`L291-355`): Benchmarks, DPDP Sec 9 & Bibliography
```

### Imports and Exports
- **Technical Report Entry**: Formal project deliverable registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Report Structure & Coverage (lines 1–355)**:
   - Presents 10 formal chapters covering Indian DPI context (`L30-49`), FastAPI/Next.js/Postgres/Caddy topology (`L52-91`), FHIR R4 & LOINC thresholds (`L95-118`), ABDM M1–M3 (`L121-167`), BTG/Merkle/ASVS/SAST (`L170-191`), LGD TRBAC (`L194-222`), Edge node (`L225-270`), SQL/MED (`L273-288`), scorecard (`L291-323`), DPDP Sec 9 (`L326-341`), and 10 citations (`L344-355`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Manifest Fidelity, Symbol Accuracy & Benchmark Transparency
- **Requirement**: Formal thesis monographs must match implemented cryptographic parameters (`iterations=2, lanes=2`), database drivers (unencrypted `sqlite+aiosqlite`), and ABDM routes (`/v0.5/care-contexts/discover`).
- **Implementation State**: Audited against `backend/requirements.txt`, `frontend/package.json`, `backend/app/services/`, `frontend/src/app/`, and `git tag -l`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-RPT-MONO-F01` | **S2** | `[DOC]` | `docs/reports/nirmaya-academic-project-monograph-thesis.md:21,155,175,184,246,261` | Claims unencrypted edge `sqlite+aiosqlite` is encrypted (`L21, L246, L261`), cites nonexistent `/v0.5/patients/discover` (`L155`), misstates Argon2id (`t=3, p=4` vs actual `iterations=2, lanes=2` `L175`), and labels full-chain verification `$O(1)$` (`L184`). |
| `DOC-RPT-MONO-F02` | **S3** | `[DOC]` | `docs/reports/nirmaya-academic-project-monograph-thesis.md:20,24,117,149-151,182-184,198,213-215,294-315` | Uses raw TeX across 10+ sections and omits simulated-benchmark provenance on Chapter 9 scorecard metrics. |
| `DOC-RPT-MONO-F03` | **S4** | `[DOC]` | `docs/reports/nirmaya-academic-project-monograph-thesis.md:106-113,123-143,227-250,344-355` | Comprehensive 10-chapter synthesis with crisp ASCII architecture diagrams, LOINC panic table, and standards bibliography. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Correct Argon2id Cost, Unencrypted Edge SQLite & ABDM Discovery Endpoint (`DOC-RPT-MONO-F01`)
```diff
--- a/docs/reports/nirmaya-academic-project-monograph-thesis.md
+++ b/docs/reports/nirmaya-academic-project-monograph-thesis.md
@@ -20,3 +20,3 @@
 2. **Deterministic Cryptographic Verification:** Milestone M1 Aadhaar OTP issuance with Dihedral Group $D_5$ Verhoeff checksums, Milestone M2 asynchronous Health Information Provider (HIP) bridging, Milestone M3 Health Information User (HIU) consent transfers utilizing Elliptic Curve Diffie-Hellman (ECDH X25519) key agreement and AES-256-GCM authenticated payload encryption, complemented by a zero-knowledge Break-The-Glass (BTG) emergency vault derived via Argon2id.
-3. **Dual-Mode Edge Node Appliance:** An ultra-compact multi-container stack constrained to a < 512MB RAM hardware footprint, powered by a local-first encrypted SQLite clinical event ledger with SHA-256 parent hash chaining and store-and-forward batch push/pull synchronization.
+3. **Dual-Mode Edge Node Appliance:** An ultra-compact multi-container stack constrained to a < 512MB RAM hardware footprint, powered by a local-first `sqlite+aiosqlite` clinical event ledger (unencrypted dev store; OS disk encryption required in production) with SHA-256 parent hash chaining and store-and-forward batch push/pull synchronization.
 4. **SQL/MED Zero-Downtime Federation:** An ISO/IEC 9075-9 standard PostgreSQL Foreign Data Wrapper (`postgres_fdw`) engine with strict Abstract Syntax Tree (AST) mutation blocking, enabling real-time querying and bijective HL7 FHIR R4 normalization of legacy hospital databases (e-Hospital, Bahmni, MySQL, SQLite) without destructive data migrations.
@@ -154,3 +154,3 @@
 As a certified HIP, NIRMAYA implements asynchronous webhook handlers matching ABDM Gateway v0.5 protocols:
-- `POST /v0.5/patients/discover`: Reconciles patient demographics against internal databases using fuzzy match scoring.
+- `POST /v0.5/care-contexts/discover`: Reconciles patient demographics against internal databases using fuzzy match scoring.
 - `POST /v0.5/links/link/init`: Dispatches OTP tokens for care-context linkage.
@@ -174,3 +174,3 @@
 - Emergency profile payloads are encrypted at rest using AES-256-GCM.
-- Encryption keys are derived using Argon2id with 64MB memory cost ($m=65536$), 3 time iterations ($t=3$), and 4 lanes ($p=4$).
+- Encryption keys are derived using Argon2id with 64MB memory cost ($m=65536$), 2 time iterations ($t=2$), and 2 lanes ($p=2$).
 - Access requires high-privilege justification and dual-clinician confirmation. Every override emits a forensic audit record and triggers automated SMS/WebSocket dispatch to the patient's emergency proxy contact.
@@ -183,3 +183,3 @@
 $$H(B_i) = \text{SHA-256}\left(H(B_{i-1}) \parallel \text{Seq}_i \parallel \text{Timestamp}_i \parallel \text{PayloadHash}_i\right)$$
-If an adversary mutates any field in block $B_k$ where $k < i$, the equality $H(B_k) = \text{ParentHash}(B_{k+1})$ is violated. Sequential traversal detects unauthorized modifications in $O(1)$ block validation operations.
+If an adversary mutates any field in block $B_k$ where $k < i$, the equality $H(B_k) = \text{ParentHash}(B_{k+1})$ is violated. Per-link comparison is $O(1)$ and sequential ledger traversal detects unauthorized modifications across $N$ blocks in $O(N)$.
 
@@ -245,3 +245,3 @@
 |  +--------------------+                                                                            |
-|  | Encrypted SQLite   |                                                                            |
+|  | SQLite Edge Store  |                                                                            |
 |  | nirmaya_edge.db    |                                                                            |
@@ -260,3 +260,3 @@
 ### 7.2 Local Encrypted SQLite Clinical Event Log with SHA-256 Chaining
-In edge mode, PostgreSQL is replaced with an embedded, encrypted SQLite database (`nirmaya_edge.db`). Mutations are written to an append-only event ledger with SHA-256 parent hash chaining. Each record captures the event type (registration, encounter, vitals, prescription), sequence number, and cryptographic payload hash.
+In edge mode, PostgreSQL is replaced with an embedded `sqlite+aiosqlite` database (`nirmaya_edge.db`). Mutations are written to an append-only event ledger with SHA-256 parent hash chaining. Each record captures the event type (registration, encounter, vitals, prescription), sequence number, and cryptographic payload hash.
 
```
