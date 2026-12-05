# Codebase Technical Audit Report: src/components/clinical/CareContextLinkageModal.tsx

**Target File**: `frontend/src/components/clinical/CareContextLinkageModal.tsx`  
**Subsystem**: Frontend Clinical Components / ABDM Milestone 2 Care-Context Linkage Wizard  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/CareContextLinkageModal.tsx` (525 LOC) implements a 3-step ABDM Milestone 2 Care-Context linkage wizard (`Init -> OTP Challenge -> Records Linked`). The component exposes an **S1 authentication/OTP bypass UX risk**: in Step 2, it displays `data.otp_sandbox_hint || "123456"` inside a prominent `"Sandbox Test OTP Hint"` banner paired with a 1-click **`Auto-Fill OTP`** button (lines 360–378) directly in production frontend code, while calling `/api/v1/abdm/m2/bridge/link/{init,confirm}/simulate` without an `Authorization` token and embedding `demoPatients` ABHA numbers. Additionally, `patientIdentifier` ignores prop updates after mount, `selectedCareContexts` is unwired state permanently empty (`[]`), and `navigator.clipboard.writeText` lacks error catching.

### Architectural Topology & Flow
```text
  HipBridgeConsoleCard / DoctorEMRPage ──▶ CareContextLinkageModal (step: 1 | 2 | 3)
                                              │
                                              ├─ Step 1: handleInitLink ─▶ POST .../link/init/simulate
                                              │     └── stores otp_sandbox_hint || "123456"
                                              ├─ Step 2: Shows "Sandbox Test OTP Hint" + "Auto-Fill OTP"!
                                              │     └── handleVerifyOtp ─▶ POST .../link/confirm/simulate
                                              └─ Step 3: Displays linked episodes & On-Confirm JSON
```

### Imports and Exports
- **External Imports**: `React`, `useState`, 12 icons from `lucide-react`.
- **Exposed Exports**: `CareContextItem`, `CareContextLinkageModalProps`, `CareContextLinkageModal`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Wizard State & Simulation Endpoints (lines 31–171)**:
   - Tracks 3 steps, target ABHA address, sandbox OTP hint (`"123456"`), 3 verification attempts (`attemptsLeft`), linked episodes, and callback payload JSON (`callbackPayload`), posting to `/api/v1/abdm/m2/bridge/link/*/simulate`.
2. **3-Step Dialog Interface (lines 172–525)**:
   - Renders progress stepper, Step 1 patient ABHA form with 3 demo preset buttons (`Arun Patel`, `Priya Sharma`, `Kavita Rao`), Step 2 OTP challenge + `"Auto-Fill OTP"` helper, and Step 3 confirmation + copyable JSON viewer.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Zero In-UI OTP Auto-Fill Outside Development Sandbox & Authorized Transport
- **Requirement**: Clinical modals targeting `/api/v1/abdm/m2/...` must never expose fallback `"123456"` OTP auto-fill helpers in production builds (`NODE_ENV === "production"`), should guard demo patient profiles behind dev flags, and must include `Authorization: Bearer` tokens.
- **Implementation State**: Lines 50, 101, and 360–378 render the static `"123456"` hint and `"Auto-Fill OTP"` button unconditionally, and `fetch` calls omit auth headers.

### 2. Invariant: Prop Synchronization, Episode Selection Wiring & Safe Clipboard
- **Requirement**: Opening the modal with a new `initialPatientId` / `initialPatientName` should synchronize wizard state (`useEffect`), `navigator.clipboard.writeText` must catch rejected promises, and dialogs require `role="dialog"` / `aria-modal="true"` / `Escape` close support.
- **Implementation State**: Lines 41 & 57 freeze initial values on mount, line 42 (`setSelectedCareContexts`) is dead state, line 159 omits clipboard `.catch`, and line 174 omits `role="dialog"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-LINK-F01` | **S1** | `[SEC]` | `CareContextLinkageModal.tsx:50,65-84,123,360-378` | Exposes live `"123456"` OTP fallback hint and 1-click `"Auto-Fill OTP"` helper unconditionally in production code alongside client-embedded `demoPatients` ABHAs and unauthenticated `fetch` calls to `/simulate` bridge routes. |
| `FE-CLN-LINK-F02` | **S2** | `[QUAL]` | `CareContextLinkageModal.tsx:41-58,157-162` | `patientIdentifier` and `linkedPatientName` ignore prop updates across patient switches; `selectedCareContexts` is permanently empty (`setSelectedCareContexts` unused); `navigator.clipboard.writeText` lacks error catching and timer cleanup. |
| `FE-CLN-LINK-F03` | **S3** | `[QUAL]` | `CareContextLinkageModal.tsx:173-195,391` | Modal wrapper omits `role="dialog"`, `aria-modal="true"`, `Escape` key handler, and `type="button"` / `aria-label` on close button. |
| `FE-CLN-LINK-F04` | **S4** | `[DOC]` | `CareContextLinkageModal.tsx:198-521` | Clear 3-step ABDM Milestone 2 workflow visualization including `/v0.5/links/link/on-confirm` payload inspection. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Gate Sandbox OTP Auto-Fill Behind Dev Environment, Attach Auth Headers & Sync Props on Open (`FE-CLN-LINK-F01`, `FE-CLN-LINK-F02`, `FE-CLN-LINK-F03`)
```diff
--- a/frontend/src/components/clinical/CareContextLinkageModal.tsx
+++ b/frontend/src/components/clinical/CareContextLinkageModal.tsx
@@ -1,6 +1,7 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useState, useEffect } from "react";
+import { useAuth } from "@/context/AuthContext";
 import {
   X,
   Link2,
@@ -35,6 +36,8 @@ export function CareContextLinkageModal({
   initialPatientId = "arun.patel@abdm",
   initialPatientName = "Arun Patel",
 }: CareContextLinkageModalProps) {
+  const { token } = useAuth();
+  const isSandboxDemo = process.env.NODE_ENV !== "production";
   // Wizard steps: 1 = Init, 2 = Verify OTP, 3 = Confirmed
   const [step, setStep] = useState<1 | 2 | 3>(1);
 
@@ -47,7 +50,7 @@ export function CareContextLinkageModal({
   const [linkRefNumber, setLinkRefNumber] = useState<string>("");
   const [transactionId, setTransactionId] = useState<string>("");
   const [communicationHint, setCommunicationHint] = useState<string>("+91 ******3210");
-  const [sandboxOtp, setSandboxOtp] = useState<string>("123456");
+  const [sandboxOtp, setSandboxOtp] = useState<string>("");
   const [otpInput, setOtpInput] = useState<string>("");
   const [attemptsLeft, setAttemptsLeft] = useState<number>(3);
   const [verifyLoading, setVerifyLoading] = useState<boolean>(false);
@@ -59,6 +62,15 @@ export function CareContextLinkageModal({
   const [callbackPayload, setCallbackPayload] = useState<Record<string, unknown> | null>(null);
   const [copied, setCopied] = useState(false);
 
+  useEffect(() => {
+    if (isOpen) {
+      setPatientIdentifier(initialPatientId);
+      setLinkedPatientName(initialPatientName);
+      handleReset();
+    }
+  }, [isOpen, initialPatientId, initialPatientName]);
+
   if (!isOpen) return null;
@@ -74,9 +86,13 @@ export function CareContextLinkageModal({
     setInitError(null);
 
     try {
+      const headers: Record<string, string> = { "Content-Type": "application/json" };
+      if (token) headers.Authorization = `Bearer ${token}`;
+
       const res = await fetch("/api/v1/abdm/m2/bridge/link/init/simulate", {
         method: "POST",
-        headers: { "Content-Type": "application/json" },
+        headers,
+        credentials: "include",
         body: JSON.stringify({
           patient_identifier: patientIdentifier,
           care_context_references: selectedCareContexts.length > 0 ? selectedCareContexts : null,
@@ -98,7 +114,7 @@ export function CareContextLinkageModal({
       setLinkRefNumber(data.link_ref_number);
       setTransactionId(data.transaction_id);
       setCommunicationHint(data.communication_hint);
-      setSandboxOtp(data.otp_sandbox_hint || "123456");
+      setSandboxOtp(isSandboxDemo && data.otp_sandbox_hint ? data.otp_sandbox_hint : "");
       setAttemptsLeft(3);
       setStep(2);
@@ -357,24 +373,26 @@ export function CareContextLinkageModal({
                 </div>
               </div>
 
-              {/* Sandbox auto-fill helper */}
-              <div className="p-2.5 bg-[#ecfdf5] border border-[#a7f3d0] rounded-[6px] flex items-center justify-between text-xs">
-                <div>
-                  <span className="font-semibold text-[#065f46] block text-[11px]">
-                    Sandbox Test OTP Hint
-                  </span>
-                  <span className="text-xs text-[#047857]">
-                    Simulated verification code:{" "}
-                    <span className="font-mono font-bold text-[#065f46]">{sandboxOtp}</span>
-                  </span>
-                </div>
-                <button
-                  type="button"
-                  onClick={() => setOtpInput(sandboxOtp)}
-                  className="px-2.5 py-1 bg-[#065f46] text-[#ffffff] rounded-[4px] text-[11px] font-medium hover:bg-[#047857] transition-colors"
-                >
-                  Auto-Fill OTP
-                </button>
-              </div>
+              {isSandboxDemo && sandboxOtp && (
+                <div className="p-2.5 bg-[#ecfdf5] border border-[#a7f3d0] rounded-[6px] flex items-center justify-between text-xs">
+                  <div>
+                    <span className="font-semibold text-[#065f46] block text-[11px]">
+                      Sandbox Test OTP Hint
+                    </span>
+                    <span className="text-xs text-[#047857]">
+                      Simulated verification code:{" "}
+                      <span className="font-mono font-bold text-[#065f46]">{sandboxOtp}</span>
+                    </span>
+                  </div>
+                  <button
+                    type="button"
+                    onClick={() => setOtpInput(sandboxOtp)}
+                    className="px-2.5 py-1 bg-[#065f46] text-[#ffffff] rounded-[4px] text-[11px] font-medium hover:bg-[#047857] transition-colors"
+                  >
+                    Auto-Fill OTP
+                  </button>
+                </div>
+              )}
```
