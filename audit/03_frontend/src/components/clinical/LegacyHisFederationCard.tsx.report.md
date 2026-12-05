# Codebase Technical Audit Report: src/components/clinical/LegacyHisFederationCard.tsx

**Target File**: `frontend/src/components/clinical/LegacyHisFederationCard.tsx`  
**Subsystem**: Frontend Clinical Components / PostgreSQL FDW & Legacy HIS Federation Console  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/LegacyHisFederationCard.tsx` (660 LOC) provides a 3-tab legacy Hospital Information System (`postgres_fdw`) federation UI (`Federated Patient Explorer`, `Foreign Servers Fleet`, `SQL/MED DDL`). It has an **S1 offline-data & simulated-import defect**: despite claiming `"FastAPI Gateway: /api/v1/his/*"` (`L541`), the component issues **zero backend HTTP requests**. It embeds synthetic hospital patient PII (`Ramesh Sharma`, `Sunita Patel`, `Arun Krishnan` w/ MRNs, ABHAs, phone numbers at `L92-235`) and internal server IPs (`10.0.4.15`, `10.0.5.22`, `10.0.6.8`, `192.168.1.100` at `L45-90`), `handleTestConnection` (`L255-265`) fabricates `Math.random()` ping latencies after a `500ms` timeout, and `handleImportToVault` (`L267-276`) simulates vault migration in `700ms`—even hardcoding `"with 10 resources"` (`L272`) regardless of the selected patient's actual clinical record count (`timeline.length`). Accessibility and cleanup issues also remain: clickable patient cards render as `<div onClick>` (`L366-368`) without keyboard support, 3 `setTimeout` timers (`L257`, `L269`, `L274`) leak on unmount, and 6 tab/view buttons omit `type="button"` (`L315-335`, `L444-460`).

### Architectural Topology & Flow
```text
  AdminConsole ──▶ LegacyHisFederationCard (Claims `/api/v1/his/*` L541, ZERO network calls!)
                      │
                      ├── `INITIAL_SERVERS` (`L45-90`): hardcoded internal LAN/RFC1918 server IPs
                      ├── `INITIAL_FEDERATED_PATIENTS` (`L92-235`): Ramesh Sharma, Sunita Patel, Arun Krishnan PII
                      ├── handleTestConnection (`L255-265`): 500ms timeout -> Math.random() latency
                      └── handleImportToVault (`L267-276`): 700ms timeout -> hardcoded `"with 10 resources"` (`L272`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `LegacyServerItem`, `FederatedPatientSummary`, `INITIAL_SERVERS`, `INITIAL_FEDERATED_PATIENTS`, `export const LegacyHisFederationCard`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Legacy Fleet, Patient Fixtures & Local Action Timers (lines 45–277)**:
   - Exports 4 legacy servers (`e-Hospital`, `Bahmni`, `MedSys`, `Alwar SQLite`) and 3 patient clinical timelines (`L92-235`).
   - `handleTestConnection` (`L255-265`) and `handleImportToVault` (`L267-276`) run pure `setTimeout` simulations without backend `/api/v1/his/*` calls.
2. **Patient Search, View Switcher, Fleet Grid & DDL View (lines 278–660)**:
   - Renders header telemetry (`"4 / 4 Online"`, `"98.4%"`, `"9.3 ms"` `L300-308`), interactive `<div onClick>` patient tiles (`L366`), FHIR R4 / SQL row previews, and DDL template.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Live `/api/v1/his/*` Federation & Authentic Vault Import
- **Requirement**: Federated patient discovery, server ping diagnostics (`handleTestConnection`), and sovereign FHIR vault migration (`handleImportToVault`) must invoke live `/api/v1/his/*` APIs (`L541`) rather than fabricating latencies (`L260`), shipping embedded hospital PII/private IPs (`L45-235`), or hardcoding `"10 resources"` (`L272`).
- **Implementation State**: Zero backend requests across all handlers (`L255-276`).

### 2. Invariant: Semantic Keyboard Patient Selection, Timer Cleanup & Button Types
- **Requirement**: Interactive patient list rows (`L366`) must use `<button type="button">` for keyboard accessibility, `setTimeout` handles (`L257`, `L269`, `L274`) must clear on unmount, and all tab/view buttons (`L315-335`, `L444-460`) must declare `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-LHIS-F01` | **S1** | `[DATA]` | `LegacyHisFederationCard.tsx:45-235,255-276,541` | Completely offline despite advertising `/api/v1/his/*` (`L541`); embeds hardcoded patient PII (`Ramesh Sharma`, `Sunita Patel`, `Arun Krishnan`) and internal RFC1918 DB IPs (`L45-90`), `handleTestConnection` (`L255-265`) mocks `Math.random()` ping latency, and `handleImportToVault` (`L267-276`) fakes vault import with hardcoded `"10 resources"` (`L272`). |
| `FE-CLN-LHIS-F02` | **S2** | `[A11Y]` | `LegacyHisFederationCard.tsx:257,269,274,366` | Renders selectable patient list items as `<div onClick>` (`L366`) inaccessible via keyboard navigation, and schedules 3 uncleaned `setTimeout` timers (`L257`, `L269`, `L274`). |
| `FE-CLN-LHIS-F03` | **S3** | `[QUAL]` | `LegacyHisFederationCard.tsx:300-308,315-335,444-460` | Static KPI pills (`"4 / 4 Online"`, `"98.4%"`, `"9.3 ms"` `L300-308`) and 6 tab/view-mode `<button>` controls omitting `type="button"` (`L315`, `L325`, `L335`, `L444`, `L452`, `L460`). |
| `FE-CLN-LHIS-F04` | **S4** | `[DOC]` | `LegacyHisFederationCard.tsx:278-659` | Clear SQL/MED `postgres_fdw` DDL specification and tri-mode Timeline/Raw/FHIR inspection layout. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live `/api/v1/his/*` Endpoints, Clear Timers & Make Patient Rows Semantic `<button>`s (`FE-CLN-LHIS-F01`, `FE-CLN-LHIS-F02`)
```diff
--- a/frontend/src/components/clinical/LegacyHisFederationCard.tsx
+++ b/frontend/src/components/clinical/LegacyHisFederationCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
@@ -244,32 +244,35 @@ export const LegacyHisFederationCard: React.FC = () => {
   const [servers, setServers] = useState<LegacyServerItem[]>(INITIAL_SERVERS);
   const [testingServerId, setTestingServerId] = useState<string | null>(null);
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
 
-  const handleTestConnection = (serverId: string) => {
+  const handleTestConnection = async (serverId: string) => {
     setTestingServerId(serverId);
-    setTimeout(() => {
-      setServers((prev) => prev.map((s) => (s.serverId === serverId ? { ...s, latencyMs: Math.round((Math.random() * 4 + 7) * 10) / 10 } : s)));
+    try {
+      const res = await fetch(`/api/v1/his/servers/${encodeURIComponent(serverId)}/ping`, { method: "POST" });
+      if (!res.ok) throw new Error(`Ping failed (${res.status})`);
+      const { latency_ms } = await res.json();
+      setServers((prev) => prev.map((s) => (s.serverId === serverId ? { ...s, latencyMs: latency_ms } : s)));
+    } finally {
       setTestingServerId(null);
-    }, 500);
+    }
   };
 
-  const handleImportToVault = () => {
+  const handleImportToVault = async () => {
     setIsImporting(true);
-    setTimeout(() => {
+    try {
+      const res = await fetch(`/api/v1/his/patients/${encodeURIComponent(selectedPatient.patientId)}/import`, { method: "POST" });
+      if (!res.ok) throw new Error(`Vault import failed (${res.status})`);
+      const data = await res.json();
+      setImportStatus(`Imported ${selectedPatient.fullName} (${selectedPatient.mrnNo}) with ${data.imported_count ?? selectedPatient.timeline.length} resources to sovereign vault.`);
+      timerRef.current = setTimeout(() => setImportStatus(null), 5000);
+    } finally {
       setIsImporting(false);
-      setImportStatus(`Imported ${selectedPatient.fullName} (${selectedPatient.mrnNo}) with 10 resources to sovereign vault.`);
-      setTimeout(() => setImportStatus(null), 5000);
-    }, 700);
+    }
   };
@@ -365,8 +368,8 @@ export const LegacyHisFederationCard: React.FC = () => {
                 return (
-                  <div
+                  <button
+                    type="button"
                     key={pt.patientId}
                     onClick={() => setSelectedPatient(pt)}
-                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
+                    className={`w-full text-left p-3 rounded-lg border cursor-pointer transition-all ${
```
