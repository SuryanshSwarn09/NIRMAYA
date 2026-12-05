# Codebase Technical Audit Report: src/app/patient/page.tsx

**Target File**: `frontend/src/app/patient/page.tsx`  
**Subsystem**: Frontend App Router / Citizen Health Portal & Specialist Patient Vault  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/patient/page.tsx` (1,294 LOC) implements `PatientVaultPage`, supporting both a streamlined 3-tile Citizen Health Portal (`DpiHealthIdTile`, `DpiActiveMedicinesTile`, `DpiPastVisitsTile`) and a 5-tab Specialist Health Vault (`overview`, `prescriptions`, `problems`, `records`, `book`) alongside dependent persona switching (`CalcomDependentSwitcher`). The route suffers from an S1 security/privacy flaw: it reads `const { user } = useAuth();` without checking `isAuthenticated`, `isLoading`, or role permissions, exposing embedded synthetic health records (`"pat-arun-patel"`, conditions for hypertension/hyperlipidemia/Type 2 diabetes, vitals, and lab diagnostics) to unauthenticated sessions and defaulting backend reads/writes to `"pat-arun-patel"` whenever `user?.id` is absent. Additionally, switching `selectedContext` to Pediatric/Geriatric dependents refreshes the 3-tile view only and leaves Specialist Vault tabs (`prescriptions`, `conditions`, `abhaCardData`) locked to the primary user's data.

### Architectural Topology & Flow
```text
  [ /patient ] ─▶ PatientVaultPage (useAuth() UNGUARDED; defaults -> "pat-arun-patel")
                     │
                     ├─ CalcomDependentSwitcher (selectedContext: SELF | PEDIATRIC_MINOR | GERIATRIC_SENIOR)
                     │
                     ├─ portalMode === "citizen_tiles"
                     │     └─ apiClient.getCitizenPortalTiles(patientId) ─▶ 3 DPI Tiles + Dependent Timeline
                     │
                     └─ portalMode === "clinical_vault"
                           ├── overview: PatientHeader + MetricsBar + PatientOverviewTab (ABHA Card/Consent)
                           ├── prescriptions: PatientPrescriptionsTab (NO reload on dependent switch!)
                           ├── problems: PatientProblemsTab (NO reload on dependent switch!)
                           ├── records: PatientRecordsTab (7-day vitals, lab panel, local logging fallback)
                           └── book: CLINICIANS + ClinicalSlotPicker + AppointmentBookingModal (simulated hold fallback)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`.
- **Internal Imports**: `@/context/AuthContext`, `@/components/patient` (23 symbols), `@/components/appointments` (`ClinicalSlotPicker`, `AppointmentBookingModal`), `@/components/clinical` (`ProblemListPanel` — unused), `@/components/ui` (`Badge`), `@/lib/api`, `@/lib/vitals`.
- **Exposed Export**: `export default function PatientVaultPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Seeded Clinicians & Dependent Context Loading (lines 55–186)**:
   - Defines 3 hardcoded specialists (`CLINICIANS`), loads 3-tile citizen summaries via `apiClient.getCitizenPortalTiles(...)`, and fetches the patient's ABHA card via `apiClient.getPatientAbhaCard(user?.id || "pat-arun-patel")`.
2. **Clinical State, Vitals Logging & Booking Handlers (lines 187–899)**:
   - Initializes hardcoded problem lists, scheduled appointments, 7-day vitals time series, and diagnostic lab records; dispatches `recordObservation`, `updateCondition`, `holdDoctorSlot` (falling back to a client `simulatedHold`), and FHIR modal fetches.
3. **Dual-Mode Portal Shell & Modals (lines 900–1294)**:
   - Renders `CalcomDependentSwitcher`, Citizen vs Specialist toggle, the 3-tile grid or 5 clinical tabs, and 7 overlay modals (`AppointmentBookingModal`, `PatientModals`, `AbhaCardExportModal`, `AbhaQrVerificationModal`, `AbhaCreationModal`, `TelemedicineReadinessModal`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated Patient Session & Zero Fallback User Substitution
- **Requirement**: Accessing personal medical records or posting self-reported vitals/slot holds must verify `isAuthenticated && user?.id` and redirect anonymous sessions to `/login?next=/patient` rather than silently operating on hardcoded `"pat-arun-patel"`.
- **Implementation State**: Lines 83, 101, 159, 246, 260, and 592 default to `"pat-arun-patel"`, and lines 96–100 override pediatric/geriatric IDs with `"pat-aarav-patel"` / `"pat-ramesh-patel"` instead of using `selectedContext.id`.

### 2. Invariant: Zero-Contamination Context Switching Across Both Modes
- **Requirement**: Switching `selectedContext` must trigger reloads across **both** `citizen_tiles` and `clinical_vault` (`loadPrescriptions`, `loadConditions`, `loadAbhaCard`) scoped to `activePatientId` so dependent profiles never mix with the primary guardian's prescriptions or ABHA card.
- **Implementation State**: Only `loadCitizenTiles` includes `selectedContext.id`/`selectedContext.type` in its dependency array (line 116); lines 185 and 274 only watch `user?.id`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-PATIENT-F01` | **S1** | `[SEC]` | `patient/page.tsx:82-186,246,260,592` | Missing authentication/role check in `PatientVaultPage`; anonymous users inspect embedded PHI records (`Arun Patel` conditions, labs, vitals, ABHA card, emergency contact) and fall back to reading/writing hardcoded `"pat-arun-patel"` / `"pat-aarav-patel"` IDs. |
| `FE-APP-PATIENT-F02` | **S2** | `[QUAL]` | `patient/page.tsx:156-274,544-555,1013,1285` | Switching `selectedContext` fails to reload `loadAbhaCard`, `loadPrescriptions`, or `loadConditions` in Specialist Vault mode; `handleHoldSlot` fabricates a `simulatedHold` on API error; `onExportFhir` & `onJoinRoom` trigger dead-end `alert()` dialogs; initial state `new Date()` timestamps diverge on SSR vs client. |
| `FE-APP-PATIENT-F03` | **S3** | `[QUAL]` | `patient/page.tsx:33,190,397,453,802` | Unused import `ProblemListPanel` from `@/components/clinical`, plus untyped `any` state arrays (`vitalsList`, `viewingFhirRx`, `selectedFhirJson`, `updateData`). |
| `FE-APP-PATIENT-F04` | **S4** | `[DOC]` | `patient/page.tsx:55-80,194-535` | 1,294-LOC component bundles 5 workspace tabs, 7 modals, and large static mock clinical datasets inline rather than extracting data fixtures and hooks. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Authenticated Session Gate, Remove Unused Import & Scope Vault Fetches to Active Patient/Dependent (`FE-APP-PATIENT-F01`, `FE-APP-PATIENT-F02`, `FE-APP-PATIENT-F03`)
```diff
--- a/frontend/src/app/patient/page.tsx
+++ b/frontend/src/app/patient/page.tsx
@@ -1,7 +1,8 @@
 "use client";
 
 import React, { useState, useEffect } from "react";
+import { useRouter } from "next/navigation";
 import { useAuth } from "@/context/AuthContext";
 import { 
   PatientHeader, 
@@ -30,7 +31,6 @@ import {
   ClinicalSlotPicker, 
   AppointmentBookingModal 
 } from "@/components/appointments";
-import { ProblemListPanel } from "@/components/clinical";
 import { Badge } from "@/components/ui";
 import { 
   apiClient, 
@@ -80,9 +80,19 @@ const CLINICIANS = [
 ];
 
 export default function PatientVaultPage() {
-  const { user } = useAuth();
+  const { user, isAuthenticated, isLoading } = useAuth();
+  const router = useRouter();
   const [activeTab, setActiveTab] = useState<PatientTabId>("overview");
   const [selectedContext, setSelectedContext] = useState<DependentContext>(SEEDED_CONTEXTS[0]);
+  const activePatientId =
+    selectedContext.type === "SELF" ? (user?.id ?? "") : selectedContext.id;
+
+  useEffect(() => {
+    if (!isLoading && (!isAuthenticated || !user?.id)) {
+      router.replace("/login?next=/patient");
+    }
+  }, [isLoading, isAuthenticated, user?.id, router]);
+
   const [consentActive, setConsentActive] = useState(true);
   const [portalMode, setPortalMode] = useState<"citizen_tiles" | "clinical_vault">("citizen_tiles");
   const [citizenData, setCitizenData] = useState<CitizenThreeTileResponse | null>(null);
@@ -91,15 +101,10 @@ export default function PatientVaultPage() {
   useEffect(() => {
     let isMounted = true;
     async function loadCitizenTiles() {
+      if (!activePatientId) return;
       try {
         setLoadingCitizenData(true);
-        const patientId =
-          selectedContext.type === "PEDIATRIC_MINOR"
-            ? "pat-aarav-patel"
-            : selectedContext.type === "GERIATRIC_SENIOR"
-            ? "pat-ramesh-patel"
-            : (user?.id || "pat-arun-patel");
-        const res = await apiClient.getCitizenPortalTiles(patientId);
+        const res = await apiClient.getCitizenPortalTiles(activePatientId);
         if (isMounted && res) {
           setCitizenData(res);
         }
@@ -113,7 +118,7 @@ export default function PatientVaultPage() {
     return () => {
       isMounted = false;
     };
-  }, [selectedContext.id, selectedContext.type, user?.id]);
+  }, [activePatientId]);
```
