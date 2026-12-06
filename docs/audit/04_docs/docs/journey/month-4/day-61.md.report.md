# Codebase Technical Audit Report: docs/journey/month-4/day-61.md

**Target File**: `docs/journey/month-4/day-61.md`  
**Subsystem**: Phase 4 Docs / Day 61 Distributed WebSockets & Redis Pub/Sub Journal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`docs/journey/month-4/day-61.md` (123 LOC) opens Phase 4 / Month 4 (`Milestone 13-01`), documenting Redis Pub/Sub WebSocket infrastructure (`websocket_events.py`, `websocket_manager.py`, `endpoints/websockets.py`), `/ws/*` channels (`queue`, `workspace`, `events`), `10/10` `test_websockets_gateway.py` cases, and `448/448` total tests. One **S2 eight-fold broken `file:///` links & Supabase JWT claim drift** defect exists:
1. **Eight Hardcoded Local Windows `file:///` URIs + Non-Existent `Supabase JWT Claims` (`L6, L18-19, L23, L27, L37 [x2], L39, L94`)**: Eight markdown links (`L18, L19, L23, L27, L37 [x2], L39, L94`) embed `file:///e:/nirmaya-side/backend/...`, breaking remote GitBook and GitHub navigation. Additionally, `L6` lists **`Supabase JWT Claims`** despite NIRMAYA using native FastAPI HS256 JWT tokens.

**S3** findings capture personal email exposure (`suryanshswarn@gmail.com` `L4`), unhashed commit 7 (`L88`), and omitted Phase 2/3 security caveats (query-string `?token=` logging leakage, unauthenticated `/api/v1/websockets/metrics` & `/broadcast` injection, and horizontal channel eavesdropping).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ docs/journey/month-4/day-61.md (`L1-123`)
                        ├── Dual-Mode Bus (`L48-76`): Next.js WS -> FastAPI Auth -> Redis/InMemory PubSub
                        ├── Defect (`L6,18-19,23,27,37x2,39,94`): 8 file:/// URIs + Supabase JWT claim
                        └── Tests (`L96-116`): 10/10 websockets_gateway, 448/448 cumulative
```

### Imports and Exports
- **Journey Entry**: Historical Milestone `13-01` engineering log linked by `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Redis Pub/Sub WebSocket Gateway & Topic Topology (lines 1–123)**:
   - Documents Settings constants (`L18`), `QueueUpdatePayload` / `CriticalAlertPayload` schemas (`L20-22`), `RedisPubSubAdapter` vs `InMemoryPubSubAdapter` (`L24-26`), 3 `/ws/*` channels + REST `/metrics` & `/broadcast` (`L28-35`), Mermaid topology (`L48-76`), 7 micro-commits (`L82-88`), and 10 pytest cases (`L101-112`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Relative Repo Links & Native JWT Specification Alignment
- **Requirement**: Replace all 8 `file:///e:/nirmaya-side/...` links (`L18-39, L94`) with `../../../backend/...` relative paths and replace `Supabase JWT Claims` (`L6`) with `FastAPI HS256 JWT Claims`.
- **Implementation State**: Eight local drive URIs fail remotely and `L6` misidentifies the JWT issuer.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-JRN-D61-F01` | **S2** | `[DOC]` | `docs/journey/month-4/day-61.md:6,18-19,23,27,37,39,94` | Hardcodes 8 local Windows `file:///e:/nirmaya-side/...` URIs and lists non-existent `Supabase JWT Claims` (`L6`) instead of native FastAPI JWT tokens. |
| `DOC-JRN-D61-F02` | **S3** | `[DOC]` | `docs/journey/month-4/day-61.md:4,28,34-35,88` | Exposes personal email `suryanshswarn@gmail.com` (`L4`), omits step 7 SHA (`L88`), and omits Phase 2 query-token logging & unauthenticated WS broadcast/metrics caveats (`L28, L34-35`). |
| `DOC-JRN-D61-F03` | **S4** | `[DOC]` | `docs/journey/month-4/day-61.md:48-76,101-116` | Clear Mermaid Pub/Sub architecture diagram and `10/10` WebSocket gateway verification (`448/448` green). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace All 8 `file:///` Links & Fix JWT Issuer (`DOC-JRN-D61-F01`)
```diff
--- a/docs/journey/month-4/day-61.md
+++ b/docs/journey/month-4/day-61.md
@@ -3,7 +3,7 @@
 **Milestone:** 13-01 (Month 4, Week 13 / Distributed Real-Time Messaging Gateway)  
 **Author:** Suryansh Swarn (`suryanshswarn@gmail.com`)  
 **Status:** Completed & Verified (448/448 Tests Passing)  
-**Standards:** RFC 6455 (WebSocket Protocol), Redis 7+ Pub/Sub Specification, Supabase JWT Claims, Cal.com Minimalist Enterprise Design  
+**Standards:** RFC 6455 (WebSocket Protocol), Redis 7+ Pub/Sub Specification, FastAPI HS256 JWT Claims, Cal.com Minimalist Enterprise Design  
@@ -15,17 +15,17 @@
 Day 61 establishes the **Distributed Real-Time WebSocket Infrastructure** for NIRMAYA through:
 1. **Core Configuration Extension:**
-   - Introduced `REDIS_URL`, `REDIS_ENABLED`, `WS_HEARTBEAT_INTERVAL_SECONDS` (30s), `WS_HEARTBEAT_TIMEOUT_SECONDS` (60s), `WS_MAX_MESSAGE_BYTES` (64KB), and `WS_TOKEN_PARAM` (`token`) into [`app.core.config.Settings`](file:///e:/nirmaya-side/backend/app/core/config.py).
-2. **Clinical WebSocket Event Schemas ([`backend/app/schemas/websocket_events.py`](file:///e:/nirmaya-side/backend/app/schemas/websocket_events.py)):**
+   - Introduced `REDIS_URL`, `REDIS_ENABLED`, `WS_HEARTBEAT_INTERVAL_SECONDS` (30s), `WS_HEARTBEAT_TIMEOUT_SECONDS` (60s), `WS_MAX_MESSAGE_BYTES` (64KB), and `WS_TOKEN_PARAM` (`token`) into [`app.core.config.Settings`](../../../backend/app/core/config.py).
+2. **Clinical WebSocket Event Schemas ([`backend/app/schemas/websocket_events.py`](../../../backend/app/schemas/websocket_events.py)):**
@@ -21,18 +21,18 @@
-3. **Dual-Mode Redis Pub/Sub Adapter & Connection Manager ([`backend/app/services/websocket_manager.py`](file:///e:/nirmaya-side/backend/app/services/websocket_manager.py)):**
+3. **Dual-Mode Redis Pub/Sub Adapter & Connection Manager ([`backend/app/services/websocket_manager.py`](../../../backend/app/services/websocket_manager.py)):**
-4. **FastAPI Authenticated WebSocket Endpoints ([`backend/app/api/v1/endpoints/websockets.py`](file:///e:/nirmaya-side/backend/app/api/v1/endpoints/websockets.py)):**
+4. **FastAPI Authenticated WebSocket Endpoints ([`backend/app/api/v1/endpoints/websockets.py`](../../../backend/app/api/v1/endpoints/websockets.py)):**
@@ -34,10 +34,10 @@
 5. **FastAPI Lifespan & Application Mount:**
-   - Mounted WebSocket router under `/ws` and `/api/v1/websockets` in [`backend/app/main.py`](file:///e:/nirmaya-side/backend/app/main.py) and [`backend/app/api/v1/router.py`](file:///e:/nirmaya-side/backend/app/api/v1/router.py).
+   - Mounted WebSocket router under `/ws` and `/api/v1/websockets` in [`backend/app/main.py`](../../../backend/app/main.py) and [`backend/app/api/v1/router.py`](../../../backend/app/api/v1/router.py).
    - Wired `ws_manager.initialize()` and `ws_manager.shutdown()` into the application `lifespan` context manager.
-6. **Dedicated Test Suite ([`backend/tests/test_websockets_gateway.py`](file:///e:/nirmaya-side/backend/tests/test_websockets_gateway.py)):**
+6. **Dedicated Test Suite ([`backend/tests/test_websockets_gateway.py`](../../../backend/tests/test_websockets_gateway.py)):**
@@ -91,7 +91,7 @@
 ## 4. Verification & Testing Benchmark
 
-The dedicated test suite is located in [`backend/tests/test_websockets_gateway.py`](file:///e:/nirmaya-side/backend/tests/test_websockets_gateway.py):
+The dedicated test suite is located in [`backend/tests/test_websockets_gateway.py`](../../../backend/tests/test_websockets_gateway.py):
```
