# Codebase Technical Audit Report: src/lib/offlineQueue.ts

**Target File**: `frontend/src/lib/offlineQueue.ts`  
**Subsystem**: Frontend Core Libraries / Local-First Offline Store-and-Forward Event Queue  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/offlineQueue.ts` (92 LOC) buffers clinical sync events (`QueuedClinicalEvent`) in browser `localStorage` under `"nirmaya_offline_event_queue"` with chain-digest links and network online checks. It exhibits an **S1 hash-chain forgery & plaintext PHI storage flaw**:
1. **`Math.random()` Hash Chain Poisoning & Unencrypted Clinical Payloads in `localStorage` (`L43-68`)**: `enqueueClinicalEvent` serializes `const payloadStr = JSON.stringify(payload);` (`L47` — an unused variable!) and then populates `payloadSha256: "sha256-" + Math.random().toString(36).substring(2, 10)` (`L54`) instead of computing a real cryptographic digest (`crypto.subtle.digest("SHA-256", ...)`), chaining fabricated non-deterministic digests into `prevEventHash` (`L44`, `L55`). In addition, unencrypted clinical payloads sit in XSS-accessible `localStorage` (`L65`).

Additionally, **S2** storage/resilience gaps exist: `enqueueClinicalEvent` enforces no queue length limit (exhausting 5MB `localStorage` quotas before `catch` silently drops clinical writes at `L66`), `getOfflineQueue` (`L28`) trusts raw `JSON.parse` without `Array.isArray(...)`, and default parameters hardcode `"doc-offline-clinician"` / `"EDGE-PHC-BIHAR-042"` (`L38-39`). Minor **S3** debt includes dead `payloadStr` (`L47`), non-CSPRNG event IDs (`L43`), and unused `syncState` transition helpers (`L19`).

### Architectural Topology & Flow
```text
  EdgeSync Views ──▶ lib/offlineQueue.ts (`L24-91`)
                        ├── getOfflineQueue (`L24-32`): JSON.parse(localStorage[STORAGE_KEY])
                        └── enqueueClinicalEvent (`L34-72`): unused payloadStr + Math.random() sha256!
```

### Imports and Exports
- **Exposed Exports**: `QueuedClinicalEvent`, `getOfflineQueue`, `enqueueClinicalEvent`, `clearOfflineQueue`, `getOfflineQueueDepth`, `isClientOnline`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Queue Read, Hash-Chained Enqueue & Connectivity Helpers (lines 8–92)**:
   - Reads and writes `QueuedClinicalEvent[]` in `localStorage`, generates client event IDs (`L43`), copies the prior entry's `payloadSha256` into `prevEventHash` (`L44`), appends to the queue array (`L62-68`), and exposes queue depth and `navigator.onLine` wrappers (`L74-91`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Deterministic Canonical SHA-256 Digests & Bounded Storage Quotas
- **Requirement**: Replace `Math.random()` (`L54`) with Web Crypto `crypto.subtle.digest("SHA-256", ...)` (or canonical deterministic hashing if sync signature is required), use `crypto.randomUUID()` for `eventId` (`L43`), verify `Array.isArray(parsed)` in `getOfflineQueue` (`L28`), and bound queue depth / surface quota errors explicitly (`L66`).
- **Implementation State**: `payloadStr` (`L47`) is computed and discarded, while `L54` assigns `Math.random()` prefixed with `"sha256-"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-OFFQ-F01` | **S1** | `[CRYPTO]` | `offlineQueue.ts:43-68` | Computes unused `payloadStr` (`L47`) while forging `payloadSha256` with `Math.random()` (`L54`), corrupting tamper-evident `prevEventHash` chains (`L44`, `L55`); stores plaintext clinical payloads in XSS-accessible `localStorage`. |
| `FE-LIB-OFFQ-F02` | **S2** | `[CORR]` | `offlineQueue.ts:28,38-39,65-68` | Unvalidated `JSON.parse` without `Array.isArray`, unbounded queue growth risking silent quota drops (`L66`), and hardcoded `"EDGE-PHC-BIHAR-042"` defaults (`L38-39`). |
| `FE-LIB-OFFQ-F03` | **S3** | `[QUAL]` | `offlineQueue.ts:19,43,47` | Unused `payloadStr` variable (`L47`), non-UUID event IDs, and missing update/dequeue helpers for `syncState` (`"syncing"`/`"synced"`). |
| `FE-LIB-OFFQ-F04` | **S4** | `[DOC]` | `offlineQueue.ts:25,63,75,89` | Clean SSR guards preventing `ReferenceError` during Next.js server rendering. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Compute Real Canonical SHA-256 Chain Digest, Validate Queue Array & Enforce Quota Bound (`FE-LIB-OFFQ-F01`, `FE-LIB-OFFQ-F02`, `FE-LIB-OFFQ-F03`)
```diff
--- a/frontend/src/lib/offlineQueue.ts
+++ b/frontend/src/lib/offlineQueue.ts
@@ -22,38 +22,49 @@ export interface QueuedClinicalEvent {
 const STORAGE_KEY = "nirmaya_offline_event_queue";
+const MAX_QUEUE_DEPTH = 250;
+
+async function sha256Hex(input: string): Promise<string> {
+  if (typeof crypto !== "undefined" && crypto.subtle) {
+    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(input));
+    return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
+  }
+  throw new Error("Web Crypto API unavailable for offline event hashing");
+}
 
 export function getOfflineQueue(): QueuedClinicalEvent[] {
   if (typeof window === "undefined") return [];
   try {
     const raw = localStorage.getItem(STORAGE_KEY);
-    return raw ? JSON.parse(raw) : [];
+    const parsed = raw ? JSON.parse(raw) : [];
+    return Array.isArray(parsed) ? parsed : [];
   } catch {
     return [];
   }
 }
 
-export function enqueueClinicalEvent(
+export async function enqueueClinicalEvent(
   eventType: string,
   aggregateId: string,
   payload: Record<string, unknown>,
-  authorId: string = "doc-offline-clinician",
-  facilityId: string = "EDGE-PHC-BIHAR-042"
-): QueuedClinicalEvent {
+  authorId: string,
+  facilityId: string
+): Promise<QueuedClinicalEvent> {
   const queue = getOfflineQueue();
+  if (queue.length >= MAX_QUEUE_DEPTH) {
+    throw new Error("Offline sync queue capacity exceeded");
+  }
   const sequence = queue.length + 1;
-  const eventId = `evt-client-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`;
+  const eventId = typeof crypto !== "undefined" && crypto.randomUUID ? `evt-${crypto.randomUUID()}` : `evt-client-${Date.now()}`;
   const prevHash = queue.length > 0 ? queue[queue.length - 1].payloadSha256 : "00000000000000000000000000000000";
 
-  // Deterministic digest
-  const payloadStr = JSON.stringify(payload);
+  const payloadStr = JSON.stringify(payload, Object.keys(payload).sort());
+  const digest = await sha256Hex(`${prevHash}:${payloadStr}`);
   const event: QueuedClinicalEvent = {
     eventId,
     sequenceNumber: sequence,
     eventType,
     aggregateId,
     payload,
-    payloadSha256: `sha256-${Math.random().toString(36).substring(2, 10)}`,
+    payloadSha256: digest,
     prevEventHash: prevHash,
```
