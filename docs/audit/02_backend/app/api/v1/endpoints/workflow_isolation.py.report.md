# Codebase Technical Audit Report: api/v1/endpoints/workflow_isolation.py

**Target File**: `backend/app/api/v1/endpoints/workflow_isolation.py`  
**Subsystem**: Backend API / Pediatric & Geriatric Dependent Workflow Isolation  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/app/api/v1/endpoints/workflow_isolation.py` provides 7 endpoints under `/patients/proxy/workflow` managing zero-contamination context isolation between primary citizen accounts and their dependent children (pediatric UIP immunizations, WHO anthropometric growth history) or senior parents (Comprehensive Geriatric Assessments, Beers Criteria polypharmacy alerts, fall-risk TUG scores) under DPDP Act 2023 Sec 9. Critically, **all 7 endpoints completely lack user authentication and guardian-to-dependent relationship validation**. Anonymous attackers can list switchable vault contexts, switch active contexts on behalf of arbitrary `requested_by_user_id` accounts, read and forge children's Universal Immunization Programme (UIP) vaccination records, and read or modify senior citizens' geriatric polypharmacy assessments across arbitrary IDs.

### Architectural Topology & Flow
```
                       [Guardian / Caregiver / Attacker]
                                        │
                                        ▼
        FastAPI Router (`/patients/proxy/workflow`, ZERO AUTHENTICATION)
                                        │
         ┌──────────────────────────────┼──────────────────────────────┐
         ▼                              ▼                              ▼
[Context Switching]            [Pediatric Dependent EHR]      [Geriatric Dependent EHR]
 - `GET /contexts`              - `GET/POST /pediatric/        - `GET/POST /geriatric/
 - `POST /switch`                       {child_id}/...`                {senior_id}/assessment`
   (Defaults `pat-priya-sharma-01`) (Read & Log Immunizations)  (Read & Mutate CGA / Beers)
         │                              │                              │
         └──────────────────────────────┼──────────────────────────────┘
                                        │ (7x Duplicated Header Boilerplate)
                                        ▼
                          `workflow_isolation_service`
                                        │
                     In-Memory Pediatric & Geriatric Store
```

### Imports and Exports
- **External Imports**: `typing.Any`, `typing.Dict`, `typing.Optional` (all 3 unused), `typing.List`, `fastapi.APIRouter`, `fastapi.HTTPException`, `fastapi.Query`, `fastapi.Response`, `fastapi.status`.
- **Internal Imports**:
  - `app.core.container_security.get_container_security_headers`
  - `app.schemas.workflow_isolation.DependentContextSummary`, `GeriatricAssessmentProfile`, `PediatricGrowthObservation`, `PediatricImmunizationMilestone`, `WorkflowSwitchRequest`, `WorkflowSwitchResponse`
  - `app.services.workflow_isolation_service.workflow_isolation_service`
- **Exposed Routes**:
  - `GET /patients/proxy/workflow/contexts` -> `list_available_contexts`
  - `POST /patients/proxy/workflow/switch` -> `switch_vault_context`
  - `GET /patients/proxy/workflow/pediatric/{child_id}/immunizations` -> `get_pediatric_immunizations`
  - `POST /patients/proxy/workflow/pediatric/{child_id}/immunizations` -> `record_pediatric_immunization`
  - `GET /patients/proxy/workflow/pediatric/{child_id}/growth` -> `get_pediatric_growth_history`
  - `GET /patients/proxy/workflow/geriatric/{senior_id}/assessment` -> `get_geriatric_assessment`
  - `POST /patients/proxy/workflow/geriatric/{senior_id}/assessment` -> `update_geriatric_assessment`

---

## Layer B: Plain-Language Developer Walkthrough

1. **Context Discovery & Switching (`list_available_contexts`, `switch_vault_context`, lines 21–61)**:
   - `list_available_contexts`: Defaults `user_id` to hardcoded mock identity `"pat-priya-sharma-01"` and enumerates all linked pediatric and geriatric personas unauthenticated.
   - `switch_vault_context`: Trusts `payload.requested_by_user_id` directly from the unauthenticated JSON body to execute a context transition into `target_patient_id`.

2. **Pediatric Immunization & Growth Endpoints (lines 63–117)**:
   - `get_pediatric_immunizations` & `get_pediatric_growth_history`: Return minor children's immunization records and WHO anthropometric growth curves directly by `{child_id}` without verifying caller identity or parental guardianship.
   - `record_pediatric_immunization`: Allows any anonymous HTTP caller to log UIP vaccination doses (with batch numbers and administering facility metadata) onto any child's medical timeline.

3. **Geriatric Assessment Endpoints (`get_geriatric_assessment`, `update_geriatric_assessment`, lines 119–153)**:
   - Allows anonymous callers to view and overwrite senior patients' fall-risk TUG scores, Katz ADL scores, polypharmacy drug-safety alerts, and caregiver notes via `{senior_id}`. All 7 handlers duplicate security header loops plus `X-Dependent-Context-Isolated: true`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Minor Child & Senior Dependent Record Authentication & Proxy Enforcement
- **Requirement**: Accessing or modifying pediatric immunization/growth data (protected minor data under DPDP Act Sec 9) or geriatric polypharmacy assessments requires JWT authentication (`get_current_user`) paired with active proxy authorization (`family_proxy_service.verify_proxy_access_permission`) or treating clinician status.
- **Implementation State**: Lines 63–153 omit caller authentication completely, leaving minor and senior clinical profiles open to unauthenticated read/write tampering (BOLA / IDOR).

### 2. Invariant: Session-Bound Context Transitions
- **Requirement**: Switching active EHR vault context must extract the initiating user strictly from verified JWT claims (`current_user.id`) rather than trusting a spoofable `requested_by_user_id` JSON body field or defaulting to a hardcoded demo persona.
- **Implementation State**: `switch_vault_context` (line 56) passes attacker-supplied `payload.requested_by_user_id`, and `list_available_contexts` (line 29) embeds hardcoded `"pat-priya-sharma-01"` as default query parameter.

### 3. Invariant: DRY Middleware & Import Cleanliness
- **Requirement**: Repeated container security headers and workflow-isolation response headers belong in router/ASGI middleware, and unused imports must be removed.
- **Implementation State**: All 7 handlers duplicate identical header loops (lines 32, 50, 74, 94, 112, 130, 149) and line 1 retains unused `Any`, `Dict`, and `Optional` imports.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `BE-WFI-EP-F01` | **S1** | `[SEC]` | `workflow_isolation.py:63-153` | Pediatric UIP vaccination/growth (`{child_id}`) and Geriatric assessment (`{senior_id}`) endpoints lack authentication and guardian proxy checks, allowing unauthenticated attackers to read and tamper with dependent minors' and seniors' clinical records. |
| `BE-WFI-EP-F02` | **S1** | `[SEC]` | `workflow_isolation.py:21-61` | `list_available_contexts` and `switch_vault_context` omit authentication, trusting client-supplied `user_id` / `requested_by_user_id` to enumerate dependent contexts and trigger unauthorized EHR context switches. |
| `BE-WFI-EP-F03` | **S2** | `[SEC]` | `workflow_isolation.py:29` | Hardcoded mock patient persona `"pat-priya-sharma-01"` exposed as default query parameter in OpenAPI schema for `list_available_contexts`. |
| `BE-WFI-EP-F04` | **S3** | `[QUAL]` | `workflow_isolation.py:1,32,50,74,94,112,130,149` | Unused `Any`, `Dict`, `Optional` imports and 7x duplicated container security header + `X-Dependent-Context-Isolated` boilerplate loops across every handler. |
| `BE-WFI-EP-F05` | **S4** | `[DOC]` | `workflow_isolation.py:15-18` | Missing documentation explaining how JWT context claims are re-scoped after `/switch` to prevent cross-dependent UI/API state contamination under DPDP Act Sec 9. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce User Authentication, Caller Binding & Clinical Privilege Checks (`BE-WFI-EP-F01`, `BE-WFI-EP-F02`, `BE-WFI-EP-F03`, `BE-WFI-EP-F04`)
```diff
--- a/backend/app/api/v1/endpoints/workflow_isolation.py
+++ b/backend/app/api/v1/endpoints/workflow_isolation.py
@@ -1,7 +1,10 @@
-from typing import Any, Dict, Optional
-from fastapi import APIRouter, HTTPException, Query, Response, status
+from typing import List
+from fastapi import APIRouter, Depends, HTTPException, Response, status
 
+from app.core.dependencies import get_current_user, require_roles
 from app.core.container_security import get_container_security_headers
+from app.models.enums import UserRole
+from app.models.user import User
 from app.schemas.workflow_isolation import (
     DependentContextSummary,
     GeriatricAssessmentProfile,
@@ -15,6 +18,7 @@ from app.services.workflow_isolation_service import workflow_isolation_service
 router = APIRouter(
     prefix="/patients/proxy/workflow",
     tags=["Workflow Isolation & Dependent EHR View Segmentation"],
+    dependencies=[Depends(get_current_user)],
 )
 
@@ -26,14 +30,14 @@ router = APIRouter(
 async def list_available_contexts(
     response: Response,
-    user_id: str = Query("pat-priya-sharma-01", description="Guardian user ID"),
+    current_user: User = Depends(get_current_user),
 ) -> List[DependentContextSummary]:
     """Retrieve switchable patient contexts."""
     for header, value in get_container_security_headers().items():
         response.headers[header] = value
     response.headers["X-Dependent-Context-Isolated"] = "true"
 
-    return workflow_isolation_service.list_available_contexts(user_id)
+    return workflow_isolation_service.list_available_contexts(current_user.id)
 
 
 @router.post(
@@ -45,6 +49,7 @@ async def list_available_contexts(
 async def switch_vault_context(
     payload: WorkflowSwitchRequest,
     response: Response,
+    current_user: User = Depends(get_current_user),
 ) -> WorkflowSwitchResponse:
     """Switch active vault session context."""
     for header, value in get_container_security_headers().items():
@@ -52,9 +57,10 @@ async def switch_vault_context(
     response.headers["X-Dependent-Context-Isolated"] = "true"
 
     try:
         return workflow_isolation_service.switch_active_context(
-            user_id=payload.requested_by_user_id,
+            user_id=current_user.id,
             target_patient_id=payload.target_patient_id,
         )
@@ -88,6 +94,7 @@ async def record_pediatric_immunization(
 async def record_pediatric_immunization(
     child_id: str,
     payload: PediatricImmunizationMilestone,
     response: Response,
+    current_user: User = Depends(require_roles([UserRole.DOCTOR, UserRole.ADMIN])),
 ) -> PediatricImmunizationMilestone:
```
