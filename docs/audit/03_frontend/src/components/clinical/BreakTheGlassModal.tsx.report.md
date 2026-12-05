# Codebase Technical Audit Report: src/components/clinical/BreakTheGlassModal.tsx

**Target File**: `frontend/src/components/clinical/BreakTheGlassModal.tsx`  
**Subsystem**: Frontend Clinical Components / Emergency Break-The-Glass Trauma Override Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/BreakTheGlassModal.tsx` (497 LOC) implements the emergency Break-The-Glass (BTG) trauma override dialog (`BreakTheGlassModal`) displaying patient allergies, critical medications, emergency contacts, and forensic audit SHA-256 fingerprint after submitting a >=15-character clinical justification. An **S1 patient-safety & cryptographic flaw** sits inside `handleExecuteBTG`: whenever `fetch(${apiBaseUrl}/api/v1/emergency/btg/override)` rejects with a network or CORS error (`catch`), the modal **silently synthesizes a fake `"Emergency Vault Decrypted"` screen** containing hardcoded `Penicillin V`, `Lisinopril`, `Pooja Patel` (`+91 98765 09991`), and forged `auditFingerprint` (`8f3a9e2d...`) / `btg-evt-mock-01`—creating severe clinical risk if an ER physician administers drugs or trusts allergies displayed for the wrong unconscious patient while offline! Furthermore, the `POST` call omits `Authorization` headers and defaults `apiBaseUrl` to unencrypted `http://localhost:8000`.

### Architectural Topology & Flow
```text
  DoctorEMRPage ──▶ BreakTheGlassModal (patientName, patientAbha, doctorId, doctorHpr)
                       │
                       ├─ Step 1: Justification Presets + Rationale >= 15 chars
                       └─ handleExecuteBTG ─▶ POST ${apiBaseUrl}/api/v1/emergency/btg/override (NO Bearer header)
                              ├── res.ok ─▶ setDecryptedProfile(data.emergencyProfile)
                              └── catch  ─▶ FORGES "Emergency Vault Decrypted" w/ hardcoded Penicillin V / Lisinopril!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, 12 icons from `lucide-react` (`CheckCircle2`, `FileCheck`, `Lock`, `Heart`, `Activity` unused).
- **Exposed Exports**: `EmergencyAllergy`, `EmergencyMedication`, `EmergencyCondition`, `EmergencyContact`, `EmergencyProfile`, `BreakTheGlassModalProps`, `BreakTheGlassModal`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Modal State & Justification Step (lines 104–326)**:
   - Displays statutory notice under ABDM emergency exception framework, clinician/patient metadata summary, 6 acute trauma category preset buttons, and diagnostic rationale textarea (`>= 15` chars).
2. **BTG Override Execution & Decrypted Vault View (lines 127–497)**:
   - Posts override request to `${apiBaseUrl}/api/v1/emergency/btg/override`, switches into Step 2 on success OR on `catch` network error (`!decryptedProfile` -> `decryptedProfile`), and renders blood group, donor/code directives, allergies, high-risk medications, `tel:` emergency contacts, and audit SHA-256 fingerprint.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Trauma Decryption (Zero Fabricated Allergies / Medications)
- **Requirement**: During unconscious emergency care, failing to reach `/api/v1/emergency/btg/override` MUST abort with a clear error banner (`setErrorMessage(...)`) rather than inventing synthetic `Penicillin V` anaphylaxis or `Lisinopril` records attributed to whatever `patientName` was passed in props! Authenticated requests must also include caller `Authorization: Bearer` tokens from `AuthContext` / cookie credentials.
- **Implementation State**: Lines 161–205 display `Emergency Vault Decrypted` (`Event ID: btg-evt-mock-01`) for any patient on `catch`, and lines 137–139 send unauthenticated requests without `Authorization`.

### 2. Invariant: Encrypted Origin Default & Dialog Accessibility
- **Requirement**: Default `apiBaseUrl` to relative `""` (same-origin `/api/v1/...` via TLS Caddy ingress) instead of `http://localhost:8000`; add `role="dialog"`, `aria-modal="true"`, `aria-label`, and `Escape` close support.
- **Implementation State**: Line 113 hardcodes `"http://localhost:8000"`, lines 220 & 237 omit dialog ARIA attributes and close `aria-label` / `type="button"`, and 5 imports are unused.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-BTG-F01` | **S1** | `[SEC]` | `BreakTheGlassModal.tsx:136-208` | On network/CORS failure (`catch`), fabricates an `"Emergency Vault Decrypted"` clinical dossier (hardcoded `Penicillin V`, `Lisinopril`, `Pooja Patel`, forged `auditFingerprint`) for any unconscious patient and sends `POST /btg/override` without `Authorization` token. |
| `FE-CLN-BTG-F02` | **S2** | `[QUAL]` | `BreakTheGlassModal.tsx:113,219-243` | Defaults `apiBaseUrl` to plaintext `http://localhost:8000` (mixed-content failure in HTTPS production) and omits `role="dialog"`, `aria-modal="true"`, and `Escape` key handler. |
| `FE-CLN-BTG-F03` | **S3** | `[QUAL]` | `BreakTheGlassModal.tsx:8-15,237-242` | Five unused icon imports (`CheckCircle2`, `FileCheck`, `Lock`, `Heart`, `Activity`) and missing `type="button"` / `aria-label` on close button. |
| `FE-CLN-BTG-F04` | **S4** | `[DOC]` | `BreakTheGlassModal.tsx:250-395` | Prominent legal accountability notice under ABDM emergency exception and clear blood-group/allergy/code-status triage grid. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Emergency Override Errors, Attach Bearer Auth, Default Relative Origin & Add Dialog A11y (`FE-CLN-BTG-F01`, `FE-CLN-BTG-F02`, `FE-CLN-BTG-F03`)
```diff
--- a/frontend/src/components/clinical/BreakTheGlassModal.tsx
+++ b/frontend/src/components/clinical/BreakTheGlassModal.tsx
@@ -1,20 +1,16 @@
 "use client";
 
-import React, { useState } from "react";
+import React, { useState, useEffect } from "react";
 import { 
   ShieldAlert, 
   AlertTriangle, 
   X, 
-  CheckCircle2, 
   Phone, 
-  FileCheck, 
-  Lock, 
   Unlock, 
-  Heart, 
   Pill, 
-  Activity 
 } from "lucide-react";
+import { useAuth } from "@/context/AuthContext";
 
 export interface EmergencyAllergy {
@@ -110,8 +106,9 @@ export const BreakTheGlassModal: React.FC<BreakTheGlassModalProps> = ({
   doctorHpr,
   doctorName,
   facilityId = "fac-aiims-delhi",
-  apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
+  apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || "",
 }) => {
+  const { token } = useAuth();
   const [justificationCategory, setJustificationCategory] = useState<string>("UNCONSCIOUS_TRAUMA");
   const [clinicalJustification, setClinicalJustification] = useState<string>(
     "Patient arrived unresponsive following motor vehicle collision. GCS 6, hypotensive, urgent resuscitation required."
@@ -122,6 +119,14 @@ export const BreakTheGlassModal: React.FC<BreakTheGlassModalProps> = ({
   const [auditFingerprint, setAuditFingerprint] = useState<string | null>(null);
   const [eventId, setEventId] = useState<string | null>(null);
 
+  useEffect(() => {
+    if (!isOpen) return;
+    const onKeyDown = (e: KeyboardEvent) => {
+      if (e.key === "Escape" && !isSubmitting) handleResetAndClose();
+    };
+    window.addEventListener("keydown", onKeyDown);
+    return () => window.removeEventListener("keydown", onKeyDown);
+  }, [isOpen, isSubmitting]);
+
   if (!isOpen) return null;
 
@@ -134,9 +139,13 @@ export const BreakTheGlassModal: React.FC<BreakTheGlassModalProps> = ({
     setErrorMessage(null);
 
     try {
+      const headers: Record<string, string> = { "Content-Type": "application/json" };
+      if (token) headers.Authorization = `Bearer ${token}`;
+
       const res = await fetch(`${apiBaseUrl}/api/v1/emergency/btg/override`, {
         method: "POST",
-        headers: { "Content-Type": "application/json" },
+        headers,
+        credentials: "include",
         body: JSON.stringify({
           patientAbha,
           doctorId,
@@ -158,49 +167,8 @@ export const BreakTheGlassModal: React.FC<BreakTheGlassModalProps> = ({
         const errorData = await res.json().catch(() => ({}));
         setErrorMessage(errorData.detail || "Emergency override authorization failed.");
       }
     } catch {
-      // Offline fallback mock data for testing
-      setDecryptedProfile({ ... });
-      setAuditFingerprint("8f3a9e2d1c4b7f0e8a2d5c9e1b4a7f0e8a2d5c9e1b4a7f0e8a2d5c9e1b4a7f0e");
-      setEventId("btg-evt-mock-01");
+      setErrorMessage("Emergency vault gateway unreachable. Follow offline hospital trauma protocol.");
     } finally {
       setIsSubmitting(false);
     }
```
