# Codebase Technical Audit Report: src/components/patient/PatientOverviewTab.tsx

**Target File**: `frontend/src/components/patient/PatientOverviewTab.tsx`  
**Subsystem**: Frontend Patient Components / Citizen Vault Overview Dashboard Tab  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/PatientOverviewTab.tsx` (472 LOC) assembles the patient's overview dashboard grid combining `DigitalAbhaCard`, `DigiLockerAuthCard`, consent grant management, scheduled appointments, recent prescriptions, and observational vitals snapshots with plain-language `jargonHelper` explanations. Two **S2 identity-contamination & UI-control defects** exist:
1. **Unconditional `isVerified={true}` Identity Spoofing & Hardcoded Mock Consent/Doctor Strings (`L61-71`, `L139`, `L166-176`, `L375`)**: Rendering `<DigiLockerAuthCard isVerified={true} />` (`L139`) without `initialDemographics` forces `DigiLockerAuthCard` to display `"Arun Kumar Patel"` `"Govt. Certified"` for *every* user, while default props pre-seed Arun Patel/Pooja Patel PII (`L61-71`). Additionally, `Consent Token Delegations` (`L167-176`) and `Family Guide` (`L375`) hardcode `"Dr. Ananya Sharma"` / `"HPR-91024"` / `"23h 41m TTL"` / `"speaking to Dr. Sharma"` regardless of the active patient's actual grants or prescriber!
2. **Blocking `alert()` Stub, Missing Button Types & Nullish Array Assumptions (`L89`, `L247-308`, `L323`, `L352`, `L407`, `L417`)**: Appointment `FHIR R4` download triggers a blocking browser `alert(...)` (`L302`), 4 navigation `<button>` controls omit `type="button"` (`L247`, `L323`, `L352`, `L407`), and `.slice`/`.map` assume non-null `prescriptions`, `scheduledAppointments` (with no empty state), and `vitalsList`.

Minor **S3** debt includes 4 unused icon imports (`QrCode`, `CheckCircle2`, `Stethoscope`, `Info` at `L12`, `L21-22`, `L25`) and `vitalsList: any[]` (`L53`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ PatientOverviewTab (`L60-472`)
                       ├── Left Col (5): DigitalAbhaCard, DigiLockerAuthCard(isVerified=true), Consent Card
                       └── Right Col (7): jargonHelper banner, Appointments (`L237-314`), Rx (`L317-383`), Vitals (`L386-466`)
```

### Imports and Exports
- **External Imports**: `React`, `lucide-react` (`QrCode`, `Lock`, `Clock`, `Calendar`, `Download`, `Pill`, `Activity`, `ArrowRight`, `ShieldCheck`, `CheckCircle2`, `Stethoscope`, `Video`, `Sparkles`, `Info`, `HelpCircle`).
- **Internal Imports**: `Card`, `CardTitle`, `CardDescription`, `Badge`, `Button` (`@/components/ui`), `Appointment`, `MedicationRequest` (`@/lib/api`), `DigitalAbhaCard` (`./DigitalAbhaCard`), `DigiLockerAuthCard` (`./DigiLockerAuthCard`), `useAccessibility` (`@/context/AccessibilityContext`).
- **Exposed Exports**: `PatientOverviewTabProps`, `export function PatientOverviewTab(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Vitals Explanation Helper & Left Sovereign Identity Column (lines 60–215)**:
   - Initializes sample ABHA defaults (`L61-71`), maps LOINC vitals to readable targets (`L91-109`), renders `DigitalAbhaCard` + `DigiLockerAuthCard` (`L120-139`), and toggles mock `"Dr. Ananya Sharma"` consent revocation (`L142-201`).
2. **Right Clinical Snapshots Column (lines 216–472)**:
   - Renders `Upcoming Clinical Consultations` (`L237-314`), up to 2 recent prescriptions (`L317-383`), and up to 4 vitals tiles switching between LOINC metadata and caregiver explanations (`L386-466`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Never Force Verified Fake Demographics or Hardcoded Physician Grants
- **Requirement**: Avoid passing bare `isVerified={true}` (`L139`) without backed citizen demographics, clear Arun Patel defaults (`L61-71`), parameterize consent grant metadata (`consentGrant` prop instead of hardcoded `"Dr. Ananya Sharma"`), and avoid naming `"Dr. Sharma"` statically in generic prescription guidance (`L375`).
- **Implementation State**: `L139` forces `Arun Kumar Patel` via `isVerified={true}` and `L170`/`L375` hardcode Dr. Sharma.

### 2. Invariant: Explicit Button Types, Non-Blocking Export & Null-Safe Arrays
- **Requirement**: Add `type="button"` to `L247`, `L323`, `L352`, `L407`; replace `alert(...)` (`L302`) with a JSON download/modal callback; guard nullable arrays; and remove the 4 unused icon imports (`QrCode`, `CheckCircle2`, `Stethoscope`, `Info`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-OVRT-F01` | **S2** | `[CORR]` | `PatientOverviewTab.tsx:61-71,139,167-176,375` | Passes bare `isVerified={true}` to `<DigiLockerAuthCard />` (`L139`) fabricating `"Arun Kumar Patel"`, hardcodes Arun Patel default props (`L61-71`), and hardcodes `"Dr. Ananya Sharma"` consent grants (`L170`) and medication advice (`L375`). |
| `FE-PAT-OVRT-F02` | **S2** | `[CORR]` | `PatientOverviewTab.tsx:89,247,302,323,352,407,417` | Appointment FHIR action runs blocking `alert()` (`L302`), 4 `<button>` controls omit `type="button"` (`L247`, `L323`, `L352`, `L407`), empty `scheduledAppointments` shows no empty state, and arrays lack null guards. |
| `FE-PAT-OVRT-F03` | **S3** | `[QUAL]` | `PatientOverviewTab.tsx:12,21-22,25,53` | Retains 4 unused icon imports (`QrCode`, `CheckCircle2`, `Stethoscope`, `Info`) and loose `vitalsList: any[]` (`L53`). |
| `FE-PAT-OVRT-F04` | **S4** | `[DOC]` | `PatientOverviewTab.tsx:91-109,222-234` | Accessible caregiver plain-language `jargonHelper` mode translating LOINC measurements into understandable target ranges. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Unverified `DigiLockerAuthCard` Spoofing, Add `type="button"` & Clean Imports (`FE-PAT-OVRT-F01`, `FE-PAT-OVRT-F02`, `FE-PAT-OVRT-F03`)
```diff
--- a/frontend/src/components/patient/PatientOverviewTab.tsx
+++ b/frontend/src/components/patient/PatientOverviewTab.tsx
@@ -9,20 +9,16 @@ import {
   Button 
 } from "@/components/ui";
 import { 
-  QrCode, 
   Lock, 
   Clock, 
   Calendar, 
   Download, 
   Pill, 
   Activity, 
   ArrowRight,
   ShieldCheck,
-  CheckCircle2,
-  Stethoscope,
   Video,
   Sparkles,
-  Info,
   HelpCircle
 } from "lucide-react";
@@ -58,17 +54,17 @@ export interface PatientOverviewTabProps {
 }
 
 export function PatientOverviewTab({
-  abhaId = "91-8472-1092-4821",
-  abhaAddress = "arun.patel@abdm",
-  patientName = "Arun Patel",
-  gender = "Male",
-  dob = "1990-06-04",
-  mobile = "+91 98*** **421",
-  bloodGroup = "O Positive (O+)",
-  stateNode = "NCT of Delhi",
-  distName = "South Delhi",
-  emergencyContact = "Pooja Patel (+91 98*** **991)",
-  organDonor = true,
+  abhaId = "",
+  abhaAddress = "",
+  patientName = "Citizen Profile",
+  gender = "",
+  dob = "",
+  mobile = "",
+  bloodGroup = "Not Recorded",
+  stateNode = "",
+  distName = "",
+  emergencyContact = "Not Provided",
+  organDonor = false,
   qrPayload,
@@ -86,7 +82,7 @@ export function PatientOverviewTab({
   const { jargonHelper } = useAccessibility();
 
   // Most recent 2 prescriptions
-  const recentPrescriptions = prescriptions.slice(0, 2);
+  const recentPrescriptions = (prescriptions ?? []).slice(0, 2);
@@ -136,7 +132,7 @@ export function PatientOverviewTab({
         {/* DigiLocker e-Aadhaar Verification Card */}
-        <DigiLockerAuthCard isVerified={true} />
+        <DigiLockerAuthCard isVerified={false} />
@@ -244,6 +240,7 @@ export function PatientOverviewTab({
               <button
+                type="button"
                 onClick={() => onSelectTab("book")}
                 className="text-xs text-[#111111] hover:underline font-medium flex items-center gap-1 cursor-pointer"
               >
@@ -320,6 +317,7 @@ export function PatientOverviewTab({
             <button
+              type="button"
               onClick={() => onSelectTab("prescriptions")}
               className="text-xs text-[#111111] hover:underline font-medium flex items-center gap-1 cursor-pointer"
             >
@@ -349,6 +347,7 @@ export function PatientOverviewTab({
                     {onViewFhirPrescription && (
                       <button
+                        type="button"
                         onClick={() => onViewFhirPrescription(rx)}
                         className="text-[11px] font-mono text-[#2563eb] hover:underline cursor-pointer"
                       >
@@ -371,7 +370,7 @@ export function PatientOverviewTab({
                       <span>
-                        <strong>Family Guide:</strong> Take as prescribed with a full glass of water. Do not stop midway without speaking to Dr. Sharma.
+                        <strong>Family Guide:</strong> Take as prescribed with a full glass of water. Do not stop midway without consulting your attending physician.
                       </span>
                     </div>
                   )}
@@ -404,6 +403,7 @@ export function PatientOverviewTab({
               <button
+                type="button"
                 onClick={() => onSelectTab("records")}
                 className="text-xs text-[#111111] hover:underline font-medium flex items-center gap-1 cursor-pointer"
               >
```
