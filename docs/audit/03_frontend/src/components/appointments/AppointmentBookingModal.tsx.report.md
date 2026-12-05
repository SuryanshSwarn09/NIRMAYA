# Codebase Technical Audit Report: src/components/appointments/AppointmentBookingModal.tsx

**Target File**: `frontend/src/components/appointments/AppointmentBookingModal.tsx`  
**Subsystem**: Frontend Appointment Components / Consultation Intake & Booking Confirmation Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/appointments/AppointmentBookingModal.tsx` (367 LOC) implements the patient consultation intake modal (`AppointmentBookingModal`) paired with `SlotHoldCountdown`, submitting `AppointmentCreate` payloads to `apiClient.bookAppointment(...)` and displaying the resulting ABDM `CareContext` reference (`APPT-...`). Two medium-priority issues exist: `appointmentType` `useState` initializes from `slot?.is_teleconsult` only on first mount (when `slot` is typically `null` in `patient/page.tsx`), leaving teleconsultation slots defaulting to `"routine_checkup"` when opened; and the confirmed screen's `"Download FHIR Bundle"` button merely executes `window.alert(...)`, while clipboard writes omit async error handling and patient identity falls back to hardcoded `"Arun Patel"`.

### Architectural Topology & Flow
```text
  PatientVaultPage ──▶ AppointmentBookingModal (isOpen, slot, doctorId, activeHold)
                            │
                            ├─ Form View:
                            │    ├── SlotHoldCountdown (heldUntil, onRelease)
                            │    ├── Patient Card (fallback "Arun Patel" / 91-8472-1092-4821)
                            │    ├── AppointmentType selector (stale useState if mounted w/ slot=null!)
                            │    └── Submit ─▶ apiClient.bookAppointment(payload) ─▶ Confirmed View
                            │
                            └─ Confirmed View:
                                 ├── Copy CareContext (unguarded navigator.clipboard)
                                 └── "Download FHIR Bundle" ─▶ window.alert(...) placeholder!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, 12 icons from `lucide-react` (`Calendar`, `Clock`, `ShieldCheck`, `FileText`, `ExternalLink` unused).
- **Internal Imports**: `@/components/ui` (`Button`, `Badge`, `Card` — `Card` unused), `@/lib/api`, `./SlotHoldCountdown`, `@/context/AuthContext` (`useAuth`).
- **Exposed Exports**: `AppointmentBookingModalProps`, `AppointmentBookingModal`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Modal Initialization & Submit Flow (lines 42–128)**:
   - Initializes form state (`appointmentType`, `reason`, `clinicalNotes`), short-circuits `null` when closed or missing `slot`, posts `AppointmentCreate` (adding `https://meet.nirmaya.health/room/${slot.id}` for teleconsult slots) to `apiClient.bookAppointment`, and handles CareContext clipboard copy and reset.
2. **Confirmed Screen & Intake Form JSX (lines 130–367)**:
   - Renders either the green ABDM confirmation card with CareContext copy and FHIR bundle download button (`alert()`) or the intake form displaying `SlotHoldCountdown`, fee summary, patient ABHA badge, consultation type toggle grid, and complaint/notes textareas.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Synchronization of Modal Form Defaults with Selected Slot Props
- **Requirement**: Whenever `slot` or `isOpen` changes, `appointmentType` must reset to match `slot.is_teleconsult` so teleconsultation bookings are not accidentally submitted as in-person `"routine_checkup"` appointments (and vice versa).
- **Implementation State**: Lines 56–58 rely solely on initial `useState(slot?.is_teleconsult ? "teleconsultation" : "routine_checkup")`. Because `PatientVaultPage` mounts `<AppointmentBookingModal isOpen={false} slot={null} ... />` upfront, `appointmentType` locks to `"routine_checkup"` until full page reload.

### 2. Invariant: Real FHIR Export & Unconditional Auth Attribution
- **Requirement**: Confirmed booking FHIR bundle export must fetch and download JSON via Blob rather than calling `window.alert()`, and modals should read patient identity from authenticated session rather than defaulting to `"Arun Patel"`.
- **Implementation State**: Line 221 calls `alert(...)`, lines 264–267 hardcode `"Arun Patel"` / `"91-8472-1092-4821"`, and line 119 omits clipboard error catching.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-MODAL-F01` | **S2** | `[QUAL]` | `AppointmentBookingModal.tsx:56-58,119,221,264` | `appointmentType` state stays stale at `"routine_checkup"` across modal openings when initially mounted with `slot={null}`; `"Download FHIR Bundle"` fires dead-end `window.alert()`; `clipboard.writeText` lacks async catch; patient badge falls back to hardcoded `"Arun Patel"`. |
| `FE-APP-MODAL-F02` | **S3** | `[QUAL]` | `AppointmentBookingModal.tsx:4-17,131-137` | Six unused imports (`Calendar`, `Clock`, `ShieldCheck`, `FileText`, `ExternalLink`, `Card`) and missing `Escape` key handler on `role="dialog"` overlay. |
| `FE-APP-MODAL-F03` | **S4** | `[DOC]` | `AppointmentBookingModal.tsx:89-117,235-240` | Clean integration with `SlotHoldCountdown` and ABDM `CareContext` reference formatting (`APPT-<8HEX>`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync `appointmentType` via `useEffect`, Support `Escape` Key Close, Guard Clipboard & Clean Unused Imports (`FE-APP-MODAL-F01`, `FE-APP-MODAL-F02`)
```diff
--- a/frontend/src/components/appointments/AppointmentBookingModal.tsx
+++ b/frontend/src/components/appointments/AppointmentBookingModal.tsx
@@ -1,22 +1,16 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useState, useEffect } from "react";
 import { 
   X, 
   CheckCircle2, 
-  Calendar, 
-  Clock, 
   User, 
-  ShieldCheck, 
   Download, 
-  FileText,
   AlertCircle,
   Copy,
-  ExternalLink
 } from "lucide-react";
-import { Button, Badge, Card } from "@/components/ui";
+import { Button, Badge } from "@/components/ui";
 import { 
   apiClient, 
   DoctorSlot, 
@@ -65,6 +59,19 @@ export function AppointmentBookingModal({
   const [confirmedAppointment, setConfirmedAppointment] = useState<Appointment | null>(null);
   const [copiedAbdm, setCopiedAbdm] = useState(false);
 
+  useEffect(() => {
+    if (slot) {
+      setAppointmentType(slot.is_teleconsult ? "teleconsultation" : "routine_checkup");
+    }
+  }, [slot]);
+
+  useEffect(() => {
+    if (!isOpen) return;
+    const onKeyDown = (e: KeyboardEvent) => {
+      if (e.key === "Escape" && !isSubmitting) handleModalClose();
+    };
+    window.addEventListener("keydown", onKeyDown);
+    return () => window.removeEventListener("keydown", onKeyDown);
+  }, [isOpen, isSubmitting]);
+
   if (!isOpen || !slot) return null;
@@ -115,10 +122,14 @@ export function AppointmentBookingModal({
     ? `APPT-${confirmedAppointment.id.replace(/-/g, "").substring(0, 8).toUpperCase()}`
     : "APPT-06EC8B98";
 
-  const handleCopyCareContext = () => {
-    navigator.clipboard.writeText(careContextRef);
-    setCopiedAbdm(true);
-    setTimeout(() => setCopiedAbdm(false), 2000);
+  const handleCopyCareContext = async () => {
+    try {
+      await navigator.clipboard.writeText(careContextRef);
+      setCopiedAbdm(true);
+      setTimeout(() => setCopiedAbdm(false), 2000);
+    } catch {
+      // Clipboard write unavailable in non-secure context
+    }
   };
```
