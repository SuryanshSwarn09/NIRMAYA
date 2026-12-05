# Codebase Technical Audit Report: src/app/lab/page.tsx

**Target File**: `frontend/src/app/lab/page.tsx`  
**Subsystem**: Frontend App Router / NABL Diagnostic Gateway & LOINC Report Builder  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/lab/page.tsx` (872 LOC) implements `DiagnosticLabPage`, featuring PDF cryptographic hashing via Web Crypto (`crypto.subtle.digest("SHA-256", ...)`), an interactive LOINC observation builder (`1558-6`, `2093-3`, `2085-9`, `13457-7`, `2571-8`, `4548-4`), a doctor requisitions queue, `DiagnosticOrderTracker`, a live FHIR `DiagnosticReport` JSON preview, and a recent ingestion ledger. Two S1 defects exist: `useAuth()` is invoked at line 42 but `user` is never checked or used to gate lab/admin access while `handleIngestPDF` merely toggles `setIsIngested(true)` in RAM without sending any API request or performing an RSA-PSS signature; and if `crypto.subtle.digest` fails (e.g., non-HTTPS HTTP contexts), the error handler silently sets `fileSha256` to a hardcoded static hash (`b7e31d42...`) and displays `"Verified"`.

### Architectural Topology & Flow
```text
  [ /lab ] ─▶ DiagnosticLabPage (user = useAuth() UNCHECKED)
                   │
                   ├─ Left Pane: PDF Dropzone ─▶ FileReader ─▶ crypto.subtle.digest("SHA-256")
                   │      └── on catch: silently falls back to hardcoded "b7e31d42..." hash!
                   │      └── on submit (handleIngestPDF): setIsIngested(true) ONLY (no API!)
                   │
                   └─ Right Pane (5 Tabs):
                         ├─ builder: 6 numeric LOINC inputs
                         ├─ orders: static state requisitions (ord-req-901, 902)
                         ├─ tracker: <DiagnosticOrderTracker isLabView />
                         ├─ fhir: live FHIR R4 DiagnosticReport preview
                         └─ ledger: hardcoded static lab dispatch rows
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useMemo`, `next/link`, 20 icons from `lucide-react` (11 unused).
- **Internal Imports**: `@/components/ui` (`Badge`, `Button`, `Card`, `CardTitle`, `CardDescription`), `@/components/common/NationalEmblem`, `@/context/AuthContext` (`useAuth`), `@/components/clinical` (`DiagnosticOrderTracker`).
- **Exposed Export**: `export default function DiagnosticLabPage()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **State, LOINC Observations & FHIR Assembly (lines 41–220)**:
   - Initializes hardcoded patient selection (`Arun Patel`), initial PDF hash, and 6 quantitative lab inputs (`fastingGlucose`, `totalCholesterol`, `hdlCholesterol`, `ldlCholesterol`, `triglycerides`, `hba1c`), dynamically assembling `fhirDiagnosticReport` matching NRCeS `DiagnosticReportLab`.
2. **Client Hashing, Mock Ingestion & Tab Views (lines 222–872)**:
   - Computes SHA-256 on uploaded files via `FileReader`, triggers client-only `setIsIngested(true)` on submit, and renders the 5 right-hand workspace tabs plus hardcoded commercial lab branding (`Apollo Diagnostics Central`, `HFR-DEL-91024`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Fail-Closed Cryptographic Hashing & Persisted Ingestion
- **Requirement**: Diagnostic PDF integrity verification must never fabricate a hardcoded SHA-256 digest when Web Crypto fails, and submitting a "Signed & Sealed" report must persist the report via authenticated backend endpoints rather than toggling local boolean state.
- **Implementation State**: Lines 251–253 substitute a static dummy hash on error, lines 261–264 set `isIngested` with zero network I/O, and lines 386 & 401–402 display `"RSA-PSS 4096-bit Signed"` / `"Dispatched to ABHA Health Locker"`.

### 2. Invariant: Diagnostic Portal Authorization & Commercial Neutrality
- **Requirement**: `/lab` must verify authenticated `lab` / `admin` role membership and resolve facility name/HFR ID from clinician/facility context instead of hardcoding `"Apollo Diagnostics Central"`.
- **Implementation State**: `user` from `useAuth()` is never checked, and `"Apollo Diagnostics Central"` / `HFR-DEL-91024` are embedded across lines 194, 284, and 388.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-LAB-F01` | **S1** | `[SEC]` | `lab/page.tsx:41-43,261-265,386-405` | Completely skips `isAuthenticated` / `lab` role enforcement despite calling `useAuth()`, and `handleIngestPDF` fakes backend ingestion and `"RSA-PSS 4096-bit Signed"` ABHA Health Locker dispatch via local `setIsIngested(true)` alone. |
| `FE-APP-LAB-F02` | **S1** | `[SEC]` | `lab/page.tsx:45-50,244-256,804-861` | Catch block on `crypto.subtle.digest` silently writes a static dummy SHA-256 hex string (`b7e31d42...`) as `"Verified"` tamper-seal; static citizen ABHA IDs and hashes are embedded directly in client code. |
| `FE-APP-LAB-F03` | **S2** | `[QUAL]` | `lab/page.tsx:57,194,236-260,551,597,620` | Hardcodes `"Apollo Diagnostics Central"` (`HFR-DEL-91024`); `handleFileChange` omits MIME/size validation and `FileReader.onerror`; numeric LOINC inputs emit `NaN` when cleared; Total Cholesterol/LDL/Triglyceride UI badges use 2-tier warnings instead of matching the 3-tier `high` logic inside `observations`. |
| `FE-APP-LAB-F04` | **S3** | `[QUAL]` | `lab/page.tsx:8-29,459` | Eleven unused `lucide-react` imports (`TestTube2`, `FileCheck`, `FileText`, `Activity`, `QrCode`, `AlertCircle`, `Hash`, `Download`, `Building2`, `RefreshCw`, `Inbox`) and invalid Tailwind spacing class `py-0.2`. |
| `FE-APP-LAB-F05` | **S4** | `[DOC]` | `lab/page.tsx:152-219,786` | Hardcodes static `"Payload Size: ~1.4 KB"` display instead of measuring serialized JSON byte length, and refreshes FHIR `lastUpdated`/`issued` on every memo recomputation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Enforce Lab Role Gate & Fail Closed on SHA-256 Web Crypto Errors (`FE-APP-LAB-F01`, `FE-APP-LAB-F02`, `FE-APP-LAB-F03`, `FE-APP-LAB-F04`)
```diff
--- a/frontend/src/app/lab/page.tsx
+++ b/frontend/src/app/lab/page.tsx
@@ -1,31 +1,22 @@
 "use client";
 
-import React, { useState, useMemo } from "react";
+import React, { useState, useMemo, useEffect } from "react";
 import Link from "next/link";
+import { useRouter } from "next/navigation";
 import { Button, Badge, Card, CardTitle, CardDescription } from "@/components/ui";
 import { NationalEmblem } from "@/components/common/NationalEmblem";
 import { useAuth } from "@/context/AuthContext";
 import {
-  TestTube2,
-  FileCheck,
   ShieldCheck,
   UploadCloud,
-  FileText,
   CheckCircle2,
-  Activity,
   Code,
-  QrCode,
-  AlertCircle,
-  Hash,
-  Download,
-  Building2,
   Fingerprint,
   Lock,
   Copy,
   Check,
-  RefreshCw,
-  Inbox,
   ArrowRight,
 } from "lucide-react";
 import { DiagnosticOrderTracker } from "@/components/clinical";
@@ -39,7 +30,19 @@ interface ObservationItem {
 }
 
 export default function DiagnosticLabPage() {
-  const { user } = useAuth();
+  const { user, isAuthenticated, isLoading } = useAuth();
+  const router = useRouter();
+  const isLabStaff =
+    isAuthenticated &&
+    Boolean(user && ["lab", "doctor", "admin"].includes(user.role.toLowerCase()));
+  const [hashError, setHashError] = useState<string | null>(null);
+
+  useEffect(() => {
+    if (!isLoading && !isLabStaff) {
+      router.replace("/login?next=/lab");
+    }
+  }, [isLoading, isLabStaff, router]);
+
+  if (isLoading || !isLabStaff) {
+    return null;
+  }
 
   // Patient & Document State
@@ -234,26 +237,33 @@ export default function DiagnosticLabPage() {
   // Cryptographic Stamping
   const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
     if (e.target.files && e.target.files[0]) {
       const file = e.target.files[0];
+      if (file.type !== "application/pdf" || file.size > 20 * 1024 * 1024) {
+        setHashError("Invalid diagnostic attachment: PDF under 20 MB required.");
+        return;
+      }
       setFileName(file.name);
       setIsHashing(true);
       setIsIngested(false);
+      setHashError(null);
 
       const reader = new FileReader();
+      reader.onerror = () => {
+        setFileSha256("");
+        setHashError("Failed to read PDF file for hashing.");
+        setIsHashing(false);
+      };
       reader.onload = async () => {
         try {
           const buffer = reader.result as ArrayBuffer;
           const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
           const hashArray = Array.from(new Uint8Array(hashBuffer));
           const hashHex = hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
           setFileSha256(hashHex);
         } catch {
-          setFileSha256("b7e31d4289cf0829a1b945112fa572183e20da85c962b1093f48a192e40938bb");
+          setFileSha256("");
+          setHashError("Web Crypto SHA-256 unavailable (requires HTTPS/localhost secure context).");
         } finally {
           setIsHashing(false);
         }
       };
       reader.readAsArrayBuffer(file);
     }
   };
```
