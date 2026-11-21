# NIRMAYA Codebase Technical Audit Report

## File Identity
- **File Path**: `backend/app/api/v1/endpoints/auth.py`
- **Subsystem**: Authentication & Identity Management
- **Component**: User Identity, JWT Verification & Test Token Minting Endpoints
- **Layer**: Routing & Presentation Layer

---

## Layer A: Executive TL;DR & Architectural Roster

### System Topology & Module Boundary
```
  [Client Application / Frontend]
                 │
  ┌──────────────┼──────────────┐
  ▼ (GET /me)    ▼ (POST /verify)▼ (POST /test-token)
[get_me]       [verify_token]   [generate_test_token]
  │ (JWT Auth)   │ (Decode JWT)   │ (MINT TEST JWT)
  ▼              ▼                ▼
[current_user] [decode_access_  [create_access_token]
                token()]          │
                                  ▼
                            [HMAC-SHA256 Token]
```

### Imports & Exports
- **Imports**: `timedelta`, `Optional`, `fastapi` (`APIRouter`, `Depends`, `Query`, `status`), `pydantic` (`BaseModel`, `EmailStr`, `Field`), `sqlalchemy` (`select`), `sqlalchemy.ext.asyncio` (`AsyncSession`), `app.core.config` (`settings`), `app.core.dependencies`, `app.core.exceptions`, `app.core.security`, `app.db.session`, `app.models.user` (`User`), schemas from `app.schemas.auth`, `app.schemas.common`, `app.schemas.user`.
- **Exports**: `router: APIRouter()`
- **Downstream Consumers**: `app/api/v1/router.py` (mounted at `/auth` with tags `["Authentication"]`).

---

## Layer B: Plain-Language Developer Walkthrough

`backend/app/api/v1/endpoints/auth.py` provides the HTTP authentication interface for NIRMAYA:
1. `GET /me`: Extracts the current authenticated user profile and roles from the bearer token.
2. `POST /verify`: Stateless verification of JWT access token signature, expiry, and payload claims.
3. `POST /test-token`: Generates signed test JWT tokens for development and testing environments, blocked when `settings.is_production` is true.
4. Role-Guarded Test Routes: `/roles/patient-only`, `/roles/doctor-only`, `/roles/lab-only`, `/roles/admin-only`, `/roles/clinical-staff-only`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

1. **Test Token Minting Privilege Escalation (`generate_test_token`)**:
   Lines 98-130 define `POST /test-token`. While guarded by `if settings.is_production: raise PermissionDeniedException(...)`, in any non-production deployment (staging, QA, UAT), this endpoint is completely unauthenticated. Anyone can request a JWT token with `role="admin"` and arbitrary `sub` UID, gaining root administrative access to the staging database and all connected services.
2. **Stateless Token Verification Information Disclosure (`verify_token`)**:
   `POST /verify` (lines 66-89) accepts any JWT token and returns all decoded claims (email, roles, app metadata, user ID). This allows external clients to inspect token internals without verifying caller authorization.
3. **Missing Token Expiry Upper Bound**:
   `TestTokenRequest` allows specifying `expires_minutes` without an upper bound validation constraint.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target Location | Description |
| :--- | :---: | :---: | :--- | :--- |
| `BE-AUTH-EP-F01` | **S1** | `[SEC]` | `backend/app/api/v1/endpoints/auth.py:98-130` | `generate_test_token` is unauthenticated in non-production environments and allows minting arbitrary administrative JWT tokens without validation. |
| `BE-AUTH-EP-F02` | **S2** | `[SEC]` | `backend/app/api/v1/endpoints/auth.py:66` | `verify_token` exposes decoded JWT claim structures and metadata to unauthenticated callers. |
| `BE-AUTH-EP-F03` | **S3** | `[QUAL]` | `backend/app/api/v1/endpoints/auth.py:39` | `TestTokenRequest.expires_minutes` lacks maximum duration bounds validation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch `BE-AUTH-EP-P01`: Restrict Test Token Issuance

```diff
--- a/backend/app/api/v1/endpoints/auth.py
+++ b/backend/app/api/v1/endpoints/auth.py
@@ -37,5 +37,5 @@ class TestTokenRequest(BaseModel):
     sub: str = Field(default="sb-auth-patient-001", description="Subject claim / Supabase UID")
     role: str = Field(default="patient", description="Assigned platform role")
-    expires_minutes: Optional[int] = Field(default=60, description="Token validity duration in minutes")
+    expires_minutes: Optional[int] = Field(default=60, ge=1, le=1440, description="Token validity duration in minutes")
 
 
@@ -102,4 +102,6 @@ async def generate_test_token(
     """Generate test JWT token for automated tests and sandbox verification."""
     if settings.is_production:
         raise PermissionDeniedException(
             message="Test token issuance is disabled in production environment",
         )
+    if req.role.lower() == "admin":
+        raise PermissionDeniedException(message="Administrative test tokens cannot be generated via public test endpoint")
```
