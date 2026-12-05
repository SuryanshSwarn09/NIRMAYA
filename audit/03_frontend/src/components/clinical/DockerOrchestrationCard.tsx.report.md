# Codebase Technical Audit Report: src/components/clinical/DockerOrchestrationCard.tsx

**Target File**: `frontend/src/components/clinical/DockerOrchestrationCard.tsx`  
**Subsystem**: Frontend Clinical Components / Docker Swarm & Caddy Ingress Orchestration Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/DockerOrchestrationCard.tsx` (372 LOC) visualizes container orchestration nodes (`TOPOLOGY_NODES`) and reverse-proxy routing (`CADDY_ROUTES`). It exhibits an **S2 synthetic-telemetry defect**: all topology data is static client constants with hardcoded `v0.4.0` image versions (`L52`, `L62`), and the interactive `handleProbeMesh` (`L114-121`) simulates network probing via `setTimeout(..., 400)` that computes **`setMeshLatency(1.4 + Math.round(Math.random() * 5) / 10)`** (`L117`) and records literal `"Just now"` (`L119`) instead of querying a live container health or mesh-latency API. Sub-tab buttons also omit `type="button"` (`L212-241`).

### Architectural Topology & Flow
```text
  InfraDashboard ──▶ DockerOrchestrationCard
                        │
                        ├── Static TOPOLOGY_NODES (v0.4.0 `L52`, `L62`) & CADDY_ROUTES
                        └── handleProbeMesh (`L114-121`):
                               setTimeout(..., 400)
                                 ├── Math.random() latency (1.4 - 1.9ms `L117`)
                                 └── Literal timestamp "Just now" (`L119`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui` primitives.
- **Exposed Export**: `export function DockerOrchestrationCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Node Roster & Simulated Mesh Probe (lines 1–130)**:
   - Declares `TOPOLOGY_NODES` (with hardcoded `v0.4.0` image tags at `L52`, `L62`) and `CADDY_ROUTES`.
   - `handleProbeMesh` (`L114-121`) waits `400ms`, fabricates randomized latency between `1.4` and `1.9` ms (`L117`), and stamps `"Just now"` (`L119`).
2. **Topology, Routing & Ingress Tabs (lines 131–372)**:
   - Renders tab controls at `L212-241` omitting `type="button"`, along with static container cards and Caddy route tables.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Authentic Mesh Health Probing Over Randomized Simulation
- **Requirement**: Infrastructure probe triggers (`handleProbeMesh`) must invoke real health-check endpoints and measure genuine round-trip latency with ISO timestamps, rather than generating fake `Math.random()` timings (`L117`) over static `v0.4.0` node descriptors (`L52`, `L62`).
- **Implementation State**: `handleProbeMesh` (`L114-121`) performs zero network requests and stamps `"Just now"` (`L119`).

### 2. Invariant: Safe Button Semantics & Cleanup
- **Requirement**: Tab buttons (`L212-241`) must carry `type="button"`, and probe timers (`L114-121`) must clear on unmount.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-DOCK-F01` | **S2** | `[DATA]` | `DockerOrchestrationCard.tsx:52,62,114-121` | Entirely static `TOPOLOGY_NODES` (`v0.4.0` hardcoded images `L52`, `L62`) and `CADDY_ROUTES`; `handleProbeMesh` (`L114-121`) simulates health probing via `setTimeout(..., 400)` and `Math.random()` latency (`L117`) with no backend telemetry call. |
| `FE-CLN-DOCK-F02` | **S3** | `[QUAL]` | `DockerOrchestrationCard.tsx:119,212-241` | Stamps non-standard literal `"Just now"` (`L119`) instead of localized time / ISO string, and sub-tab `<button>` controls (`L212-241`) omit `type="button"`. |
| `FE-CLN-DOCK-F03` | **S4** | `[DOC]` | `DockerOrchestrationCard.tsx:1-372` | Clear architecture visualization distinguishing app replicas, DB mesh, and Caddy TLS ingress routing. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace Randomized `handleProbeMesh` Simulation with Live `/api/v1/system/health` Probe & ISO Timestamp (`FE-CLN-DOCK-F01`, `FE-CLN-DOCK-F02`)
```diff
--- a/frontend/src/components/clinical/DockerOrchestrationCard.tsx
+++ b/frontend/src/components/clinical/DockerOrchestrationCard.tsx
@@ -111,13 +111,21 @@ export function DockerOrchestrationCard() {
-  const handleProbeMesh = () => {
+  const [probeError, setProbeError] = useState<string | null>(null);
+
+  const handleProbeMesh = async () => {
     setIsProbing(true);
-    setTimeout(() => {
-      setMeshLatency(1.4 + Math.round(Math.random() * 5) / 10);
-      setLastProbedAt("Just now");
+    setProbeError(null);
+    const started = performance.now();
+    try {
+      const res = await fetch("/api/v1/system/mesh/probe", { cache: "no-store" });
+      if (!res.ok) throw new Error(`Mesh probe failed (${res.status})`);
+      const elapsed = Math.round((performance.now() - started) * 10) / 10;
+      setMeshLatency(elapsed);
+      setLastProbedAt(new Date().toISOString());
+    } catch (err) {
+      setProbeError(err instanceof Error ? err.message : "Probe unreachable");
+    } finally {
       setIsProbing(false);
-    }, 400);
+    }
   };
```
