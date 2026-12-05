# Codebase Technical Audit Report: src/components/clinical/ChildAbhaBindingCard.tsx

**Target File**: `frontend/src/components/clinical/ChildAbhaBindingCard.tsx`  
**Subsystem**: Frontend Clinical Components / Pediatric Child ABHA Binding & DigiLocker Wizard  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/ChildAbhaBindingCard.tsx` (525 LOC) renders a 4-step pediatric ABHA binding wizard (`ChildAbhaBindingCard`) intended to link a child's birth record via DigiLocker verification and guardian OTP confirmation. It suffers from an **S1 security/identity-fabrication defect**: every workflow stage (`handleSendOtp`, `handleVerifyDigiLocker`, `handleMintChildAbha`) relies solely on `setTimeout` simulations with zero backend API calls, **hardcodes OTP `"123456"`** (`L39`, `L277`) and mock transaction ID `"txn-child-abha-mock-9102"` (`L40`), fabricates a fake DigiLocker SHA-256 hash (`L71`), ignores `childDob` by hardcoding **`childAge: 5`** (`L86`), and synthesizes an ABHA number via `14-${Math.random()...}` (`L81`) with no Verhoeff checksum or ABDM M1 gateway validation. Additionally, guardian defaults (`"Dr. Priya Sharma"` / `pat-priya-sharma-01` at `L135`, `L217`), `new Date().toISOString()` initialization (`L146`), unsafe `as any` cast (`L300`), and unused Lucide icons (`AlertCircle` `L8`, `Baby` `L10`, `ShieldCheck` `L17`) impair type safety and auditability.

### Architectural Topology & Flow
```text
  Patient / Pediatric Portal ──▶ ChildAbhaBindingCard (4-step wizard, ZERO network I/O)
                                    │
                                    ├── Step 1 (handleSendOtp): setTimeout -> "txn-child-abha-mock-9102" + OTP "123456"
                                    ├── Step 2 (handleVerifyDigiLocker): setTimeout -> synthetic DigiLocker SHA-256 (`L71`)
                                    └── Step 3-4 (handleMintChildAbha): Math.random() 14-digit ABHA (`L81`), hardcoded `childAge: 5` (`L86`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (including unused `AlertCircle` `L8`, `Baby` `L10`, `ShieldCheck` `L17`).
- **Internal Imports**: `@/components/ui` primitives.
- **Exposed Export**: `export function ChildAbhaBindingCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Mock Credentials & Client-Only Binding Logic (lines 1–225)**:
   - Declares unused icons alongside active icons, seeds `otp = "123456"` (`L39`), mock transaction `"txn-child-abha-mock-9102"` (`L40`), and guardian identity `"Dr. Priya Sharma"` / `pat-priya-sharma-01` (`L135`, `L217`).
   - `handleSendOtp`, `handleVerifyDigiLocker`, and `handleMintChildAbha` use `setTimeout` instead of backend REST requests, fabricate a DigiLocker hash (`L71`), mint `14-${Math.random()...}` (`L81`), force `childAge: 5` regardless of entered `childDob` (`L86`), and compute `new Date().toISOString()` (`L146`).
2. **4-Step Wizard Form & Binding Certificate UI (lines 226–525)**:
   - Pre-populates OTP hint `"123456"` (`L277`), applies `as any` at `L300` for relation/tab selection, and displays the locally constructed child ABHA binding record.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Issued ABDM Child ABHA Minting & Real DigiLocker Verification
- **Requirement**: Pediatric ABHA creation must initiate an authentic backend `/api/v1/abha/...` OTP session without pre-seeding OTP values, verify cryptographically signed DigiLocker birth certificates server-side, derive `childAge` accurately from `childDob`, and receive Verhoeff-valid ABHA numbers exclusively from the ABDM gateway.
- **Implementation State**: Hardcoded `"123456"` (`L39`, `L277`), static `"txn-child-abha-mock-9102"` (`L40`), client `Math.random()` ABHA generation (`L81`), fake DigiLocker hash (`L71`), and ignored `childDob` (`childAge: 5` at `L86`) bypass all identity verification.

### 2. Invariant: Dynamic Guardian Context, Strict Typing & SSR Determinism
- **Requirement**: Guardian name/ID must flow from authenticated props/session instead of `"Dr. Priya Sharma"` / `pat-priya-sharma-01` (`L135`, `L217`), step/enum setters must avoid `as any` (`L300`), and initial ledger timestamps must avoid calling `new Date().toISOString()` during SSR render (`L146`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-CABHA-F01` | **S1** | `[SEC]` | `ChildAbhaBindingCard.tsx:39-40,71,81,86,277` | Purely simulated `setTimeout` wizard with zero backend API calls; pre-fills `"123456"` OTP and `"txn-child-abha-mock-9102"`, fabricates DigiLocker SHA-256 hash (`L71`), generates invalid `14-${Math.random()...}` child ABHA without Verhoeff checksum (`L81`), and hardcodes `childAge: 5` (`L86`) ignoring `childDob`. |
| `FE-CLN-CABHA-F02` | **S2** | `[DATA]` | `ChildAbhaBindingCard.tsx:135,146,217` | Hardcodes `"Dr. Priya Sharma"` / `pat-priya-sharma-01` fallback guardian metadata and invokes `new Date().toISOString()` during initial render (`L146`), creating SSR/client hydration mismatches and hardcoded identity leakage. |
| `FE-CLN-CABHA-F03` | **S3** | `[QUAL]` | `ChildAbhaBindingCard.tsx:8,10,17,300` | Retains 3 unused Lucide icon imports (`AlertCircle` `L8`, `Baby` `L10`, `ShieldCheck` `L17`) and uses unsafe `as any` type assertion (`L300`). |
| `FE-CLN-CABHA-F04` | **S4** | `[DOC]` | `ChildAbhaBindingCard.tsx:226-525` | Clear 4-step pediatric ABHA binding stepper layout with explicit status progression and validation feedback once wired to live ABDM endpoints. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live ABDM Pediatric Binding API, Derive `childAge` from `childDob`, Remove Hardcoded OTP/Random ABHA & Clean Type/Import Hygiene (`FE-CLN-CABHA-F01`, `FE-CLN-CABHA-F02`, `FE-CLN-CABHA-F03`)
```diff
--- a/frontend/src/components/clinical/ChildAbhaBindingCard.tsx
+++ b/frontend/src/components/clinical/ChildAbhaBindingCard.tsx
@@ -5,17 +5,25 @@ import React, { useState } from "react";
-import {
-  AlertCircle,
-  Baby,
-  ...
-  ShieldCheck,
-} from "lucide-react";
+// Pruned unused icons: AlertCircle, Baby, ShieldCheck
+
+const computeAgeYears = (dobIso: string): number => {
+  const dob = new Date(dobIso);
+  if (Number.isNaN(dob.getTime())) return 0;
+  const today = new Date();
+  let age = today.getFullYear() - dob.getFullYear();
+  const m = today.getMonth() - dob.getMonth();
+  if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) age -= 1;
+  return Math.max(0, age);
+};
 
 export function ChildAbhaBindingCard() {
-  const [otp, setOtp] = useState("123456");
-  const [txnId, setTxnId] = useState("txn-child-abha-mock-9102");
+  const [otp, setOtp] = useState("");
+  const [txnId, setTxnId] = useState<string | null>(null);
@@ -68,26 +76,29 @@ export function ChildAbhaBindingCard() {
   const handleVerifyDigiLocker = async () => {
-    // Simulated DigiLocker SHA-256 hash & timeout
+    const res = await fetch("/api/v1/abha/pediatric/digilocker/verify", {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({ txnId, childDob }),
+    });
+    if (!res.ok) throw new Error(`DigiLocker verification failed (${res.status})`);
   };
 
   const handleMintChildAbha = async () => {
-    const generatedAbha = `14-${Math.random()...}`;
-    const childAge = 5;
+    const res = await fetch("/api/v1/abha/pediatric/mint", {
+      method: "POST",
+      headers: { "Content-Type": "application/json" },
+      body: JSON.stringify({
+        txnId,
+        otp,
+        childDob,
+        childAge: computeAgeYears(childDob),
+      }),
+    });
+    if (!res.ok) throw new Error(`ABDM pediatric mint failed (${res.status})`);
+    const data = await res.json();
+    const generatedAbha: string = data.abha_number;
+    const childAge: number = computeAgeYears(childDob);
   };
```
