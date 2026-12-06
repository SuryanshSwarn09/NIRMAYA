# Codebase Technical Audit Report: docs/vision/tech-stack.md

**Target File**: `docs/vision/tech-stack.md`  
**Subsystem**: Phase 4 Docs / Vision Technology Stack & Architectural Rationale  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/vision/tech-stack.md` (38 LOC) justifies Next.js 15, FastAPI, PostgreSQL 16, and auth choices. One **S2 stale stack defect** exists (`L13, L26, L36-38`):
1. **Nonexistent `Supabase Auth` / `Supabase Storage` (`L13, L36-38`)**: Diagram and Section 2 depict `[ Supabase Auth ]` and `[ Supabase Storage ]` with `"Presigned S3-Compatible Storage"` for encrypted lab PDFs (`L38`); neither exists in the codebase (`AuthContext` & FastAPI use local HS256 JWTs, and `/lab` / `medications` generate deterministic client/ReportLab PDFs). Also lists `Python 3.11` (`L26`, environment uses Python 3.12).

**S3** notes omission of Redis 7, Caddy TLS 1.3, SQLite edge store, Recharts, UX4G, and pytest verification.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/vision/tech-stack.md (`L1-38`)
                        ├── Diagram (`L7-14`): Depicts nonexistent Supabase Auth & Storage
                        └── Rationale (`L20-38`): Python 3.11 & presigned S3 PDF claims
```

### Imports and Exports
- **Documentation Asset**: Registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Document Scope (lines 1–38)**:
   - Depicts 4-box ASCII stack (`L7-14`) and explains Next.js/React, FastAPI, PostgreSQL row-locking, and auth storage rationale (`L20-38`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Architecture Stack & Route/Schema Alignment
- **Requirement**: Vision stack docs must name implemented auth (`PyJWT` / `python-jose`) and Python (`3.12`) dependencies.
- **Implementation State**: Audited against `backend/app/`, `frontend/src/app/`, and `docs/` companions.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-VIS-STK-F01` | **S2** | `[DOC]` | `docs/vision/tech-stack.md:13,26,36-38` | Depicts and explains nonexistent `Supabase Auth`, `Supabase Storage`, and `Presigned S3-Compatible Storage` (`L13, L36-38`), and cites `Python 3.11` (`L26` vs Python 3.12). |
| `DOC-VIS-STK-F02` | **S3** | `[DOC]` | `docs/vision/tech-stack.md:8-14` | Omits Redis 7, Caddy, ReportLab, Recharts, `ux4g-web-components`, and pytest verification added across Months 2–5. |
| `DOC-VIS-STK-F03` | **S4** | `[DOC]` | `docs/vision/tech-stack.md:20-34` | Accurate rationale for React 19, Pydantic v2, SQLAlchemy async, and PostgreSQL row-level locking. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace `Supabase Auth/Storage` with Local HS256 JWT & ReportLab PDF (`DOC-VIS-STK-F01`)
```diff
--- a/docs/vision/tech-stack.md
+++ b/docs/vision/tech-stack.md
@@ -12,3 +12,3 @@
              v               v               v
-    [ PostgreSQL 16 ]  [ Supabase Auth ]  [ Supabase Storage ]
+    [ PostgreSQL 16 ]  [ Local HS256 JWT ]  [ Redis 7 / Caddy ]
 ```
@@ -25,3 +25,3 @@
 
-### Backend: FastAPI (Python 3.11)
+### Backend: FastAPI (Python 3.12)
 - **High-Throughput Asynchronous Performance:** Starlette/Uvicorn ASGI foundation handles concurrent patient searches and slot reservations efficiently.
@@ -35,4 +35,4 @@
 
-### Authentication & Storage: Supabase
-- **Role-Based Access Control (RBAC):** Built-in JWT tokens convey user roles (`patient`, `doctor`, `lab`, `admin`), cryptographically verified in FastAPI middleware.
-- **Presigned S3-Compatible Storage:** Encrypted lab report PDFs remain private; access is gated behind short-lived presigned URLs generated on demand only for authorized record owners.
+### Authentication & PDF Export: PyJWT / ReportLab
+- **Role-Based Access Control (RBAC):** Local HS256 JWT tokens convey user roles (`patient`, `doctor`, `lab`, `admin`), cryptographically verified via `RoleChecker` in FastAPI middleware.
+- **Tamper-Evident PDF Summaries:** Diagnostic reports and prescriptions are serialized with SHA-256 verification stamps (ReportLab / client Blob generation) rather than external S3 storage.
```
