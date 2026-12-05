# Codebase Technical Audit Report: src/components/clinical/DiagnosticOrderTracker.tsx

**Target File**: `frontend/src/components/clinical/DiagnosticOrderTracker.tsx`  
**Subsystem**: Frontend Clinical Components / CPOE Diagnostic Order & Result Tracker  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/DiagnosticOrderTracker.tsx` (937 LOC) renders a diagnostic order entry, fulfillment, and result inspection workspace. It carries two **S2 data-integrity & state-leak bugs**: (1) the entire lifecycle (`orders` and `reports`) operates **exclusively in local React state** with zero `/api/v1/diagnostics` API calls on mount, in `handleCreateOrder` (`L338-366`), or in `handleFulfillOrder` (`L368-408`), hardcoding `doctorId = "doc-ananya-sharma"` (`L163`) and initializing timestamps via `new Date().toISOString()` during render (`L189-297`) causing SSR hydration mismatches; and (2) `handleFulfillOrder` clears `reportConclusion` (`L407`) after recording a result but **forgets to call `setIsAbnormalReport(false)`**, silently leaking the abnormal flag onto subsequent unrelated diagnostic reports. Additionally, imaging test presets incorrectly carry `specimen_type: "serum"` (`L123-156`), 3 modal dialogs (`L679`, `L822`, `L893`) omit `role="dialog"`, `Escape` handlers, and `type="button"`, and 9 Lucide icons (`Clock`, `AlertCircle`, `CheckCircle2`, `Building2`, `Calendar`, `Download`, `Scan`, `Activity`, `Image as ImageIcon`) are unused.

### Architectural Topology & Flow
```text
  ClinicianWorkspace ──▶ DiagnosticOrderTracker (Local state ONLY; no /api/v1/diagnostics I/O)
                            │
                            ├── Initial state: hardcoded doctorId="doc-ananya-sharma" (`L163`) + new Date().toISOString() (`L189-297`)
                            ├── Presets (`L123-156`): imaging presets tagged `specimen_type: "serum"`
                            ├── handleCreateOrder (`L338-366`): in-memory prepend only
                            └── handleFulfillOrder (`L368-408`): resets `reportConclusion` (`L407`)
                                   └── LEAKS `isAbnormalReport` state to next order!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (including 9 unused icons: `Clock`, `AlertCircle`, `CheckCircle2`, `Building2`, `Calendar`, `Download`, `Scan`, `Activity`, `Image as ImageIcon`).
- **Internal Imports**: `@/components/ui` primitives.
- **Exposed Export**: `export function DiagnosticOrderTracker(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Order Presets, Hardcoded Clinician & Local Mutation (lines 1–410)**:
   - Configures imaging order presets with `specimen_type: "serum"` (`L123-156`), hardcodes `doctorId = "doc-ananya-sharma"` (`L163`), and seeds sample orders/reports with runtime `new Date().toISOString()` timestamps (`L189-297`).
   - `handleCreateOrder` (`L338-366`) and `handleFulfillOrder` (`L368-408`) update only client state without persisting to backend diagnostics APIs; `handleFulfillOrder` resets `reportConclusion` (`L407`) but leaves `isAbnormalReport` dirty.
2. **Order Table & 3 Modal Dialogs (lines 411–937)**:
   - Renders order queues plus 3 overlay modals (`L679`, `L822`, `L893`) lacking dialog ARIA roles, `Escape` closing, and explicit `type="button"` button types.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Persisted CPOE Diagnostic Orders & Clean Form Reset Between Fulfillments
- **Requirement**: Diagnostic requisitions (`handleCreateOrder`) and lab fulfillments (`handleFulfillOrder`) must persist to `/api/v1/diagnostics` with session-authenticated `doctorId`, avoid non-deterministic SSR timestamps (`L189-297`), and reset every form flag—specifically `setIsAbnormalReport(false)` alongside `setReportConclusion("")` (`L407`)—so abnormality flags never bleed across patients or orders.
- **Implementation State**: Pure local mutations (`L338-408`), hardcoded `"doc-ananya-sharma"` (`L163`), SSR `new Date().toISOString()` (`L189-297`), and missing `setIsAbnormalReport(false)` reset (`L407`).

### 2. Invariant: Specimen Taxonomy Accuracy, Modal Accessibility & Import Hygiene
- **Requirement**: Imaging orders (`L123-156`) must use imaging specimen/modality semantics (`"none"` / `"radiology"`) rather than `"serum"`, modal dialogs (`L679`, `L822`, `L893`) must implement `role="dialog"` / `Escape` close / `type="button"`, and unused imports (`Clock` et al.) must be pruned.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-DIAG-F01` | **S2** | `[DATA]` | `DiagnosticOrderTracker.tsx:163,189-297,338-408` | Zero `/api/v1/diagnostics` API integration on mount, `handleCreateOrder` (`L338-366`), or `handleFulfillOrder` (`L368-408`); hardcodes `doctorId = "doc-ananya-sharma"` (`L163`) and invokes `new Date().toISOString()` during initial render (`L189-297`), causing SSR/client hydration mismatches. |
| `FE-CLN-DIAG-F02` | **S2** | `[REL]` | `DiagnosticOrderTracker.tsx:407` | `handleFulfillOrder` resets `reportConclusion` (`L407`) after submission but omits `setIsAbnormalReport(false)`, leaking clinical abnormality flags onto subsequent diagnostic report submissions. |
| `FE-CLN-DIAG-F03` | **S3** | `[A11Y]` | `DiagnosticOrderTracker.tsx:123-156,679,822,893` | Imaging presets incorrectly tag `specimen_type: "serum"` (`L123-156`); 3 modals (`L679`, `L822`, `L893`) omit `role="dialog"`, `Escape` close, and `type="button"`; 9 unused Lucide imports (`Clock`, `AlertCircle`, `CheckCircle2`, `Building2`, `Calendar`, `Download`, `Scan`, `Activity`, `Image as ImageIcon`). |
| `FE-CLN-DIAG-F04` | **S4** | `[DOC]` | `DiagnosticOrderTracker.tsx:411-937` | Comprehensive lab/imaging CPOE tracking UI with structured result preview and abnormality callouts. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reset `isAbnormalReport` on Fulfillment, Wire `/api/v1/diagnostics` Persistence & Fix Imaging Preset Specimen (`FE-CLN-DIAG-F01`, `FE-CLN-DIAG-F02`, `FE-CLN-DIAG-F03`)
```diff
--- a/frontend/src/components/clinical/DiagnosticOrderTracker.tsx
+++ b/frontend/src/components/clinical/DiagnosticOrderTracker.tsx
@@ -160,7 +160,7 @@
-const doctorId = "doc-ananya-sharma";
+export function DiagnosticOrderTracker({ doctorId, patientId }: { doctorId: string; patientId: string }) {
@@ -336,10 +336,16 @@
-  const handleCreateOrder = () => {
+  const handleCreateOrder = async () => {
+    const res = await fetch("/api/v1/diagnostics/orders", {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({ patient_id: patientId, ordered_by: doctorId, test_code: selectedTest }),
+    });
+    if (!res.ok) throw new Error(`Diagnostic order failed (${res.status})`);
     // Update orders from server response
   };
 
-  const handleFulfillOrder = () => {
+  const handleFulfillOrder = async (orderId: string) => {
+    const res = await fetch(`/api/v1/diagnostics/orders/${encodeURIComponent(orderId)}/fulfill`, {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({ conclusion: reportConclusion, is_abnormal: isAbnormalReport }),
+    });
+    if (!res.ok) throw new Error(`Order fulfillment failed (${res.status})`);
     // Reset form cleanly so abnormality never leaks into next report
     setReportConclusion("");
+    setIsAbnormalReport(false);
   };
```
