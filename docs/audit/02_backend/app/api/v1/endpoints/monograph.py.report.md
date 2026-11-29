# Codebase Technical Audit Report: api/v1/endpoints/monograph.py

**Target File**: `backend/app/api/v1/endpoints/monograph.py`  
**Subsystem**: Backend API / Academic Project Monograph & IEEE Research Deliverables  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/monograph.py` exposes 22 read-only GET endpoints serving the NIRMAYA academic engineering monograph, chapter outlines, formal mathematical proofs, benchmark scorecards, formatted academic citations, and Phase 6 (Days 91–95) IEEE Transactions capstone manuscript datasets (Tables I–VIII, Algorithms 1–3, LaTeX math formulations, and 26 citations). While strictly read-only, mounting this large academic publication subsystem without authentication or environment gating into the live clinical API presents operational and security risks: benchmark and infrastructure specification endpoints (`/benchmarks`, `/manuscript/table-4` through `table-7`) disclose internal cluster topologies, PostgreSQL `ltree` performance boundaries, edge hardware specs, and cryptographic execution latencies to unauthenticated callers; exposing 22 non-clinical thesis routes in production expands OpenAPI schema bloat; and every single handler duplicates the manual container security header injection loop across 22 functions.

### Architectural Topology & Flow
```
                        [Reviewer / Evaluator / Public Client]
                                          │
                                          ▼
                   FastAPI Router (`monograph.py`, 22 Unauthenticated Routes)
                                          │
         ┌────────────────────────────────┼────────────────────────────────┐
         ▼                                ▼                                ▼
[Monograph & Chapters]            [Proofs & Benchmarks]          [IEEE Days 91-95 Manuscript]
 - `GET /overview`                 - `GET /proofs`                - `GET /manuscript/day91..95`
 - `GET /chapters`, `/{slug}`      - `GET /proofs/{id}`           - `GET /manuscript/table-1..8`
 - `GET /citations`, `/catalog`    - `GET /benchmarks`            - `GET /manuscript/algorithms`
                                   (Testbed/Perf Disclosures)     - `GET /manuscript/math-formulations`
         │                                │                                │
         └────────────────────────────────┼────────────────────────────────┘
                                          │ (22x Per-handler security header loop)
                                          ▼
                                `monograph_service`
                                          │
                        In-Memory Static Academic Repository
```

### Imports and Exports
- **External Imports**: `typing.Any` (unused), `typing.Dict` (unused), `typing.List`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Response`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.monograph.ArchitecturalProof`, `BenchmarkSummary`, `CitationItem`, `CitationCatalogSummary`, `MonographChapter`, `MonographMetadataResponse`, `IeeeManuscriptDay91Overview`..`Day95Overview`, `AlgorithmListingItem`, `MathematicalFormulationItem`, `NotationTableSummary`, `TableIRelatedWorksMatrix`, `TraceTableSummary`, `TableIVTestbedSummary`..`TableVIIIStatisticalSignificanceSummary`
  - `app.services.monograph_service.monograph_service`
- **Exposed Routes (22 total)**:
  - `GET /overview`, `/chapters`, `/chapters/{slug}`, `/proofs`, `/proofs/{proof_id}`, `/benchmarks`, `/citations`, `/citations/catalog`
  - `GET /manuscript/day91`, `/manuscript/table-1`, `/manuscript/day92`, `/manuscript/algorithms`, `/manuscript/math-formulations`, `/manuscript/day93`, `/manuscript/trace-table`, `/manuscript/notation-table`, `/manuscript/day94`, `/manuscript/table-4`..`table-8`, `/manuscript/day95`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Core Monograph Endpoints (lines 38–148)**:
   - `get_monograph_overview`, `list_monograph_chapters`, `get_monograph_chapter`: Serve 10-chapter thesis outlines and section metadata. Raise HTTP 404 if `slug` is missing.
   - `list_architectural_proofs`, `get_architectural_proof`: Return formal theorem proofs for Verhoeff check digits, Merkle hash chains, and Scoped TRBAC.
   - `list_monograph_benchmarks`, `list_academic_citations`: Return static performance scorecard records and formatted citations (IEEE, APA, BibTeX).

2. **IEEE Manuscript Sections & Evaluation Tables (lines 154–379)**:
   - Delivers structured endpoints corresponding to research milestones Day 91 through Day 95:
     - Day 91 (`get_ieee_manuscript_day91_endpoint`, `get_table_1_matrix_endpoint`): Related works gap matrix comparing NIRMAYA with OpenMRS, Bahmni, Epic, Medplum, and ABDM Reference.
     - Day 92 (`get_ieee_manuscript_day92_endpoint`, `list_algorithms_endpoint`, `list_math_formulations_endpoint`): Dual-plane threat model, mathematical formulations, and Algorithms 1–3.
     - Day 93 (`get_ieee_manuscript_day93_endpoint`, `get_trace_table_endpoint`, `get_notation_table_endpoint`): Proxy custody logic and trace/notation tables II–III.
     - Day 94–95 (`get_ieee_manuscript_day94_endpoint`, `get_table_4_endpoint`..`table_8_endpoint`, `get_ieee_manuscript_day95_endpoint`, `get_citation_catalog_endpoint`): Testbed hardware specs, throughput saturation curves (1k–50k req/s), Curve25519/AES-GCM timings, PostgreSQL `ltree` vs CTE latency comparisons, statistical tests, and camera-ready citation catalog.

3. **Repeated Boilerplate Pattern**:
   - All 22 endpoints perform an identical 2-line loop injecting `get_container_security_headers()` onto `response.headers` before delegating synchronously to `monograph_service`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Production Attack Surface & Testbed Reconnaissance Control
- **Requirement**: Non-clinical academic manuscript routes, experimental testbed cluster hardware inventories, saturation bottleneck data, and cryptographic latency measurements should be gated behind environment flags (`ENVIRONMENT != "production"`) or authentication rather than exposed unconditionally on production hospital API gateways.
- **Implementation State**: Lines 35–379 expose 22 unauthenticated public endpoints including `/benchmarks` and `/manuscript/table-4` through `/manuscript/table-7`, revealing cluster hardware specs, edge appliance specs, `ltree` query characteristics, and load tolerance profiles.

### 2. Invariant: Separation of Clinical Operational Planes from Documentation Artifacts
- **Requirement**: Static academic thesis manuscripts should be served as static documentation assets (e.g., GitBook / LaTeX artifacts) or isolated behind an optional documentation sub-app, avoiding tight coupling and OpenAPI bloat on the transactional clinical REST API.
- **Implementation State**: `monograph.py` couples 22 static manuscript endpoints and 22 bespoke Pydantic models directly into `api/v1` runtime routing.

### 3. Invariant: DRY Security Middleware & Response Caching
- **Requirement**: HTTP security headers belong in global FastAPI ASGI middleware, unused imports must be eliminated, and static monograph JSON endpoints should declare HTTP `Cache-Control` directives.
- **Implementation State**: The 2-line security header loop is copied **22 times** across every route handler, `Any` and `Dict` are unused on line 6, and no caching headers are emitted.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-MONO-EP-F01` | **S2** | `[SEC]` | `monograph.py:122-134,284-338` | Unauthenticated `/benchmarks` and `/manuscript/table-4`..`table-7` endpoints disclose cluster testbed hardware specs, edge mini-PC topologies, saturation throughput boundaries, and cryptographic latency profiles without authentication or environment gating. |
| `BE-MONO-EP-F02` | **S2** | `[QUAL]` | `monograph.py:35-379` | 22 static academic thesis and IEEE manuscript routes are permanently mounted into the clinical production API surface without `settings.ENVIRONMENT` gating, causing OpenAPI bloat and non-clinical maintenance coupling. |
| `BE-MONO-EP-F03` | **S3** | `[QUAL]` | `monograph.py:47,61,75,...,377` | Severe DRY violation repeating identical `get_container_security_headers()` response header injection boilerplate across all 22 handlers instead of middleware, plus missing HTTP `Cache-Control` headers. |
| `BE-MONO-EP-F04` | **S3** | `[QUAL]` | `monograph.py:6` | Unused `typing.Any` and `typing.Dict` imports retained in module header. |
| `BE-MONO-EP-F05` | **S4** | `[DOC]` | `monograph.py:1-4,267-351` | Module docstring omits explicit note clarifying that Tables IV–VIII serve frozen experimental IEEE manuscript figures rather than live production telemetry. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Non-Production Environment Gate & Remove Redundant Header Loops (`BE-MONO-EP-F01`, `BE-MONO-EP-F02`, `BE-MONO-EP-F03`, `BE-MONO-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/monograph.py
+++ b/backend/app/api/v1/endpoints/monograph.py
@@ -3,10 +3,12 @@
 Serves table of contents, formal mathematical proofs, empirical benchmarks, and citations.
 """
 
-from typing import Any, Dict, List
-from fastapi import APIRouter, HTTPException, Response, status
+from typing import List
+from fastapi import APIRouter, Depends, HTTPException, Response, status
 
+from app.core.config import settings
+from app.core.dependencies import get_current_user
 from app.core.container_security import get_container_security_headers
 from app.schemas.monograph import (
     ArchitecturalProof,
@@ -32,7 +34,15 @@ from app.schemas.monograph import (
 )
 from app.services.monograph_service import monograph_service
 
-router = APIRouter()
+def _require_non_production_or_auth() -> None:
+    if settings.ENVIRONMENT == "production":
+        raise HTTPException(
+            status_code=status.HTTP_404_NOT_FOUND,
+            detail="Academic monograph endpoints are disabled in production",
+        )
+
+router = APIRouter(
+    dependencies=[Depends(_require_non_production_or_auth)],
+)
 
 
 @router.get(
```
