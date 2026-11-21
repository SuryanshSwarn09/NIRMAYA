# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/accessibility.py`
- **Subsystem**: Indian DPI Accessibility Suite & Bilingual Localization
- **Component**: Bilingual Glossaries, Audio Prompts & User Accessibility Preferences API
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Citizen / Low-Literacy User / Doctor]
                     │
  ┌──────────────────┼──────────────────┐
  ▼ (GET /dictionary)▼ (POST /audio-..) ▼ (POST /preferences)
[get_bilingual_...] [create_audio_...] [save_user_preferences]
  │                  │                  │ (UNAUTHENTICATED IDOR)
  ▼                  ▼                  ▼
[accessibility_    [accessibility_    [accessibility_service.
 service.get_dict]  service.audio]     save_preferences()]
```

### Imports & Exports
- **Imports**: `Optional`, `fastapi` (`APIRouter`, `Path`, `Query`, `status`), schemas from `app.schemas.accessibility` and `app.schemas.common`, `accessibility_service` from `app.services.accessibility_service`.
- **Exports**: `router: APIRouter(prefix="/accessibility")`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at root with tags `["Indian DPI Accessibility Suite"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/accessibility.py` delivers Indian Digital Public Infrastructure (DPI) accessibility controls:
1. `GET /accessibility/dictionary`: Retrieves English and Hindi Devanagari medical terminology glossaries.
2. `GET /accessibility/dictionary/{locale}`: Returns filtered terminology for a specified locale (`en` or `hi`).
3. `POST /accessibility/audio-prompt`: Generates simplified, phonetic speech prompts for client-side Web Speech synthesis.
4. `GET /accessibility/preferences/{user_id}`: Retrieves visual control preferences (font size, high contrast, screen reader toggle) for a given user.
5. `POST /accessibility/preferences`: Persists updated accessibility preferences for a user.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Unauthenticated User Preference Mutation / IDOR**:
   Lines 110-119 expose `POST /preferences`. It takes `UserAccessibilityPreference` without any authentication dependency (`current_user: User = Depends(get_current_user)`). Any caller can post arbitrary preferences for any `user_id`, modifying or corrupting another user's visual settings.
2. **Unauthenticated Preference Retrieval (`get_user_preferences`)**:
   Lines 91-100 allow any caller to query visual accessibility preferences for any `user_id`. While preferences are low-sensitivity, associating them with external user IDs without auth permits user enumeration.
3. **Missing Rate Limiting on Audio Synthesis Prompts**:
   `POST /audio-prompt` (lines 72-82) accepts arbitrary text and runs phonetic transformations without rate limiting.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-A11Y-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/accessibility.py:110` | `save_user_preferences` is unauthenticated, allowing arbitrary users to overwrite other users' accessibility settings (IDOR). |
| `BE-A11Y-EP-F02` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/accessibility.py:91` | `get_user_preferences` is unauthenticated, exposing user identifiers and accessibility settings. |
| `BE-A11Y-EP-F03` | **S3** | `[PERF]` | `backend/app/api/v1/endpoints/accessibility.py:72` | `create_audio_prompt` lacks rate limiting against automated text submission. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-A11Y-EP-P01`: Authenticate and Authorize Accessibility Preferences

```diff
--- a/backend/app/api/v1/endpoints/accessibility.py
+++ b/backend/app/api/v1/endpoints/accessibility.py
@@ -11,4 +11,6 @@ from typing import Optional
-from fastapi import APIRouter, Path, Query, status
+from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
+from app.core.dependencies import get_current_user
+from app.models.user import User
 
 from app.schemas.accessibility import (
@@ -92,3 +94,4 @@ async def get_user_preferences(
     user_id: str = Path(..., description="User ID or session identifier"),
+    current_user: User = Depends(get_current_user),
 ) -> APIResponse[UserAccessibilityPreference]:
     """Retrieve user visual accessibility preferences."""
@@ -111,3 +114,6 @@ async def save_user_preferences(
     preferences: UserAccessibilityPreference,
+    current_user: User = Depends(get_current_user),
 ) -> APIResponse[UserAccessibilityPreference]:
     """Save or update user visual accessibility preferences."""
+    if str(getattr(current_user, "id", "")) != preferences.user_id and not getattr(current_user, "is_superuser", False):
+        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot modify another user's preferences")
     saved = accessibility_service.save_preferences(preferences)
```
