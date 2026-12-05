# Codebase Technical Audit Report: src/components/clinical/AbdmGatewayStatusCard.tsx

**Target File**: `frontend/src/components/clinical/AbdmGatewayStatusCard.tsx`  
**Subsystem**: Frontend Clinical Components / ABDM National Gateway Session Status Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/AbdmGatewayStatusCard.tsx` (220 LOC) renders gateway connectivity, bearer JWT expiration (`TTL`), NHA Consent Manager ID (`cm_id`), and RSA-2048 OAEP encryption status for ABDM Gateway integration. In `handleRefresh`, whenever `POST /api/v1/abdm/sessions/refresh` returns an HTTP error (`!res.ok`) OR throws a network exception (`catch`), the component silently updates client state with a synthetic `token_expiry_seconds: 3600` and displays a **green confirmation banner** claiming `"ABDM Gateway session token refreshed successfully with 3,600s TTL"`. Furthermore, initial state pre-populates `"connected"` / `is_authenticated: true` before `/api/v1/abdm/status` resolves, and the connection dot (`bg-[#10b981]`) always renders green even if disconnected.

### Architectural Topology & Flow
```text
  AdminConsolePage / DoctorEMRPage ──▶ AbdmGatewayStatusCard
                                          │
                                          ├─ Initial state: { status: "connected", is_authenticated: true }
                                          ├─ useEffect ─▶ GET /api/v1/abdm/status (catch silently ignored)
                                          └─ Refresh ─▶ POST /api/v1/abdm/sessions/refresh
                                                 ├── !res.ok ─▶ setTimeout(600ms) ─▶ sets fake 3600s + green banner!
                                                 └── catch   ─▶ sets refreshSuccess=true green banner!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `lucide-react` (`ShieldCheck`, `RefreshCw`, `Globe`, `KeyRound`, `CheckCircle2`, `AlertCircle`, `Server`).
- **Exposed Exports**: `AbdmGatewayStatus`, `AbdmGatewayStatusCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Gateway Fetch & Token Refresh Handlers (lines 21–98)**:
   - Initializes state optimistically as connected to `https://dev.abdm.gov.in/gateway` (`cm_id: "sbx"`), polls `/api/v1/abdm/status` on mount, exposes `handleRefresh` triggering `/api/v1/abdm/sessions/refresh` with optimistic error fallback, and formats `token_expiry_seconds` as `Xm Ys`.
2. **4-Tile Status Grid UI (lines 100–220)**:
   - Displays Sandbox vs Production badge, Refresh button, gateway endpoint, JWT Active/Inactive pill + TTL, CM ID, and RSA-OAEP-256 indicator.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Connectivity & Refresh Truthfulness
- **Requirement**: Gateway telemetry cards must initialize in a `"checking"` / unknown state until `/api/v1/abdm/status` succeeds, and failed token refreshes must display an explicit error banner instead of fabricating a green 3,600s renewal.
- **Implementation State**: Lines 22–31 assume `connected` upfront, line 45 ignores fetch failures, and lines 70–88 display a false-positive green success banner on HTTP failure or network error.

### 2. Invariant: Stale Timer & Closure Hygiene
- **Requirement**: Pending timeouts inside `handleRefresh` should be tracked and cleared on unmount, and `<button>` controls should declare `type="button"`.
- **Implementation State**: Lines 68, 82, and 87 launch uncleaned `setTimeout` timers, line 73 reads stale `status` inside a delayed callback, and line 123 omits `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-ABDMGW-F01` | **S2** | `[COMP]` | `AbdmGatewayStatusCard.tsx:22-91,150` | Pre-populates `"connected"` / `is_authenticated: true` before backend probe, always draws a green connection dot, and displays a green `"refreshed successfully with 3,600s TTL"` banner even when `/api/v1/abdm/sessions/refresh` fails or errors. |
| `FE-CLN-ABDMGW-F02` | **S3** | `[QUAL]` | `AbdmGatewayStatusCard.tsx:68,73,82,87,123` | Uncleaned `setTimeout` timers leak across unmounts, `status` closure inside 600ms timeout can be stale, and refresh `<button>` omits `type="button"`. |
| `FE-CLN-ABDMGW-F03` | **S4** | `[DOC]` | `AbdmGatewayStatusCard.tsx:100-218` | Clear 4-tile NHA bridge health summary covering sandbox mode, Bearer TTL, CM ID, and RSA key readiness. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Surface Explicit Refresh/Connectivity Errors & Track Unmount Timer (`FE-CLN-ABDMGW-F01`, `FE-CLN-ABDMGW-F02`)
```diff
--- a/frontend/src/components/clinical/AbdmGatewayStatusCard.tsx
+++ b/frontend/src/components/clinical/AbdmGatewayStatusCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState, useEffect } from "react";
+import React, { useState, useEffect, useRef } from "react";
 import { ShieldCheck, RefreshCw, Globe, KeyRound, CheckCircle2, AlertCircle, Server } from "lucide-react";
 
 export interface AbdmGatewayStatus {
@@ -19,21 +19,17 @@ interface AbdmGatewayStatusCardProps {
 }
 
 export function AbdmGatewayStatusCard({ className = "" }: AbdmGatewayStatusCardProps) {
-  const [status, setStatus] = useState<AbdmGatewayStatus | null>({
-    status: "connected",
-    gateway_url: "https://dev.abdm.gov.in/gateway",
-    cm_id: "sbx",
-    sandbox_mode: true,
-    is_authenticated: true,
-    token_expiry_seconds: 3540,
-    rsa_key_configured: true,
-    last_verified_at: new Date().toISOString(),
-  });
+  const [status, setStatus] = useState<AbdmGatewayStatus | null>(null);
   const [loading, setLoading] = useState(false);
   const [refreshSuccess, setRefreshSuccess] = useState(false);
+  const [errorMsg, setErrorMsg] = useState<string | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
 
   const fetchStatus = async () => {
     try {
       setLoading(true);
+      setErrorMsg(null);
       const res = await fetch("/api/v1/abdm/status");
       if (res.ok) {
         const body = await res.json();
         if (body.success && body.data) {
           setStatus(body.data);
         }
+      } else {
+        setErrorMsg(`Gateway status check returned HTTP ${res.status}`);
       }
     } catch {
-      // Keep existing status state on local dev simulation
+      setErrorMsg("Unable to reach ABDM gateway status endpoint.");
     } finally {
       setLoading(false);
     }
   };
 
   useEffect(() => {
     fetchStatus();
+    return () => {
+      if (timerRef.current) clearTimeout(timerRef.current);
+    };
   }, []);
 
   const handleRefresh = async () => {
     setLoading(true);
     setRefreshSuccess(false);
+    setErrorMsg(null);
     try {
       const res = await fetch("/api/v1/abdm/sessions/refresh", {
         method: "POST",
       });
       if (res.ok) {
         const body = await res.json();
         if (body.success && body.data) {
           setStatus(body.data);
           setRefreshSuccess(true);
-          setTimeout(() => setRefreshSuccess(false), 3000);
+          timerRef.current = setTimeout(() => setRefreshSuccess(false), 3000);
         }
       } else {
-        // Fallback simulated refresh for sandbox testing
-        setTimeout(() => {
-          if (status) {
-            setStatus({
-              ...status,
-              is_authenticated: true,
-              token_expiry_seconds: 3600,
-              last_verified_at: new Date().toISOString(),
-            });
-          }
-          setRefreshSuccess(true);
-          setTimeout(() => setRefreshSuccess(false), 3000);
-        }, 600);
+        setErrorMsg(`Token refresh rejected (HTTP ${res.status}).`);
       }
     } catch {
-      setRefreshSuccess(true);
-      setTimeout(() => setRefreshSuccess(false), 3000);
+      setErrorMsg("Failed to contact ABDM session refresh endpoint.");
     } finally {
       setLoading(false);
     }
```
