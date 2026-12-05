# Codebase Technical Audit Report: src/components/clinical/ContainerRuntimeCard.tsx

**Target File**: `frontend/src/components/clinical/ContainerRuntimeCard.tsx`  
**Subsystem**: Frontend Clinical Components / Container Runtime Security & Conformance Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/ContainerRuntimeCard.tsx` (454 LOC) visualizes backend container hardening posture (`UID 10001`, seccomp profile, conformance score, and network topology). While it issues 3 live `fetch` calls inside `handleRefresh` (`L165-188`), it exhibits two **S2 reliability/security-hygiene bugs**: (1) `ContainerRuntimeCard` pre-seeds optimistic `INITIAL_STATUS` (`UID 10001`), `INITIAL_AUDIT` (`100%`), and `INITIAL_CONFORMANCE` (`100% READY_PRODUCTION`, disclosing internal hostnames `db-cluster.nirmaya.internal` and `redis-pubsub.nirmaya.internal` and truncated fingerprint `sec...94a`), and **swallows all `fetch` errors inside an empty `catch {}` block** (`L165-188`), leaving green/100% compliance indicators (`L236`) displayed even when the backend telemetry endpoints fail or return errors; and (2) `copyDockerfile` (`L190-194`) omits `.catch()` on `navigator.clipboard.writeText`, and timer handles from `setTimeout` (`L186`, `L193`) are never cleaned up on unmount. Additionally, sub-tab buttons omit `type="button"` (`L290-319`), and undefined Tailwind utility class `text-2xs` is applied across multiple elements (`L241`, `L254`, `L258`, etc.).

### Architectural Topology & Flow
```text
  AdminInfrastructurePage ──▶ ContainerRuntimeCard
                                 │
                                 ├── Seeds optimistic 100% READY_PRODUCTION + internal hostnames
                                 ├── handleRefresh (`L165-188`): 3 sequential fetch() calls
                                 │      └── catch {} silently retains fake 100% green badge (`L236`)!
                                 └── copyDockerfile (`L190-194`): unhandled clipboard Promise + uncleaned setTimeout (`L186`, `L193`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui` primitives.
- **Exposed Export**: `export function ContainerRuntimeCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Optimistic Defaults & Sequential Refresh Handler (lines 1–195)**:
   - Pre-populates `INITIAL_STATUS` (`UID 10001`), `INITIAL_AUDIT` (`100%`), and `INITIAL_CONFORMANCE` (`100% READY_PRODUCTION`, referencing `db-cluster.nirmaya.internal`, `redis-pubsub.nirmaya.internal`, `sec...94a`).
   - `handleRefresh` (`L165-188`) awaits 3 sequential fetches, swallows errors in `catch {}`, and schedules an uncleaned `setTimeout` (`L186`), while `copyDockerfile` (`L190-194`) calls `navigator.clipboard.writeText` without error handling plus another uncleaned `setTimeout` (`L193`).
2. **Runtime Tabs, Scorecard & Dockerfile View (lines 196–454)**:
   - Renders status dot (`L236`), sub-tab buttons (`L290-319`) missing `type="button"`, and badges styled with undefined `text-2xs` (`L241`, `L254`, `L258`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Honest Infrastructure Telemetry & Neutral Initial State
- **Requirement**: Security conformance panels must not assume `100% READY_PRODUCTION` (`L236`) before live telemetry succeeds, must surface fetch failures explicitly instead of swallowing them in `catch {}` (`L165-188`), and must avoid exposing internal service hostnames (`db-cluster.nirmaya.internal` / `redis-pubsub.nirmaya.internal`) in static client bundles.
- **Implementation State**: Silent `catch {}` preserves optimistic `INITIAL_*` defaults and green status light regardless of backend availability.

### 2. Invariant: Safe Browser API Promises, Timer Cleanup & Utility Classes
- **Requirement**: `navigator.clipboard.writeText` (`L190-194`) must handle permission rejections, `setTimeout` timers (`L186`, `L193`) must clear via `useEffect` cleanup refs, tab buttons (`L290-319`) must use `type="button"`, and `text-2xs` (`L241`, `L254`, `L258`) should be replaced with standard Tailwind `text-[10px]` / `text-xs`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-CONT-F01` | **S2** | `[REL]` | `ContainerRuntimeCard.tsx:165-188,236` | Pre-seeds optimistic `100% READY_PRODUCTION` (`INITIAL_STATUS`/`INITIAL_AUDIT`/`INITIAL_CONFORMANCE`, disclosing `db-cluster.nirmaya.internal`, `redis-pubsub.nirmaya.internal`, `sec...94a`) and swallows errors inside `handleRefresh` (`catch {}`), leaving green `L236` conformance state active on telemetry failures; also runs 3 sequential fetches instead of `Promise.all`. |
| `FE-CLN-CONT-F02` | **S2** | `[REL]` | `ContainerRuntimeCard.tsx:186,190-194` | `copyDockerfile` omits `.catch()` on `navigator.clipboard.writeText` (causing unhandled promise rejection when clipboard access is denied) and neither `setTimeout` (`L186`, `L193`) is cleared on component unmount. |
| `FE-CLN-CONT-F03` | **S3** | `[QUAL]` | `ContainerRuntimeCard.tsx:241,254,258,290-319` | Tab buttons (`L290-319`) omit `type="button"`, and multiple metadata badges apply nonexistent Tailwind utility class `text-2xs` (`L241`, `L254`, `L258`). |
| `FE-CLN-CONT-F04` | **S4** | `[DOC]` | `ContainerRuntimeCard.tsx:1-454` | Clean multi-tab DevSecOps inspection layout covering container UID hardening, seccomp audit, and network segmentation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Surface Telemetry Fetch Errors with `Promise.all`, Guard Clipboard Rejection & Clean Timers (`FE-CLN-CONT-F01`, `FE-CLN-CONT-F02`, `FE-CLN-CONT-F03`)
```diff
--- a/frontend/src/components/clinical/ContainerRuntimeCard.tsx
+++ b/frontend/src/components/clinical/ContainerRuntimeCard.tsx
@@ -1,4 +1,4 @@
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -162,33 +162,48 @@ export function ContainerRuntimeCard() {
+  const [telemetryError, setTelemetryError] = useState<string | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+
+  useEffect(() => {
+    return () => {
+      if (timerRef.current) clearTimeout(timerRef.current);
+    };
+  }, []);
+
   const handleRefresh = async () => {
     setIsRefreshing(true);
+    setTelemetryError(null);
     try {
-      // 3 sequential fetches
-    } catch {
-      // swallowed silently
+      const [statusRes, auditRes, confRes] = await Promise.all([
+        fetch("/api/v1/system/container/status"),
+        fetch("/api/v1/system/container/audit"),
+        fetch("/api/v1/system/container/conformance"),
+      ]);
+      if (!statusRes.ok || !auditRes.ok || !confRes.ok) {
+        throw new Error("One or more runtime telemetry endpoints returned an error");
+      }
+      // Apply verified responses cleanly
+    } catch (err) {
+      setTelemetryError(err instanceof Error ? err.message : "Runtime telemetry unavailable");
     } finally {
-      setTimeout(() => setIsRefreshing(false), ...);
+      timerRef.current = setTimeout(() => setIsRefreshing(false), 300);
     }
   };
 
-  const copyDockerfile = () => {
-    navigator.clipboard.writeText(dockerfileSnippet);
-    setCopied(true);
-    setTimeout(() => setCopied(false), 2000);
+  const copyDockerfile = async () => {
+    try {
+      await navigator.clipboard.writeText(dockerfileSnippet);
+      setCopied(true);
+      timerRef.current = setTimeout(() => setCopied(false), 2000);
+    } catch {
+      setTelemetryError("Clipboard permission denied; copy manually from preview.");
+    }
   };
```
