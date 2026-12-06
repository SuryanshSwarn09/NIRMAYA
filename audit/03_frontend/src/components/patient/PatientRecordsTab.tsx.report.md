# Codebase Technical Audit Report: src/components/patient/PatientRecordsTab.tsx

**Target File**: `frontend/src/components/patient/PatientRecordsTab.tsx`  
**Subsystem**: Frontend Patient Components / Longitudinal Records, SOAP Notes & Diagnostic Lab Reports Tab  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/PatientRecordsTab.tsx` (533 LOC) composes `PatientVitalsTelemetry`, a signed SOAP consultation viewer, tabbed `Diagnostic Lab Reports` / `Orders`, and a chronological health timeline with on-click HL7 FHIR R4 `Composition`, `DiagnosticReport`, and `ServiceRequest` JSON generation. One **S2 static fixture contamination & FHIR misattribution defect** and **S3** typing/import debt were identified:
1. **Hardcoded Static SOAP/Timeline Records & Wrong-Patient/Hardcoded `E78.5` FHIR Exports (`L55-201`, `L355-372`, `L436-438`, `L455-529`)**: Section 2 (`Clinical Consultation Notes (SOAP)` at `L55-201`) and Section 4 (`Longitudinal Clinical Timeline` at `L455-529`) render hardcoded fixture encounters (`"Dr. Ananya Sharma"`, `"I10 - Essential hypertension"`, `"Metformin HCl 500mg"`, `"Apollo Diagnostics Central"`) statically across all citizens and dependents. Worse, every synthesized FHIR `Composition` (`L163`), `DiagnosticReport` (`L355-372`), and `ServiceRequest` (`L436`) hardcodes `subject: { reference: "Patient/pat-arun-patel", display: "Arun Patel" }`, overwrites issue timestamps with `new Date().toISOString()` (`L356-357`, `L438`), and stamps `conclusionCode: E78.5 Hyperlipidemia` (`L368`) on every lab report regardless of `report.coded_diagnosis_icd10`! Also `obs.interpretation.toUpperCase()` (`L305`) crashes when `interpretation` is omitted.

Minor **S3** debt includes **5 unused imports** (`Button` `L9`, plus `Activity`, `Plus`, `Calendar`, `Clock` `L12-19`), loose `any[]` props (`L25-30`), omitted `aria-pressed` on `reports`/`orders` toggle pills (`L217-238`), and no empty-state fallback for empty lab lists.

### Architectural Topology & Flow
```text
  PatientPortal ──▶ PatientRecordsTab (`L33-533`)
                       ├── 1. PatientVitalsTelemetry (`L47-52`)
                       ├── 2. Static SOAP Composition Card (`L55-201`) -> Inspect FHIR Composition
                       ├── 3. Tabbed Lab Reports & Orders (`L204-452`) -> Inspect DiagnosticReport / ServiceRequest
                       └── 4. Static 3-Item Longitudinal Timeline (`L455-529`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (`Activity`, `Plus`, `Download`, `CheckCircle2`, `FlaskConical`, `Calendar`, `FileText`, `Clock`).
- **Internal Imports**: `Card`, `CardTitle`, `CardDescription`, `Badge`, `Button` (`@/components/ui`), `VitalsTimeSeriesPoint` (`@/lib/vitals`), `PatientVitalsTelemetry` (`./PatientVitalsTelemetry`).
- **Exposed Exports**: `PatientRecordsTabProps`, `export function PatientRecordsTab(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Telemetry & Static SOAP Note Block (lines 33–202)**:
   - Wraps `PatientVitalsTelemetry` (`L47-52`), switches between lab `reports` and `orders` (`L41`), and renders a fixed AIIMS Cardiology SOAP block with an inline FHIR R4 `Composition` JSON builder (`L148-192`).
2. **Diagnostic Lab Cards & Static Timeline (lines 203–533)**:
   - Renders lab observation sub-cards (`L289-322`), constructs `DiagnosticReport` / `ServiceRequest` FHIR objects on click (`L334-373`, `L424-441`), and finishes with 3 hardcoded chronological timeline cards (`L466-528`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Dynamic Subject Attribution & Accurate ICD-10 / Timestamp Provenance in FHIR Exports
- **Requirement**: Exported `Composition`, `DiagnosticReport`, and `ServiceRequest` objects must derive `subject` from patient props (rather than hardcoding `"Patient/pat-arun-patel"` / `"Arun Patel"` at `L163`, `L355`, `L436`), encode `report.coded_diagnosis_icd10` rather than hardcoded `E78.5` (`L368`), preserve `report.issued_date_time` / `ord.authored_on` instead of synthesizing `new Date().toISOString()` (`L356-357`, `L438`), and guard `(obs.interpretation || "normal").toUpperCase()` (`L305`).
- **Implementation State**: `L355-372` and `L436-438` bake Arun Patel subject claims, `E78.5`, and live render timestamps directly into exported FHIR payloads.

### 2. Invariant: Accessible Report/Order Toggles & Zero Dead Imports
- **Requirement**: Add `aria-pressed` (`L217`, `L228`) on lab section toggle buttons, render empty-state panels when report/order arrays are empty, and drop the 5 unused imports (`Button`, `Activity`, `Plus`, `Calendar`, `Clock`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-RECT-F01` | **S2** | `[CORR]` | `PatientRecordsTab.tsx:55-201,305,355-372,436-438,455-529` | Hardcodes static SOAP/Timeline fixtures across all patients; exported FHIR bundles hardcode `"Patient/pat-arun-patel"`/`"Arun Patel"`, replace record dates with `new Date().toISOString()`, and stamp `"E78.5 Hyperlipidemia"` (`L368`) on every lab report; unguarded `obs.interpretation.toUpperCase()` (`L305`). |
| `FE-PAT-RECT-F02` | **S3** | `[QUAL]` | `PatientRecordsTab.tsx:9,12-13,17,19,25-30,217-238` | Retains 5 unused imports (`Button`, `Activity`, `Plus`, `Calendar`, `Clock`), `any[]` props, omits `aria-pressed` on `reports`/`orders` toggle pills, and lacks empty lab-list UI. |
| `FE-PAT-RECT-F03` | **S4** | `[DOC]` | `PatientRecordsTab.tsx:106-139,338-348` | Structured 4-quadrant LOINC SOAP presentation (`61150-9`, `61149-1`, `51848-0`, `18776-5`) and NRCeS `DiagnosticReportLab` profile references. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Parameterize Patient Subject, Preserve Record Diagnosis/Timestamps & Remove Unused Imports (`FE-PAT-RECT-F01`, `FE-PAT-RECT-F02`)
```diff
--- a/frontend/src/components/patient/PatientRecordsTab.tsx
+++ b/frontend/src/components/patient/PatientRecordsTab.tsx
@@ -6,23 +6,21 @@ import {
   CardTitle, 
   CardDescription, 
   Badge, 
-  Button 
 } from "@/components/ui";
 import { 
-  Activity, 
-  Plus, 
   Download, 
   CheckCircle2, 
   FlaskConical, 
-  Calendar, 
   FileText, 
-  Clock 
 } from "lucide-react";
 import { VitalsTimeSeriesPoint } from "@/lib/vitals";
 import { PatientVitalsTelemetry } from "./PatientVitalsTelemetry";
 
 export interface PatientRecordsTabProps {
+  patientId?: string;
+  patientName?: string;
   vitalsList: any[];
   timeSeriesData?: VitalsTimeSeriesPoint[];
@@ -31,12 +29,15 @@ export interface PatientRecordsTabProps {
 }
 
 export function PatientRecordsTab({
+  patientId = "self",
+  patientName = "Citizen Profile",
   vitalsList,
   timeSeriesData = [],
   patientLabReports,
   patientLabOrders,
   onOpenLogVitals,
   onInspectFhir,
 }: PatientRecordsTabProps) {
```
```diff
--- a/frontend/src/components/patient/PatientRecordsTab.tsx
+++ b/frontend/src/components/patient/PatientRecordsTab.tsx
@@ -215,17 +216,19 @@ export function PatientRecordsTab({
           <div className="flex items-center gap-1 bg-[#f3f4f6] p-1 rounded-lg">
             <button
               type="button"
+              aria-pressed={labSectionTab === "reports"}
               onClick={() => setLabSectionTab("reports")}
@@ -226,6 +229,7 @@ export function PatientRecordsTab({
             <button
               type="button"
+              aria-pressed={labSectionTab === "orders"}
               onClick={() => setLabSectionTab("orders")}
@@ -299,11 +303,11 @@ export function PatientRecordsTab({
                             <span className="text-[10px] font-mono text-[#6b7280]">
                               LOINC {obs.code_value}
                             </span>
                             <Badge variant={isHigh ? "critical" : "emerald"} size="sm">
-                              {obs.interpretation.toUpperCase()}
+                              {(obs.interpretation || "normal").toUpperCase()}
                             </Badge>
                           </div>
@@ -351,21 +355,21 @@ export function PatientRecordsTab({
-                        subject: { reference: "Patient/pat-arun-patel", display: "Arun Patel" },
-                        effectiveDateTime: new Date().toISOString(),
-                        issued: new Date().toISOString(),
+                        subject: { reference: `Patient/${patientId}`, display: patientName },
+                        effectiveDateTime: report.issued_date_time,
+                        issued: report.issued_date_time,
                         performer: [{ reference: "Organization/HFR-DEL-91024", display: report.performer }],
                         basedOn: [{ reference: `ServiceRequest/${report.order_id}` }],
                         result: report.observations.map((o: any) => ({
                           reference: `Observation/loinc-${o.code_value}`,
                           display: `${o.code_display}: ${o.value_quantity} ${o.value_unit}`,
                         })),
                         conclusion: report.conclusion,
                         conclusionCode: [
                           {
                             coding: [
-                              { system: "http://hl7.org/fhir/sid/icd-10", code: "E78.5", display: "Hyperlipidemia, unspecified" },
+                              { system: "http://hl7.org/fhir/sid/icd-10", code: report.coded_diagnosis_icd10, display: report.conclusion },
                             ],
                           },
                         ],
@@ -432,9 +436,9 @@ export function PatientRecordsTab({
-                        subject: { reference: "Patient/pat-arun-patel", display: "Arun Patel" },
-                        requester: { reference: "Practitioner/doc-ananya-sharma", display: ord.doctor_name },
-                        authoredOn: new Date().toISOString(),
+                        subject: { reference: `Patient/${patientId}`, display: patientName },
+                        requester: { reference: `Practitioner/${ord.doctor_id || "attending"}`, display: ord.doctor_name },
+                        authoredOn: ord.authored_on,
                         reasonCode: [{ text: ord.reason_display }],
```
