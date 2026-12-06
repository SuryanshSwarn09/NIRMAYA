# Codebase Technical Audit Report: backend/tests/conftest.py

**Target File**: `backend/tests/conftest.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Shared Pytest Fixtures  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/conftest.py` (24 LOC) provides shared `pytest` fixtures (`client` and `clean_rate_limit_state`) for `backend/tests/`. Inspection identified **one S2 fixture isolation defect (`L12-17`)**: `client` binds `AsyncClient(transport=ASGITransport(app=app))` without overriding `get_db` (`app.dependency_overrides[get_db]`) or isolating an in-memory SQLite database, forcing tests that consume the shared `client` fixture directly to hit the runtime `DATABASE_URL` and forcing 10+ downstream test modules to re-implement their own ad-hoc `ASGITransport` / SQLite fixtures.

### Architectural Topology & Flow
```text
  conftest.py (L1-24)
   ├── client (L12-17): AsyncClient(ASGITransport(app=app)) ──▶ NO get_db override (hits default engine)
   └── clean_rate_limit_state (L20-24, autouse=True) ──▶ clears rate_limiter._requests & _lockouts
```

### Imports and Exports
- **Imports**: `AsyncGenerator`, `pytest`, `pytest_asyncio`, `AsyncClient`, `ASGITransport`, `app` (`app.main`), `rate_limiter` (`app.core.rate_limit`) (`L1-9`).
- **Fixtures Exported**: `client` (`L12`), `clean_rate_limit_state` (`L20`).

---

## Layer B: Plain-Language Developer Walkthrough

1. **`client` Async HTTP Fixture (`L12-17`)**:
   - Opens an `httpx.AsyncClient` bound to `app` via `ASGITransport` at `http://testserver`.
   - Does not create an isolated SQLite session or override `get_db`, nor clear `app.dependency_overrides` on teardown.
2. **`clean_rate_limit_state` Autouse Fixture (`L20-24`)**:
   - Resets `rate_limiter._requests` and `rate_limiter._lockouts` before and after every test function across the entire suite.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Hermetic Test Database & State Reset
- **Requirement**: Shared API client fixtures should guarantee an isolated database dependency override (`try/finally` cleanup) and expose public store-reset methods rather than mutating private singleton dicts directly.
- **Implementation State**: `client` leaves `get_db` unbound (`L12-17`), while `clean_rate_limit_state` directly calls `.clear()` on internal `_requests` and `_lockouts` dicts (`L22-24`) and omits reset hooks for in-memory ABDM/audit singletons.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-CONFTEST-01` | **S2** | `[TST]` | `backend/tests/conftest.py:12-17` | Shared `client` fixture omits `get_db` test database isolation/override and `app.dependency_overrides` cleanup, coupling callers to runtime `DATABASE_URL`. |
| `TST-CONFTEST-02` | **S3** | `[MAINT]` | `backend/tests/conftest.py:20-24` | `clean_rate_limit_state` mutates private attributes `_requests`/`_lockouts` directly instead of calling a dedicated `rate_limiter.reset()` method. |
| `TST-CONFTEST-03` | **S4** | `[ARCH]` | `backend/tests/conftest.py:20-24` | Autouse rate-limiter cleanup prevents cross-test 429 lockout flakiness across all 163 Batch B6-02 tests. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Isolate `get_db` on In-Memory SQLite with `try/finally` Cleanup (`TST-CONFTEST-01`)
```diff
--- a/backend/tests/conftest.py
+++ b/backend/tests/conftest.py
@@ -4,16 +4,32 @@
 import pytest
 import pytest_asyncio
 from httpx import AsyncClient, ASGITransport
+from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
 
+from app.db.base import Base
+from app.db.session import get_db
 from app.main import app
 from app.core.rate_limit import rate_limiter
 
 
 @pytest_asyncio.fixture(scope="function")
 async def client() -> AsyncGenerator[AsyncClient, None]:
-    """Provide an isolated async HTTP test client wired to FastAPI app."""
-    async with AsyncClient(
-        transport=ASGITransport(app=app),
-        base_url="http://testserver",
-    ) as ac:
-        yield ac
+    """Provide an isolated async HTTP test client with per-test in-memory SQLite DB."""
+    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
+    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
+    async with engine.begin() as conn:
+        await conn.run_sync(Base.metadata.create_all)
+
+    async def override_get_db():
+        async with session_factory() as session:
+            yield session
+
+    app.dependency_overrides[get_db] = override_get_db
+    try:
+        async with AsyncClient(
+            transport=ASGITransport(app=app),
+            base_url="http://testserver",
+        ) as ac:
+            yield ac
+    finally:
+        app.dependency_overrides.pop(get_db, None)
+        await engine.dispose()
```
