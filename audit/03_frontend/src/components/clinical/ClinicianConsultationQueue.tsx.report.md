# Codebase Technical Audit Report: src/components/clinical/ClinicianConsultationQueue.tsx

**Target File**: `frontend/src/components/clinical/ClinicianConsultationQueue.tsx`  
**Subsystem**: Frontend Clinical Components / Real-Time OPD Triage & Consultation Queue  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/ClinicianConsultationQueue.tsx` (572 LOC) displays a live doctor OPD waiting/triage queue wired to `useOpdQueueWebSocket`. It exhibits an **S1 data-integrity & PII exposure defect**: (1) the component embeds `INITIAL_MOCK_QUEUE` (`L63-144`) containing synthetic PII (names, ABHA numbers, and phone numbers for `"Arun Patel"`, `"Priya Nair"`, `"Vikram Malhotra"`, `"Anita Deshmukh"`), (2) ignores its `doctorId` prop (`L147`) and hardcodes **`facilityId: "IN0410000123"`** (`L161`, `L306`) in both WebSocket subscription and UI copy without any initial REST queue hydration, and (3) `handleStartConsult` (`L266-275`) and `handleCompleteConsult` (`L277-285`) mutate **only local React state** with zero backend API calls to persist consultation start/completion transitions. Accessibility & cleanup issues also remain: clickable queue items use non-semantic `<div onClick>` (`L416`) instead of `<button>` / keyboard handlers, and 9 Lucide icons (`User` `L18`, `AlertCircle` `L20`, `Check` `L22`, `Filter` `L23`, `PhoneCall` `L24`, `Activity` `L26`, `ArrowRight` `L27`, `MoreVertical` `L28`, `Sparkles` `L30`) are imported unused.

### Architectural Topology & Flow
```text
  DoctorPage(doctorId) ──▶ ClinicianConsultationQueue (ignores `doctorId` L147!)
                              │
                              ├── Seeds INITIAL_MOCK_QUEUE (`L63-144`: Arun Patel, Priya Nair, ...)
                              ├── useOpdQueueWebSocket({ facilityId: "IN0410000123" }) (`L161`, no REST seed!)
                              └── handleStartConsult (`L266-275`) / handleCompleteConsult (`L277-285`)
                                     └── Local setState only — ZERO API persistence!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (9 unused icons: `L18`, `L20`, `L22`, `L23`, `L24`, `L26`, `L27`, `L28`, `L30`).
- **Internal Imports**: `useOpdQueueWebSocket` hook, `@/components/ui`.
- **Exposed Export**: `export function ClinicianConsultationQueue(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Mock Patient PII & Queue State Setup (lines 1–170)**:
   - Imports 9 unused Lucide icons (`L18–L30`), defines `INITIAL_MOCK_QUEUE` (`L63-144`) for 4 sample patients with ABHA IDs and mobile numbers, and accepts `doctorId` (`L147`) without forwarding it to `useOpdQueueWebSocket`, which hardcodes `facilityId: "IN0410000123"` (`L161`, `L306`).
2. **State-Only Consult Transitions & Card Rendering (lines 171–572)**:
   - `handleStartConsult` (`L266-275`) and `handleCompleteConsult` (`L277-285`) update in-memory queue entries locally without REST confirmation, and queue rows use `<div onClick>` (`L416`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authoritative Server Queue Hydration & Persisted State Transitions
- **Requirement**: Clinical consultation queues must hydrate from scoped backend endpoints (`/api/v1/opd/queue?doctor_id=...`), never ship fallback synthetic patient PII in production bundles (`L63-144`), scope WebSocket channels dynamically via caller `facilityId`/`doctorId` instead of hardcoded `"IN0410000123"` (`L161`, `L306`), and persist `start`/`complete` transitions via backend API before committing queue state.
- **Implementation State**: `INITIAL_MOCK_QUEUE` (`L63-144`) injects phantom patients; `doctorId` (`L147`) is ignored; `handleStartConsult`/`handleCompleteConsult` (`L266-285`) are purely local.

### 2. Invariant: Keyboard-Accessible Queue Selection & Bundle Hygiene
- **Requirement**: Interactive queue rows (`L416`) must use native `<button>` or keyboard-accessible `role="button"` handlers, and unused Lucide icon imports (`L18–L30`) should be pruned.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-QUEUE-F01` | **S1** | `[DATA]` | `ClinicianConsultationQueue.tsx:63-144,147,161,266-285,306` | Embeds `INITIAL_MOCK_QUEUE` with patient PII (`Arun Patel`, `Priya Nair`, `Vikram Malhotra`, `Anita Deshmukh`, ABHAs/phones), ignores `doctorId` prop (`L147`), hardcodes `facilityId: "IN0410000123"` (`L161`, `L306`) with zero initial REST hydration, and runs `handleStartConsult`/`handleCompleteConsult` (`L266-285`) locally without backend API persistence. |
| `FE-CLN-QUEUE-F02` | **S2** | `[A11Y]` | `ClinicianConsultationQueue.tsx:416` | Interactive queue item container renders as clickable `<div onClick>` without keyboard `onKeyDown` handler or semantic `<button>` role, locking keyboard-only clinicians out of queue selection. |
| `FE-CLN-QUEUE-F03` | **S3** | `[QUAL]` | `ClinicianConsultationQueue.tsx:18,20,22-24,26-28,30` | Retains 9 unused Lucide icon imports (`User`, `AlertCircle`, `Check`, `Filter`, `PhoneCall`, `Activity`, `ArrowRight`, `MoreVertical`, `Sparkles`). |
| `FE-CLN-QUEUE-F04` | **S4** | `[DOC]` | `ClinicianConsultationQueue.tsx:155-572` | Clean WebSocket live-indicator integration and clear triage priority styling for waiting room management. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Synthetic Mock Queue PII, Respect Props, Persist Consult Transitions & Add Semantic Queue Button (`FE-CLN-QUEUE-F01`, `FE-CLN-QUEUE-F02`, `FE-CLN-QUEUE-F03`)
```diff
--- a/frontend/src/components/clinical/ClinicianConsultationQueue.tsx
+++ b/frontend/src/components/clinical/ClinicianConsultationQueue.tsx
@@ -15,17 +15,10 @@
-import {
-  User,
-  AlertCircle,
-  Check,
-  Filter,
-  PhoneCall,
-  Activity,
-  ArrowRight,
-  MoreVertical,
-  Sparkles,
-  ...
-} from "lucide-react";
+// Pruned unused icons: User, AlertCircle, Check, Filter, PhoneCall, Activity, ArrowRight, MoreVertical, Sparkles
@@ -60,20 +53,16 @@
-const INITIAL_MOCK_QUEUE = [ /* Arun Patel, Priya Nair, ... */ ];
+const INITIAL_MOCK_QUEUE: QueueItem[] = [];
 
-export function ClinicianConsultationQueue({ doctorId }: Props) {
-  const facilityId = "IN0410000123";
+export function ClinicianConsultationQueue({ doctorId, facilityId }: Props) {
+  // Hydrate initial queue from /api/v1/opd/queue?doctor_id=${doctorId}&facility_id=${facilityId}
@@ -264,18 +253,20 @@ export function ClinicianConsultationQueue({ doctorId, facilityId }: Props) {
-  const handleStartConsult = (id: string) => {
-    setQueue((prev) => prev.map((q) => (q.id === id ? { ...q, status: "IN_CONSULT" } : q)));
+  const handleStartConsult = async (id: string) => {
+    const res = await fetch(`/api/v1/opd/queue/${encodeURIComponent(id)}/start`, { method: "POST" });
+    if (!res.ok) throw new Error(`Failed to start consult (${res.status})`);
+    setQueue((prev) => prev.map((q) => (q.id === id ? { ...q, status: "IN_CONSULT" } : q)));
   };
 
-  const handleCompleteConsult = (id: string) => {
-    setQueue((prev) => prev.map((q) => (q.id === id ? { ...q, status: "COMPLETED" } : q)));
+  const handleCompleteConsult = async (id: string) => {
+    const res = await fetch(`/api/v1/opd/queue/${encodeURIComponent(id)}/complete`, { method: "POST" });
+    if (!res.ok) throw new Error(`Failed to complete consult (${res.status})`);
+    setQueue((prev) => prev.map((q) => (q.id === id ? { ...q, status: "COMPLETED" } : q)));
   };
@@ -413,7 +404,7 @@ export function ClinicianConsultationQueue({ doctorId, facilityId }: Props) {
-      <div onClick={() => onSelectPatient?.(item)} className="...">
+      <button type="button" onClick={() => onSelectPatient?.(item)} className="w-full text-left ...">
```
