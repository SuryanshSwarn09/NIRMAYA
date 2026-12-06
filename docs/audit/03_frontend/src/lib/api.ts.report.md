# Codebase Technical Audit Report: src/lib/api.ts

**Target File**: `frontend/src/lib/api.ts`  
**Subsystem**: Frontend Core Libraries / Typed FastAPI HTTP Client & Domain DTO Registry  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/api.ts` (1,909 LOC) is the centralized TypeScript HTTP client (`NIRMAYAAPIClient` / singleton `apiClient`) and clinical domain interface catalog covering auth, slots, appointments, conditions, vitals, SOAP notes, CPOE diagnostics, pharmacy/CDS, ABHA cards, Citizen 3-tile DPI, Express OPD consultations, and standalone accessibility API helpers. Two high-impact architectural/security defects (**S1** + **S2**) were identified:
1. **Unauthenticated Standalone Accessibility Fetchers, XSS-Readable `localStorage` JWTs & Unescaped Path Parameters (`L218-228`, `L367-886`, `L1865-1906`)**:
   - Four exported helper functions at the bottom (`getBilingualDictionary`, `createAudioPrompt`, `getUserAccessibilityPreferences`, `saveUserAccessibilityPreferences` at `L1865-1906`) bypass `apiClient.request()` entirely—issuing raw `fetch(...)` calls **without `Authorization: Bearer ...` headers** and interpolating raw `${userId}` (`L1887`) without `encodeURIComponent`.
   - `getAuthToken` (`L218-228`) sources bearer JWTs from `localStorage.getItem("nirmaya_token")`, leaving session credentials readable to any XSS payload.
   - Across `NIRMAYAAPIClient`, ~20+ route helpers (`L367`–`L886`, e.g., `getDoctorById`, `recordCondition`, `createPrescription`, `dispensePrescription`, `getPatientAbhaCard`) interpolate path IDs without `encodeURIComponent(...)`, unlike Day 87/88 endpoints (`L901`, `L933`).
2. **Falsy Body Drop (`body ? ...`), Relative-BaseURL Crash, Unhandled 204/Non-JSON & Missing Timeouts (`L195-205`, `L248-276`, `L289`, `L301`, `L954`)**:
   - `new URL("${this.baseUrl}${cleanEndpoint}")` (`L205`) throws `TypeError: Invalid URL` whenever `NEXT_PUBLIC_API_URL` is configured as a relative path (`/api`), defaulting otherwise to cleartext `http://localhost:8000` (`L196`, `L1862`).
   - `post`/`put`/`patch` (`L289`, `L301`, `L954`) check `body ? JSON.stringify(body) : undefined`, silently discarding valid falsy primitives (`0`, `false`, `""`); `request()` (`L248`) has no `AbortSignal` timeout; `L269` (`await response.json()`) crashes on `204 No Content`; and `L275` (`json.data !== undefined ? json.data : json`) ambiguously unwraps raw objects having a domain `data` property.

Minor **S3** debt includes monolithic 1,909-LOC coupling, duplicated `API_BASE_URL` parsing (`L195` vs `L1859`), exposing `issueTestToken` (`L339-349`) unconditionally in production client bundles, and `claims?: Record<string, any>` (`L1623`).

### Architectural Topology & Flow
```text
  UI & Hooks ──▶ apiClient (`L191-958`) -> request() (`L230-276`): Bearer nirmaya_token + fetch
             ├── Day 87/88 endpoints (`L900-945`): use encodeURIComponent
             └── Accessibility helpers (`L1865-1906`): bypass apiClient (no Bearer auth, raw ${userId})
```

### Imports and Exports
- **Exposed Exports**: `APIResponseEnvelope`, `PaginationMeta`, `PaginatedResponse`, `ErrorDetail`, `ErrorResponseEnvelope`, `APIError`, `RequestOptions`, `apiClient`, 60+ domain DTO interfaces/unions, and `getBilingualDictionary`, `createAudioPrompt`, `getUserAccessibilityPreferences`, `saveUserAccessibilityPreferences`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Envelope Models, `NIRMAYAAPIClient` & Endpoint Methods (lines 6–958)**:
   - Defines standard pagination/error envelopes (`L6-57`), constructs URLs (`L200-216`), injects `Authorization: Bearer` tokens from `localStorage` (`L218-246`), parses responses (`L253-276`), and wraps ~55 backend endpoints (`L313-957`).
2. **Domain Types & Accessibility API Functions (lines 960–1909)**:
   - Exports TypeScript contracts matching FastAPI schemas for conditions, observations, SOAP notes, diagnostic orders/reports, medications/prescriptions/CDS/dispensing, ABHA cards, Citizen Portal tiles, Express Consultations, and standalone bilingual accessibility fetchers (`L1858-1907`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Unified Auth/Request Pipeline & Encoded Path Parameters
- **Requirement**: Route accessibility fetchers (`L1865-1906`) through `apiClient.get`/`apiClient.post` so Bearer auth headers, `APIError` normalization, and URL encoding apply uniformly; apply `encodeURIComponent` consistently on all interpolated IDs (`L367–L886`).
- **Implementation State**: `L1865-1906` invoke raw `fetch` without auth headers, and `L367–L886` interpolate unencoded path IDs.

### 2. Invariant: Safe Request Serialization (`body !== undefined`), 204 Handling & Relative BaseURL Support
- **Requirement**: Change `body ? JSON.stringify(body)` (`L289`, `L301`, `L954`) to `body !== undefined ? JSON.stringify(body) : undefined`; handle `response.status === 204` before calling `response.json()` (`L269`); support relative `baseUrl` strings in `buildUrl` (`L205`); and provide `AbortSignal.timeout` resilience.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-API-F01` | **S1** | `[SEC]` | `api.ts:218-228,367-886,1865-1906` | Accessibility helpers (`L1865-1906`) bypass `apiClient` and omit Bearer auth headers + `encodeURIComponent(userId)`; 20+ client methods (`L367-886`) interpolate unencoded IDs; `getAuthToken` (`L222`) stores session JWTs in XSS-readable `localStorage`. |
| `FE-LIB-API-F02` | **S2** | `[CORR]` | `api.ts:195-205,248-276,289,301,954` | `new URL()` (`L205`) crashes if `NEXT_PUBLIC_API_URL` is a relative path; `body ? ...` drops falsy primitives; `L269` crashes on HTTP 204 empty bodies; `L248` omits request timeouts. |
| `FE-LIB-API-F03` | **S3** | `[QUAL]` | `api.ts:339-349,1623,1859-1863` | 1,909-LOC monolith duplicates `API_BASE_URL`, exposes `issueTestToken` unconditionally in production builds, and uses `Record<string, any>` (`L1623`). |
| `FE-LIB-API-F04` | **S4** | `[DOC]` | `api.ts:43-57,960-1856` | Thorough end-to-end TypeScript interface coverage mirroring backend FHIR/ABDM Pydantic schemas and structured `APIError` normalization. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Route Accessibility Fetchers Through `apiClient`, Fix `body !== undefined` & Handle HTTP 204 (`FE-LIB-API-F01`, `FE-LIB-API-F02`)
```diff
--- a/frontend/src/lib/api.ts
+++ b/frontend/src/lib/api.ts
@@ -266,6 +266,9 @@ class NIRMAYAAPIClient {
       throw new APIError(errorPayload, response.status);
     }
 
+    if (response.status === 204) {
+      return undefined as unknown as T;
+    }
     const json = (await response.json()) as Record<string, unknown>;
@@ -286,7 +289,7 @@ class NIRMAYAAPIClient {
     return this.request<T>(endpoint, {
       method: "POST",
-      body: body ? JSON.stringify(body) : undefined,
+      body: body !== undefined ? JSON.stringify(body) : undefined,
       ...options,
     });
   }
@@ -298,7 +301,7 @@ class NIRMAYAAPIClient {
     return this.request<T>(endpoint, {
       method: "PUT",
-      body: body ? JSON.stringify(body) : undefined,
+      body: body !== undefined ? JSON.stringify(body) : undefined,
       ...options,
     });
   }
@@ -951,7 +954,7 @@ class NIRMAYAAPIClient {
     return this.request<T>(endpoint, {
       method: "PATCH",
-      body: body ? JSON.stringify(body) : undefined,
+      body: body !== undefined ? JSON.stringify(body) : undefined,
       ...options,
     });
   }
```
```diff
--- a/frontend/src/lib/api.ts
+++ b/frontend/src/lib/api.ts
@@ -1858,52 +1861,21 @@ export interface UserAccessibilityPreference {
 // Accessibility API helper functions
-const API_BASE_URL = (
-  typeof process !== "undefined" && process.env?.NEXT_PUBLIC_API_URL
-    ? process.env.NEXT_PUBLIC_API_URL
-    : "http://localhost:8000"
-).replace(/\/$/, "");
-
 export async function getBilingualDictionary(locale?: LocaleCode): Promise<BilingualDictionaryResponse> {
-  const query = locale ? `?locale=${locale}` : "";
-  const res = await fetch(`${API_BASE_URL}/api/v1/accessibility/dictionary${query}`, { ... });
-  if (!res.ok) throw new Error("Failed to fetch bilingual dictionary");
-  const json = await res.json();
-  return json.data;
+  return apiClient.get<BilingualDictionaryResponse>("/api/v1/accessibility/dictionary", {
+    params: locale ? { locale } : undefined,
+  });
 }
 
 export async function createAudioPrompt(request: AudioPromptRequest): Promise<AudioPromptResponse> {
-  const res = await fetch(`${API_BASE_URL}/api/v1/accessibility/audio-prompt`, { ... });
-  ...
+  return apiClient.post<AudioPromptResponse>("/api/v1/accessibility/audio-prompt", request);
 }
 
 export async function getUserAccessibilityPreferences(userId: string): Promise<UserAccessibilityPreference> {
-  const res = await fetch(`${API_BASE_URL}/api/v1/accessibility/preferences/${userId}`, { ... });
-  ...
+  return apiClient.get<UserAccessibilityPreference>(`/api/v1/accessibility/preferences/${encodeURIComponent(userId)}`);
 }
 
 export async function saveUserAccessibilityPreferences(
   preferences: UserAccessibilityPreference
 ): Promise<UserAccessibilityPreference> {
-  const res = await fetch(`${API_BASE_URL}/api/v1/accessibility/preferences`, { ... });
-  ...
+  return apiClient.post<UserAccessibilityPreference>("/api/v1/accessibility/preferences", preferences);
 }
```
