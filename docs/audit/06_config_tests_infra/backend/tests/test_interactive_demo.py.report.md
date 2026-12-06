# Codebase Technical Audit Report: backend/tests/test_interactive_demo.py

**Target File**: `backend/tests/test_interactive_demo.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Interactive Demo Sandbox & Slide Deck Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_interactive_demo.py` (235 LOC, `17` test functions, `17/17 PASSED` in Batch B6-05 `pytest` run) tests `demo_service` directly (`SCEN-01` through `SCEN-05`, error paths, sandbox reset, 12 presentation slides) and via `conftest.client` REST routes (`/api/v1/demo/scenarios`, `/execute`, `/reset`, `/slides`). Inspection identified **one S2 defect (`L1-235`)**: omits an `autouse` isolation fixture to reset global `demo_service` sandbox state between tests and exercises completely unauthenticated state-mutating REST endpoints (`/api/v1/demo/.../execute`, `/reset`) while verifying synthetic metrics, plus **one S3 maintainability defect (`L4, L13`)**: `3` unused imports (`ScenarioExecutionResult`, `SlideDeckMetadata`, `DemoService`).

### Architectural Topology & Flow
```text
  demo_service (global singleton) + conftest.client
   ├── Unit Scenario Suite (L18-158): SCEN-01..05, invalid key, reset_sandbox_state(), 12 slides
   └── API Integration Suite (L161-235): Unauthenticated GET/POST /api/v1/demo/* without autouse reset
```

### Imports and Exports
- **Imports**: `pytest`, `ScenarioExecutionResult` (unused), `SlideDeckMetadata` (unused), `WorkflowStepTrace`, `DemoService` (unused), `demo_service` (`L1-15`).
- **Exports**: `17` tests (`3` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Direct Service Execution (`L18-158`)**:
   - Exercises all 5 curated scenarios (`SCEN-01`..`SCEN-05`), expects `KeyError` for unknown scenario IDs, checks `reset_sandbox_state()`, and validates 12 slide-deck metadata entries.
2. **REST Endpoint Integration (`L161-235`)**:
   - Calls `/api/v1/demo/scenarios`, executes `SCEN-01` and all scenarios in sequence, triggers `/api/v1/demo/reset`, and fetches `/api/v1/demo/slides` over `conftest.client` with no `Authorization` header.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Singleton State Isolation & Authenticated Admin Demo Controls
- **Requirement**: Tests exercising mutable process-wide singletons (`demo_service`) must use an `autouse` fixture resetting sandbox state before/after every test case; state-mutating endpoints should require authentication or enforce isolation checks (`401`/`403` when anonymous in hardened mode).
- **Implementation State**: No `autouse` fixture resets `demo_service` (`L161-235` mutates shared singleton state prior to any ordering change), unauthenticated `/execute` and `/reset` succeed with `200`, and `L4`/`L13` retain `3` unused imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-DEMO-01` | **S2** | `[TST]` | `backend/tests/test_interactive_demo.py:16-235` | Missing `autouse` fixture to reset mutable `demo_service` singleton between tests; validates unauthenticated `POST /execute` and `POST /reset` (`L190-235`) against synthetic scenario traces. |
| `TST-DEMO-02` | **S3** | `[MAINT]` | `backend/tests/test_interactive_demo.py:4,13` | `3` unused imports (`ScenarioExecutionResult`, `SlideDeckMetadata`, `DemoService`). |
| `TST-DEMO-03` | **S4** | `[COMP]` | `backend/tests/test_interactive_demo.py:18-158` | Full functional path matrix covering all 5 scenarios (`SCEN-01`..`SCEN-05`), unknown-ID `KeyError`, and 12-slide catalog integrity (`17/17 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Prune Unused Imports & Add `autouse` Singleton Sandbox Reset Fixture (`TST-DEMO-01`, `TST-DEMO-02`)
```diff
--- a/backend/tests/test_interactive_demo.py
+++ b/backend/tests/test_interactive_demo.py
@@ -1,19 +1,19 @@
 import pytest
 from app.schemas.demo import (
-    ScenarioExecutionResult,
-    SlideDeckMetadata,
     WorkflowStepTrace,
 )
-from app.services.demo_service import DemoService, demo_service
+from app.services.demo_service import demo_service
+
+
+@pytest.fixture(autouse=True)
+def reset_demo_singleton():
+    demo_service.reset_sandbox_state()
+    yield
+    demo_service.reset_sandbox_state()
```
