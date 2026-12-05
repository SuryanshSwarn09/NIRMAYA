# Codebase Technical Audit Report: src/components/clinical/PatientDiscoverySimulatorModal.tsx

**Target File**: `frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx`  
**Subsystem**: Frontend Clinical Components / ABDM M2 Patient Discovery Fuzzy-Match Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx` (404 LOC) implements an interactive ABDM M2 CareContext patient discovery testing dialog wired directly to **`POST /api/v1/abdm/m2/bridge/discovery/simulate`** (`L83-96`). Unlike offline simulation cards, this modal inspects `response.ok` (`L91-93`), avoids forging mock fallback results in `catch` (`L97-99`), surfaces explicit HTTP/network failure banners (`L236-244`), and enforces `type="button"` / `type="submit"` across every button (`L120`, `L203`, `L217`, `L394`). Its main gap is **S2 modal accessibility & request cancellation**: the overlay backdrop (`L105`) omits `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, and `Escape`-key handling, and `handleSimulate` omits an `AbortController` guard if the modal closes mid-request. Minor issues include unused `ChevronRight` (`L4`), sample pre-filled PII defaults (`"Ananya Sharma"`, `"ananya.sharma@abdm"`, `"9876543210"` `L42-46`, `L205-209`), and unguarded `parseInt(yearOfBirth, 10)` (`L63`) which produces `NaN` on non-digit input.

### Architectural Topology & Flow
```text
  HipBridgeConsoleCard ──▶ PatientDiscoverySimulatorModal (`L41-403`)
                              │
                              ├── Live POST `/api/v1/abdm/m2/bridge/discovery/simulate` (`L83-96`)
                              │      └── Explicit failure banner (`L236-244`, NO mock fallback!)
                              └── Overlay (`L105`): missing role="dialog", aria-modal, Esc handler
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `ChevronRight` `L4`).
- **Exposed Export**: `CareContextItem`, `MatchScoreBreakdown`, `SimulationResult`, `export function PatientDiscoverySimulatorModal(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Form State & Discovery API Request (lines 41–103)**:
   - Pre-fills sample demographic fields (`L42-46`) and posts verified/unverified identifier arrays (`MOBILE`, `ABHA_ADDRESS`) to `/api/v1/abdm/m2/bridge/discovery/simulate` (`L83-89`), catching failures cleanly (`L97-99`).
2. **Form Inputs, Error Alert & Score Breakdown (lines 104–404)**:
   - Renders inputs with `type="button"`/`type="submit"` buttons (`L120`, `L203`, `L217`, `L394`), error callout (`L236-244`), deterministic match tier banner (`L249-303`), 5-axis dimension breakdown (`L306-343`), and care contexts list (`L346-382`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Accessible Dialog Semantics & In-Flight Request Cleanup
- **Requirement**: Modal dialogs must declare `role="dialog"`, `aria-modal="true"`, and `Escape` dismissal (`L105`), and in-flight requests should cancel via `AbortController` when the modal unmounts or closes.
- **Implementation State**: Root dialog `<div>` (`L105`) lacks ARIA modal attributes and `Escape` closing.

### 2. Invariant: Input Parsing Safety & Unused Import Cleanup
- **Requirement**: Guard `parseInt(yearOfBirth, 10)` (`L63`) with `Number.isFinite(...)` so empty/non-numeric strings never pass `NaN`, and remove unused `ChevronRight` (`L4`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-DISC-F01` | **S2** | `[A11Y]` | `PatientDiscoverySimulatorModal.tsx:53-106` | Overlay container (`L105`) omits `role="dialog"`, `aria-modal="true"`, and `Escape`-key close handling; `handleSimulate` (`L53-102`) lacks `AbortController` cancellation if closed mid-flight. |
| `FE-CLN-DISC-F02` | **S3** | `[QUAL]` | `PatientDiscoverySimulatorModal.tsx:4,42-46,63,205-209` | Imports unused `ChevronRight` (`L4`), embeds synthetic sample PII (`"ananya.sharma@abdm"`, `"9876543210"`) in initial/reset state, and passes `parseInt(yearOfBirth, 10)` (`L63`) without checking `Number.isFinite`. |
| `FE-CLN-DISC-F03` | **S4** | `[DOC]` | `PatientDiscoverySimulatorModal.tsx:83-99,118-399` | Benchmark live API integration (`response.ok` check, zero counterfeit catch fallback, proper `type="button"`/`aria-label` discipline). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add `role="dialog"`, `Escape` Close, `Number.isFinite` YOB Guard & Remove Unused Icon (`FE-CLN-DISC-F01`, `FE-CLN-DISC-F02`)
```diff
--- a/frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx
+++ b/frontend/src/components/clinical/PatientDiscoverySimulatorModal.tsx
@@ -1,7 +1,7 @@
 "use client";
 
-import React, { useState } from "react";
-import { X, Search, ShieldCheck, CheckCircle2, AlertTriangle, FileText, ChevronRight, RefreshCw } from "lucide-react";
+import React, { useEffect, useState } from "react";
+import { X, Search, ShieldCheck, CheckCircle2, AlertTriangle, FileText, RefreshCw } from "lucide-react";
@@ -51,16 +51,23 @@ export function PatientDiscoverySimulatorModal({ isOpen, onClose }: PatientDisco
   if (!isOpen) return null;
 
+  const parsedYob = yearOfBirth ? parseInt(yearOfBirth, 10) : NaN;
   const handleSimulate = async (e: React.FormEvent) => {
     e.preventDefault();
     setIsLoading(true);
     setErrorMsg(null);
     setResult(null);
 
     try {
       const payload: Record<string, unknown> = {
         name: name.trim() || undefined,
         gender: gender || undefined,
-        yearOfBirth: yearOfBirth ? parseInt(yearOfBirth, 10) : undefined,
+        yearOfBirth: Number.isFinite(parsedYob) ? parsedYob : undefined,
       };
@@ -102,7 +109,7 @@ export function PatientDiscoverySimulatorModal({ isOpen, onClose }: PatientDisco
   return (
-    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111827]/40 p-4 backdrop-blur-[2px]">
+    <div role="dialog" aria-modal="true" aria-label="ABDM M2 Patient Discovery Simulator" onKeyDown={(e) => e.key === "Escape" && onClose()} className="fixed inset-0 z-50 flex items-center justify-center bg-[#111827]/40 p-4 backdrop-blur-[2px]">
```
