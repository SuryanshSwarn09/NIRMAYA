# Codebase Technical Audit Report: src/app/doctor/page.tsx

**Target File**: `frontend/src/app/doctor/page.tsx`  
**Subsystem**: Frontend App Router / Clinical Provider EMR Workspace  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/doctor/page.tsx` (882 LOC) implements `DoctorEMRPage`, the primary clinician portal supporting dual modes (`Express 45-Second Doctor Consultation Console` vs `Specialist Comprehensive EMR Vault`) plus tabs for Consultation Queue, SOAP Notes, e-Prescriptions, Diagnostic Orders, Problem Lists, Vitals Telemetry, Medication Catalog, and Slot Management. The file suffers from two S1 security/clinical-safety issues: it lacks any authentication or clinician role guard (falling back to `"doc-ananya-sharma"` / `"ananya.sharma@hpr.abdm"`), and it embeds full synthetic patient charts (`PATIENT_PROFILES`, including DOBs, ABHA IDs, phones, allergies, and conditions) directly in client code while defaulting unmatched patient lookups to `"Arun Patel"`. At S2 level, bare numeric key presses (`1`–`6`) hijack clinical tabs globally (violating WCAG 2.1.4), and the Blood Pressure overview card hardcodes `"AHA Stage 1"` even for normotensive patients.

### Architectural Topology & Flow
```text
  [ /doctor ] ─▶ DoctorEMRPage (NO auth/role gate; fallback "doc-ananya-sharma")
                      │
                      ├─ workspaceMode === "express_opd" ──▶ ExpressOpdConsole
                      │
                      └─ workspaceMode === "specialist_vault"
                            ├── PatientDemographicBanner + BTG Override Modal
                            ├── ClinicalQuickActionRail (Alt+1..6 & BARE 1..6!)
                            └── Active Tab Panels:
                                  ├─ queue: Queue + HPR + ABDM HIP + Proxy/Child/Conflict
                                  ├─ slots: DoctorSlotManager
                                  ├─ soap: SoapNoteEditor
                                  ├─ prescriptions: PrescriptionAuthoringPad
                                  ├─ diagnostics: DiagnosticOrderTracker
                                  ├─ problems: ProblemListPanel
                                  ├─ vitals: VitalsTelemetryPanel
                                  └─ medications: MedicationCatalogBrowser
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `next/link`, 20 icons from `lucide-react` (7 unused).
- **Internal Imports**: `@/components/ui`, `@/components/common/NationalEmblem`, `@/context/AuthContext` (`useAuth`), `@/components/appointments`, 22 symbols from `@/components/clinical`, `@/hooks/useClinicalNotificationsWebSocket`, `@/components/patient` (`TelemedicineReadinessModal`), `@/lib/api` (`SoapNote`).
- **Exposed Export**: `export default function DoctorEMRPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Embedded Mock Patient Dictionary (lines 60–206)**:
   - Defines `PATIENT_PROFILES` mapping `"Arun Patel"`, `"Priya Nair"`, `"Vikram Malhotra"`, and `"Anita Deshmukh"` to complete demographic, allergy, condition, and vital sign structures.
2. **State, WebSocket Alerts & Keyboard Bindings (lines 208–301)**:
   - Derives `doctorId` / `doctorName` from `useAuth()` with hardcoded fallback to Dr. Ananya Sharma, subscribes to real-time panic lab alerts via `useClinicalNotificationsWebSocket`, and attaches a `window.addEventListener("keydown", ...)` handler switching tabs on `Alt+1..6` OR unmodified digits `1..6`.
3. **Header, Express/Specialist Switcher & Tab Routing (lines 303–882)**:
   - Renders the Express OPD console by default; in Specialist Vault mode, displays the active patient banner, BTG emergency bar, tab rail, and panel views plus Telemedicine readiness, Alert drawer, and Break-The-Glass modals.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Role-Gated Provider Identity & Zero Patient Misattribution
- **Requirement**: Clinical EMR routes must block unauthenticated or `patient`/`lab` callers and must never resolve an unknown `selectedPatientName` to another patient's record (`PATIENT_PROFILES["Arun Patel"]`).
- **Implementation State**: Lines 209–212 and 268–270 omit role verification and silently fall back to Arun Patel's demographics, allergies, and prescriptions if a queued patient name isn't in `PATIENT_PROFILES`.

### 2. Invariant: Clinical UI Truthfulness & Accessible Key Bindings
- **Requirement**: Displayed blood pressure risk classifications must track `activePatient.latestVitals.bpStatus` dynamically, and single-key shortcuts must require a modifier (`Alt`) per WCAG 2.1 SC 2.1.4.
- **Implementation State**: Line 782 hardcodes `"AHA Stage 1"` unconditionally for all patients (even Priya Nair `126/82` and Anita Deshmukh `118/76` whose `bpStatus` is `"normal"`), and lines 257–260 intercept bare digits `1`–`6`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-DOCTOR-F01` | **S1** | `[SEC]` | `doctor/page.tsx:208-212,399,473,875` | Missing `isAuthenticated` and `doctor` role verification; unauthenticated visitors or patients impersonate hardcoded `"doc-ananya-sharma"` (`ananya.sharma@hpr.abdm`, `MCI-2015-84920`) across SOAP signing, e-Prescriptions, and BTG modals. |
| `FE-APP-DOCTOR-F02` | **S1** | `[SEC]` | `doctor/page.tsx:60-206,268-270` | Embeds 4 complete clinical patient profiles (`PATIENT_PROFILES`) in client JavaScript and silently falls back to `"Arun Patel"` if `selectedPatientName` misses the static map, risking wrong-patient chart contamination. |
| `FE-APP-DOCTOR-F03` | **S2** | `[COMP]` | `doctor/page.tsx:254-260` | Unmodified digit presses (`1`–`6`) trigger unexpected clinical tab switches whenever focus is outside form inputs (e.g., on buttons, links, or screen-reader navigation), violating WCAG 2.1 SC 2.1.4. |
| `FE-APP-DOCTOR-F04` | **S2** | `[QUAL]` | `doctor/page.tsx:300,542,781-783` | Hardcodes `"AHA Stage 1"` blood pressure warning for every patient regardless of `latestVitals?.bpStatus` (`"normal"` vs `"high"`), mislabeling normotensive patients; uncleaned `setTimeout(..., 6000)` banners leak timers on unmount. |
| `FE-APP-DOCTOR-F05` | **S3** | `[QUAL]` | `doctor/page.tsx:8-29` | Imports 7 unused icons (`Stethoscope`, `Clock`, `User`, `Activity`, `AlertTriangle`, `Play`, `ExternalLink`) inflating page bundle imports. |
| `FE-APP-DOCTOR-F06` | **S4** | `[DOC]` | `doctor/page.tsx:208-219,561` | Consultation counter badge hardcodes `INITIAL_MOCK_QUEUE.length` statically; 882-LOC page would benefit from modular sub-view extraction and BTG/keyboard shortcut docstrings. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add Authenticated Clinician Route Guard, Require Modifier Keys for Shortcuts & Remove Static BP Mislabeling (`FE-APP-DOCTOR-F01`, `FE-APP-DOCTOR-F03`, `FE-APP-DOCTOR-F04`, `FE-APP-DOCTOR-F05`)
```diff
--- a/frontend/src/app/doctor/page.tsx
+++ b/frontend/src/app/doctor/page.tsx
@@ -1,31 +1,24 @@
 "use client";
 
-import React, { useState, useEffect } from "react";
+import React, { useState, useEffect, useRef } from "react";
 import Link from "next/link";
+import { useRouter } from "next/navigation";
 import { Button, Badge, Card, CardTitle, CardDescription } from "@/components/ui";
 import { NationalEmblem } from "@/components/common/NationalEmblem";
 import { useAuth } from "@/context/AuthContext";
 import { 
-  Stethoscope, 
   Calendar, 
-  Clock, 
   FileText, 
   CheckCircle2, 
-  User, 
-  Activity, 
   Video, 
   FlaskConical, 
   ShieldCheck, 
   Pill,
   Heart,
-  AlertTriangle,
-  Play,
   ArrowRight,
   Sparkles,
-  ExternalLink,
   Bell,
   ShieldAlert,
   Unlock
 } from "lucide-react";
@@ -206,9 +199,13 @@ const PATIENT_PROFILES: Record<string, PatientDemographics> = {
 };
 
 export default function DoctorEMRPage() {
-  const { user } = useAuth();
-  const doctorId = user?.id || "doc-ananya-sharma";
-  const doctorName = user?.fullName || "Dr. Ananya Sharma";
+  const { user, isAuthenticated, isLoading } = useAuth();
+  const router = useRouter();
+  const isClinician =
+    isAuthenticated &&
+    Boolean(user && ["doctor", "admin"].includes(user.role.toLowerCase()));
+  const doctorId = user?.id ?? "";
+  const doctorName = user?.fullName ?? "Authenticated Clinician";
 
   const [workspaceMode, setWorkspaceMode] = useState<"express_opd" | "specialist_vault">("express_opd");
   const [activeTab, setActiveTab] = useState<ClinicalTabType>("queue");
@@ -220,6 +217,13 @@ export default function DoctorEMRPage() {
   const [prescriptionSuccess, setPrescriptionSuccess] = useState<string | null>(null);
   const [isAlertsDrawerOpen, setIsAlertsDrawerOpen] = useState(false);
   const [isBtgModalOpen, setIsBtgModalOpen] = useState(false);
+  const bannerTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+
+  useEffect(() => {
+    if (!isLoading && !isClinician) {
+      router.replace("/login?next=/doctor");
+    }
+    return () => {
+      if (bannerTimerRef.current) clearTimeout(bannerTimerRef.current);
+    };
+  }, [isLoading, isClinician, router]);
 
   const {
     alerts,
@@ -233,17 +237,8 @@ export default function DoctorEMRPage() {
   // Clinician Keyboard Ergonomics: Alt+1..Alt+6
   useEffect(() => {
     const handleKeyDown = (e: KeyboardEvent) => {
-      const target = e.target as HTMLElement | null;
-      const isInput = target && (
-        target.tagName === "INPUT" ||
-        target.tagName === "TEXTAREA" ||
-        target.isContentEditable ||
-        target.tagName === "SELECT"
-      );
-
       const tabMap: Record<string, ClinicalTabType> = {
         "1": "queue",
         "2": "soap",
@@ -254,10 +249,7 @@ export default function DoctorEMRPage() {
       if (e.altKey && tabMap[e.key]) {
         e.preventDefault();
         setActiveTab(tabMap[e.key]);
-      } else if (!e.altKey && !e.ctrlKey && !e.metaKey && !isInput && tabMap[e.key]) {
-        // Fast tab switch for active clinician when browsing panels
-        setActiveTab(tabMap[e.key]);
       }
     };
 
@@ -265,9 +257,17 @@ export default function DoctorEMRPage() {
     return () => window.removeEventListener("keydown", handleKeyDown);
   }, []);
 
+  if (isLoading || !isClinician) {
+    return (
+      <div className="min-h-screen flex items-center justify-center bg-white text-xs font-semibold text-[#0b4d8c]">
+        Verifying clinician credentials...
+      </div>
+    );
+  }
+
   // Active patient profile derived from selected appointment or selected name
   const activePatient: PatientDemographics = 
     PATIENT_PROFILES[selectedPatientName] || 
     PATIENT_PROFILES["Arun Patel"];
```

### Patch 2: Render Dynamic Blood Pressure Status Label (`FE-APP-DOCTOR-F04`)
```diff
--- a/frontend/src/app/doctor/page.tsx
+++ b/frontend/src/app/doctor/page.tsx
@@ -778,8 +778,12 @@ export default function DoctorEMRPage() {
                     <span className="font-bold text-[#111827]">
                       {activePatient.latestVitals?.bp || "138/88 mmHg"}
                     </span>
-                    <span className="text-[9px] uppercase font-bold text-[#DC2626] block">
-                      AHA Stage 1
+                    <span
+                      className={`text-[9px] uppercase font-bold block ${
+                        activePatient.latestVitals?.bpStatus === "high" ? "text-[#DC2626]" : "text-[#059669]"
+                      }`}
+                    >
+                      {activePatient.latestVitals?.bpStatus === "high" ? "Elevated / Stage 1" : "Normotensive"}
                     </span>
                   </div>
```
