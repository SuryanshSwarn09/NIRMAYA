# Codebase Technical Audit Report: src/components/clinical/HprOnboardingCard.tsx

**Target File**: `frontend/src/components/clinical/HprOnboardingCard.tsx`  
**Subsystem**: Frontend Clinical Components / Healthcare Professional Registry (HPR) Onboarding Card  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/HprOnboardingCard.tsx` (308 LOC) collects state medical council credentials and registers a clinician's `@hpr.abdm` handle via `/api/v1/abdm/m1/hpr/onboard`. It exhibits an **S1 regulatory-attestation spoofing defect**: inside `handleOnboard` (`L68-113`), the `catch` handler (`L104-110`) catches **every** error—including server HTTP 4xx/5xx validation or authorization rejections thrown at `L96-98`—and unconditionally transitions the component to verified state (`setHprId(fullHprAddress)`, exits editing mode, sets `"Doctor credentials registered ... (Simulated)."`, and calls `onOnboarded?.(fullHprAddress)`), causing invalid/rejected clinicians to display `"HPR Verified"` / `"NHA Active"` badges (`L128-130`, `L172`). Default props also embed fallback clinician credentials (`"Dr. Ananya Sharma"`, `"ananya.sharma@hpr.abdm"`, `"DMC-2015-8839"` at `L49-52`, `L62`), `catch` uses `err: any` (`L104`), and 4 icons (`Stethoscope` `L9`, `Building2` `L10`, `ChevronDown` `L13`, `ExternalLink` `L14`) are unused.

### Architectural Topology & Flow
```text
  DoctorConsole ──▶ HprOnboardingCard (defaults: Dr. Ananya Sharma / ananya.sharma@hpr.abdm)
                       │
                       └── handleOnboard (`L68-113`):
                              POST /api/v1/abdm/m1/hpr/onboard
                                └── catch (err: any) (`L104-110`):
                                       Sets hprId + calls onOnboarded(fullHprAddress) ANYWAY!
                                       -> displays "HPR Verified" / "NHA Active" despite backend rejection!
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `Stethoscope` `L9`, `Building2` `L10`, `ChevronDown` `L13`, `ExternalLink` `L14`).
- **Internal Imports**: `@/components/ui` (`Card`, `CardTitle`, `CardDescription`, `Badge`, `Button`).
- **Exposed Export**: `HprOnboardingCardProps`, `export function HprOnboardingCard(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Default Practitioner Props & Submit Flow (lines 47–113)**:
   - Pre-fills `doctorName = "Dr. Ananya Sharma"`, `initialHprId = "ananya.sharma@hpr.abdm"`, and `"DMC-2015-8839"`, then posts to `/api/v1/abdm/m1/hpr/onboard` inside `handleOnboard` (`L68-113`), falling back inside `catch` (`L104-110`) to accepting the entered `@hpr.abdm` handle anyway.
2. **Verified Status & Registration Form Views (lines 115–307)**:
   - Renders status alerts, verified practitioner summary card, and registration form with explicit `type="button"` / `type="submit"` attributes.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Practitioner Registry Attestation
- **Requirement**: Healthcare Professional Registry verification must fail closed: if `/api/v1/abdm/m1/hpr/onboard` rejects a registration number or fails due to network/auth error (`L96-98`, `L104-110`), `handleOnboard` must populate `errorMsg`, keep the form open, and **never** set `hprId` or invoke `onOnboarded`.
- **Implementation State**: `catch (err: any)` (`L104-110`) ignores server failure, mutates `hprId`, and fires `onOnboarded`.

### 2. Invariant: Clean Typing, Unused Import Removal & Empty Production Defaults
- **Requirement**: Remove `err: any` (`L104`), prune 4 unused icons (`L9-14`), and avoid defaulting clinician identity to `"Dr. Ananya Sharma"` / `"ananya.sharma@hpr.abdm"` (`L49-52`, `L62`) when `initialHprId` should represent unregistered state (`null` / `""`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-HPR-F01` | **S1** | `[SEC]` | `HprOnboardingCard.tsx:49-52,62,96-110,128-130,172` | `handleOnboard` `catch` (`L104-110`) overrides any server 4xx/5xx validation rejection or network failure (`L96-98`), marking the clinician `"HPR Verified"` / `"NHA Active"` (`L128-130`, `L172`) and invoking `onOnboarded`; also ships hardcoded default `"Dr. Ananya Sharma"` / `"ananya.sharma@hpr.abdm"` / `"DMC-2015-8839"` (`L49-52`, `L62`). |
| `FE-CLN-HPR-F02` | **S3** | `[QUAL]` | `HprOnboardingCard.tsx:9-10,13-14,104` | Retains 4 unused Lucide icon imports (`Stethoscope` `L9`, `Building2` `L10`, `ChevronDown` `L13`, `ExternalLink` `L14`) and types catch clause as `err: any` (`L104`). |
| `FE-CLN-HPR-F03` | **S4** | `[DOC]` | `HprOnboardingCard.tsx:115-307` | Clean verified-vs-edit state transition with proper `type="button"` / `type="submit"` controls and inline error alert slot. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fail Closed on HPR Onboarding Rejection & Remove `err: any` / Unused Icons (`FE-CLN-HPR-F01`, `FE-CLN-HPR-F02`)
```diff
--- a/frontend/src/components/clinical/HprOnboardingCard.tsx
+++ b/frontend/src/components/clinical/HprOnboardingCard.tsx
@@ -6,15 +6,11 @@ import {
   CheckCircle2,
   AlertCircle,
   RefreshCw,
-  Stethoscope,
-  Building2,
   Award,
   AtSign,
-  ChevronDown,
-  ExternalLink,
   Check
 } from "lucide-react";
@@ -47,12 +43,12 @@ const SPECIALTY_OPTIONS = [
 export function HprOnboardingCard({
   doctorId,
-  doctorName = "Dr. Ananya Sharma",
-  initialHprId = "ananya.sharma@hpr.abdm",
+  doctorName = "Clinician Profile",
+  initialHprId = null,
   initialCouncilName = "Delhi Medical Council (DMC)",
-  initialRegistrationNumber = "DMC-2015-8839",
+  initialRegistrationNumber = "",
   className = "",
   onOnboarded,
 }: HprOnboardingCardProps) {
@@ -59,7 +55,7 @@ export function HprOnboardingCard({
   const [username, setUsername] = useState(
-    initialHprId ? initialHprId.replace(/@hpr\.abdm$/, "") : "ananya.sharma"
+    initialHprId ? initialHprId.replace(/@hpr\.abdm$/, "") : ""
   );
@@ -100,12 +96,8 @@ export function HprOnboardingCard({
       setHprId(data.data.hpr_id);
       setIsEditing(false);
       setSuccessMsg("Doctor credentials registered in ABDM Healthcare Professional Registry.");
       onOnboarded?.(data.data.hpr_id);
-    } catch (err: any) {
-      // Local simulated fallback
-      setHprId(fullHprAddress);
-      setIsEditing(false);
-      setSuccessMsg("Doctor credentials registered in ABDM Healthcare Professional Registry (Simulated).");
-      onOnboarded?.(fullHprAddress);
+    } catch (err: unknown) {
+      setErrorMsg(err instanceof Error ? err.message : "Failed to verify and register HPR credentials.");
     } finally {
       setLoading(false);
     }
```
