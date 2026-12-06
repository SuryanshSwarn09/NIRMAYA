# Codebase Technical Audit Report: docs/standards/federated-database-edge-architecture.md

**Target File**: `docs/standards/federated-database-edge-architecture.md`  
**Subsystem**: Phase 4 Docs / Federated Database Systems, Edge Nodes & Solo Doctor Model  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/standards/federated-database-edge-architecture.md` (396 LOC) synthesizes the FDBS architecture, 3-Tier Multi-Tenancy spectrum, 2-Tier BTG storage topology, and 8 `/grill-me` ADR decisions. Three concrete **S2 mismatches** exist against the codebase:
1. **Unencrypted SQLite Overclaim (`L13, L39, L128, L142, L262, L340, L342`)**: Repeatedly specifies `Embedded Encrypted SQLite` for Tier 1 solo doctors/edge clients, whereas `edge_sync_service.py` uses plain unencrypted `sqlite+aiosqlite` (no SQLCipher encryption).
2. **Wrong Webhook & BTG API Paths (`L156, L239`)**: Diagram lists `/v0.5/consents/notify` (`L156`; actual in `abdm_m3_consent.py`: `/v0.5/consents/hip/notify`) and BTG sequence invokes `POST /api/v1/emergency/btg/request` (`L239`; actual in `emergency_vault.py`: `POST /api/v1/emergency/btg/override`).
3. **Unimplemented ECDSA Signing Format (`L179`)**: Sample append-only event shows `"doctorSignature": "SHA256withECDSA/MEQCID..."`, whereas NIRMAYA services compute plain SHA-256 hex digests without ECDSA keys.

**S3** notes frozen `Week 11 (Days 51-55) [CURRENT]` scheduling (`L378-395`) and `DISHA / HIPAA` references (`L6, L73`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/standards/federated-database-edge-architecture.md (`L1-396`)
                        ├── FDBS & Anti-Patterns (`L17-105`): API federation vs raw WAN SQL links
                        ├── Defects (`L13-239`): Encrypted SQLite 7x + /consents/notify + /btg/request + ECDSA
                        └── ADRs (`L256-396`): 8 /grill-me decisions + frozen Week 11 schedule
```

### Imports and Exports
- **Documentation Asset**: Registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Document Scope (lines 1–396)**:
   - Contrasts raw cross-hospital SQL anti-patterns (`L44-74`) with consent-bound FHIR APIs (`L77-105`), proposes 3-tier solo-doctor hosting (`L108-189`), models BTG emergency override (`L192-253`), and archives 8 `/grill-me` ADRs (`L256-396`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Architecture Stack & Route/Schema Alignment
- **Requirement**: Architecture specs must align API routes (`/v0.5/consents/hip/notify`, `/api/v1/emergency/btg/override`), cryptographic primitives (SHA-256 vs ECDSA), and storage encryption caveats (`sqlite+aiosqlite`).
- **Implementation State**: Audited against `backend/app/`, `frontend/src/app/`, and `docs/` companions.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-STD-FDBS-F01` | **S2** | `[DOC]` | `docs/standards/federated-database-edge-architecture.md:13,128,142,156,179,239,340` | Claims unencrypted edge `sqlite+aiosqlite` is encrypted (7x), cites wrong ABDM path `/v0.5/consents/notify` (`L156`) and wrong BTG route `/btg/request` (`L239`), and shows unimplemented `SHA256withECDSA` signature format (`L179`). |
| `DOC-STD-FDBS-F02` | **S3** | `[DOC]` | `docs/standards/federated-database-edge-architecture.md:6,73,378-395` | Retains `Week 11 [CURRENT]` frozen schedule (`L378-395`) and pre-DPDP `DISHA` compliance mentions (`L6, L73`). |
| `DOC-STD-FDBS-F03` | **S4** | `[DOC]` | `docs/standards/federated-database-edge-architecture.md:44-131,256-373` | Strong engineering synthesis of 3-tier Indian clinic topology and complete 8-branch `/grill-me` ADR log. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix ABDM/BTG Routes, Qualify SQLite Driver & Align Sample Event Hash (`DOC-STD-FDBS-F01`)
```diff
--- a/docs/standards/federated-database-edge-architecture.md
+++ b/docs/standards/federated-database-edge-architecture.md
@@ -12,3 +12,3 @@
 
-This technical document outlines the principles of database federation in healthcare, analyzes what works versus what fails catastrophically, details the **3-Tier Spectrum Architecture** (solving the "No-Database" solo doctor dilemma via a **Local-First Encrypted SQLite + Managed Cloud Tenant** model), and records the architectural decisions resolved through formal design evaluation (`/grill-me`).
+This technical document outlines the principles of database federation in healthcare, analyzes what works versus what fails catastrophically, details the **3-Tier Spectrum Architecture** (solving the "No-Database" solo doctor dilemma via a **Local-First SQLite (`sqlite+aiosqlite`) + Managed Cloud Tenant** model), and records the architectural decisions resolved through formal design evaluation (`/grill-me`).
 
@@ -127,3 +127,3 @@
 | :--- | :--- | :--- | :--- | :--- |
-| **Tier 1: Solo Doctor / Micro-Clinic** | Solo GPs, Pediatricians, Dental clinics (85% of market) | Lightweight PWA / Desktop App with embedded encrypted SQLite | Managed Multi-Tenant partition on NIRMAYA Cloud (PostgreSQL RLS) | NIRMAYA Cloud acts as 24/7 ABDM Gateway Bridge on doctor's behalf |
+| **Tier 1: Solo Doctor / Micro-Clinic** | Solo GPs, Pediatricians, Dental clinics (85% of market) | Lightweight PWA / Desktop App with embedded `sqlite+aiosqlite` store | Managed Multi-Tenant partition on NIRMAYA Cloud (PostgreSQL RLS) | NIRMAYA Cloud acts as 24/7 ABDM Gateway Bridge on doctor's behalf |
 | **Tier 2: Mid-Sized Clinic / Nursing Home** | 10–50 bed nursing homes, multi-specialty polyclinics | Dual-Mode Docker Compose appliance (`docker-compose.edge.yml`) | Minimal metadata & emergency backup only | Local edge appliance handles direct ABDM mTLS webhooks |
@@ -141,3 +141,3 @@
    │  - NIRMAYA Desktop / PWA Client                             │
-   │  - Embedded Local SQLite Database (Encrypted)               │
+   │  - Embedded Local SQLite Database (`sqlite+aiosqlite`)      │
    │  - Instant 0ms local response time                          │
@@ -155,3 +155,3 @@
    │      * Answers national ABHA discovery queries              │
-   │      * Handles consent notifications (/v0.5/consents/notify)│
+   │      * Handles consent notifications (/v0.5/consents/hip/notify)│
    │      * Streams encrypted FHIR bundles to other hospitals    │
@@ -178,3 +178,3 @@
      "signedAt": "2026-10-30T10:15:00.000Z",
-     "doctorSignature": "SHA256withECDSA/MEQCID..."
+     "payloadHash": "sha256:9f86d081884c7d659a2feaa0c55ad015..."
    }
@@ -238,3 +238,3 @@
 
-    ER->>Cloud: POST /api/v1/emergency/btg/request (Patient ABHA, Clinical Justification)
+    ER->>Cloud: POST /api/v1/emergency/btg/override (Patient ABHA, Clinical Justification)
     Cloud->>HPR: Verify Doctor HPR Registration & Active License
```
