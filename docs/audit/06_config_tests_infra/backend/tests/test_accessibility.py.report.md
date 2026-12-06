# Codebase Technical Audit Report: backend/tests/test_accessibility.py

**Target File**: `backend/tests/test_accessibility.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Bilingual DPI Accessibility Tests  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`backend/tests/test_accessibility.py` (335 LOC, `26` test functions/methods, `26/26 PASSED` in Batch B6-02 `pytest` run) tests English/Hindi Devanagari dictionaries, phonetic TTS prompt generation, user visual accessibility preferences, WCAG AAA contrast toggles, and `/api/v1/accessibility/*` routes. Inspection flagged **one S2 defect (`L36-39, L204-209, L268-300`)**: `test_api_user_preferences_lifecycle` (`L268-300`) mutates the shared `accessibility_service` singleton unauthenticated without teardown cleanup (leaving stale preference state in memory), `L205-209` asserts a wall-clock CPU threshold (`elapsed_ms < 100.0`), and `L37-39` yields an unclosed `TestClient(app)`.

### Architectural Topology & Flow
```text
  fresh_service + client (L30-40: AccessibilityService(), unclosed TestClient(app))
   ├── TestAccessibilityService (L42-217, 17 tests): en/hi glossary, TTS contexts, prefs, <100ms perf SLA
   └── REST API Tests (L224-335, 9 tests): /dictionary/{locale}, /audio-prompt, /preferences (unauth mutation), 422
```

### Imports and Exports
- **Imports**: `pytest`, `datetime`, `List`, `TestClient`, `app`, `AudioPromptRequest`, `AudioPromptResponse`, `BilingualDictionaryResponse`, `FontSizeLevel`, `TranslationEntry`, `UserAccessibilityPreference`, `AccessibilityService`, `accessibility_service`, plus inline `import time` (`L204`) (`L1-27, L204`).
- **Exports**: `fresh_service` (`L31`), `client` (`L37`), `TestAccessibilityService` (`L42`), and 26 total tests (`0` unused imports).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Glossary, TTS & Preference Unit Tests (`L42-217`)**:
   - Verifies >= 25 English/Hindi dictionary entries, vernacular Devanagari TTS prompts (`active_medicines`, `citizen_tiles`, `clinical_warning`), font-size literals, national helplines (`104`, Tele-MANAS, `108`), plain-language dosing, and sub-100ms batch timing (`L198-209`).
2. **REST Endpoint & OpenAPI Checks (`L224-335`)**:
   - Validates `/api/v1/accessibility/dictionary`, `/audio-prompt`, unauthenticated `GET`/`POST /preferences` mutation (`L268-300`), OpenAPI route presence, and `422` error handling (`L331-334`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Isolated Service State, Context-Managed Client & Flake-Free Performance Tests
- **Requirement**: Integration tests mutating `accessibility_service` preferences must clear/isolate the singleton store (`try/finally`), `TestClient` should exit cleanly via `with TestClient(app) as tc:`, and timing tests must avoid tight CI wall-clock assertions.
- **Implementation State**: Zero unused imports exist; however, `L268-300` leaves `"test-citizen-session-42"` persisted inside global `accessibility_service` unauthenticated, `L37-39` omits `with TestClient(app)`, and `L205-209` fails if CI scheduling exceeds `100.0ms` for 50 calls.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `TST-A11Y-01` | **S2** | `[TST]` | `backend/tests/test_accessibility.py:36-39,204-209,268-300` | Unclosed `TestClient(app)` fixture (`L37-39`), unauthenticated preference overwrite mutating global `accessibility_service` without cleanup (`L268-300`), and CPU-sensitive wall-clock threshold `< 100.0ms` (`L209`). |
| `TST-A11Y-02` | **S3** | `[MAINT]` | `backend/tests/test_accessibility.py:204,331-334` | Late inline `import time` (`L204`), and `422` route test triggers Starlette `HTTP_422_UNPROCESSABLE_ENTITY` deprecation warning (`L334`). |
| `TST-A11Y-03` | **S4** | `[ARCH]` | `backend/tests/test_accessibility.py:45-196,224-328` | Thorough validation of Hindi Devanagari translations, transliteration phonetics, plain-language clinical instructions, and OpenAPI schema registration (`26/26 passed`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Context-Manage `TestClient` & Isolate Singleton Preference Store (`TST-A11Y-01`)
```diff
--- a/backend/tests/test_accessibility.py
+++ b/backend/tests/test_accessibility.py
@@ -34,9 +34,15 @@
 
 
 @pytest.fixture
-def client():
-    """TestClient fixture bound to FastAPI app."""
-    return TestClient(app)
+def client():
+    """TestClient fixture bound to FastAPI app with preference store isolation."""
+    saved = dict(getattr(accessibility_service, "_preferences", {}))
+    try:
+        with TestClient(app) as tc:
+            yield tc
+    finally:
+        if hasattr(accessibility_service, "_preferences"):
+            accessibility_service._preferences.clear()
+            accessibility_service._preferences.update(saved)
```
