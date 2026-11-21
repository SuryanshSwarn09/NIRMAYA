# Codebase Technical Audit Report: api/v1/endpoints/demo.py

**Target File**: `backend/app/api/v1/endpoints/demo.py`  
**Subsystem**: Backend API / Interactive Guided Demo & Presentation Deck  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/demo.py` exposes RESTful endpoints supporting reproducible interactive demonstrations of the NIRMAYA healthcare platform, including automated scenario execution, sandbox state reset, and a 12-slide comprehensive capstone defense presentation deck with ASCII architecture diagrams. The module facilitates seamless testing and evaluation. However, **every endpoint in the `/demo` router is completely unauthenticated**. Anonymous public callers can trigger live scenario pipelines (`execute_demonstration_scenario`), reset the demonstration sandbox (`reset_sandbox_state`) causing denial-of-service during active presentations, and exfiltrate architectural designs and slides. Furthermore, container security headers are manually injected via per-route loops across all 5 endpoints.

### Architectural Topology & Flow
```
                           [Anonymous Caller / Presenter]
                                         │
                                         ▼
                 FastAPI Router (`/demo`, tags=["Interactive Guided Demo"])
                     (CRITICAL: NO AUTHENTICATION DEPENDENCIES)
                                         │
         ┌───────────────────────────────┼───────────────────────────────┐
         ▼                               ▼                               ▼
[`/scenarios`, `/{id}`]        [`/scenarios/{id}/execute`]         [`/reset`, `/slides`]
  - List Catalog (5 Scenarios)   - Executes atomic steps             - Resets Sandbox State
  - Fetch Telemetry & Steps      - Returns Verification Proofs       - Exports 12-Slide Deck
         │                               │                               │
         └───────────────────────┬───────┴───────────────────────────────┘
                                 │ (Per-handler security header loop)
                                 ▼
                     `demo_service` (Service Layer)
                                 │
                     In-Memory Demonstration State
```

### Imports and Exports
- **External Imports**: `typing.Any`, `typing.Dict`, `typing.List`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Response`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.demo.DemoScenario`, `ScenarioExecutionResult`, `SlideDeckMetadata`
  - `app.services.demo_service.demo_service`
- **Exposed Routes**:
  - `GET /demo/scenarios` -> `list_demonstration_scenarios`
  - `GET /demo/scenarios/{scenario_id}` -> `get_demonstration_scenario`
  - `POST /demo/scenarios/{scenario_id}/execute` -> `execute_demonstration_scenario`
  - `POST /demo/reset` -> `reset_sandbox_state`
  - `GET /demo/slides` -> `get_presentation_slide_deck`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Header Injection Pattern**:
   - Each endpoint handler iterates through the dictionary returned by `get_container_security_headers()` and manually assigns them to `response.headers`.

2. **Scenario Discovery (`list_demonstration_scenarios`, `get_demonstration_scenario`)**:
   - `list_demonstration_scenarios`: Invokes `demo_service.list_scenarios()`, returning 5 pre-configured scenarios illustrating ABDM workflows, emergency overrides, and CDS checks.
   - `get_demonstration_scenario`: Accepts `scenario_id` path parameter, querying `demo_service.get_scenario(scenario_id)`. If absent, raises 404.

3. **Live Scenario Execution (`execute_demonstration_scenario`)**:
   - Accepts a `scenario_id` and executes atomic simulation steps via `demo_service.execute_scenario(scenario_id)`. Returns cryptographic hashes, simulated latencies, and assertion proofs.
   - Lacks user authentication, allowing anyone on the network to invoke CPU-intensive mock pipelines.

4. **Sandbox Reset & Presentation Export (`reset_sandbox_state`, `get_presentation_slide_deck`)**:
   - `reset_sandbox_state`: Invokes `demo_service.reset_sandbox_state()`, clearing demo state and resetting counters to an initial baseline. Unauthenticated invocation can interrupt active demonstrations.
   - `get_presentation_slide_deck`: Returns a structured 12-slide presentation deck with ASCII architectural diagrams, capstone defense narratives, and project metrics.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Demonstration Sandbox Isolation & Execution Authorization
- **Requirement**: Execution of state-altering demo scenarios and sandbox resets must be restricted to authorized presenters, administrators, or gated behind dedicated non-production environment flags.
- **Implementation State**: `execute_demonstration_scenario` (lines 48–64) and `reset_sandbox_state` (lines 66–77) are exposed to public unauthenticated HTTP requests without rate limiting or role validation. An attacker can repeatedly reset the sandbox during an active defense or evaluation presentation.

### 2. Invariant: Telemetry & Intellectual Property Protection
- **Requirement**: Internal defense slides, platform telemetry benchmarks, and architecture blueprints should not be exposed to unauthenticated public web traffic in production deployments.
- **Implementation State**: `get_presentation_slide_deck` (lines 80–89) serves the complete defense slide deck to any requester.

### 3. Invariant: Clean Layering of Security Headers
- **Requirement**: Security headers (`X-Content-Type-Options`, `X-Frame-Options`, CSP) should be applied uniformly by ASGI middleware.
- **Implementation State**: The per-handler loop appears verbatim across all 5 routes (lines 23, 36, 55, 74, 87), introducing code duplication and maintenance friction.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-DEMO-EP-F01` | **S1** | `[SEC]` | `demo.py:66-77` | `reset_sandbox_state` (`POST /demo/reset`) lacks authentication, allowing arbitrary external callers to wipe or reset active sandbox state. |
| `BE-DEMO-EP-F02` | **S1** | `[SEC]` | `demo.py:48-64` | `execute_demonstration_scenario` is unauthenticated, allowing arbitrary callers to trigger live demo scenario execution and mock pipelines. |
| `BE-DEMO-EP-F03` | **S2** | `[SEC]` | `demo.py:79-89` | `get_presentation_slide_deck` exposes structured capstone defense slides, architecture diagrams, and internal engineering metrics to unauthenticated callers. |
| `BE-DEMO-EP-F04` | **S3** | `[QUAL]` | `demo.py:23,36,55,74,87` | Repetitive boilerplate container security header loop duplicated across all 5 endpoints instead of using FastAPI middleware. |
| `BE-DEMO-EP-F05` | **S4** | `[DOC]` | `demo.py:12` | Missing environment guard documentation restricting the `/demo` router from loading in production environments. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Administrator Authentication on Demo Execution & Reset (`BE-DEMO-EP-F01`, `BE-DEMO-EP-F02`)
```diff
--- a/backend/app/api/v1/endpoints/demo.py
+++ b/backend/app/api/v1/endpoints/demo.py
@@ -1,7 +1,10 @@
 from typing import Any, Dict, List
-from fastapi import APIRouter, HTTPException, Response, status
+from fastapi import APIRouter, Depends, HTTPException, Response, status
 
+from app.core.dependencies import get_current_user, require_roles
 from app.core.container_security import get_container_security_headers
+from app.models.enums import UserRole
+from app.models.user import User
 from app.schemas.demo import (
     DemoScenario,
     ScenarioExecutionResult,
@@ -50,6 +53,7 @@ router = APIRouter(prefix="/demo", tags=["Interactive Guided Demo & Presentation
     description="Triggers reproducible execution of a demonstration scenario, generating cryptographic proofs and live telemetry.",
     response_model=ScenarioExecutionResult,
 )
-async def execute_demonstration_scenario(scenario_id: str, response: Response) -> ScenarioExecutionResult:
+async def execute_demonstration_scenario(
+    scenario_id: str,
+    response: Response,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
+) -> ScenarioExecutionResult:
     """Execute all atomic steps of a scenario and return verification assertions."""
@@ -69,6 +73,9 @@ router = APIRouter(prefix="/demo", tags=["Interactive Guided Demo & Presentation
     response_model=Dict[str, Any],
 )
-async def reset_sandbox_state(response: Response) -> Dict[str, Any]:
+async def reset_sandbox_state(
+    response: Response,
+    current_user: User = Depends(require_roles([UserRole.ADMIN])),
+) -> Dict[str, Any]:
     """Reset demonstration sandbox environment."""
```
