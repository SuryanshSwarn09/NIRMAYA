# Codebase Technical Audit Report: docs/ARCHITECTURE.md

**Target File**: `docs/ARCHITECTURE.md`  
**Subsystem**: Phase 4 Docs / Core System Architecture & Data Flow Specification  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/ARCHITECTURE.md` (284 LOC) specifies NIRMAYA's 5-tier system architecture (`C4` Mermaid graph `L27-140`), 6-stage clinical sequence diagram (`L148-217`), PostgreSQL Entity-Relationship diagram (`L225-254`), module-standards matrix (`L258-274`), and security controls (`L278-284`). One **S2 factual architecture-drift defect** exists:
1. **Reverse Proxy, Migration Count & Object Storage Mismatches (`L21, L46, L84, L86, L280-284`)**:
   - `L46` names **`Nginx / Traefik`** as the TLS/reverse-proxy tier, whereas the actual container topology deploys **Caddy** (`RELEASE_NOTES_v1.0.0:65`, `DockerOrchestrationCard`).
   - `L84` claims **`15+ Numbered Alembic Migrations`**, whereas `backend/alembic/versions/` contains **11** migrations (`0001`–`0011`, audited in Phase 2).
   - `L86` claims encrypted **`S3 / MinIO`** object storage for PDFs/FHIR bundles without a MinIO service in the Docker topology or S3 SDK implementation (codebase references Supabase Storage in `README.md:161` / mock storage).
   - `L280-284` guarantees strict RBAC enforcement and continuous drift-free migrations while active `S0` PostgreSQL migration issues (`0008–0010`) and unauthenticated routes exist on `main`.

Minor **S3** currency debt occurs at `L4` (`Specification Release: 1.0`), leaving Phase 5–8 subsystems (DPDP Sec 9 Proxy, Child-ABHA, Universal Gateway, LGD `ltree`, Edge SQLite Sync, SQL/MED FDW, UX4G) undocumented in this canonical spec.

### Architectural Topology & Flow
```text
  docs/ARCHITECTURE.md (`L1-284`)
    ├── Philosophy & C4 Diagram (`L12-140`): UI -> Reverse Proxy -> Core Services -> FHIR/ABDM -> Postgres/Redis/MinIO
    ├── 6-Stage Sequence Diagram (`L148-217`): Booking -> SOAP -> DDI Rx -> Lab -> FIDELIUS M2 -> Dispense
    ├── ERD Map (`L225-254`): Users/Patients/Doctors/Labs/Pharmacies/Conditions/Rx/Consents
    └── Standards & Security (`L258-284`): 13-row Standards Matrix + 5 Security Guarantees
```

### Imports and Exports
- **GitBook Architecture Page**: Referenced by `README.md:21` and `docs/SUMMARY.md:8`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **System Tiers, Clinical Sequence & Relational Map (lines 1–284)**:
   - Establishes platform design tenets (`L12-21`), renders a 5-tier C4 component graph (`L27-140`), traces end-to-end clinical state transitions from slot hold to pharmacy dispense (`L148-217`), maps core PostgreSQL relationships (`L225-254`), and aligns domain modules with FHIR/ABDM/LOINC/SNOMED standards (`L258-284`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Architecture Specifications Must Mirror Shipped Infrastructure
- **Requirement**: Update `GW_REVERSE` (`L46`) from `Nginx / Traefik` to `Caddy (HTTP/3, TLS 1.3)`, correct `DB_POSTGRES` migration count (`L84`) from `15+` to `11`, replace hypothetical `S3 / MinIO` (`L86`) with `Supabase Storage / Planned S3`, and increment `Specification Release` (`L4`) once Phase 5–8 components are integrated.
- **Implementation State**: `L46`, `L84`, and `L86` describe unshipped infrastructure (`Nginx/Traefik`, `MinIO`, `15+` migrations).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-DOCS-ARCH-F01` | **S2** | `[DOC]` | `docs/ARCHITECTURE.md:46,84,86,280-284` | Misidentifies reverse proxy as `Nginx / Traefik` (`L46` vs Caddy), overstates Alembic count (`15+` at `L84` vs `11`), depicts unshipped `S3 / MinIO` (`L86`), and omits active migration/auth caveats (`L280-284`). |
| `DOC-DOCS-ARCH-F02` | **S3** | `[DOC]` | `docs/ARCHITECTURE.md:4,258-274` | Frozen at `Specification Release: 1.0`, omitting post-v1.0 subsystems (LGD `ltree`, BTG Argon2id vault, Edge SQLite sync, SQL/MED FDW, Family Proxy, National Gateway). |
| `DOC-DOCS-ARCH-F03` | **S4** | `[DOC]` | `docs/ARCHITECTURE.md:27-254` | Cohesive Mermaid architecture triad (C4 topology, 6-stage clinical sequence diagram, and ER diagram) clearly illustrating HL7 FHIR & FIDELIUS flows. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Align Infrastructure Components & Migration Count with Repository Reality (`DOC-DOCS-ARCH-F01`)
```diff
--- a/docs/ARCHITECTURE.md
+++ b/docs/ARCHITECTURE.md
@@ -43,7 +43,7 @@
     %% ==========================================
     subgraph GATEWAY_TIER["2. API Gateway & Security Perimeter (FastAPI + Async Python 3.12)"]
         direction TB
-        GW_REVERSE["<b>Reverse Proxy & TLS Terminator</b><br/>Nginx / Traefik • HTTP/2 • TLS 1.3"]
+        GW_REVERSE["<b>Reverse Proxy & TLS Terminator</b><br/>Caddy • HTTP/3 • Auto TLS 1.3"]
         GW_ROUTER["<b>FastAPI Core APIRouter (/api/v1)</b><br/>OpenAPI 3.1 • Automatic Pydantic v2 Validation"]
@@ -81,9 +81,9 @@
     subgraph INFRA_TIER["5. Persistence, Caching & Cloud Infrastructure"]
         direction TB
-        DB_POSTGRES[("<b>PostgreSQL 16 Enterprise</b><br/>• Relational Multi-Tenant Schemas<br/>• 15+ Numbered Alembic Migrations<br/>• B-Tree Indexed Medical Codes<br/>• Foreign-Key Cascade Governance")]
+        DB_POSTGRES[("<b>PostgreSQL 16 Enterprise</b><br/>• Relational Multi-Tenant Schemas<br/>• 11 Numbered Alembic Migrations<br/>• B-Tree / GiST Indexed Codes & LGD<br/>• Foreign-Key Cascade Governance")]
         CACHE_REDIS[("<b>Redis 7 In-Memory Cluster</b><br/>• Slot Hold TTL Leases<br/>• WebRTC Session Ephemeral State<br/>• Rate Limit Token Buckets")]
-        OBJ_STORAGE[("<b>Encrypted Object Storage (S3 / MinIO)</b><br/>• Cryptographically Signed PDF Reports<br/>• Exported FHIR Bundles<br/>• Telehealth Session Logs")]
+        OBJ_STORAGE[("<b>Object Storage (Supabase Storage)</b><br/>• Signed Clinical PDF Reports<br/>• Exported FHIR Bundles<br/>• Presigned URL Access")]
```
