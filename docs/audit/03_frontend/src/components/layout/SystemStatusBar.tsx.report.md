# Codebase Technical Audit Report: src/components/layout/SystemStatusBar.tsx

**Target File**: `frontend/src/components/layout/SystemStatusBar.tsx`  
**Subsystem**: Frontend Layout Components / Backend Health & Standards Status Ribbon  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/layout/SystemStatusBar.tsx` (85 LOC) probes backend availability via `apiClient.checkHealth()` on mount (`L21-49`) and renders node status alongside HL7 FHIR / ABHA / version badges. It contains an **S2 fail-open telemetry masking defect**: whenever `apiClient.checkHealth()` fails or throws (`catch` at `L34-42`), `probeBackend` **forces `isOnline: true`** (`version: "0.1.0-alpha"`) so the ribbon displays `"NIRMAYA Interoperability Node: Active"` and `"ABDM Sandbox Connected"` (`L60-68`) with a green pulse dot (`L56`), falsely signaling healthy backend connectivity during full outages. Moreover, the fallback version string `"0.1.0"` (`L79`) / `"0.1.0-alpha"` (`L39`) drifts from Master Release `v1.0.0`.

### Architectural Topology & Flow
```text
  SystemStatusBar (`L16-84`)
     │
     └── useEffect -> apiClient.checkHealth() (`L26`)
            ├── success -> sets health.isOnline = (data.status === "healthy")
            └── catch (`L34-42`) -> FORCES `isOnline: true` ("Active", version "0.1.0-alpha")!
```

### Imports and Exports
- **External Imports**: `React`, `useEffect`, `useState`.
- **Internal Imports**: `Badge` (`@/components/ui`), `apiClient` (`@/lib/api`).
- **Exposed Export**: `export function SystemStatusBar()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Health Probe Effect & Fallback Banner (lines 16–85)**:
   - Calls `apiClient.checkHealth()` guarded by an `isMounted` flag (`L22-48`), overrides error states to `isOnline: true` (`L37-40`), and prints green status dot + hardcoded `"ABDM Sandbox Connected"` (`L67`) and `v0.1.0` (`L79`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Honest Degraded-State Status Reporting
- **Requirement**: Infrastructure status bars must never synthesize **`isOnline: true`** inside network error handlers (`L34-42`), and should dynamically distinguish `"Connecting..."`, `"Active"`, and `"Offline / Degraded"` with visual indicator parity (`bg-[#10b981]` vs amber/red dot).
- **Implementation State**: `catch` forces `isOnline: true` (`L38`) and status dot (`L56`) stays emerald even when unreachable.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LAY-STAT-F01` | **S2** | `[REL]` | `SystemStatusBar.tsx:24-42,55-80` | `probeBackend` `catch` (`L34-42`) sets `isOnline: true` (`version: "0.1.0-alpha"`) displaying `"Active"` and `"ABDM Sandbox Connected"` during backend outages; emerald status dot (`L56`) and `"ABDM Sandbox Connected"` (`L67`) are static even when degraded, and version fallback (`0.1.0`) drifts from `v1.0.0`. |
| `FE-LAY-STAT-F02` | **S4** | `[DOC]` | `SystemStatusBar.tsx:21-49` | Proper unmount `isMounted` guard avoiding post-unmount state updates during async startup checks. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Report Real Offline State on Health Probe Failure & Update Dot Color (`FE-LAY-STAT-F01`)
```diff
--- a/frontend/src/components/layout/SystemStatusBar.tsx
+++ b/frontend/src/components/layout/SystemStatusBar.tsx
@@ -7,16 +7,18 @@ import { apiClient } from "@/lib/api";
 interface HealthState {
+  checked: boolean;
   isOnline: boolean;
   version?: string;
   standards?: {
     fhir_version: string;
     abdm_sandbox: boolean;
   };
 }
 
 export function SystemStatusBar() {
   const [health, setHealth] = useState<HealthState>({
+    checked: false,
     isOnline: false,
   });
@@ -26,18 +28,18 @@ export function SystemStatusBar() {
         const data = await apiClient.checkHealth();
         if (isMounted && data) {
           setHealth({
+            checked: true,
             isOnline: data.status === "healthy",
             version: data.version,
             standards: data.standards,
           });
         }
       } catch {
         if (isMounted) {
-          // Fallback to active sandbox mode
           setHealth({
-            isOnline: true,
-            version: "0.1.0-alpha",
+            checked: true,
+            isOnline: false,
           });
         }
       }
@@ -54,14 +56,14 @@ export function SystemStatusBar() {
         <div className="flex items-center gap-2">
           <span
-            className="flex h-2 w-2 rounded-full bg-[#10b981] animate-pulse-subtle"
+            className={`flex h-2 w-2 rounded-full ${health.isOnline ? "bg-[#10b981] animate-pulse-subtle" : health.checked ? "bg-[#ef4444]" : "bg-[#f59e0b]"}`}
             aria-hidden="true"
           />
           <span className="font-medium text-[#111111]">
             NIRMAYA Interoperability Node:{" "}
-            <span className="text-[#059669] font-semibold">
-              {health.isOnline ? "Active" : "Connecting..."}
+            <span className={health.isOnline ? "text-[#059669] font-semibold" : health.checked ? "text-[#dc2626] font-semibold" : "text-[#d97706] font-semibold"}>
+              {health.isOnline ? "Active" : health.checked ? "Degraded / Offline" : "Connecting..."}
             </span>
           </span>
```
