# Codebase Technical Audit Report: src/components/clinical/EdgeNodeSyncCard.tsx

**Target File**: `frontend/src/components/clinical/EdgeNodeSyncCard.tsx`  
**Subsystem**: Frontend Clinical Components / Offline PHC Edge-Node Telemetry & Merkle Sync Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/EdgeNodeSyncCard.tsx` (300 LOC) displays offline primary health center (`EDGE-PHC-BIHAR-042`) sync status, queued clinical events, and Ledger Merkle Root verification. It contains an **S2 cryptographic/operational simulation defect**: `INITIAL_OFFLINE_EVENTS` uses the **SHA-256 hash of an empty string** (`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`) as both event digest and verified Ledger Merkle Root (`L24`, `L273`), alongside static KPIs (`"14.2 MB"` queue size `L133` and `"48.5 ms"` latency `L157`), while `handleForceSync` (`L56-68`) mutates `sync_state: "synced"` locally after a `600ms` timeout with zero backend sync API call. Tab buttons omit `type="button"` (`L167-196`), and list rendering uses unstable array index keys `key={i}` (`L217`).

### Architectural Topology & Flow
```text
  AdminEdgeConsole ──▶ EdgeNodeSyncCard (Static EDGE-PHC-BIHAR-042 ledger)
                          │
                          ├── Merkle Root (`L24`, `L273`): empty-string SHA-256 (`e3b0c44298fc1c149...`)!
                          ├── KPIs: static "14.2 MB" (`L133`), "48.5 ms" (`L157`)
                          └── handleForceSync (`L56-68`):
                                 setTimeout(..., 600) ──▶ sync_state = "synced" (NO network sync!)
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui` primitives.
- **Exposed Export**: `export function EdgeNodeSyncCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Empty-String Digest Fixture & Local Sync Simulation (lines 1–75)**:
   - Seeds `INITIAL_OFFLINE_EVENTS` under `"EDGE-PHC-BIHAR-042"` referencing SHA-256 of empty bytes (`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, `L24`).
   - `handleForceSync` (`L56-68`) triggers a `600ms` `setTimeout` and marks all events `"synced"` strictly in component memory.
2. **KPI Banner, Tabs & Event/Merkle Views (lines 76–300)**:
   - Renders hardcoded `"14.2 MB"` (`L133`), `"48.5 ms"` (`L157`), navigation tabs lacking `type="button"` (`L167-196`), event rows keyed by `key={i}` (`L217`), and repeats the empty-string SHA-256 as verified Ledger Merkle Root (`L273`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Executed Edge Sync & Authentic Payload Digests
- **Requirement**: `handleForceSync` must trigger `/api/v1/edge/sync` and reconcile backend ACK responses before marking queued offline PHC clinical packets as `"synced"`, compute real SHA-256/Merkle proofs over serialized event payloads rather than empty-string hashes (`L24`, `L273`), and render real payload sizes/latencies.
- **Implementation State**: Static empty-string SHA-256 (`L24`, `L273`), fixed KPIs (`L133`, `L157`), and local `600ms` timeout (`L56-68`).

### 2. Invariant: Accessible Controls & Stable React Keys
- **Requirement**: Sub-tab buttons (`L167-196`) must declare `type="button"`, and offline event rows (`L217`) should key off stable event IDs rather than index `i`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-EDGE-F01` | **S2** | `[DATA]` | `EdgeNodeSyncCard.tsx:24,56-68,133,157,273` | Displays empty-string SHA-256 (`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`) as event hash and verified Ledger Merkle Root (`L24`, `L273`), renders static `"14.2 MB"` (`L133`) & `"48.5 ms"` (`L157`) metrics, and fakes sync via `setTimeout(..., 600)` in `handleForceSync` (`L56-68`) without backend sync API calls. |
| `FE-CLN-EDGE-F02` | **S3** | `[QUAL]` | `EdgeNodeSyncCard.tsx:167-196,217` | Tab `<button>` controls omit `type="button"` (`L167-196`), and offline event rows use unstable array index `key={i}` (`L217`). |
| `FE-CLN-EDGE-F03` | **S4** | `[DOC]` | `EdgeNodeSyncCard.tsx:76-300` | Clear offline-first PHC synchronization dashboard layout highlighting sync queue depth and hash-chain auditability. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live Edge Node Sync API & Clear Timer Safely (`FE-CLN-EDGE-F01`)
```diff
--- a/frontend/src/components/clinical/EdgeNodeSyncCard.tsx
+++ b/frontend/src/components/clinical/EdgeNodeSyncCard.tsx
@@ -54,15 +54,23 @@ export function EdgeNodeSyncCard() {
-  const handleForceSync = () => {
+  const [syncError, setSyncError] = useState<string | null>(null);
+
+  const handleForceSync = async () => {
     setIsSyncing(true);
-    setTimeout(() => {
-      setEvents((prev) => prev.map((ev) => ({ ...ev, sync_state: "synced" })));
+    setSyncError(null);
+    try {
+      const res = await fetch("/api/v1/edge/sync", { method: "POST" });
+      if (!res.ok) throw new Error(`Edge sync failed (${res.status})`);
+      const data = await res.json();
+      if (Array.isArray(data.events)) {
+        setEvents(data.events);
+      } else {
+        setEvents((prev) => prev.map((ev) => ({ ...ev, sync_state: "synced" })));
+      }
+    } catch (err) {
+      setSyncError(err instanceof Error ? err.message : "Sync failed");
+    } finally {
       setIsSyncing(false);
-    }, 600);
+    }
   };
```
