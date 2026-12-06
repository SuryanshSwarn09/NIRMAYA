# Codebase Technical Audit Report: .gsd/FRONTEND-AUDIT.md

**Target File**: `.gsd/FRONTEND-AUDIT.md`  
**Subsystem**: Phase 4 Docs / Phase 7 Visual File-by-File Remediation Audit  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.gsd/FRONTEND-AUDIT.md` (190 LOC) documents the Phase 7 visual audit covering global styles, layout shell components, UI primitives, and core Next.js routes, prescribing decoupling of the 8.37 MB `ux4g-web-components/styles.css` stylesheet. One **S2 codebase-accuracy & scope drift defect** exists:
1. **Stale Scope Count & Non-Existent Component Reference (`L5`, `L176`, `L185`)**: Header claims `"All 22 Visual Files Audited 1-by-1"` (`L5`, though item 22 covers two files and `frontend/src/` contains 120 modules across portals, clinical, and patient views), and `patient/page.tsx` remediation (`L176`) directs developers to preserve **`OfficialAbhaCard`**—a symbol/component that **does not exist in the codebase** (actual module is `DigitalAbhaCard`). Additionally, every heading link (`L12-185`) embeds machine-specific `file:///e:/nirmaya-side/...` paths.

Minor **S3** drift appears in token prescriptions (`L92` cites `bg-[#dc2626]` vs `#db372d` in `Button.tsx`; `L98` / `L116` specify `rounded-full` vs `rounded-[4px]` / `rounded-[8px]` in `Badge.tsx` / `NavPillGroup.tsx`).

### Architectural Topology & Flow
```text
  Phase 7 Audit ──▶ .gsd/FRONTEND-AUDIT.md (`L1-190`)
                       ├── Group A (`L33-72`): globals.css, layout.tsx, AppShell, AccessibilityBar, Navbar, Footer
                       ├── Group B (`L75-117`): Card, Button, Badge, Input, Alert, NavPillGroup
                       └── Group C (`L120-190`): Route pages + Gateway + ExpressOpdConsole
```

### Imports and Exports
- **Document Artifacts Referenced**: `globals.css`, `layout.tsx`, `layout/*`, `ui/*`, `app/{page,register,login,doctor,patient,fhir,admin,lab}/page.tsx`, `PatientPasswordlessAuthCard.tsx`, `UniversalNationalGatewayCard.tsx`, `ExpressOpdConsole.tsx`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **CSS Reset Diagnosis & 22-Item Prescription Catalogue (lines 1–190)**:
   - Documents how `:where(*)` reset rules broke Tailwind v4 utilities (`L14-27`) and enumerates component-by-component Tailwind class remediations across Groups A–C (`L33-190`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Verify Symbol Names, Token Parity & Portable Paths in Architectural Specs
- **Requirement**: Replace non-existent `OfficialAbhaCard` (`L176`) with `DigitalAbhaCard`, qualify `22 Visual Files` (`L5`) as `"23 core layout/route visual files (out of 120 frontend source files)"`, align token color/radius specs (`#db372d`, `rounded-[4px]`/`rounded-[8px]`) with `Button.tsx`/`Badge.tsx`/`NavPillGroup.tsx`, and use relative repo paths instead of `file:///e:/nirmaya-side/...`.
- **Implementation State**: `L176` cites non-existent `OfficialAbhaCard` and `L92-116` diverge from shipped Tailwind tokens.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `DOC-GSD-FEAU-F01` | **S2** | `[DOC]` | `.gsd/FRONTEND-AUDIT.md:5,12-185,176` | Cites non-existent `OfficialAbhaCard` (`L176`, actual symbol `DigitalAbhaCard`), overstates scope as `"All 22 Visual Files"` (`L5` vs 120 files in `frontend/src`), and embeds Windows `file:///e:/nirmaya-side/...` links. |
| `DOC-GSD-FEAU-F02` | **S3** | `[DOC]` | `.gsd/FRONTEND-AUDIT.md:92,98,116` | Token values drift slightly from actual UI primitives (`#dc2626` vs `#db372d` in `Button.tsx`; `rounded-full` vs `rounded-[4px]`/`rounded-[8px]` in `Badge.tsx`/`NavPillGroup.tsx`). |
| `DOC-GSD-FEAU-F03` | **S4** | `[DOC]` | `.gsd/FRONTEND-AUDIT.md:14-28,35-72` | Clear diagnosis of the 8.37 MB `ux4g-web-components/styles.css` `:where(*)` specificity reset and structured remediation checklist. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix Non-Existent Symbol Reference & Clarify Visual Audit Scope (`DOC-GSD-FEAU-F01`, `DOC-GSD-FEAU-F02`)
```diff
--- a/.gsd/FRONTEND-AUDIT.md
+++ b/.gsd/FRONTEND-AUDIT.md
@@ -2,7 +2,7 @@
 
 **Milestone:** Frontend Visual Audit & Layout Remediation (v1.3.1)  
 **Date:** 2026-11-08  
-**Scope:** `frontend/` directory (All 22 Visual Files Audited 1-by-1)  
+**Scope:** `frontend/src/` Core Layout, Primitive & Route Visual Subset (23 core files)  
 **Strategy:** Hybrid Clean Token Architecture (Decouple 8.3MB UX4G CSS Reset, preserve Sovereign Indian DPI identity)  
@@ -89,14 +89,14 @@
   - `secondary`: `bg-[#e8f1f9] text-[#0b4d8c] hover:bg-[#d0e4f5] border border-[#b9d5ee]`
   - `outline`: `bg-white text-[#0b4d8c] border border-[#0b4d8c] hover:bg-[#e8f1f9]`
-  - `danger`: `bg-[#dc2626] text-white hover:bg-[#b91c1c]`
+  - `danger`: `bg-[#db372d] text-white hover:bg-[#b3251e]`
 
 #### 9. [`frontend/src/components/ui/Badge.tsx`](file:///e:/nirmaya-side/frontend/src/components/ui/Badge.tsx)
 - **Role:** Status indicators for verified ABHA, HPR, LOINC, and clinical priority levels.
 - **Current Defect:**
   - `.ux4g-badge` reset removed vertical alignment and font weights.
-- **Remediation:** Restore clean pill badges: `inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold`.
+- **Remediation:** Restore clean pill badges: `inline-flex items-center px-2.5 py-0.5 rounded-[4px] border font-bold`.
@@ -173,7 +173,7 @@
 - **Current Defect:**
   - ABHA card container and prescription timeline cards lost distinct white canvas elevation.
-- **Remediation:** Restore `Card` borders and ensure `OfficialAbhaCard` has sharp holographic security borders.
+- **Remediation:** Restore `Card` borders and ensure `DigitalAbhaCard` has crisp security borders.
```
