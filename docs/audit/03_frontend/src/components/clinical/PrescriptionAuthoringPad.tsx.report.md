# Codebase Technical Audit Report: src/components/clinical/PrescriptionAuthoringPad.tsx

**Target File**: `frontend/src/components/clinical/PrescriptionAuthoringPad.tsx`  
**Subsystem**: Frontend Clinical Components / CPOE e-Prescription Authoring, CDS Safety & Signing Pad  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/PrescriptionAuthoringPad.tsx` (1688 LOC) implements a full e-Prescribing (e-Rx) authoring workflow with formulary search (`apiClient.listMedications`), live Clinical Decision Support (`apiClient.evaluatePrescriptionSafety` + `CDSAlertBanner`), prescription creation/signing (`apiClient.createPrescription` / `apiClient.signPrescription`), FHIR inspector, and `PharmacyDispenseModal` launch. Despite live backend wiring, it harbors **two critical S1 clinical-safety & non-repudiation defects**:
1. **Counterfeit Offline Signing & Mock Prescription Fallback (`L612-651`, `L479-527`)**: When `apiClient.signPrescription` throws inside `handleAuthorAndSign` (e.g., server rejection, invalid prescriber authorization, or outage), `catch` (`L617-651`) **silently constructs a forged signed prescription** (`is_signed: true`, hardcoded static digest `"a4f89b1c2e1f3a718cbe268ab93ccc988a11e583b1c2e17f83b1657ff1fc53b9"` `L628`), displays `"e-Prescription Signed & Transmitted to Patient Health Vault!"` (`L828`), and invokes `onPrescriptionSigned()`. Meanwhile `fetchPatientPrescriptions` (`L479-526`) injects a fake mock `"rx-mock-001"` signed prescription on error (`"7f83b1657..."` `L504`).
2. **Fail-Open CDS Safety Surveillance (`L537-566`, `L572-577`)**: When `apiClient.evaluatePrescriptionSafety` rejects (`L552-556`), `catch` resets `setSafetyReport(null)` cleanly—silently disabling all drug-drug interaction (DDI) and allergy warnings (`L572` only checks `if (safetyReport?.has_critical_alerts && !isOverridden)` without blocking or warning that safety screening failed, AND `L572` accepts `!isOverridden` even if `overrideReason` is blank!).

Additional **S2** bugs include silent swallowing of `apiClient.createPrescription` failures (`L662-664` logs only to console with zero user error banner), blocking native `alert(...)` (`L573`), `parseFloat(...) || 0` (`L1000`), unguarded clipboard write (`L760`), uncleaned `setTimeout` timers (`L655`, `L762`), mock FHIR fallback (`L676-754`, `L1617`), and missing `role="dialog"` / `aria-modal` / `Escape` close on the FHIR modal (`L1431`). Pre-populated prescriber defaults (`"doc-ananya-sharma"`, `"Dr. Ananya Sharma"`, `"MCI-2015-84920"` `L298-301`), pre-checked `certifyDeclaration = true` (`L343`), and 4 unused icons (`AlertCircle` `L20`, `Send` `L27`, `Calendar` `L28`, `XCircle` `L33`) complete the findings.

### Architectural Topology & Flow
```text
  DoctorConsole ──▶ PrescriptionAuthoringPad (`L295-1688`)
                       │
                       ├── Safety Check (`L537-566`): catch ──▶ setSafetyReport(null) [FAIL-OPEN!]
                       ├── fetchPrescriptions (`L472-530`): catch ──▶ fake `"rx-mock-001"` signed Rx!
                       └── handleAuthorAndSign (`L569-667`):
                              createPrescription (`L607`) -> fallback `rx-local-*` (`L608`)
                              signPrescription (`L613`)   -> catch ──▶ FORGED `is_signed: true` + static SHA256 (`L628`)!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `useMemo`, `lucide-react` (unused: `AlertCircle` `L20`, `Send` `L27`, `Calendar` `L28`, `XCircle` `L33`).
- **Internal Imports**: `@/components/ui`, `@/lib/api` (`apiClient`), `./CDSAlertBanner`, `./PharmacyDispenseModal`.
- **Exposed Export**: `FORMULARY_PRESETS`, `DOSAGE_PRESETS_BY_DRUG`, `MEAL_TIMINGS`, `DURATION_PRESETS`, `PrescriptionAuthoringPadProps`, `export function PrescriptionAuthoringPad(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Formulary Presets, Search & CDS Checks (lines 40–566)**:
   - Exposes 10 presets (`L41-252`), debounced `apiClient.listMedications` search (`L406-435`), patient prescription loader with `"rx-mock-001"` fallback (`L472-530`), and `evaluatePrescriptionSafety` effect (`L537-566`) resetting `safetyReport` to `null` on failure.
2. **Authoring Submit, Signing & FHIR/Dispense Modals (lines 568–1688)**:
   - `handleAuthorAndSign` (`L569-667`) catches signing failures by faking a signed prescription (`L617-651`), omits UI error surfacing in outer `catch` (`L662-664`), and renders the authoring form, history list, FHIR modal (`L1430-1672`), and `PharmacyDispenseModal` (`L1675-1685`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Prescription Signing & Non-Bypassable CDS Safety Screen
- **Requirement**: Cryptographic prescription signing (`L612-651`) must never fabricate `"is_signed: true"` or static SHA-256 hashes when backend signing rejects; prescription history (`L479-526`) must surface errors cleanly rather than injecting `"rx-mock-001"`; CDS safety failures (`L552-556`) must track `safetyCheckError` and block blind signing unless explicitly acknowledged (`L572-577`, requiring non-empty `overrideReason`).
- **Implementation State**: Both signing and history endpoints silently fall back to synthetic signed objects (`L504`, `L628`), and CDS failures erase the safety report (`setSafetyReport(null)`).

### 2. Invariant: Explicit Submit Errors, Dialog ARIA, Timer Cleanup & Attestation Intent
- **Requirement**: Replace `console.error` (`L662-664`) & blocking `alert()` (`L573`) with visible submit error alerts, guard `navigator.clipboard.writeText` (`L760`), clean `setTimeout` refs (`L655`, `L762`), add `role="dialog"` / `Escape` handling to the FHIR modal (`L1431`), require explicit checkbox click (`certifyDeclaration` initially `false` at `L343`), and prune unused icons (`L20`, `L27`, `L28`, `L33`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-PRSC-F01` | **S1** | `[SEC]` | `PrescriptionAuthoringPad.tsx:479-527,607-655,828` | `handleAuthorAndSign` catches `signPrescription` rejections (`L617-651`) and forges `is_signed: true` with hardcoded static digest `a4f89b1c2e...` (`L628`) & displays `"e-Prescription Signed!"` (`L828`); `fetchPatientPrescriptions` injects fake `"rx-mock-001"` on error (`L480-526`). |
| `FE-CLN-PRSC-F02` | **S1** | `[SEC]` | `PrescriptionAuthoringPad.tsx:537-577` | Fail-open CDS surveillance: `evaluatePrescriptionSafety` errors clear `safetyReport` to `null` (`L552-556`) silently disabling allergy/DDI blocks (`L572`), and `L572` permits critical override (`isOverridden`) without requiring non-empty `overrideReason`. |
| `FE-CLN-PRSC-F03` | **S2** | `[REL]` | `PrescriptionAuthoringPad.tsx:573,655,662-664,676-763,1000` | Outer `catch` (`L662-664`) silently swallows `createPrescription` failures without displaying UI error state; uses blocking `alert()` (`L573`), leaks `setTimeout` handles (`L655`, `L762`), lacks `.catch()` on clipboard (`L760`), and falls back to synthetic FHIR JSON (`L676-754`, `L1617`). |
| `FE-CLN-PRSC-F04` | **S2** | `[A11Y]` | `PrescriptionAuthoringPad.tsx:532-534,867,1431` | FHIR Inspector Modal (`L1431`) omits `role="dialog"`, `aria-modal="true"`, and `Escape` close support; drug dropdown (`L867`) lacks outside-click/Esc dismiss; prescription fetch (`L532-534`) omits `doctorId`. |
| `FE-CLN-PRSC-F05` | **S3** | `[QUAL]` | `PrescriptionAuthoringPad.tsx:20,27-28,33,298-301,343` | Pre-checks legal declaration (`certifyDeclaration = true` `L343`), hardcodes fallback prescriber defaults (`L298-301`), and retains 4 unused icons (`AlertCircle`, `Send`, `Calendar`, `XCircle`). |
| `FE-CLN-PRSC-F06` | **S4** | `[DOC]` | `PrescriptionAuthoringPad.tsx:794-1686` | Comprehensive NRCeS MedicationRequest authoring workflow with structured Sig generator and integrated dispense launcher. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on Prescription Signing & CDS Evaluation Errors (`FE-CLN-PRSC-F01`, `FE-CLN-PRSC-F02`, `FE-CLN-PRSC-F03`)
```diff
--- a/frontend/src/components/clinical/PrescriptionAuthoringPad.tsx
+++ b/frontend/src/components/clinical/PrescriptionAuthoringPad.tsx
@@ -334,6 +334,7 @@ export function PrescriptionAuthoringPad({
   const [lastSignedHash, setLastSignedHash] = useState<string | null>(null);
   const [signingSuccess, setSigningSuccess] = useState(false);
+  const [submitError, setSubmitError] = useState<string | null>(null);
@@ -347,6 +348,7 @@ export function PrescriptionAuthoringPad({
   const [safetyReport, setSafetyReport] = useState<SafetyCheckResponse | null>(null);
   const [isCheckingSafety, setIsCheckingSafety] = useState(false);
+  const [safetyCheckError, setSafetyCheckError] = useState<string | null>(null);
   const [isOverridden, setIsOverridden] = useState(false);
@@ -540,6 +542,7 @@ export function PrescriptionAuthoringPad({
       if (!selectedDrug?.id || !patientId) return;
       setIsCheckingSafety(true);
+      setSafetyCheckError(null);
       try {
         const res = await apiClient.evaluatePrescriptionSafety(patientId, {
           medication_id: selectedDrug.id,
@@ -552,8 +555,9 @@ export function PrescriptionAuthoringPad({
       } catch {
         if (active) {
-          // If medication not seeded in backend catalog or endpoint offline, clear report
           setSafetyReport(null);
+          setSafetyCheckError("CDS safety screening unavailable — manual allergy/interaction verification required.");
         }
       } finally {
         if (active) setIsCheckingSafety(false);
@@ -568,14 +572,19 @@ export function PrescriptionAuthoringPad({
   // Author and immediately sign prescription
   const handleAuthorAndSign = async (e: React.FormEvent) => {
     e.preventDefault();
+    setSubmitError(null);
 
-    if (safetyReport?.has_critical_alerts && !isOverridden) {
-      alert(
-        "A critical clinical safety contraindication was intercepted. Please review the CDS alert and certify an override justification before signing."
-      );
+    if (safetyCheckError) {
+      setSubmitError("Cannot digitally sign e-Rx while CDS safety engine is unreachable.");
+      return;
+    }
+
+    if (safetyReport?.has_critical_alerts && (!isOverridden || !overrideReason.trim())) {
+      setSubmitError("Critical clinical safety alert requires documented override justification before signing.");
       return;
     }
 
     setIsSubmitting(true);
     try {
@@ -606,53 +615,20 @@ export function PrescriptionAuthoringPad({
       const createRes = await apiClient.createPrescription(patientId, createPayload);
-      const rxId = createRes?.id || `rx-local-${Date.now()}`;
+      if (!createRes?.id) {
+        throw new Error("Server did not return a persisted prescription ID.");
+      }
+      const signedRx = await apiClient.signPrescription(createRes.id, {
+        signature_notes: "Authorized via NIRMAYA Clinician EMR",
+      });
 
-      setLastSignedHash(signedRx.signature_hash || "SHA256-DIGEST-VERIFIED");
+      setLastSignedHash(signedRx.signature_hash || null);
       setSigningSuccess(true);
-      setTimeout(() => setSigningSuccess(false), 5000);
-
       await fetchPatientPrescriptions();
-      if (onPrescriptionSigned) {
-        onPrescriptionSigned();
-      }
+      onPrescriptionSigned?.();
     } catch (err) {
-      console.error("Prescription authoring failed:", err);
+      setSubmitError(err instanceof Error ? err.message : "Failed to authorize & sign prescription.");
     } finally {
       setIsSubmitting(false);
     }
   };
```
