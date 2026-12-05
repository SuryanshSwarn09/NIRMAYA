# Codebase Technical Audit Report: src/components/clinical/InteractiveDemoSandboxCard.tsx

**Target File**: `frontend/src/components/clinical/InteractiveDemoSandboxCard.tsx`  
**Subsystem**: Frontend Clinical Components / Guided Demonstration & Defense Slide Deck Sandbox  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/InteractiveDemoSandboxCard.tsx` (671 LOC) provides an interactive 5-scenario architectural verification stepper and 12-slide capstone defense deck viewer (`Milestone 16-03`). It contains an **S2 simulation & timer-lifecycle defect**: `handleExecuteScenario` (`L291-326`) performs zero backend `/api/v1/demo/...` API verification, stepping purely via `setInterval(..., 450)` (`L298-325`) before stamping a synthetic `"Live Verification Certified"` summary (`elapsedMs = slaTargetMs * 0.75` `L309`, hardcoded Merkle root `"9f81a04b82e1c9d2"` `L319`), and neither that `setInterval` (`L298`) nor `handleResetSandbox`'s `setTimeout(..., 3000)` (`L333`) is tracked in a ref or cleared on unmount—clicking **Reset State** while a scenario is executing fails to cancel the running `setInterval`, causing state updates to race back in. Additionally, `executionResult` uses `any | null` (`L284`), 5 icons (`Activity` `L8`, `Database` `L12`, `FileCode2` `L13`, `Lock` `L14`, `Zap` `L21`) are unused, tab/pill/dismiss buttons omit `type="button"` (`L366`, `L374`, `L417`, `L430`), and list items use array index keys (`L560`, `L572`, `L627`).

### Architectural Topology & Flow
```text
  AdminDashboard ──▶ InteractiveDemoSandboxCard
                        │
                        ├── Static `DEMO_SCENARIOS` (5) & `SLIDES_DATA` (12)
                        ├── handleExecuteScenario (`L291-326`): uncleaned setInterval(450ms)
                        │      └── Forges `"Live Verification Certified"`, `9f81a04b82e1c9d2`, `slaTargetMs * 0.75`
                        └── handleResetSandbox (`L328-334`): does NOT clear active interval + uncleaned timeout
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `Activity` `L8`, `Database` `L12`, `FileCode2` `L13`, `Lock` `L14`, `Zap` `L21`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `ScenarioStepUI`, `DemoScenarioUI`, `SlideUI`, `DEMO_SCENARIOS`, `SLIDES_DATA`, `export const InteractiveDemoSandboxCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Scenarios, Slide Deck & Stepper Timer Loop (lines 50–335)**:
   - Defines 5 scenarios (`SCEN-01`..`SCEN-05`) and 12 slides (`SLIDES_DATA`), then executes `handleExecuteScenario` (`L291-326`) using an untracked `setInterval(..., 450)` that writes synthetic assertion results on completion; `handleResetSandbox` (`L328-334`) clears only state and leaves running timers active.
2. **Header, KPI Banner, Scenario Timeline & Slide Viewer (lines 336–671)**:
   - Renders tab toggles (`L366`, `L374`), dismiss button (`L417`), scenario selector pills (`L430`) missing `type="button"`, step timeline, and slide navigation controls.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Cancellable Timer Refs, Strict Types & Backend Scenario Execution
- **Requirement**: Active stepper `setInterval` (`L298`) and reset `setTimeout` (`L333`) handles must be stored in `useRef` and cancelled both on `handleResetSandbox` / scenario switching and component unmount, and live verification execution should query `/api/v1/demo/scenarios/{id}/execute` rather than inventing `"Live Verification Certified"` timings locally (`L309`, `L319`).
- **Implementation State**: Untracked timers race across resets/unmounts and forge synthetic proofs locally (`L291-334`).

### 2. Invariant: Clean Typing, Button Attributes & Bundle Hygiene
- **Requirement**: Define an explicit `ExecutionResultUI` interface replacing `any | null` (`L284`), prune 5 unused icons (`L8`, `L12-14`, `L21`), add `type="button"` to navigation/dismiss buttons (`L366`, `L374`, `L417`, `L430`), and key lists cleanly.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-DEMO-F01` | **S2** | `[REL]` | `InteractiveDemoSandboxCard.tsx:291-334` | `handleExecuteScenario` runs an untracked `setInterval(..., 450)` (`L298`) fabricating `"Live Verification Certified"` / `9f81a04b82e1c9d2` (`L319`) / `slaTargetMs * 0.75` (`L309`) with zero API calls; `handleResetSandbox` fails to clear an in-flight interval, and neither timer cleans up on unmount. |
| `FE-CLN-DEMO-F02` | **S3** | `[QUAL]` | `InteractiveDemoSandboxCard.tsx:8,12-14,21,284,366,374,417,430,560,572,627` | Uses `any \| null` (`L284`), imports 5 unused Lucide icons (`Activity`, `Database`, `FileCode2`, `Lock`, `Zap`), omits `type="button"` on 4 button groups (`L366`, `L374`, `L417`, `L430`), and keys lists with array indices (`L560`, `L572`, `L627`). |
| `FE-CLN-DEMO-F03` | **S4** | `[DOC]` | `InteractiveDemoSandboxCard.tsx:123-277,336-671` | Clean architectural stepper visualization and reproducible 12-slide defense presentation deck. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Track & Cancel Stepper/Reset Timers via Refs and Remove `any` Type (`FE-CLN-DEMO-F01`, `FE-CLN-DEMO-F02`)
```diff
--- a/frontend/src/components/clinical/InteractiveDemoSandboxCard.tsx
+++ b/frontend/src/components/clinical/InteractiveDemoSandboxCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -282,19 +282,36 @@ export const InteractiveDemoSandboxCard: React.FC = () => {
   const [isRunning, setIsRunning] = useState<boolean>(false);
   const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
-  const [executionResult, setExecutionResult] = useState<any | null>(null);
+  const [executionResult, setExecutionResult] = useState<{
+    executionId: string;
+    elapsedMs: string;
+    stepsCompleted: number;
+    assertions: string[];
+    proofs: string[];
+  } | null>(null);
   const [currentSlideIndex, setCurrentSlideIndex] = useState<number>(0);
   const [statusMessage, setStatusMessage] = useState<string | null>(null);
+  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
+  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+
+  const clearTimers = () => {
+    if (intervalRef.current) { clearInterval(intervalRef.current); intervalRef.current = null; }
+    if (timeoutRef.current) { clearTimeout(timeoutRef.current); timeoutRef.current = null; }
+  };
+
+  useEffect(() => clearTimers, []);
 
   const handleExecuteScenario = () => {
+    clearTimers();
     setIsRunning(true);
     setExecutionResult(null);
     setCurrentStepIndex(1);
     setStatusMessage(`Executing Step 1: ${activeScenario.steps[0].title}...`);
 
     let step = 1;
-    const interval = setInterval(() => {
+    intervalRef.current = setInterval(() => {
       step += 1;
       if (step <= activeScenario.steps.length) {
         setCurrentStepIndex(step);
         setStatusMessage(`Executing Step ${step}: ${activeScenario.steps[step - 1].title}...`);
       } else {
-        clearInterval(interval);
+        clearTimers();
         setIsRunning(false);
         ...
       }
     }, 450);
   };
 
   const handleResetSandbox = () => {
+    clearTimers();
     setIsRunning(false);
     setCurrentStepIndex(0);
     setExecutionResult(null);
     setStatusMessage("Demonstration sandbox restored to clean initial reproducible baseline.");
-    setTimeout(() => setStatusMessage(null), 3000);
+    timeoutRef.current = setTimeout(() => setStatusMessage(null), 3000);
   };
```
