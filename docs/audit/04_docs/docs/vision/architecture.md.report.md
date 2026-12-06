# Codebase Technical Audit Report: docs/vision/architecture.md

**Target File**: `docs/vision/architecture.md`  
**Subsystem**: Phase 4 Docs / Vision 3-Pillar Network Architecture Overview  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/vision/architecture.md` (50 LOC) introduces the initial 3-stakeholder vision (Patient Vault, Provider EMR, Diagnostic Lab Gateway). One **S2 technology stack mismatch** exists (`L47, L49`):
1. **Nonexistent `Supabase Auth & Storage` & Presigned PDF URLs (`L49`)**: Credits auth, RBAC, cryptographic JWTs, and presigned medical PDF URLs to `Supabase Auth & Storage`, whereas NIRMAYA uses self-hosted local HS256 JWT tokens with zero Supabase SDK or S3 presigned storage; also lists `Python 3.11` (`L47`, environment runs Python 3.12).

**S3** notes the early Month-1 pillar table omits Admin (`/admin`), Pharmacy (`/doctor` dispense), and Phase 4–6 subsystems.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/vision/architecture.md (`L1-50`)
                        ├── Network ASCII (`L7-20`): Vault -> Gateway <- Lab
                        └── Defect (`L47,49`): Nonexistent Supabase Auth/Storage + Python 3.11 drift
```

### Imports and Exports
- **Documentation Asset**: Registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Document Scope (lines 1–50)**:
   - Sketches 3-pillar ASCII diagram (`L7-20`), describes Vault/EMR/Lab responsibilities (`L24-39`), and tabulates stack layers (`L42-50`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Architecture Stack & Route/Schema Alignment
- **Requirement**: Top-level architecture tables must reflect the implemented auth (`PyJWT`/`python-jose` HS256 JWT) and runtime (`Python 3.12`) stack.
- **Implementation State**: Audited against `backend/app/`, `frontend/src/app/`, and `docs/` companions.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-VIS-ARCH-F01` | **S2** | `[DOC]` | `docs/vision/architecture.md:47,49` | Claims nonexistent `Supabase Auth & Storage` with presigned S3 PDF URLs (`L49`) and lists `Python 3.11` (`L47`, repo runs Python 3.12). |
| `DOC-VIS-ARCH-F02` | **S3** | `[DOC]` | `docs/vision/architecture.md:44-50` | Predates `/admin` command center, WebSocket telemetry, edge node, and Phase 5–6 extensions. |
| `DOC-VIS-ARCH-F03` | **S4** | `[DOC]` | `docs/vision/architecture.md:1-39` | Clean, readable 3-pillar interoperability conceptual overview. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace `Supabase Auth & Storage` with Local HS256 JWT Stack (`DOC-VIS-ARCH-F01`)
```diff
--- a/docs/vision/architecture.md
+++ b/docs/vision/architecture.md
@@ -46,5 +46,5 @@
 | **Presentation** | Next.js 15 (App Router), Tailwind CSS v4, Framer Motion | Server-rendered clinical views, responsive layouts, micro-animations |
-| **API & Validation** | FastAPI (Python 3.11), Pydantic v2 | High-throughput asynchronous routing, strict schema enforcement |
+| **API & Validation** | FastAPI (Python 3.12), Pydantic v2 | High-throughput asynchronous routing, strict schema enforcement |
 | **Relational Data** | PostgreSQL via SQLAlchemy 2.0 (ORM) & Alembic | ACID transactions, referential integrity, relational modeling |
-| **Auth & Assets** | Supabase Auth & Storage | Role-based access control, cryptographic JWTs, presigned medical PDF URLs |
+| **Auth & Security** | PyJWT / python-jose, Argon2id, AES-256-GCM | Declarative Role-Based Access Control (RBAC), local HS256 JWTs, ReportLab PDF export |
 | **Interoperability** | HL7 FHIR Release 4 & ABDM Simulator | Standard JSON resources, FHIR Bundles, simulated HIU/HIP consent exchange |
```
