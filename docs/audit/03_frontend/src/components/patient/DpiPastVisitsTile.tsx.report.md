# Codebase Technical Audit Report: src/components/patient/DpiPastVisitsTile.tsx

**Target File**: `frontend/src/components/patient/DpiPastVisitsTile.tsx`  
**Subsystem**: Frontend Patient Components / DPI Tile 3 Past Consultations & Verifiable Reports  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/patient/DpiPastVisitsTile.tsx` (199 LOC) renders `"Tile 3: Past Consultations & Reports"` with category filters (`all`, `prescription`, `diagnostic`) and per-record downloads. One **S2 download-forgery & memory-leak defect** and minor **S3** accessibility/typing debt exist:
1. **Simulated Local JSON Download, Unrevoked Object URL & Fabricated Signature Seal (`L27-59`)**: `handleDownload` runs a 450ms `setTimeout` (`L30-58`) synthesizing a local `.json` Blob instead of fetching signed PDF/FHIR bundles, never revokes `URL.createObjectURL(file)` (`L52`), lacks unmount timeout cleanup, and backfills missing signatures with `item.digital_signature_seal || "SHA256:AUTHENTIC-RECORD"` (`L43`)—falsely stamping unsigned records as cryptographically authentic! In addition, `visits.filter(...)` (`L21`) throws if `visits` is nullish.

Minor **S3** debt includes unexported `DpiPastVisitsTileProps` (`L8`), missing `aria-pressed` on the 3 category filter pills (`L84-116`), and incomplete Hindi translations across card badges, empty states, and download CTAs (`L124-127`, `L142`, `L152`, `L185-189`).

### Architectural Topology & Flow
```text
  PatientPortal ──▶ DpiPastVisitsTile (`L13-199`)
                       ├── Filter pills (`L83-117`): all / prescription / diagnostic
                       ├── Feed list (`L121-196`): semantic <article> per CitizenVisitReportItem
                       └── handleDownload (`L27-59`): 450ms timeout -> Blob URL (unrevoked) + fallback SHA256 seal
```

### Imports and Exports
- **External Imports**: `React`, `useState`.
- **Internal Imports**: `CitizenVisitReportItem` (`@/lib/api`), `useAccessibility` (`@/context/AccessibilityContext`).
- **Exposed Exports**: `export const DpiPastVisitsTile` (`DpiPastVisitsTileProps` unexported).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Category Filtering & Synthetic Export (lines 13–60)**:
   - Maintains `filter` and `downloadingId` state (`L18-19`), filters `visits` by `item_type` (`L21-25`), and constructs a downloadable JSON file in `handleDownload` (`L27-59`).
2. **Accessible Tile Section & Record Cards (lines 61–199)**:
   - Renders a semantic `<section aria-labelledby="tile-visits-title">` header with bilingual filter tabs (`L83-117`) and an `<article>` list (`L130-194`) displaying encounter tags, plain-language diagnoses, facility names, signature pills, and download buttons.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Never Fabricate Cryptographic Seals on Unsigned Records & Revoke Object URLs
- **Requirement**: `digitalSignatureSeal` (`L43`) must remain `null` when `item.digital_signature_seal` is absent rather than substituting `"SHA256:AUTHENTIC-RECORD"`; `URL.revokeObjectURL(url)` (`L52`) must free Blob memory immediately after click; `setTimeout` (`L30`) needs unmount cleanup; and `(visits ?? [])` (`L21`) must prevent nullish crashes.
- **Implementation State**: `L43` injects `"SHA256:AUTHENTIC-RECORD"`, `L52` leaks object URLs, and `L21` assumes non-null `visits`.

### 2. Invariant: Exposed Toggle States, Null-Safe Filters & Exported Prop Types
- **Requirement**: Export `DpiPastVisitsTileProps` (`L8`) and attach `aria-pressed={filter === ...}` to the 3 filter buttons (`L84`, `L95`, `L106`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-PAT-DPVS-F01` | **S2** | `[CORR]` | `DpiPastVisitsTile.tsx:21,27-59` | `handleDownload` simulates export via uncleaned `setTimeout` (`L30`), leaks `URL.createObjectURL(file)` without `revokeObjectURL` (`L52`), and fabricates `"SHA256:AUTHENTIC-RECORD"` when `item.digital_signature_seal` is missing (`L43`); `visits.filter` (`L21`) lacks null guard. |
| `FE-PAT-DPVS-F02` | **S3** | `[A11Y]` | `DpiPastVisitsTile.tsx:8,84-116,124-189` | Unexported `DpiPastVisitsTileProps` (`L8`), missing `aria-pressed` on filter buttons (`L84-116`), and hardcoded English record/empty-state labels bypassing `t(...)`/`locale`. |
| `FE-PAT-DPVS-F03` | **S4** | `[DOC]` | `DpiPastVisitsTile.tsx:62-75,131,176-190` | Clean semantic `<section aria-labelledby>` + `<article>` markup and explicit `type="button"` controls. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Remove Fabricated Signature Seal, Revoke Blob URL, Guard `visits` & Add `aria-pressed` (`FE-PAT-DPVS-F01`, `FE-PAT-DPVS-F02`)
```diff
--- a/frontend/src/components/patient/DpiPastVisitsTile.tsx
+++ b/frontend/src/components/patient/DpiPastVisitsTile.tsx
@@ -5,11 +5,11 @@ import { CitizenVisitReportItem } from "@/lib/api";
 import { useAccessibility } from "@/context/AccessibilityContext";
 
 
-interface DpiPastVisitsTileProps {
+export interface DpiPastVisitsTileProps {
   visits: CitizenVisitReportItem[];
   patientName: string;
 }
@@ -18,7 +18,8 @@ export const DpiPastVisitsTile: React.FC<DpiPastVisitsTileProps> = ({
   const [filter, setFilter] = useState<"all" | "prescription" | "diagnostic">("all");
   const [downloadingId, setDownloadingId] = useState<string | null>(null);
+  const safeVisits = visits ?? [];
 
-  const filteredItems = visits.filter((item) => {
+  const filteredItems = safeVisits.filter((item) => {
     if (filter === "prescription") return item.item_type === "prescription";
     if (filter === "diagnostic") return item.item_type === "diagnostic_report";
     return true;
   });
@@ -40,21 +41,22 @@ export const DpiPastVisitsTile: React.FC<DpiPastVisitsTileProps> = ({
               facility: item.facility_name,
               diagnosis: item.plain_diagnosis,
               date: item.encounter_date,
-              digitalSignatureSeal: item.digital_signature_seal || "SHA256:AUTHENTIC-RECORD",
+              digitalSignatureSeal: item.digital_signature_seal || null,
               issuedAt: new Date().toISOString(),
             },
             null,
             2
           ),
         ],
         { type: "application/json" }
       );
-      element.href = URL.createObjectURL(file);
+      const objectUrl = URL.createObjectURL(file);
+      element.href = objectUrl;
       element.download = `${item.id}-clinical-summary.json`;
       document.body.appendChild(element);
       element.click();
       document.body.removeChild(element);
+      URL.revokeObjectURL(objectUrl);
       setDownloadingId(null);
     }, 450);
   };
@@ -83,30 +85,33 @@ export const DpiPastVisitsTile: React.FC<DpiPastVisitsTileProps> = ({
           <button
             type="button"
+            aria-pressed={filter === "all"}
             onClick={() => setFilter("all")}
             className={`rounded-md px-3 py-1 font-medium transition cursor-pointer ${
               filter === "all"
                 ? "bg-[#0b4d8c] text-white shadow-sm font-semibold"
                 : "text-gray-600 hover:text-[#0b4d8c]"
             }`}
           >
-            {locale === "hi" ? "सभी" : "All"} ({visits.length})
+            {locale === "hi" ? "सभी" : "All"} ({safeVisits.length})
           </button>
           <button
             type="button"
+            aria-pressed={filter === "prescription"}
             onClick={() => setFilter("prescription")}
             className={`rounded-md px-3 py-1 font-medium transition cursor-pointer ${
               filter === "prescription"
                 ? "bg-[#0b4d8c] text-white shadow-sm font-semibold"
                 : "text-gray-600 hover:text-[#0b4d8c]"
             }`}
           >
             {locale === "hi" ? "पर्चे" : "Prescriptions"}
           </button>
           <button
             type="button"
+            aria-pressed={filter === "diagnostic"}
             onClick={() => setFilter("diagnostic")}
             className={`rounded-md px-3 py-1 font-medium transition cursor-pointer ${
               filter === "diagnostic"
```
