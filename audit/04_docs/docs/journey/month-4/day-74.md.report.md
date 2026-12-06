# Codebase Technical Audit Report: docs/journey/month-4/day-74.md

**Target File**: `docs/journey/month-4/day-74.md`  
**Subsystem**: Phase 4 Docs / Day 74 Edge Node Appliance & Local-First Sync Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-4/day-74.md` (108 LOC) logs Milestone `15-04`, documenting the `< 512 MB` PHC Edge Appliance (`docker-compose.edge.yml`, `Caddyfile.edge`, `.env.edge.example`), append-only Merkle/SHA-256 event ledger (`edge_sync.py`, `edge_sync_service.py`), client `offlineQueue.ts`, `EdgeNodeSyncCard.tsx`, `16/16` `test_edge_node_sync.py` cases, and `614/614` backend tests. One **S2 eight-fold broken `file:///` links & unencrypted SQLite overclaim** defect exists:
1. **Eight Hardcoded Local Windows `file:///` URIs + Plain SQLite vs `"SQLite Encrypted"` (`L6, L61, L66 [x2], L68, L74, L83, L90, L98, L104`)**: Eight links (`L66 [x2], L68, L74, L83, L90, L98, L104`) point to `file:///e:/nirmaya-side/...`, breaking GitBook/GitHub navigation. Furthermore, `L6` claims **`SQLite Encrypted`** while `L61` mounts unencrypted `sqlite+aiosqlite:////data/nirmaya_edge.db` (no SQLCipher encryption).

**S3** issues involve inline TeX (`$< 512\text{ MB}$` at `L16, L64`) and omitted Phase 2/3 caveats (`process_sync_batch_push` discarding clinical data into volatile RAM, unauthenticated `/edge/sync/*` endpoints, and `offlineQueue.ts` plaintext localStorage PHI + `Math.random` SHA-256 chaining).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-4/day-74.md (`L1-108`)
                        ├── Edge Topology (`L24-53`): UI (192M) + API (256M) + SQLite -> Uplink Push/Pull
                        ├── Defect (`L6,61,66-104`): 8 file:/// URIs + unencrypted sqlite+aiosqlite
                        └── Metrics (`L104-107`): 16/16 edge_node_sync, 614/614 cumulative
```

### Imports and Exports
- **Journey Entry**: Historical Milestone `15-04` engineering log linked by `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **PHC Turnkey Edge Stack & Store-and-Forward Event Sync (lines 1–108)**:
   - Explains 256M/192M/64M resource caps (`L61-64`), `ClinicalEventLogEntry` Merkle hash-chaining (`L69-77`), bidirectional `/api/v1/edge/sync/*` endpoints (`L84-88`), browser `offlineQueue.ts` helpers (`L90-92`), `EdgeNodeSyncCard.tsx` (`L94-98`), and `614/614` test results (`L104-107`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Relative Repository URIs & Accurate Storage Encryption Status
- **Requirement**: Replace all 8 `file:///e:/nirmaya-side/...` URIs (`L66-104`) with relative links, align `L6`'s `SQLite Encrypted` wording with `sqlite+aiosqlite` (`L61`), convert `$< 512\text{ MB}$` (`L16, L64`), and note volatile edge buffer / plaintext localStorage caveats.
- **Implementation State**: Eight local URIs break off-machine and `L6` overstates SQLite encryption.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D74-F01` | **S2** | `[DOC]` | `docs/journey/month-4/day-74.md:6,61,66,68,74,83,90,98,104` | Hardcodes 8 local Windows `file:///e:/nirmaya-side/...` URIs and labels unencrypted `sqlite+aiosqlite` (`L61`) as `SQLite Encrypted` (`L6`). |
| `DOC-JRN-D74-F02` | **S3** | `[DOC]` | `docs/journey/month-4/day-74.md:16,64,79,84-92,96` | Uses inline TeX (`L16, L64`) and omits Phase 2/3 volatile RAM ledger, push payload discarding, unauthenticated `/edge/*`, and plaintext `localStorage` PHI / `Math.random` chain caveats (`L79, L84-96`). |
| `DOC-JRN-D74-F03` | **S4** | `[DOC]` | `docs/journey/month-4/day-74.md:24-53,104-107` | Clear store-and-forward architecture diagram and `614/614` test pass rollup. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace All 8 `file:///` URIs, Align SQLite Note & Clean TeX (`DOC-JRN-D74-F01`, `DOC-JRN-D74-F02`)
```diff
--- a/docs/journey/month-4/day-74.md
+++ b/docs/journey/month-4/day-74.md
@@ -3,19 +3,19 @@
 **Milestone:** 15-04 (Week 15: Dual-Mode Edge Appliance, Docker Containerization & Cloud CI/CD)  
 **Status:** Completed  
 **Cumulative Test Suite:** 614/614 Passing (100% Green across 38 Test Modules)  
-**Appliance Target:** Single-Workstation PHC Edge Hardware (< 512MB RAM Budget, SQLite Encrypted)  
+**Appliance Target:** Single-Workstation PHC Edge Hardware (< 512MB RAM Budget, Embedded SQLite)  
 
 ---
 
 ## 1. Architectural Overview & Engineering Intent
 
 Day 74 equips NIRMAYA with resilient, offline-first clinical operating capabilities designed specifically for primary health centers (PHCs), sub-centers, and solo rural clinic practitioners who operate in areas with unreliable electricity and intermittent internet connectivity.
 
 The architecture introduces two foundational systems:
 1. **Turnkey Edge Node Appliance Topology (`docker-compose.edge.yml`)**:
-   - A single-workstation, lightweight container stack strictly constrained to $< 512\text{ MB}$ total memory budget.
+   - A single-workstation, lightweight container stack strictly constrained to < 512 MB total memory budget.
@@ -61,44 +61,44 @@
   - `backend`: Memory limit `256M`, single worker (`WEB_CONCURRENCY=1`), embedded SQLite connection (`sqlite+aiosqlite:////data/nirmaya_edge.db`).
   - `frontend`: Memory limit `192M`, standalone Next.js server on internal port 3000.
   - `caddy`: Memory limit `64M`, reverse proxy terminating HTTP/HTTPS on port 80/443.
-- Combined memory reservation: **$< 512\text{ MB}$**, enabling operation on Raspberry Pi 5 or low-power clinic laptops.
+- Combined memory reservation: **< 512 MB**, enabling operation on Raspberry Pi 5 or low-power clinic laptops.
 - Defined local persistent volume: `edge_data:/data` and isolated edge network `nirmaya-edge-net`.
-- Configured local Caddy ingress specification ([`Caddyfile.edge`](file:///e:/nirmaya-side/Caddyfile.edge)) and configuration blueprint ([`.env.edge.example`](file:///e:/nirmaya-side/.env.edge.example)).
+- Configured local Caddy ingress specification ([`Caddyfile.edge`](../../../Caddyfile.edge)) and configuration blueprint ([`.env.edge.example`](../../../.env.edge.example)).
 
-### B. Append-Only Clinical Event Log & Store-and-Forward Schemas ([`backend/app/schemas/edge_sync.py`](file:///e:/nirmaya-side/backend/app/schemas/edge_sync.py))
+### B. Append-Only Clinical Event Log & Store-and-Forward Schemas ([`backend/app/schemas/edge_sync.py`](../../../backend/app/schemas/edge_sync.py))
@@ -71,28 +71,28 @@
-### C. Edge Synchronization Engine ([`backend/app/services/edge_sync_service.py`](file:///e:/nirmaya-side/backend/app/services/edge_sync_service.py))
+### C. Edge Synchronization Engine ([`backend/app/services/edge_sync_service.py`](../../../backend/app/services/edge_sync_service.py))
@@ -80,25 +80,25 @@
-### D. Edge Management & Sync REST Endpoints ([`backend/app/api/v1/endpoints/edge_sync.py`](file:///e:/nirmaya-side/backend/app/api/v1/endpoints/edge_sync.py))
+### D. Edge Management & Sync REST Endpoints ([`backend/app/api/v1/endpoints/edge_sync.py`](../../../backend/app/api/v1/endpoints/edge_sync.py))
@@ -87,16 +87,16 @@
-### E. Client-Side Offline Queue Manager ([`frontend/src/lib/offlineQueue.ts`](file:///e:/nirmaya-side/frontend/src/lib/offlineQueue.ts))
+### E. Client-Side Offline Queue Manager ([`frontend/src/lib/offlineQueue.ts`](../../../frontend/src/lib/offlineQueue.ts))
@@ -95,12 +95,12 @@
-- Mounted in [`/doctor`](file:///e:/nirmaya-side/frontend/src/app/doctor/page.tsx).
+- Mounted in [`/doctor`](../../../frontend/src/app/doctor/page.tsx).
 
 ---
 
 ## 3. Verification & Validation Metrics
 
-- **Dedicated Edge Sync Test Suite:** 16/16 tests passing in [`backend/tests/test_edge_node_sync.py`](file:///e:/nirmaya-side/backend/tests/test_edge_node_sync.py) (100% green in 1.92s).
+- **Dedicated Edge Sync Test Suite:** 16/16 tests passing in [`backend/tests/test_edge_node_sync.py`](../../../backend/tests/test_edge_node_sync.py) (100% green in 1.92s).
```
