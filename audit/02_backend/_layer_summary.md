# Phase 2 Layer Summary: Backend Architecture & Security Audit (`02_backend`)

> **Phase Scope**: `backend/` (`docker-entrypoint.sh`, `pytest.ini`, `app/main.py`, `core/`, `db/`, `models/`, `schemas/`, `services/`, `abdm/`, `fhir/`, `api/v1/endpoints/`, `alembic/`)  
> **Coverage**: **243 / 243 Backend Files Audited (100% of Phase 2)** across 32 Execution Batches (`B2-01` – `B2-32`)  
> **Severity Aggregate (`B2-01`–`B2-32`)**: **S0 = 3** | **S1 = 223** | **S2 = 329** | **S3 = 280** | **S4 = 129** | **Total = 964 Findings**

---

## 1. Executive Synthesis

Phase 2 completed an exhaustive file-by-file inspection of every backend configuration, ORM model, Pydantic schema, domain service, ABDM/FHIR interoperability adapter, FastAPI endpoint, and Alembic schema migration in `e:\nirmaya-side`.

At the surface, the backend implements a comprehensive clinical and Digital Public Infrastructure (DPI) domain spanning **61 API endpoint modules**, **63 service modules**, **61 Pydantic schema modules**, **18 ORM model modules**, **13 Alembic migration/configuration files**, and **HL7 FHIR R4 / NRCeS India Release 2** transformers. Beneath the route and schema surface, however, the audit uncovered **five systemic architectural fault lines** that prevent production deployment in a clinical or regulatory environment without targeted remediation:

1. **PostgreSQL DDL Crash on Fresh Provisioning (`S0` × 3 in Migrations `0008`, `0009`, `0010`)**: Three medication migrations pair `sa.Boolean()` columns with raw integer defaults (`sa.text("1")` / `sa.text("0")`), which causes PostgreSQL (`DatatypeMismatchError`) to abort `alembic upgrade head` even though SQLite silently accepts `0`/`1`.
2. **Pervasive Unauthenticated Endpoint Surface & Fail-Open RBAC (`S1` across `api/v1/endpoints/*`)**: Numerous critical administrative, ABDM gateway webhook/crypto/transfer, clinical vault, OPD queue, proxy delegation, security scanner, and demo/benchmark routes either omit FastAPI authentication dependencies (`Depends(get_current_user)`), omit mTLS gateway verification, or use role-only guards (`UserRole.DOCTOR` / `UserRole.LAB` / non-patient bypass) without patient-encounter or consent-artifact scoping (BOLA/IDOR).
3. **Volatile Process-Local RAM State Instead of Persistent / Distributed Stores (`S1` / `S2` across `services/*`)**: Critical security and clinical workflows—including ABDM HIU/linkage sessions, asymmetric RSA keypair generation, IP rate-limit/jail tracking, cryptographic audit hash chains, panic lab alerts, public health directives, offline edge sync logs, emergency vaults, and chain-of-command delegations—store mutable state in Python process-local dictionaries/deques, breaking multi-worker Uvicorn consistency and wiping records on container restart.
4. **Hardcoded Sandbox Fallbacks, Synthetic Mock Flows & Unverified External Attestations (`S1` / `S2`)**: Multiple authentication and interoperability paths accept static OTPs/master secrets, synthesize fake ABHA numbers/cards or SHA-256 "digital signatures", skip XML-DSig / Aadhaar eSign verification, hardcode commercial lab names (`Metropolis Diagnostics & Pathology Lab`) or mock patient personas (`pat-priya-sharma-01`), and compute benchmark/compliance certifications using in-memory simulations.
5. **Destructive `ondelete="CASCADE"` Foreign Keys on Statutory Clinical Records (`S1` across `alembic/versions/0001`–`0011`)**: Encounter, vital signs (`observation`), problem list (`condition`), `soap_note`, `diagnostic_report`, `medication_request`, `medication_dispense`, and `administrative_officers` tables cascade hard deletions from `user_account` or `patient_profile`, risking irreversible statutory clinical history loss and crashing against downstream `RESTRICT` constraints in `0009`/`0010`.

---

## 2. Subsystem Coverage & Findings Matrix

| Subsystem | Batches | Files Audited | S0 | S1 | S2 | S3 | S4 | Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Core Engine & Database Session/Context** | `B2-01` – `B2-02` | 17 | 0 | 6 | 15 | 17 | 4 | 42 |
| **SQLAlchemy ORM Models** | `B2-03` – `B2-04` | 18 | 0 | 2 | 20 | 20 | 1 | 43 |
| **Pydantic Validation Schemas** | `B2-05` – `B2-13` | 61 | 0 | 19 | 74 | 101 | 14 | 208 |
| **Business, Security & ABDM Services** | `B2-14` – `B2-22` | 63 | 0 | 96 | 101 | 64 | 48 | 309 |
| **Container Entrypoint, App Root & ABDM Client/RSA** | `B2-23` | 8 | 0 | 6 | 7 | 8 | 5 | 26 |
| **HL7 FHIR R4 / NRCeS Subsystem** | `B2-24` | 3 | 0 | 4 | 5 | 3 | 3 | 15 |
| **FastAPI Router & API v1 Endpoints** | `B2-25` – `B2-30` | 60 | 0 | 81 | 89 | 54 | 41 | 265 |
| **Alembic Migrations & Env Infrastructure** | `B2-31` – `B2-32` | 13 | 3 | 9 | 18 | 13 | 13 | 56 |
| **PHASE 2 TOTAL (`02_backend`)** | **`B2-01` – `B2-32`** | **243** | **3** | **223** | **329** | **280** | **129** | **964** |

---

## 3. Architectural Topology & Cross-Cutting Audit Patterns

```text
  [ Next.js / Edge Client / ABDM Gateway ]
                     |
                     v
  FastAPI app/main.py (Swagger/OpenAPI exposed; startup swallows migration errs)
        |
        +--> API v1 Router (app/api/v1/endpoints/* - 60 endpoint modules)
        |      * Missing auth / mTLS / patient-encounter scoping on sensitive routes
        |      * Spoofable X-Forwarded-For trust; inline schemas; duplicated header loops
        |
        +--> Services & ABDM/FHIR Layer (services/*, abdm/*, fhir/* - 74 files)
        |      * Process-local RAM dicts for keys, HIU sessions, queues, audit hash-chains
        |      * Unescaped XHTML/narrative injection in FHIR Composition; JSON vs JSONB
        |      * Fail-open CDS allergy/DDI bypasses & synthetic demo/certification fallbacks
        |
        +--> Data & Migration Layer (models/*, db/*, alembic/versions/0001..0011)
               * S0 crash in 0008/0009/0010: sa.Boolean() + server_default=sa.text("0"/"1")
               * S1 clinical data loss: ondelete="CASCADE" on patient_id / user_id FKs
               * Redundant PK/unique/B-tree indexes & dialect-divergent ltree paths
```

### Cross-Cutting Risk Clusters

1. **Authentication, Authorization & Multi-Tenant Isolation (`S1`)**:
   - Multiple endpoints expose clinical telemetry, patient dossiers, guardianship decrees, emergency vault overrides, and proxy token minting without verifying caller identity or consent artifacts (`Depends(get_current_user)`, ABDM consent checks, or doctor-patient relationship checks).
   - Several clinical write endpoints (`medication_requests.py`, `soap_notes.py`, `conditions.py`, `diagnostics.py`, `patients.py`, `doctors.py`) allow cross-clinician mutation or hard deletion without ownership, addendum versioning, or soft-delete immutability.
   - WebSocket streams (`websocket_manager.py`, `websockets.py`) pass JWTs via query strings, skip audience validation, and allow cross-facility eavesdropping or arbitrary channel event injection.

2. **Schema & Migration Integrity (`S0` / `S1` / `S2`)**:
   - **Immediate Deployment Blocker (`S0`)**: Migrations `2026_10_13_0008_medication_catalog_schema.py`, `2026_10_14_0009_medication_request_schema.py`, and `2026_10_15_0010_medication_dispense_schema.py` fail on PostgreSQL because boolean columns use `"0"`/`"1"` SQL integer literals instead of `sa.false()` / `sa.true()`.
   - **Cascade Deletion Hazard (`S1`)**: Migrations `0001`, `0002`, `0004`, `0005`, `0006`, `0007`, `0009`, `0010`, and `0011` apply `ondelete="CASCADE"` on core identity and patient FKs, contradicting healthcare record-retention laws and clashing with `RESTRICT` constraints on prescriptions/dispenses.
   - **Indexing & Dialect Drift (`S2`)**: Duplicate unique/PK indexes across `0002`–`0010`, plain `sa.JSON()` instead of PostgreSQL `JSONB`, unindexed `(status, held_until)` hold sweeper scans (`0003`), redundant B-tree indexes kept alongside PostgreSQL `ltree` GiST indexes (`0011`), and Alembic `env.py` omitting `lock_timeout` / `compare_server_default`.

3. **Clinical Safety & Cryptographic Assurance (`S1` / `S2`)**:
   - Pydantic schemas and service repr/logging patterns risk leaking OTPs, Aadhaar numbers, DigiLocker PKCE verifiers/tokens, legacy DB credentials, and emergency contacts into logs (`B2-05`–`B2-12`).
   - Prescription signing and CDS safety workflows allow decoupled signing bypassing DDI/anaphylaxis gates, omit mandatory active DB prescription lookups, or rely on substring allergy matching.
   - Signature, key-exchange, and QR validation modules use non-canonical JSON hashing, ephemeral in-memory RSA keys, symmetric HMACs broken across facilities, or mock token fallbacks on gateway failure.

---

## 4. Prioritized Remediation Roadmap (`02_backend`)

All fixes below have unapplied unified diff patches or specific prescriptions embedded in their respective `*.report.md` files inside `audit/02_backend/`:

1. **Priority P0 — Unblock PostgreSQL Schema Provisioning (`S0` × 3)**:
   - Replace `sa.text("0")` / `sa.text("1")` with `sa.false()` / `sa.true()` across migrations `0008`, `0009`, and `0010` so `alembic upgrade head` succeeds cleanly on PostgreSQL.
2. **Priority P1 — Enforce Endpoint Auth, mTLS, & Consent/Encounter BOLA Guards (`S1`)**:
   - Attach `Depends(get_current_user)` and role + encounter/consent authorization checks to all unauthenticated clinical, admin, proxy, emergency, OPD queue, and diagnostic routes; enforce gateway mTLS on inbound ABDM webhooks and disable `demo`/`monograph`/`security_scan` attack surfaces outside dev/CI.
3. **Priority P1 — Eliminate Volatile RAM State & Fail-Open Clinical Safety Paths (`S1`)**:
   - Back HIU/linkage sessions, DoS shield IP jails/buckets, audit hash chains, panic alerts, edge sync logs, emergency vaults, and RSA keypairs with PostgreSQL + Redis; require hard CDS clearance before e-prescription signing; fail closed when gateway/cryptographic verification fails.
4. **Priority P1 — Replace Destructive `CASCADE` FKs with `RESTRICT` + Soft-Delete Retention (`S1`)**:
   - Issue a follow-up Alembic migration changing clinical FKs (`0001`–`0011`) from `ondelete="CASCADE"` to `ondelete="RESTRICT"` and enforcing soft-delete / immutable addendum workflows in `conditions`, `soap_notes`, `doctors`, and `patients`.
5. **Priority P2 — Harden Schemas, FHIR Escaping, Indexes & Operational Observability (`S2`)**:
   - Escape XHTML narratives in `app/fhir/transformers.py`, redact sensitive fields in Pydantic `__repr__`, return HTTP `503` on degraded `/health` probes, strip duplicate PK/B-tree indexes, remove hardcoded commercial performer defaults (`0007`), and configure Alembic `lock_timeout`.

---

## 5. Phase Transition Status

- **Phase 2 (`02_backend`) Status**: **100% COMPLETE** (243 / 243 files + `_layer_summary.md`).
- **Next Active Phase**: **Phase 3 (`03_frontend`) — Batch B3-01** (`frontend/src/app/admin/page.tsx` through `frontend/src/app/page.tsx`, 9 source files).
