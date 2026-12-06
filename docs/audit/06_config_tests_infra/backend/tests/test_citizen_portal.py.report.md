# Codebase Technical Audit Report: backend/tests/test_citizen_portal.py

**Target File**: `backend/tests/test_citizen_portal.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / 3-Tile Citizen Portal (/patient) Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_citizen_portal.py` (354 LOC, `26` test functions, `26/26 PASSED` in Batch B6-03 `pytest` run) tests 3-tile health ID/medication/visit aggregation across adult, pediatric, and geriatric demo personas, plain-language frequency parsing (`1-0-1`, `PRN`), refill urgency windows, OPD QR token generation, and `/api/v1/patient/citizen-portal/*` routes. Inspection flagged **one S2 defect (`L89-197, L230-332`)**: `L166-178` asserts fragile wall-clock latency thresholds (`lat < 15.0` and avg `< 5.0`), `L230-332` replicates 7 boilerplate `ASGITransport(app=app)` blocks invoking `/patient/citizen-portal/*` completely unauthenticated against hardcoded mock personas (`"Arun Patel"`, `"Aarav Patel"`, `"Ramesh Patel"`), and unit tests couple directly to private service methods (`_parse_frequency_code`, `_calculate_refill_urgency`, `_cache`).

### Architectural Topology & Flow
```text
  clean_portal_cache (L23-27: autouse citizen_portal_service.clear_cache())
   ├── Persona & Dosing Engine Tests (L35-197): adult/pediatric/geriatric, private _parse_frequency_code/_cache
   ├── Hospital OPD QR Tests (L205-223): check-in token & facility context
   └── Unauthenticated API Tests (L230-332): 7x inline AsyncClient(ASGITransport(app=app)) without Auth
```

### Imports and Exports
- **Imports**: `time`, `pytest`, `AsyncClient`, `ASGITransport`, `app`, `citizen_portal_service`, `CitizenThreeTileResponse`, `CitizenHealthIdSummary` *(unused `L13`)*, `CitizenActiveMedicineItem` *(unused `L13`)*, `CitizenVisitReportItem` *(unused `L13`)*, `HospitalCheckInQrResponse` (`L7-19`).
- **Exports**: `clean_portal_cache` (`L23`) and `26` tests.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Persona Aggregation & Plain-Language Dosing (`L35-197`)**:
   - Exercises hardcoded adult (`34y`), pediatric (`5y`), and senior (`68y`) 3-tile fixtures, maps `1-0-1`/`0-1-0`/`1-1-1`/`0-0-1`/`PRN` to plain English time slots, verifies urgent/soon/none refill flags, and checks cached latency `< 5.0ms`.
2. **QR Token & REST API Suite (`L205-354`)**:
   - Generates `ABDM-CHECKIN-*` QR URLs (`3600s` TTL) and calls `/tiles`, `/qr-token`, `/medicines`, and `/visits` unauthenticated (`L230-332`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Non-Flaky Timing Assertions, Shared Auth Coverage & Public Interfaces
- **Requirement**: API portal endpoints serving patient PHI/medications/visits must verify caller authentication rather than anonymous HTTP `200`, remove unused schema imports (`L13`), avoid tight CI wall-clock assertions (`L177-178`), and reuse a fixture instead of 7 copied `ASGITransport` blocks.
- **Implementation State**: `L177-178` enforces wall-clock `< 5.0ms`; `L230-332` hits 7 routes without `Authorization` headers; `L13` imports 3 unused schema classes; `L89-197` calls private `_` methods.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CITIZEN-01` | **S2** | `[TST]` | `backend/tests/test_citizen_portal.py:89-197,230-332` | Wall-clock `< 5.0ms` latency assertion (`L177-178`), 7 unauthenticated `/patient/citizen-portal/*` endpoint assertions returning mock PHI (`L230-332`), and direct coupling to private `_parse_frequency_code`/`_calculate_refill_urgency`/`_cache` methods. |
| `TST-CITIZEN-02` | **S3** | `[MAINT]` | `backend/tests/test_citizen_portal.py:13,230-332` | 3 unused imports (`CitizenHealthIdSummary`, `CitizenActiveMedicineItem`, `CitizenVisitReportItem` at `L13`) and 7 duplicated `ASGITransport(app=app)` instantiations. |
| `TST-CITIZEN-03` | **S4** | `[ARCH]` | `backend/tests/test_citizen_portal.py:87-159,205-223,335-354` | Thorough verification of plain-language dosage slot conversion, refill threshold logic, schema roundtrips, and OPD QR token generation (`26/26 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune 3 Unused Imports & Share Async Client Fixture (`TST-CITIZEN-01`, `TST-CITIZEN-02`)
```diff
--- a/backend/tests/test_citizen_portal.py
+++ b/backend/tests/test_citizen_portal.py
@@ -11,11 +11,7 @@
 from app.main import app
 from app.services.citizen_portal_service import citizen_portal_service
 from app.schemas.citizen_portal import (
     CitizenThreeTileResponse,
-    CitizenHealthIdSummary,
-    CitizenActiveMedicineItem,
-    CitizenVisitReportItem,
     HospitalCheckInQrResponse,
 )
```
