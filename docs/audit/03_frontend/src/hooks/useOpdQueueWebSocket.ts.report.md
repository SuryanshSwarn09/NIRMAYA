# Codebase Technical Audit Report: src/hooks/useOpdQueueWebSocket.ts

**Target File**: `frontend/src/hooks/useOpdQueueWebSocket.ts`  
**Subsystem**: Frontend Hooks / Hospital Facility OPD Queue WebSocket Client  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/hooks/useOpdQueueWebSocket.ts` (175 LOC) streams facility OPD queue updates (`queue.update`, `queue.called`) using callback refs (`L50-54`), `isMountedRef` (`L47`), exponential backoff (`L126`), and 25-second ping keep-alives (`L92-96`). It exhibits an **S1 WebSocket credential-fallback & query-token exposure flaw**:
1. **Fallback `"demo-token"` Bearer Secret & URL Query-String Auth Leakage (`L78-80`)**: `const authToken = token || "demo-token";` (`L78`) supplies a static mock credential when no session token exists, and appends `?token=${encodeURIComponent(authToken)}` directly to the WebSocket handshake URI (`L80`), exposing active JWTs across HTTP proxy logs, CDN edge telemetry, and browser history.

Additionally, **S2** URL-construction & retry defects exist: `apiHost` (`L74-76`) falls back to literal `"localhost:8000"` instead of `window.location.host` in non-localhost deployments without `NEXT_PUBLIC_API_URL`, `facilityId` (`L80`) lacks `encodeURIComponent` escaping, and `onclose` (`L120-135`) reconnects endlessly even on auth/policy rejections (`1008`/`4401`). Minor **S3** debt includes untyped `any` callback/event signatures (`L10`, `L11`, `L18`, `L40`) and `err: any` (`L136`).

### Architectural Topology & Flow
```text
  OPDKiosk / DoctorConsole ──▶ useOpdQueueWebSocket (`L32-174`)
                                  ├── connect (`L56-142`): wss?://{apiHost}/ws/facilities/{id}/queue?token=...
                                  ├── heartbeat (`L92-96`): 25s {"action": "ping"}
                                  └── onclose (`L120-135`): infinite exponential backoff (max 10s)
```

### Imports and Exports
- **External Imports**: `useEffect`, `useRef`, `useState`, `useCallback` (`react`).
- **Exposed Exports**: `WebSocketConnectionStatus`, `UseOpdQueueWebSocketOptions`, `UseOpdQueueWebSocketResult`, `export function useOpdQueueWebSocket(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Callback Ref Stabilization & Socket Lifecycle (lines 32–143)**:
   - Tracks `connectionStatus`, `lastEvent`, `error`, and `isMountedRef`, stabilizes `onQueueUpdate`/`onQueueCalled` via refs (`L50-54`), builds `ws://`/`wss://` URIs matching `window.location.protocol` (`L77`), sends heartbeats (`L92-96`), and schedules reconnect timeouts on socket close (`L120-135`).
2. **Cleanup & Manual Reconnect API (lines 144–175)**:
   - Closes open sockets and timers on unmount (`L148-159`) and exposes `reconnect()` resetting the backoff counter (`L162-165`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authenticated WebSocket Connections Without `"demo-token"` Fallback
- **Requirement**: Require a valid `token` before opening a WebSocket (`if (!enabled || !token) return;`), avoid `"demo-token"` synthesis (`L78`), encode `${encodeURIComponent(facilityId)}` (`L80`), fall back `apiHost` safely (`process.env.NEXT_PUBLIC_API_URL ? new URL(...).host : window.location.host` for production safety), and cap or halt reconnect loops on `evt.code === 1008 || evt.code === 4401`.
- **Implementation State**: `L78` injects `"demo-token"`, `L76` defaults to `"localhost:8000"`, `L80` leaves `facilityId` unencoded, and `L120` loops infinitely on close.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-HK-OPDQ-F01` | **S1** | `[SEC]` | `useOpdQueueWebSocket.ts:78-80` | Falls back silently to literal `"demo-token"` (`L78`) when `token` is absent and passes active bearer JWTs in the WS query string (`L80`). |
| `FE-HK-OPDQ-F02` | **S2** | `[CORR]` | `useOpdQueueWebSocket.ts:74-80,120-135` | Hardcodes `"localhost:8000"` when `NEXT_PUBLIC_API_URL` is unset (`L76`), omits `encodeURIComponent(facilityId)` (`L80`), and retries infinitely on `onclose` including auth rejections (`1008`/`4401`). |
| `FE-HK-OPDQ-F03` | **S3** | `[QUAL]` | `useOpdQueueWebSocket.ts:10-18,40,136` | Uses untyped `any` across `onQueueUpdate`, `onQueueCalled`, `lastEvent`, and `catch (err: any)`. |
| `FE-HK-OPDQ-F04` | **S4** | `[DOC]` | `useOpdQueueWebSocket.ts:47-55,148-159` | Strong `isMountedRef` lifecycle safety and callback-ref stabilization preventing reconnect churn on inline callback renders. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Require Valid Token, Encode `facilityId`, Cap Reconnects & Use `unknown` Errors (`FE-HK-OPDQ-F01`, `FE-HK-OPDQ-F02`, `FE-HK-OPDQ-F03`)
```diff
--- a/frontend/src/hooks/useOpdQueueWebSocket.ts
+++ b/frontend/src/hooks/useOpdQueueWebSocket.ts
@@ -54,7 +54,7 @@ export function useOpdQueueWebSocket({
   onQueueCalledRef.current = onQueueCalled;
 
   const connect = useCallback(() => {
-    if (!enabled || typeof window === "undefined") {
+    if (!enabled || !token || typeof window === "undefined") {
       return;
     }
@@ -71,14 +71,13 @@ export function useOpdQueueWebSocket({
     try {
       const apiHost = process.env.NEXT_PUBLIC_API_URL
         ? new URL(process.env.NEXT_PUBLIC_API_URL).host
-        : "localhost:8000";
+        : window.location.host;
       const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
-      const authToken = token || "demo-token";
 
-      const url = `${wsProtocol}//${apiHost}/ws/facilities/${facilityId}/queue?token=${encodeURIComponent(authToken)}`;
+      const url = `${wsProtocol}//${apiHost}/ws/facilities/${encodeURIComponent(facilityId)}/queue?token=${encodeURIComponent(token)}`;
       const ws = new WebSocket(url);
       socketRef.current = ws;
@@ -117,10 +116,11 @@ export function useOpdQueueWebSocket({
-      ws.onclose = () => {
+      ws.onclose = (evt) => {
         if (!isMountedRef.current) return;
         setConnectionStatus("DISCONNECTED");
         if (heartbeatIntervalRef.current) clearInterval(heartbeatIntervalRef.current);
+        if (evt.code === 1008 || evt.code === 4401 || reconnectAttemptsRef.current >= 10) return;
 
         // Schedule reconnect with exponential backoff (capped at 10s)
         const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 10000);
@@ -133,10 +133,10 @@ export function useOpdQueueWebSocket({
       };
-    } catch (err: any) {
+    } catch (err: unknown) {
       if (isMountedRef.current) {
         setConnectionStatus("DISCONNECTED");
-        setError(err?.message || "Failed to establish WebSocket connection");
+        setError(err instanceof Error ? err.message : "Failed to establish WebSocket connection");
       }
     }
   }, [enabled, facilityId, token]);
```
