# Codebase Technical Audit Report: src/hooks/useClinicalNotificationsWebSocket.ts

**Target File**: `frontend/src/hooks/useClinicalNotificationsWebSocket.ts`  
**Subsystem**: Frontend Hooks / Real-Time Doctor Panic Alert WebSocket & REST Sync Hook  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/hooks/useClinicalNotificationsWebSocket.ts` (281 LOC) subscribes to real-time clinician workspace notifications over WebSocket (`doctor:${doctorId}:workspace`), performs REST alert fetching and acknowledgment, and maintains automatic exponential-backoff reconnects with 25-second ping keep-alives. It exhibits an **S1 WebSocket token-leakage & clinical panic-alert simulation/acknowledgment bypass**:
1. **Default `"mock-doctor-token"` in Query String, Fabricated Potassium Panic Alert & Offline Acknowledgment Bypass (`L34`, `L58-83`, `L95`, `L205-243`)**: Passing `?token=${encodeURIComponent(authToken)}` in `wsUrl` (`L95`, defaulting to literal `"mock-doctor-token"` at `L34`) leaks bearer credentials in proxy logs and browser history. Worse, if initial REST `fetchAlerts` fails (`L58-83`), the hook injects a synthetic critical alert (`"CRITICAL PANIC: Serum Potassium 6.8 mEq/L"` for `"Arun Patel"`); and if `POST /api/v1/alerts/${alertId}/acknowledge` throws (`L224-243`), `acknowledgeAlert` **returns `true`** (`L242`) and dismisses `latestPanicAlert` locally—silently hiding unacknowledged lethal panic values during network drops! Both REST requests (`L53`, `L205`) also omit `Authorization` headers and URL-encoding of `doctorId`/`alertId`.

Additionally, **S2** lifecycle defects exist: `ws.onclose` (`L183-194`) reconnects infinitely even on authentication rejections (`4401`/`1008`) and lacks an unmount/dependency guard around `reconnectTimeoutRef` / `fetchAlerts`, while `acknowledgeAlert` closes over stale `latestPanicAlert` (`L218`, `L245`). Minor **S3** debt includes hardcoded `http://localhost:8000` / `ws://localhost:8000` fallbacks (`L35-36`) and raw `fetch` instead of `@/lib/api`.

### Architectural Topology & Flow
```text
  DoctorPortal ──▶ useClinicalNotificationsWebSocket (`L32-280`)
                      ├── fetchAlerts (`L51-84`): GET /alerts/doctor/{id} -> catch seeds Arun Patel K+ 6.8 panic!
                      ├── connect (`L87-199`): WS ?token=mock-doctor-token (`L95`) + 25s ping + infinite backoff
                      └── acknowledgeAlert (`L202-246`): POST /acknowledge -> catch returns true!
```

### Imports and Exports
- **External Imports**: `useEffect`, `useRef`, `useState`, `useCallback` (`react`).
- **Exposed Exports**: `ClinicalAlertItem`, `UseClinicalNotificationsWebSocketOptions`, `export function useClinicalNotificationsWebSocket(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Alert Hydration & Synthetic Fallback (lines 32–85)**:
   - Initializes state (`alerts`, `latestPanicAlert`, `isConnected`, `isConnecting`, `connectionError`), fetches initial alerts (`L51-57`), and seeds a fake Arun Patel hyperkalemia panic banner on network failure (`L58-83`).
2. **WebSocket Keep-Alive, Frame Parsing & Acknowledgment (lines 86–281)**:
   - Opens WebSocket stream, dispatches `subscribe` and 25s `ping` frames (`L108-121`), merges `clinical.critical_alert` and `system.notification` events (`L129-173`), reconnects via `setTimeout` (`L188-193`), and posts alert acknowledgments with an offline local override (`L202-246`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Panic Acknowledgment, Encrypted Session Auth & No Synthetic Clinical Alerts
- **Requirement**: `acknowledgeAlert` (`L224-243`) must return `false` and preserve `latestPanicAlert` when backend acknowledgment fails so physicians never assume a lethal lab alert was logged cleanly; `fetchAlerts` (`L58-83`) must surface connection errors instead of synthesizing fake `"Arun Patel"` K+ 6.8 panic alerts; `authToken` must never default to `"mock-doctor-token"` (`L34`), and WebSockets should use subprotocol/short-lived ticket exchange (`Sec-WebSocket-Protocol`) rather than URL query parameters (`L95`).
- **Implementation State**: `L58-83` injects mock panic alerts and `L224-243` falsely confirms unpersisted acknowledgments as `true`.

### 2. Invariant: Bounded Reconnects, Mount Guards & Encoded Route Parameters
- **Requirement**: Guard reconnection against unmounted state or permanent close codes (`1008`, `4401`), encode `${encodeURIComponent(doctorId)}` / `${encodeURIComponent(alertId)}` (`L53`, `L95`, `L205`), and send Bearer tokens on REST alert requests (`L53`, `L207`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-HK-ALRT-F01` | **S1** | `[SEC]` | `useClinicalNotificationsWebSocket.ts:34,53-83,95,205-243` | Default `"mock-doctor-token"` sent in WS query string (`L95`); failed `fetchAlerts` injects fabricated Arun Patel `6.8 mEq/L` panic alert (`L58-83`); failed `acknowledgeAlert` returns `true` (`L242`) hiding unrecorded panic alerts; REST fetches omit `Authorization` and `encodeURIComponent`. |
| `FE-HK-ALRT-F02` | **S2** | `[CORR]` | `useClinicalNotificationsWebSocket.ts:183-194,218,245` | Unbounded infinite WebSocket reconnect loop (`L183-194`) lacking unmount ref guard or max-retry / auth close-code cutoff; `acknowledgeAlert` closes over stale `latestPanicAlert` (`L218`). |
| `FE-HK-ALRT-F03` | **S3** | `[QUAL]` | `useClinicalNotificationsWebSocket.ts:35-36` | Hardcodes cleartext `http://localhost:8000` / `ws://localhost:8000` fallbacks (`L35-36`) and duplicates raw `fetch` instead of `apiClient`. |
| `FE-HK-ALRT-F04` | **S4** | `[DOC]` | `useClinicalNotificationsWebSocket.ts:116-121,149,252-265` | Clean 25s ping keep-alive heartbeat, capped 10s exponential backoff, and alert deduplication updater. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Alert Errors, Encode Path Params, Bound Reconnects & Remove Query-String Mock Token (`FE-HK-ALRT-F01`, `FE-HK-ALRT-F02`)
```diff
--- a/frontend/src/hooks/useClinicalNotificationsWebSocket.ts
+++ b/frontend/src/hooks/useClinicalNotificationsWebSocket.ts
@@ -31,7 +31,7 @@ export interface UseClinicalNotificationsWebSocketOptions {
 
 export function useClinicalNotificationsWebSocket({
   doctorId,
-  authToken = "mock-doctor-token",
+  authToken,
   apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
   wsBaseUrl = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000",
   autoConnect = true,
@@ -46,49 +46,35 @@ export function useClinicalNotificationsWebSocket({
   const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
   const pingIntervalRef = useRef<NodeJS.Timeout | null>(null);
   const retryCountRef = useRef<number>(0);
+  const isMountedRef = useRef<boolean>(true);
 
   // Fetch initial alerts list via REST
   const fetchAlerts = useCallback(async () => {
+    if (!authToken || !doctorId) return;
     try {
-      const res = await fetch(`${apiBaseUrl}/api/v1/alerts/doctor/${doctorId}?limit=50`);
+      const res = await fetch(`${apiBaseUrl}/api/v1/alerts/doctor/${encodeURIComponent(doctorId)}?limit=50`, {
+        headers: { Authorization: `Bearer ${authToken}` },
+      });
       if (res.ok) {
         const data: ClinicalAlertItem[] = await res.json();
-        setAlerts(data);
+        if (isMountedRef.current) setAlerts(data);
       }
     } catch {
-      // In offline / mock mode, initialize with sample data if empty
-      setAlerts((prev) => { ... });
+      if (isMountedRef.current) setConnectionError("Failed to load clinical alerts");
     }
-  }, [apiBaseUrl, doctorId]);
+  }, [apiBaseUrl, authToken, doctorId]);
 
   // Connect WebSocket
   const connect = useCallback(() => {
+    if (!authToken || !doctorId) return;
     if (socketRef.current && (socketRef.current.readyState === WebSocket.OPEN || socketRef.current.readyState === WebSocket.CONNECTING)) {
       return;
     }
 
     setIsConnecting(true);
     setConnectionError(null);
 
-    const wsUrl = `${wsBaseUrl}/ws/doctors/${doctorId}/workspace?token=${encodeURIComponent(authToken)}`;
+    const wsUrl = `${wsBaseUrl}/ws/doctors/${encodeURIComponent(doctorId)}/workspace?token=${encodeURIComponent(authToken)}`;
```
```diff
--- a/frontend/src/hooks/useClinicalNotificationsWebSocket.ts
+++ b/frontend/src/hooks/useClinicalNotificationsWebSocket.ts
@@ -180,18 +166,22 @@ export function useClinicalNotificationsWebSocket({
-      ws.onclose = () => {
+      ws.onclose = (evt) => {
         setIsConnected(false);
         setIsConnecting(false);
         if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
+        if (!isMountedRef.current || evt.code === 1008 || evt.code === 4401 || retryCountRef.current >= 10) return;
 
         // Exponential backoff reconnect: 1s, 2s, 4s, 8s (max 10s)
         const delay = Math.min(1000 * Math.pow(2, retryCountRef.current), 10000);
         retryCountRef.current += 1;
         reconnectTimeoutRef.current = setTimeout(() => {
           connect();
         }, delay);
       };
@@ -200,11 +190,13 @@ export function useClinicalNotificationsWebSocket({
   const acknowledgeAlert = useCallback(
     async (alertId: string, clinicalAction: string, notes?: string): Promise<boolean> => {
+      if (!authToken) return false;
       try {
-        const res = await fetch(`${apiBaseUrl}/api/v1/alerts/${alertId}/acknowledge`, {
+        const res = await fetch(`${apiBaseUrl}/api/v1/alerts/${encodeURIComponent(alertId)}/acknowledge`, {
           method: "POST",
-          headers: { "Content-Type": "application/json" },
+          headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
           body: JSON.stringify({
             doctorId,
             clinicalAction,
             notes,
           }),
         });
 
         if (res.ok) {
           const updated: ClinicalAlertItem = await res.json();
           setAlerts((prev) => prev.map((a) => (a.alertId === alertId ? updated : a)));
-          if (latestPanicAlert?.alertId === alertId) {
-            setLatestPanicAlert(null);
-          }
+          setLatestPanicAlert((cur) => (cur?.alertId === alertId ? null : cur));
           return true;
         }
         return false;
       } catch {
-        // Fallback local update in offline mode
-        setAlerts((prev) => ...);
-        if (latestPanicAlert?.alertId === alertId) setLatestPanicAlert(null);
-        return true;
+        return false;
       }
     },
-    [apiBaseUrl, doctorId, latestPanicAlert]
+    [apiBaseUrl, authToken, doctorId]
   );
```
