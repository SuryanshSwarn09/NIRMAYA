# Codebase Technical Audit Report: src/components/clinical/FamilyProxyRelationshipCard.tsx

**Target File**: `frontend/src/components/clinical/FamilyProxyRelationshipCard.tsx`  
**Subsystem**: Frontend Clinical Components / DPDP Act Sec 9 Family Health Proxy Manager  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/FamilyProxyRelationshipCard.tsx` (573 LOC) implements a dependent and family health proxy console covering minor children, senior parents, and legal wards. It suffers from an **S1 identity-fabrication & persistence defect**: every operation (`handleRevoke` `L155-161`, `handleSwitchContext` `L163-167`, `handleCreateDependent` `L169-202`) executes strictly in React memory with zero backend API calls (`/api/v1/patients/proxy/...`); embeds synthetic guardian/dependent PII (`Aarav Sharma`, `Kavita Sharma`, `Dr. Priya Sharma`, `pat-priya-sharma-01` across `L52-138`, `L221-224`); **ignores `formDob`** during creation and hardcodes `dependentAge: formType === "CHILD_MINOR" ? 6 : 72` (`L179`, assigning `72` and label `"Parent (Senior)"` even for `"LEGAL_WARD"` at `L178`); mints random invalid ABHA numbers via `Math.random()` (`L180`); and attaches a static mock `verificationDocHash` (`L183`). Additionally, `handleRevoke` displays `selected.dependentName` (`L159`) rather than the revoked target row's name, 3 `setTimeout(..., 4000)` timers (`L160`, `L166`, `L201`) lack unmount cleanup, `onChange` casts with `as any` (`L288`), dependent tabs omit `type="button"` (`L372`), and 2 icons (`AlertCircle` `L8`, `ArrowRight` `L9`) are unused.

### Architectural Topology & Flow
```text
  PatientPortal ──▶ FamilyProxyRelationshipCard (Local state ONLY; zero API persistence)
                       │
                       ├── INITIAL_DEPENDENTS / INITIAL_AUDIT_LOGS (`L52-138`): hardcoded PII
                       ├── handleCreateDependent (`L169-202`):
                       │      ├── Ignores `formDob` -> hardcodes `dependentAge` 6 or 72 (`L179`)
                       │      └── Mints fake ABHA (`Math.random()`) + static doc hash (`L180,183`)
                       └── handleRevoke (`L155-161`): local mutation + reads `selected.dependentName`
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `AlertCircle` `L8`, `ArrowRight` `L9`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `export interface DependentRelationshipUI`, `export interface AuditLogUI`, `export function FamilyProxyRelationshipCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Mock Dependent Fixtures & Local Handlers (lines 52–202)**:
   - Seeds 2 dependent profiles (`Aarav Sharma`, `Kavita Sharma`) and forensic audit rows under `"pat-priya-sharma-01"`.
   - `handleRevoke` (`L155-161`), `handleSwitchContext` (`L163-167`), and `handleCreateDependent` (`L169-202`) update local state, mint random ABHA strings (`L180`), ignore `formDob` (`L179`), and hardcode `dependentLabel` (`L178`).
2. **Header, Add Form, Switcher Tabs & Audit Table (lines 204–572)**:
   - Hardcodes `"Dr. Priya Sharma"` / `pat-priya-sharma-01` (`L221-224`), casts enum value `as any` (`L288`), renders dependent tabs without `type="button"` (`L372`), and shows Zero-Contamination guard checklist plus forensic audit table.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Backed Proxy Linkage, Accurate DOB-Derived Age & Non-Fabricated ABHA
- **Requirement**: Proxy relationship creation and revocation must persist via backend proxy endpoints with session guardian identity, compute `dependentAge` from `formDob` while respecting `"LEGAL_WARD"` taxonomy (`L178-179`), and never synthesize client-side ABHA identifiers (`L180`) or verification hashes (`L183`).
- **Implementation State**: Pure client-state handlers (`L155-202`), random ABHA synthesis, and hardcoded ages/labels (`L178-179`).

### 2. Invariant: Accurate Revocation Target Reporting, Timer Cleanup & Type Safety
- **Requirement**: `handleRevoke(relId)` (`L155-161`) must resolve the target dependent matching `relId` rather than `selected`, clean `setTimeout` handles (`L160`, `L166`, `L201`) on unmount, remove `as any` (`L288`), and add `type="button"` to switcher tabs (`L372`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-FAM-F01` | **S1** | `[SEC]` | `FamilyProxyRelationshipCard.tsx:52-138,155-202,221-224` | Zero backend API calls for proxy link/revoke/context-switch; embeds mock guardian/dependent PII (`Aarav Sharma`, `Kavita Sharma`, `pat-priya-sharma-01`), ignores `formDob` (`dependentAge` hardcoded to `6`/`72` `L179`, classifying `LEGAL_WARD` as `"Parent (Senior)"` `L178`), generates fake `Math.random()` ABHA (`L180`), and hardcodes `verificationDocHash` (`L183`). |
| `FE-CLN-FAM-F02` | **S2** | `[REL]` | `FamilyProxyRelationshipCard.tsx:159-166,201,288` | `handleRevoke(relId)` reads `selected.dependentName` (`L159`) instead of the entry matching `relId`; schedules 3 uncleaned `setTimeout(..., 4000)` handles (`L160`, `L166`, `L201`); casts relationship select `as any` (`L288`). |
| `FE-CLN-FAM-F03` | **S3** | `[QUAL]` | `FamilyProxyRelationshipCard.tsx:8-9,372` | Retains unused Lucide icon imports (`AlertCircle` `L8`, `ArrowRight` `L9`) and omits `type="button"` on dependent switcher `<button>` tabs (`L372`). |
| `FE-CLN-FAM-F04` | **S4** | `[DOC]` | `FamilyProxyRelationshipCard.tsx:461-570` | Clear DPDP Act Sec 9 Zero-Contamination compliance matrix and forensic access ledger layout. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live Proxy APIs, Compute Age from `formDob`, Map `LEGAL_WARD` Label & Fix Timer/Type Safety (`FE-CLN-FAM-F01`, `FE-CLN-FAM-F02`)
```diff
--- a/frontend/src/components/clinical/FamilyProxyRelationshipCard.tsx
+++ b/frontend/src/components/clinical/FamilyProxyRelationshipCard.tsx
@@ -1,6 +1,6 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useEffect, useRef, useState } from "react";
 import { Badge } from "@/components/ui/Badge";
 import { Button } from "@/components/ui/Button";
 import { Card } from "@/components/ui/Card";
@@ -152,47 +152,55 @@ export function FamilyProxyRelationshipCard() {
   const selected = dependents.find((d) => d.relationshipId === selectedRelationshipId) || dependents[0];
   const auditLogs = selected ? INITIAL_AUDIT_LOGS[selected.relationshipId] || [] : [];
+  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
+  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);
+
+  const calcAge = (dobStr: string) => {
+    const d = new Date(dobStr);
+    if (Number.isNaN(d.getTime())) return 0;
+    const now = new Date();
+    let age = now.getFullYear() - d.getFullYear();
+    if (now.getMonth() < d.getMonth() || (now.getMonth() === d.getMonth() && now.getDate() < d.getDate())) age--;
+    return Math.max(0, age);
+  };
 
-  const handleRevoke = (relId: string) => {
+  const handleRevoke = async (relId: string) => {
+    const target = dependents.find((d) => d.relationshipId === relId);
+    const res = await fetch(`/api/v1/patients/proxy/${encodeURIComponent(relId)}`, { method: "DELETE" });
+    if (!res.ok) throw new Error(`Failed to revoke proxy (${res.status})`);
     setDependents((prev) =>
       prev.map((d) => (d.relationshipId === relId ? { ...d, status: "REVOKED" } : d))
     );
-    setActionSuccessMessage(`Proxy privilege for ${selected.dependentName} successfully revoked.`);
-    setTimeout(() => setActionSuccessMessage(null), 4000);
+    setActionSuccessMessage(`Proxy privilege for ${target?.dependentName ?? relId} successfully revoked.`);
+    timerRef.current = setTimeout(() => setActionSuccessMessage(null), 4000);
   };
 
-  const handleCreateDependent = (e: React.FormEvent) => {
+  const handleCreateDependent = async (e: React.FormEvent) => {
     e.preventDefault();
     if (!formName.trim()) return;
-
-    const newId = `rel-proxy-custom-${Date.now().toString().slice(-4)}`;
-    const newDep: DependentRelationshipUI = {
-      relationshipId: newId,
-      dependentName: formName,
-      relationshipType: formType,
-      relationshipLabel: formType === "CHILD_MINOR" ? "Son/Daughter (Minor)" : "Parent (Senior)",
-      dependentAge: formType === "CHILD_MINOR" ? 6 : 72,
-      dependentAbha: `14-${Math.floor(1000 + Math.random() * 9000)}-${Math.floor(1000 + Math.random() * 9000)}-${Math.floor(1000 + Math.random() * 9000)}`,
-      dependentPatientId: `pat-dep-${Date.now().toString().slice(-4)}`,
-      verificationTier: formTier,
-      verificationDocHash: "7c12f08a91823091823091823091823091823091823091823091823091823091",
-      ...
-    };
-    setDependents((prev) => [...prev, newDep]);
+    const res = await fetch("/api/v1/patients/proxy", {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({
+        dependent_name: formName.trim(),
+        relationship_type: formType,
+        dependent_dob: formDob,
+        dependent_age: calcAge(formDob),
+        verification_tier: formTier,
+      }),
+    });
+    if (!res.ok) throw new Error(`Failed to establish proxy (${res.status})`);
+    const newDep: DependentRelationshipUI = await res.json();
+    setDependents((prev) => [...prev, newDep]);
```
