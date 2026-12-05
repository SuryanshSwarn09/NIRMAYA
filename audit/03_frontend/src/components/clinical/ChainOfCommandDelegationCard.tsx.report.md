# Codebase Technical Audit Report: src/components/clinical/ChainOfCommandDelegationCard.tsx

**Target File**: `frontend/src/components/clinical/ChainOfCommandDelegationCard.tsx`  
**Subsystem**: Frontend Clinical Components / Administrative Chain-of-Command Delegation & TRBAC Console  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/ChainOfCommandDelegationCard.tsx` (678 LOC) renders a 4-tab government authority console (`Authority Delegations`, `Provision Authority`, `Scoped TRBAC Simulator`, `Cryptographic Audit Ledger`). It exhibits an **S1 security-theater defect**: every delegation creation and revocation occurs strictly in ephemeral React state with zero backend API calls to `/api/v1/delegation/...`, **ignores the `aadhaarOtp` input entirely** during provisioning, fails to enforce the advertised step-down rank rule (`delegatee rank < delegator rank`, permitting a `CHIEF_MEDICAL_OFFICER` to provision a `STATE_SECRETARY`), and generates pseudo-SHA-256 audit block hashes via **`Math.random()`** rather than `crypto.subtle.digest` or server cryptographic chaining. Additionally, `targetUnitLevel` stays locked to `"DISTRICT"` across all newly provisioned units, and `handleRunSimulator` hardcodes `latencyMs: 0.14`.

### Architectural Topology & Flow
```text
  AdminConsolePage ──▶ ChainOfCommandDelegationCard (4 tabs, NO API requests!)
                          │
                          ├── Provision Authority: validates .gov.in/.nic.in + 12 digits ONLY
                          │      ├── IGNORES aadhaarOtp! IGNORES step-down rank order!
                          │      └── Mints fake SHA-256 hash via Math.random() in React state
                          ├── Revoke Action: sets isActive=false in memory w/ Math.random() hash
                          └── Scoped TRBAC Simulator: local string prefix check + hardcoded latencyMs=0.14
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `@/components/ui` (`Badge`, `Button`, `Card`, `CardContent`, `CardDescription`, `CardHeader`, `CardTitle`).
- **Exposed Export**: `export function ChainOfCommandDelegationCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Static Initial Ledger & Provisioning Logic (lines 31–213)**:
   - Seeds 3 sovereign delegations (`National Director -> State Secretary -> CMO -> BMO`) and 3 SHA-256 audit blocks; `handleCreateDelegation` checks `.gov.in`/`.nic.in`/`.mohfw.gov.in` suffix and 12-digit length (admitting no Verhoeff check), skips OTP validation, mints a random hex string with `Math.random()`, and prepends records to state; `handleRevoke` marks `isActive = false` locally.
2. **TRBAC Simulator & 4-Tab Table/Form UI (lines 215–678)**:
   - Evaluates ancestor/descendant `ltree` rules locally (`india` wildcard, exact match, child prefix `.`, upward/lateral denial) returning fixed `0.14 ms` latency, alongside JSX tables, provisioning form, simulator, and hash-chain blocks.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Verified Chain-of-Command, Step-Down Rank Enforcement & Cryptographic Digest Integrity
- **Requirement**: Provisioning government health officers requires backend API persistence (`/api/v1/delegation/provision`), verification of OTP token and strictly descending rank hierarchy (`rank(delegatee) < rank(delegator)`), and authentic server SHA-256 chaining—never client `Math.random()` hashes or ignored OTP challenges.
- **Implementation State**: Lines 144–213 perform zero network requests, accept any OTP (`aadhaarOtp` unread in `handleCreateDelegation`), omit rank comparison (letting CMO delegate to State Secretary), hardcode `delegatorEmail: "secretary.health.mh@gov.in"`, and use `Math.random()`.

### 2. Invariant: Unit Level Sync & Honest Simulator Metrics
- **Requirement**: Provisioned delegation level (`STATE` / `DIVISION` / `DISTRICT` / `SUB_DISTRICT`) must derive dynamically from selected `delegateeDesignation`, and simulated latency should measure actual `performance.now()` execution rather than hardcoding `0.14 ms`.
- **Implementation State**: Line 115 locks `targetUnitLevel` to `"DISTRICT"`, line 205 hardcodes `"State Secretary"` on revocation, and line 245 returns static `latencyMs: 0.14`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-DELEG-F01` | **S1** | `[SEC]` | `ChainOfCommandDelegationCard.tsx:118-213` | Zero backend persistence; ignores `aadhaarOtp` completely, permits upward/equal-rank privilege escalation (omits `delegatee < delegator` check advertised at line 414), hardcodes delegator/revoker identity (`State Secretary`), and fabricates SHA-256 block hashes via `Math.random()`. |
| `FE-CLN-DELEG-F02` | **S2** | `[QUAL]` | `ChainOfCommandDelegationCard.tsx:115,215-247` | Locks `targetUnitLevel` permanently to `"DISTRICT"` across all designations (`BLOCK_MEDICAL_OFFICER` displays as `DISTRICT`) and hardcodes `latencyMs: 0.14` in simulator results instead of real timing or backend evaluation. |
| `FE-CLN-DELEG-F03` | **S3** | `[QUAL]` | `ChainOfCommandDelegationCard.tsx:172,181,207,294,390` | Stores static `"Just now"` strings instead of ISO timestamps; sub-tab and `Revoke` `<button>` controls omit `type="button"`. |
| `FE-CLN-DELEG-F04` | **S4** | `[DOC]` | `ChainOfCommandDelegationCard.tsx:249-675` | Clearly renders 5-tier rank hierarchy, upward/lateral violation feedback, and chained previous-hash lineage. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Strict Step-Down Rank Hierarchy, Validate 6-Digit OTP & Replace `Math.random()` Hash with Web Crypto SHA-256 + `performance.now()` (`FE-CLN-DELEG-F01`, `FE-CLN-DELEG-F02`, `FE-CLN-DELEG-F03`)
```diff
--- a/frontend/src/components/clinical/ChainOfCommandDelegationCard.tsx
+++ b/frontend/src/components/clinical/ChainOfCommandDelegationCard.tsx
@@ -141,19 +141,47 @@ export function ChainOfCommandDelegationCard() {
     return clean.length === 12;
   };
 
-  const handleCreateDelegation = (e: React.FormEvent) => {
+  const RANK_ORDER: Record<string, { rank: number; unitLevel: string }> = {
+    NATIONAL_DIRECTOR: { rank: 5, unitLevel: "COUNTRY" },
+    STATE_SECRETARY: { rank: 4, unitLevel: "STATE" },
+    DIVISIONAL_COMMISSIONER: { rank: 3, unitLevel: "DIVISION" },
+    CHIEF_MEDICAL_OFFICER: { rank: 2, unitLevel: "DISTRICT" },
+    BLOCK_MEDICAL_OFFICER: { rank: 1, unitLevel: "SUB_DISTRICT" },
+  };
+
+  const computeSha256 = async (payload: string): Promise<string> => {
+    const data = new TextEncoder().encode(payload);
+    const digest = await crypto.subtle.digest("SHA-256", data);
+    return Array.from(new Uint8Array(digest))
+      .map((b) => b.toString(16).padStart(2, "0"))
+      .join("");
+  };
+
+  const handleCreateDelegation = async (e: React.FormEvent) => {
     e.preventDefault();
 
+    const delegatorMeta = RANK_ORDER[delegatorDesignation];
+    const delegateeMeta = RANK_ORDER[delegateeDesignation];
+    if (!delegatorMeta || !delegateeMeta || delegateeMeta.rank >= delegatorMeta.rank) {
+      setProvisionStatus("Error: Delegatee rank must be strictly lower than delegator rank.");
+      return;
+    }
+
     if (!isGovEmailValid(govEmail)) {
       setProvisionStatus("Error: Official email must end in .gov.in or .nic.in");
       return;
     }
 
     if (!isAadhaarValid(aadhaarUid)) {
       setProvisionStatus("Error: Aadhaar UID must be exactly 12 digits.");
       return;
     }
 
+    if (!/^\d{6}$/.test(aadhaarOtp.trim())) {
+      setProvisionStatus("Error: 6-digit numeric Aadhaar verification OTP is required.");
+      return;
+    }
+
     const newId = `del-${Date.now().toString().slice(-4)}`;
-    const randomHash = Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join("");
     const prevHash = auditBlocks[auditBlocks.length - 1]?.auditHash || "GENESIS_HASH";
+    const createdIso = new Date().toISOString();
+    const blockHash = await computeSha256(`${prevHash}|${delegatorDesignation}|${targetPath}|${govEmail}|${createdIso}`);
 
     const newRec: DelegationRecord = {
       id: newId,
       delegatorDesignation: delegatorDesignation.replace(/_/g, " "),
       delegatorEmail: "secretary.health.mh@gov.in",
       delegateeDesignation: delegateeDesignation.replace(/_/g, " "),
       delegateeEmail: govEmail,
       jurisdictionPath: targetPath,
       unitName: targetUnitName,
-      unitLevel: targetUnitLevel,
+      unitLevel: delegateeMeta.unitLevel,
       aadhaarVerified: true,
-      auditHash: randomHash,
-      createdAt: "Just now",
+      auditHash: blockHash,
+      createdAt: createdIso,
       isActive: true,
     };
```
