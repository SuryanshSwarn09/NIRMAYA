# Codebase Technical Audit Report: .agents/skills/calcom-design-system/SKILL.md

**Target File**: `.agents/skills/calcom-design-system/SKILL.md`  
**Subsystem**: Phase 5 AI Skills / Cal.com Design System & NIRMAYA Token Translation Guide  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agents/skills/calcom-design-system/SKILL.md` (215 LOC) documents Cal.com-inspired color/typography tokens, radius/spacing scales, and NIRMAYA translation rules.

Cross-checking against the live frontend revealed **one S2 design-token & statutory drift defect (`L3, L8, L17, L30, L34-35, L49-67, L173, L182-183, L198, L206-214`)**:
- The skill mandates **`#111111` near-black primary CTAs**, **`Cal Sans` display font**, **`#101010` dark footer** linking repealed **`DISHA`**, lowercase `"nirmaya"` wordmark, and `"Launch Health Vault"` CTA.
- Yet the actual UX4G-themed codebase ([globals.css](file:///e:/nirmaya-side/frontend/src/app/globals.css#L4-L39), [layout.tsx](file:///e:/nirmaya-side/frontend/src/app/layout.tsx), [Footer.tsx](file:///e:/nirmaya-side/frontend/src/components/layout/Footer.tsx#L10-L51)) overrides `--color-primary` to **`#0b4d8c`**, never loads **`Cal Sans`** (using `Noto Sans` / `Inter` instead), and renders a **`#051c33` GIGW 3.0 footer** under **ABDM / DPDP Act 2023** rather than `DISHA`.

**S3** notes `@hpr.abdm` example phrasing (`L194`) and absence of a matching `.agent/skills/calcom-design-system/` copy.

### Architectural Topology & Flow
```text
  .agents/skills/calcom-design-system/SKILL.md (`L1-215`)
    ├── Mandates: #111111 CTA, Cal Sans font, #101010 footer + DISHA
    └── Actual UI (globals.css/Footer.tsx): #0b4d8c primary, Noto Sans/Inter, #051c33 GIGW footer
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–215)**:
   - Defines base Cal.com palette/typography/radius YAML tokens (`L12-151`), button/nav-pill/card/footer blueprints (`L155-174`), NIRMAYA portal mapping (`L177-199`), and Do/Don't guardrails (`L202-215`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Script Path & Token Consistency
- **Requirement**: AI UI skill translation instructions for NIRMAYA must match the active UX4G Sovereign theme tokens and current Indian statutory frameworks (DPDP Act 2023, not DISHA).
- **Implementation State**: Verified via full file inspection, cross-root parity checks, live frontend theme inspection, and RFC 4180 Python `csv.reader`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-CAL-01-F01` | **S2** | `[SKL]` | `.agents/skills/calcom-design-system/SKILL.md:3,8,17,30,49,173,182-183,198,205-214` | NIRMAYA translation rules prescribe superseded pre-UX4G `#111111` primary CTAs, unloaded `Cal Sans` font (`Cal Sans=False` across `globals.css`/`layout.tsx`/`page.tsx`/`Footer.tsx`), `#101010` footer, and deprecated `DISHA` link (`L198`) instead of active `#0b4d8c` / `#051c33` GIGW 3.0 + DPDP Act 2023 tokens. |
| `SKL-CAL-01-F02` | **S3** | `[SKL]` | `.agents/skills/calcom-design-system/SKILL.md:194` | Formats HPR clinician ID as `@hpr.abdm` handle (`L194`) despite numeric `XX-XXXX-XXXX-XXXX` HPR format, and has no sibling `.agent/skills/calcom-design-system/` directory. |
| `SKL-CAL-01-F03` | **S4** | `[SKL]` | `.agents/skills/calcom-design-system/SKILL.md:128-171,192-196` | Clear `rounded-md`/`rounded-xl` surface rhythm and authentic in-card product chrome pattern replacing stock illustrations. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Reconcile NIRMAYA UX4G Primary/Footer Tokens, Typography Fallback, and DPDP Act 2023 Link (`SKL-CAL-01-F01`)
```diff
--- a/.agents/skills/calcom-design-system/SKILL.md
+++ b/.agents/skills/calcom-design-system/SKILL.md
@@ -2,3 +2,3 @@
 name: calcom-design-system
-description: Cal.com-inspired clean modern SaaS design system for NIRMAYA. Covers color tokens (white canvas, #111111 primary, #f5f5f5 cards, #101010 dark footer), Cal Sans & Inter typography, 8px/12px/16px radius hierarchy, nav-pill-groups, and product UI fragments embedded directly inside cards.
+description: Cal.com-inspired structural design system with NIRMAYA UX4G overrides (#ffffff canvas, #0b4d8c primary CTA, #f5f5f5 cards, #051c33 GIGW footer, Noto Sans/Inter typography, 8px/12px/16px radius hierarchy, nav-pill-groups, and live clinical UI fragments).
 ---
@@ -178,7 +178,7 @@
 
-When styling the NIRMAYA frontend (Next.js 15 + Tailwind CSS):
+When styling the NIRMAYA frontend (Next.js 15 + Tailwind v4 with UX4G overrides in `globals.css`):
 
 1. **Header & Brand:**
-   - Wordmark: "nirmaya" with lowercase geometric Cal Sans weight 600, paired with an interoperability badge pill (`#f8f9fa`).
-   - Top-right CTA: "Launch Health Vault" (`button-primary` in `#111111`).
+   - Wordmark: uppercase `NIRMAYA` with `Noto Sans` / `Inter` font stack (`Cal Sans` not bundled), paired with ABDM/GIGW compliance badge pills.
+   - Top-right CTA: sovereign UX4G `--color-primary` (`#0b4d8c`, `#083c6f` active).
 2. **Hero Band:**
@@ -197,3 +197,3 @@
 5. **Footer:**
-   - `#101010` dark navy/black background closing the portal, with links to Standards (HL7 FHIR R4, ABDM, DISHA), API Documentation, and GitBook journey log.
+   - `#051c33` GIGW sovereign navy footer with tricolor top accent (`#ff671f` / `#ffffff` / `#046a38`) closing the portal, linking Standards (HL7 FHIR R4, ABDM M1–M3, DPDP Act 2023), API Documentation, and GitBook journey log.
 
@@ -204,5 +204,5 @@
 ### Do
-- Reserve `#111111` for primary CTAs and display type.
-- Use Cal Sans (or Inter 600 with negative tracking `-0.04em`) for display headlines.
-- Maintain strict alternating rhythm: White canvas → `#f5f5f5` feature cards → White product-mockup cards → `#101010` dark footer.
+- Reserve `#0b4d8c` (`--color-primary`) for UX4G primary CTAs and `#171717` (`--color-ink`) for high-contrast display headings.
+- Use `Noto Sans` / `Inter` 600 with tight display tracking (`-0.04em`) matching `globals.css` (`--font-sans`).
+- Maintain strict alternating rhythm: White canvas → `#f5f5f5` cards → White product-mockup cards → `#051c33` GIGW footer.
 - Keep border radii disciplined: `8px` for buttons/inputs, `12px` for cards, `16px` for hero mockup container, `9999px` for pills.
@@ -212,3 +212,3 @@
 - Don't use heavy gradient fills or glassmorphism blurs.
-- Don't use bright accent colors on primary buttons (keep buttons near-black `#111111`).
+- Don't use unapproved decorative neon accents on primary CTAs (keep primary buttons `#0b4d8c`).
 - Don't put dark cards anywhere except the footer and the featured highlight card.
```
