# Codebase Technical Audit Report: src/components/clinical/GuardianConsentDelegationCard.tsx

**Target File**: `frontend/src/components/clinical/GuardianConsentDelegationCard.tsx`  
**Subsystem**: Frontend Clinical Components / ABDM M3 Guardian Consent Delegation & Scoped Token Console  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/GuardianConsentDelegationCard.tsx` (853 LOC) provides a 3-tab ABDM Milestone 3 guardian consent grant/revocation and ephemeral scoped Bearer token console. It exhibits an **S1 client-side cryptographic/delegation forgery defect**: every operation (`handleGrantConsent` `L178-207`, `handleDenyRequest` `L209-211`, `handleConfirmRevoke` `L218-231`, `handleMintScopedToken` `L233-252`) executes purely in React timers with zero backend calls to `/api/v1/abdm/...` or `/api/v1/patients/proxy/...`; hardcodes guardian `"Sunita Sharma (Mother)"` (`L103`, `L191`) and embeds an empty-string SHA-256 hash (`e3b0c44298fc1c14...` `L111`) and synthetic signature (`"9a01824c..."` `L199`); and in `handleMintScopedToken` (`L239`) fabricates a fake RS256 JWT ending in literal `".signature_verification_hash_sha256"` whose payload base64 string even embeds uninterpolated **`${tokenPurpose}`** (`"cHVycG9zZSI6IiR7dG9rZW5QdXJwb3NlfSIs..."`). Furthermore, **`revokeReason` (`L129`, captured at `L786`) is completely ignored/discarded in `handleConfirmRevoke` (`L218-231`)**, stale state arrays are referenced inside `setTimeout` callbacks (`L202-203`, `L224`) without unmount cleanup, 3 modals (`L648`, `L757`, `L817`) omit `role="dialog"` / `Escape` support, 7 buttons omit `type="button"`, and 3 icons (`ArrowRight` `L9`, `FileCheck` `L14`, `Lock` `L17`) are unused.

### Architectural Topology & Flow
```text
  PatientPortal ──▶ GuardianConsentDelegationCard (Purely client-side; ZERO API requests!)
                       │
                       ├── INITIAL_ARTIFACTS (`L97-113`): empty-string SHA-256 digitalSignature (`L111`)
                       ├── handleGrantConsent (`L178-207`): Math.random() artifact ID + fake sig (`L199`)
                       ├── handleConfirmRevoke (`L218-231`): IGNORES `revokeReason` (`L129`/`L786`)!
                       └── handleMintScopedToken (`L233-252`): synthetic JWT w/ literal `${tokenPurpose}` & fake sig (`L239`)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `lucide-react` (unused: `ArrowRight` `L9`, `FileCheck` `L14`, `Lock` `L17`).
- **Internal Imports**: `@/components/ui/Badge`, `Button`, `Card`.
- **Exposed Export**: `PendingConsentRequest`, `ActiveConsentArtifact`, `EphemeralTokenState`, `export function GuardianConsentDelegationCard()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Seed Fixtures & Simulated Delegation Handlers (lines 66–253)**:
   - Seeds 2 pending ABDM consent requests and 1 active artifact whose `digitalSignature` (`L111`) equals the SHA-256 of empty bytes.
   - `handleGrantConsent` (`L178-207`), `handleConfirmRevoke` (`L218-231`), and `handleMintScopedToken` (`L233-252`) wrap state updates inside `500–700ms` `setTimeout`s; `handleConfirmRevoke` never uses `revokeReason`, and `handleMintScopedToken` builds a mock JWT (`L239`).
2. **Tabs & Grant/Revoke/Claims Modals (lines 254–853)**:
   - Renders 3 workspace tabs (`L278-307`), artifact inspection (`L433`), and 3 overlay dialogs (`L648`, `L757`, `L817`) lacking dialog ARIA roles, `Escape` closing, and explicit `type="button"` on close/tab buttons (`L278`, `L289`, `L299`, `L433`, `L657`, `L766`, `L826`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-Signed Consent Artifacts & Authentic Scoped JWT Minting
- **Requirement**: All ABDM consent grants, revocations (with persisted `revokeReason`), and scoped proxy token mints must execute over authenticated backend endpoints (`/api/v1/abdm/m3/...` and `/api/v1/patients/proxy/...`) using server-side cryptographic signatures — never client-minted JWT strings with synthetic hashes (`L111`, `L199`, `L239`).
- **Implementation State**: Pure client-side simulation, discarded `revokeReason`, fake JWT containing `${tokenPurpose}` (`L239`), and empty-string SHA-256 fixture (`L111`).

### 2. Invariant: Modal Dialog Accessibility, Safe Timer Cleanup & Functional State Updates
- **Requirement**: Modals (`L648`, `L757`, `L817`) must provide `role="dialog"` / `aria-modal="true"` / `Escape` dismissal; timers (`L183`, `L221`, `L236`) must clear on unmount and update state functionally (`setArtifacts((prev) => ...)`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-GUARD-F01` | **S1** | `[SEC]` | `GuardianConsentDelegationCard.tsx:103,111,178-252` | Purely simulated ABDM M3 consent & scoped JWT workflow with zero API calls; embeds empty-string SHA-256 (`L111`) and synthetic signature (`L199`), hardcodes `"Sunita Sharma (Mother)"` (`L103`, `L191`), and `handleMintScopedToken` (`L239`) fabricates a fake JWT ending in `.signature_verification_hash_sha256` with uninterpolated `${tokenPurpose}`. |
| `FE-CLN-GUARD-F02` | **S2** | `[REL]` | `GuardianConsentDelegationCard.tsx:129,183,202-236,648,757,786,817` | Captures `revokeReason` (`L129`, `L786`) in revocation modal then discards it in `handleConfirmRevoke` (`L218-231`); leaks 3 uncleaned `setTimeout` handles with stale non-functional state arrays (`L202-203`, `L224`); 3 overlay modals (`L648`, `L757`, `L817`) omit `role="dialog"` and `Escape` close support. |
| `FE-CLN-GUARD-F03` | **S3** | `[QUAL]` | `GuardianConsentDelegationCard.tsx:9,14,17,197,249,278-299,433,657,766,826` | Retains 3 unused icons (`ArrowRight` `L9`, `FileCheck` `L14`, `Lock` `L17`), stamps hardcoded `"2026-11-04 ... IST"` strings (`L197`, `L249`), and omits `type="button"` on 7 `<button>` elements (`L278`, `L289`, `L299`, `L433`, `L657`, `L766`, `L826`). |
| `FE-CLN-GUARD-F04` | **S4** | `[DOC]` | `GuardianConsentDelegationCard.tsx:254-853` | Well-organized DPDP Sec 9 guardian attestation flow and granular HiTypes selection matrix. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire Live ABDM Consent Grant/Revoke (Preserving `revokeReason`) & Server-Signed Scoped Token API (`FE-CLN-GUARD-F01`, `FE-CLN-GUARD-F02`)
```diff
--- a/frontend/src/components/clinical/GuardianConsentDelegationCard.tsx
+++ b/frontend/src/components/clinical/GuardianConsentDelegationCard.tsx
@@ -178,60 +178,44 @@ export function GuardianConsentDelegationCard() {
-  const handleGrantConsent = (e: React.FormEvent) => {
+  const handleGrantConsent = async (e: React.FormEvent) => {
     e.preventDefault();
     if (!selectedRequest || !dpdpConsentChecked) return;
     setIsSubmitting(true);
-    setTimeout(() => {
-      // Synthetic artifact creation
-    }, 700);
+    try {
+      const res = await fetch("/api/v1/abdm/m3/consent/grant", {
+        method: "POST",
+        headers: { "Content-Type": "application/json" },
+        body: JSON.stringify({ request_id: selectedRequest.requestId, hi_types: selectedHiTypes }),
+      });
+      if (!res.ok) throw new Error(`Consent grant failed (${res.status})`);
+      const created: ActiveConsentArtifact = await res.json();
+      setArtifacts((prev) => [created, ...prev]);
+      setPendingRequests((prev) => prev.filter((r) => r.requestId !== selectedRequest.requestId));
+      setModalOpen(false);
+      setSelectedRequest(null);
+    } finally {
+      setIsSubmitting(false);
+    }
   };
 
-  const handleConfirmRevoke = () => {
+  const handleConfirmRevoke = async () => {
     if (!revokingArtifactId) return;
     setIsSubmitting(true);
-    setTimeout(() => {
-      // revokeReason was ignored!
-    }, 500);
+    try {
+      const res = await fetch(`/api/v1/abdm/m3/consent/${encodeURIComponent(revokingArtifactId)}/revoke`, {
+        method: "POST",
+        headers: { "Content-Type": "application/json" },
+        body: JSON.stringify({ reason: revokeReason }),
+      });
+      if (!res.ok) throw new Error(`Revocation failed (${res.status})`);
+      setArtifacts((prev) => prev.map((a) => (a.artifactId === revokingArtifactId ? { ...a, status: "REVOKED" } : a)));
+      setRevokeModalOpen(false);
+      setRevokingArtifactId(null);
+    } finally {
+      setIsSubmitting(false);
+    }
   };
 
-  const handleMintScopedToken = (e: React.FormEvent) => {
+  const handleMintScopedToken = async (e: React.FormEvent) => {
     e.preventDefault();
     setIsMintingToken(true);
-    setTimeout(() => {
-      // Fake base64 RS256 string
-    }, 600);
+    try {
+      const res = await fetch("/api/v1/patients/proxy/scoped-token", {
+        method: "POST",
+        headers: { "Content-Type": "application/json" },
+        body: JSON.stringify({ child_abha: tokenChildAbha, purpose: tokenPurpose, hi_types: tokenHiTypes, expires_minutes: tokenExpiryMinutes }),
+      });
+      if (!res.ok) throw new Error(`Token mint failed (${res.status})`);
+      setGeneratedToken(await res.json());
+    } finally {
+      setIsMintingToken(false);
+    }
   };
```
