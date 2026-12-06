# Phase 3 Layer Summary: Frontend Architecture & Security Audit (`03_frontend`)

> **Phase Scope**: `frontend/src/` (`app/`, `components/`, `config/`, `context/`, `hooks/`, `lib/`, `middleware.ts`)  
> **Coverage**: **120 / 120 Frontend Files Audited (100% of Phase 3)** across 13 Execution Batches (`B3-01` – `B3-13`)  
> **Severity Aggregate (`B3-01`–`B3-13`)**: **S0 = 0** | **S1 = 38** | **S2 = 124** | **S3 = 117** | **S4 = 120** | **Total = 399 Findings**

---

## 1. Executive Synthesis

Phase 3 completed an exhaustive file-by-file inspection of every Next.js App Router portal page, API route handler, clinical & patient component module, UI primitive, React Context provider, real-time WebSocket hook, core HTTP/clinical utility library, and Edge middleware in `e:\nirmaya-side\frontend\src`.

At the UI/UX layer, the frontend implements an accessible, responsive, Cal.com- and GIGW 3.0-aligned Digital Public Infrastructure portal spanning citizen health cards (`ABHA`, `DigiLocker`, bilingual audio readout), clinician EMR dashboards (`SOAP`, `CPOE`, `Rx`, `CDS`, `LGD` command centers), diagnostic portals (`PACS`, labs), ABDM M1–M3 sandboxes, and real-time notification/queue sockets. Underneath that presentation layer, however, **five systemic engineering & security fault lines** block clinical/regulatory production readiness until remediated:

1. **Pervasive Fail-Open Simulation `catch` Fallbacks & Mock Auth Forgery (`S1` across pages, modals, contexts, hooks & libraries)**:
   - Critical identity verification, registry issuance, QR signature checks, clinical alerts, and session logins contain `catch` branches that silently swallow backend failures/4xx rejections and synthesize local success (`AadhaarOtpVerificationModal`, `AbhaCreationModal`, `AbhaQrVerificationModal`, `DigiLockerAuthCard`, `AuthContext`, `useClinicalNotificationsWebSocket`, `HprOnboardingCard`, `LegacyHisFederationCard`, `SoapNoteEditor`, `PrescriptionAuthoringPad`, `ExpressOpdConsole`).
2. **Broken Edge Perimeter & Client-Side Secret Exposure (`S1` across `middleware.ts`, `AuthContext.tsx`, `UniversalNationalGatewayCard.tsx`, WebSockets)**:
   - `frontend/src/middleware.ts` checks only non-`HttpOnly` cookie existence (`nirmaya_token` / `nirmaya_role`) without cryptographic JWT verification and defaults unknown/custom roles through `return NextResponse.next()` across all 4 protected workspaces.
   - WebSocket hooks pass bearer tokens (`"mock-doctor-token"` / `"demo-token"`) in query strings, `localStorage` holds plaintext JWTs and unencrypted offline queues (`Math.random()` chain hashes in `lib/offlineQueue.ts`), and multiple auth components pre-seed static `"123456"` OTP / PKCE verifier secrets.
3. **Hardcoded Sample PII Contamination Across Clinical Cards (`S2` across `patient/`, `clinical/`, `appointments/`)**:
   - Component defaults and fallback branches inject `"Arun Patel"`, `"91-8472-1092-4821"`, `"Pooja Patel"`, `"Dr. Ananya Sharma"`, or `"Dr. Priya Sharma"` (`PatientOverviewTab` passing `isVerified={true}` to `DigiLockerAuthCard`, `PatientRecordsTab` stamping `"Patient/pat-arun-patel"` and `"E78.5"` into dynamic FHIR exports, zero-prop `GeriatricCareAssessmentCard` / `PediatricImmunizationTimeline` / `CalcomDependentSwitcher`).
4. **Clinical Calculation, Charting & Form/Dialog Accessibility Gaps (`S2` across UI primitives & clinical panels)**:
   - `Button` (`src/components/ui/Button.tsx`) omits default `type="button"`, `Input` generates `undefined-error` / colliding label IDs, `NavPillGroup` omits arrow-key WAI-ARIA navigation, dozens of custom modal backdrops omit `role="dialog"` / `aria-modal="true"` / `Escape` close handling, `BloodPressureChart` / `VitalsMetricChart` substitute out-of-window stale points under empty ranges, and `lib/vitals.ts` evaluates `NaN` telemetry as `"Normal"`.
5. **Unauthenticated Accessibility Helpers, Blocking `alert()` Stubs & Dead Imports (`S1`/`S2`/`S3`)**:
   - Standalone accessibility helpers at the tail of `src/lib/api.ts` bypass `apiClient` Bearer auth, over 15 components invoke blocking `window.alert()` export stubs, `navigator.clipboard.writeText` lacks fallback error handling, and unused Lucide/UI imports accumulate across dashboard cards.

---

## 2. Batch & Subsystem Coverage Matrix

| Batch | Focus Area | Files Audited | S0 | S1 | S2 | S3 | S4 | Total |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B3-01`** | App Router Core Portals & Shell (`admin/page.tsx` – `page.tsx`) | 9 | 0 | 5 | 13 | 9 | 9 | 36 |
| **`B3-02`** | Remaining App Pages & Appointment Slots (`patient/page.tsx` – `appointments/index.ts`) | 9 | 0 | 2 | 6 | 9 | 9 | 26 |
| **`B3-03`** | Clinical Governance & Security Cards Pt 1 (`AbdmGatewayStatusCard` – `ChainOfCommand`) | 9 | 0 | 4 | 9 | 9 | 9 | 31 |
| **`B3-04`** | Clinical Governance, Ops & Diagnostics Pt 2 (`ChildAbhaBindingCard` – `ExpressOpdConsole`) | 9 | 0 | 4 | 11 | 9 | 9 | 33 |
| **`B3-05`** | Clinical Proxy, Guardian, Legacy HIS & Catalog (`FamilyProxy` – `MultiGuardianConflict`) | 9 | 0 | 6 | 9 | 9 | 9 | 33 |
| **`B3-06`** | Clinical Diagnostics, Pharmacy & Release (`PacsViewerModal` – `ProductionReleaseCard`) | 9 | 0 | 2 | 13 | 9 | 9 | 33 |
| **`B3-07`** | Clinical Security, SOAP, LGD, Gateway & Common (`SecurityScan` – `UniversalGateway`) | 9 | 0 | 4 | 10 | 9 | 9 | 32 |
| **`B3-08`** | Layout Shell, A11y & Patient Identity Modals (`gateway/index.ts` – `AadhaarOtpModal`) | 9 | 0 | 1 | 4 | 7 | 9 | 21 |
| **`B3-09`** | Patient Cards, ABHA & DPI Tiles Pt 1 (`AbhaCardExportModal` – `DpiHealthIdTile`) | 9 | 0 | 3 | 15 | 9 | 9 | 36 |
| **`B3-10`** | Patient Portal & DPI Tiles Pt 2 (`DpiPastVisitsTile` – `PatientNavTabs`) | 9 | 0 | 0 | 9 | 9 | 9 | 27 |
| **`B3-11`** | Patient Tabs, Auth & Telemetry Completion (`PatientOverviewTab` – `patient/index.ts`) | 10 | 0 | 1 | 11 | 10 | 10 | 32 |
| **`B3-12`** | UI Primitives, Navigation Config & Contexts (`ui/Alert.tsx` – `AuthContext.tsx`) | 10 | 0 | 1 | 6 | 10 | 10 | 27 |
| **`B3-13`** | Hooks, Core Libraries & Edge Middleware (`useClinicalNotifications` – `middleware.ts`) | 10 | 0 | 5 | 8 | 9 | 10 | 32 |
| **PHASE 3 TOTAL (`03_frontend`)** | **`B3-01` – `B3-13`** | **120** | **0** | **38** | **124** | **117** | **120** | **399** |

---

## 3. Architectural Topology & Cross-Cutting Audit Patterns

```text
  [ Browser Edge Request ]
             |
             v
  src/middleware.ts (cookie existence only; unlisted role falls through to next())
             |
             +--> src/context/* (AuthContext + AccessibilityContext)
             |      * simulated-jwt fallback on offline catch; localStorage JWTs
             |
             +--> src/app/* + src/components/* (104 App/UI modules)
             |      * Clinical, Patient, Appointments, Gateway, Layout, Common, UI
             |      * Hardcoded mock fallbacks on verification/signing/CDS catch blocks
             |
             +--> src/hooks/* + src/lib/* (api.ts, vitals.ts, conditions.ts, offlineQueue.ts, qr.ts)
                    * Unauthenticated accessibility helpers in api.ts; Math.random() SHA-256 queue
                    * NaN clinical fall-through in vitals.ts; query-string WS tokens
```

---

## 4. Prioritized Remediation Roadmap (`03_frontend`)

All fixes below have unapplied unified diff patches embedded inside their respective `*.report.md` files under `audit/03_frontend/`:

1. **Priority P1 — Harden Edge Middleware & Session Authentication (`S1`)**:
   - Verify signed JWT claims (`jose` / `jwtVerify`) inside `src/middleware.ts` and fail closed (`redirect("/login")`) for any role outside `["patient", "doctor", "lab", "admin"]`; remove `"simulated-jwt-*"` fallbacks from `AuthContext.tsx`; remove hardcoded OTP/PKCE constants from auth cards; migrate auth tokens to `HttpOnly; Secure; SameSite=Lax` cookies; and switch WebSocket hooks away from `"mock-doctor-token"`/`"demo-token"` query-string auth.
2. **Priority P1 — Eliminate Fail-Open Clinical/Identity Fallbacks (`S1`)**:
   - Remove catch-block identity synthesis (`AadhaarOtpVerificationModal`, `AbhaCreationModal`, `AbhaQrVerificationModal`, `DigiLockerAuthCard`, `HprOnboardingCard`, `PatientPasswordlessAuthCard`), remove mock safety/signature/panic-ack fallbacks (`PrescriptionAuthoringPad`, `ExpressOpdConsole`, `SoapNoteEditor`, `SecurityScanReportCard`, `useClinicalNotificationsWebSocket`), and route all `src/lib/api.ts` helpers cleanly through authenticated `apiClient.request()` with `encodeURIComponent(...)`.
3. **Priority P1 — Fix Offline Cryptography & Edge Integrity (`S1`)**:
   - Replace `Math.random()` event hashes in `src/lib/offlineQueue.ts` with canonical Web Crypto SHA-256 digests (`crypto.subtle.digest`) and bounded queue capacity.
4. **Priority P2 — Remove Sample PII Leakage, Fix Chart/Vitals Bounds & Repair UI Primitives (`S2`)**:
   - Clear sample citizen defaults across overview/records/header/telemetry components, add `Number.isFinite` rejection guards across `src/lib/vitals.ts` and `formatConditionDate`, fix stale window slicing in Recharts components, add default `type="button"` to `Button`, use `React.useId()` in `Input`, add WAI-ARIA `tablist` navigation in `NavPillGroup`, and apply `role="dialog"` / `aria-modal="true"` / `Escape` dismissal consistently across modals.

---

## 5. Phase Transition Status

- **Phase 3 (`03_frontend`) Status**: **100% COMPLETE** (120 / 120 source files + `_layer_summary.md`).
- **Next Active Phase**: **Phase 4 (`04_docs`) — Batch B4-01** (`ROOT`, `.gsd/*` planning/audit artifacts & project configuration/documentation).
