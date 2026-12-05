# Codebase Technical Audit Report: src/components/clinical/MultiGuardianConflictResolutionCard.tsx

**Target File**: `frontend/src/components/clinical/MultiGuardianConflictResolutionCard.tsx`  
**Subsystem**: Frontend Clinical Components / Multi-Guardian Custody Conflict & Dual-Sign Governance Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/MultiGuardianConflictResolutionCard.tsx` (684 LOC) renders a 4-tab DPDP Act Sec 9 & Guardians & Wards Act 1890 arbitration engine (`Guardian Matrix`, `Custody Governance & Policies`, `Dual-Sign Queue`, `Forensic Audit Ledger`). It exhibits an **S1 legal-signature & state-machine spoofing defect**: all four conflict-resolution operations (`handleSimulateRevocation` `L119-144`, `handleRaiseDispute` `L147-184`, `handleResolveDispute` `L187-215`, `handleCounterSign` `L218-257`) run solely in ephemeral React `setTimeout(..., 400)` callbacks with **zero backend API persistence** (`/api/v1/patients/proxy/disputes` or `dual-sign`), hardcode court reference `"HC-DEL-FAM-2026-90412"` (`L158`) and actor `"Vikram Sharma"` (`L140`, `L156`, `L647`), and forge 64-character hex `auditHash`, `coSignatureHash`, and `compositeSignatureHash` strings via **`Math.random()`** (`L124`, `L152`, `L192`, `L222-223`). Moreover, the 4 timers (`L121`, `L149`, `L189`, `L220`) lack unmount cleanup, the Governance Mode Switcher (`L535-564`) lets users toggle `"JOINT_CONCURRENT"` directly out of `"DISPUTED_LOCKED"` locally without a court resolution or audit entry (desynchronizing `custodyMode` from `disputes` & `auditLogs`), 2 icons (`AlertCircle` `L8`, `FileText` `L11`) are unused, and 8 `<button>` elements omit `type="button"` (`L320`, `L332`, `L343`, `L355`, `L365`, `L535`, `L545`, `L555`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ MultiGuardianConflictResolutionCard (ZERO backend requests!)
                       │
                       ├── handleSimulateRevocation / handleRaiseDispute / handleResolveDispute / handleCounterSign
                       │      └── 400ms timeout -> Math.random() 64-hex SHA-256 signatures (`L124,152,192,222-223`)
                       └── Mode Switcher (`L535-564`): bypasses court-locked custody freeze & omits audit log!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `AlertCircle` `L8`, `FileText` `L11`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `CustodyMode`, `GuardianItem`, `DisputeRecord`, `DualSignItem`, `AuditLedgerItem`, `export function MultiGuardianConflictResolutionCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Seed Guardians & Simulated Arbitration Handlers (lines 64–258)**:
   - Pre-loads two concurrent guardians (`Dr. Priya Sharma`, `Vikram Sharma`), one pending dual-sign consent item (`art-dual-seed-001`), and one initial audit record.
   - Four `setTimeout(..., 400)` handlers (`L119-257`) fabricate `ticketId` and 64-hex hashes using `Math.random()` and `toLocaleString("en-IN")`.
2. **Matrix, Governance Switcher, Dual-Sign & Audit Tabs (lines 259–684)**:
   - Renders status badges, mode-switching buttons (`L535-564`) capable of mutating `custodyMode` unlogged, dual-sign counter-sign button (`L647`), and audit entries.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Backend-Enforced Custody Arbitration & Authentic Composite Cryptography
- **Requirement**: Unilateral revocations, High Court sub-judice dispute freezes, dispute resolutions, and dual-guardian counter-signatures must invoke backend endpoints and verify server-computed SHA-256 digests (`auditHash`, `compositeSignatureHash`) instead of client `Math.random()` hex fabrication (`L124`, `L152`, `L192`, `L222-223`).
- **Implementation State**: Zero backend API requests and 5 `Math.random()` hash generators (`L124`, `L152`, `L192`, `L222-223`).

### 2. Invariant: Custody Freeze Lock Integrity, Timer Cleanup & Control Semantics
- **Requirement**: `custodyMode` (`L535-564`) must not allow one-click override out of `"DISPUTED_LOCKED"` while an unresolved dispute exists in `disputes`, all 4 timers (`L121`, `L149`, `L189`, `L220`) must clear on unmount, unused icons (`L8`, `L11`) must be removed, and `<button>` elements (`L320-365`, `L535-555`) must include `type="button"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-MGUARD-F01` | **S1** | `[SEC]` | `MultiGuardianConflictResolutionCard.tsx:119-257` | All 4 custody & dual-sign actions run strictly in local `400ms` timeouts with zero backend API calls, hardcoding court ref `"HC-DEL-FAM-2026-90412"` & `"Vikram Sharma"`, and forging 64-hex `auditHash`, `coSignatureHash`, and `compositeSignatureHash` values via `Math.random()` (`L124`, `L152`, `L192`, `L222-223`). |
| `FE-CLN-MGUARD-F02` | **S2** | `[REL]` | `MultiGuardianConflictResolutionCard.tsx:121,149,189,220,535-564` | Governance Mode Switcher (`L535-564`) allows direct client transition out of `"DISPUTED_LOCKED"` without resolving active disputes or appending an audit block, and all 4 `setTimeout` handles lack unmount cleanup. |
| `FE-CLN-MGUARD-F03` | **S3** | `[QUAL]` | `MultiGuardianConflictResolutionCard.tsx:8,11,320,332,343,355,365,535,545,555` | Retains 2 unused Lucide icons (`AlertCircle` `L8`, `FileText` `L11`) and omits `type="button"` on 8 `<button>` controls (`L320`, `L332`, `L343`, `L355`, `L365`, `L535`, `L545`, `L555`). |
| `FE-CLN-MGUARD-F04` | **S4** | `[DOC]` | `MultiGuardianConflictResolutionCard.tsx:260-683` | Clear legal policy cards (Pessimistic Revocation, Custodial Dispute Freeze, Dual-Guardian Co-Signing, Priority Tier Arbitration). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Backend Multi-Guardian Arbitration Endpoints, Lock Disputed Mode Switcher & Replace `Math.random()` Hashes (`FE-CLN-MGUARD-F01`, `FE-CLN-MGUARD-F02`)
```diff
--- a/frontend/src/components/clinical/MultiGuardianConflictResolutionCard.tsx
+++ b/frontend/src/components/clinical/MultiGuardianConflictResolutionCard.tsx
@@ -118,30 +118,22 @@ export function MultiGuardianConflictResolutionCard() {
-  const handleSimulateRevocation = () => {
+  const handleSimulateRevocation = async () => {
     setIsProcessing(true);
-    setTimeout(() => {
-      const auditHash = Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join("");
-      ...
-    }, 400);
+    try {
+      const res = await fetch("/api/v1/patients/proxy/conflict/revoke", { method: "POST" });
+      if (!res.ok) throw new Error(`Revocation failed (${res.status})`);
+      const entry: AuditLedgerItem = await res.json();
+      setAuditLogs((prev) => [entry, ...prev]);
+    } finally {
+      setIsProcessing(false);
+    }
   };
@@ -534,8 +526,10 @@ export function MultiGuardianConflictResolutionCard() {
             <div className="flex flex-wrap gap-3">
               <button
+                type="button"
+                disabled={custodyMode === "DISPUTED_LOCKED"}
                 onClick={() => setCustodyMode("JOINT_CONCURRENT")}
```
