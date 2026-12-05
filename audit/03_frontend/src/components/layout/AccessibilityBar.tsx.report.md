# Codebase Technical Audit Report: src/components/layout/AccessibilityBar.tsx

**Target File**: `frontend/src/components/layout/AccessibilityBar.tsx`  
**Subsystem**: Frontend Layout Components / GIGW 3.0 & WCAG 2.1 AA Accessibility Masthead  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/layout/AccessibilityBar.tsx` (333 LOC) renders NIRMAYA's top accessibility skip link, Tiranga stripe, Government of India / ABDM masthead, GIGW 3.0 assistive toolbar (English/Hindi locale switch, `A-`..`A++` text scaling, WCAG AAA high-contrast mode, bilingual Web Speech API audio readout, `tel:104` helpline), portal switcher, and simple-terms medical glossary toggle. It is cleanly engineered with zero `S0–S2` security or runtime issues (`aria-pressed` states across all toggles, explicit `type="button"`, `role="toolbar"`, `role="group"`). Only minor S3 accessibility/i18n polish items apply: role navigation `<Link>` elements (`L258-308`) convey active state via CSS classes without `aria-current="page"`, high-contrast active text (`L208`) is hardcoded in English instead of localized `t(...)`, and `/lab` route lacks a dedicated spoken readout branch (`L45-61`).

### Architectural Topology & Flow
```text
  AppShell ──▶ AccessibilityBar (`L22-332`)
                  ├── Skip link (`#main-content`) + GOI / NHA / ABDM masthead
                  ├── GIGW 3.0 Toolbar (`role="toolbar"`): locale, fontSize, highContrast, TTS, tel:104
                  └── Role Switcher (`L254-309`): /patient, /doctor, /lab, /admin + `Simple Terms` toggle
```

### Imports and Exports
- **External Imports**: `React`, `Link` (`next/link`), `usePathname` (`next/navigation`), `lucide-react` icons.
- **Internal Imports**: `useAccessibility`, `NationalEmblem`, `cn`.
- **Exposed Export**: `export function AccessibilityBar()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Spoken Readout & Assistive Masthead Toolbar (lines 22–248)**:
   - Reads `AccessibilityContext` state (`L24-37`), builds route-aware Hindi/English voice prompts (`handleToggleSpeech` `L40-64`), and renders skip-to-content (`L69`), Ashok Stambh emblem, and `aria-pressed` toolbar toggles (`L101-235`).
2. **Role Portal Links & Plain-Language Explainer Toggle (lines 250–333)**:
   - Highlights active portal links (`L258-308`) with minimum touch targets (`touch-target-48`) alongside `Simple Terms` toggle (`L313-327`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Native Screen-Reader Active-Route Semantics (`aria-current="page"`) & Route Parity
- **Requirement**: Active navigation links in `<nav>` (`L258-308`) should include `aria-current={pathname.startsWith(...) ? "page" : undefined}` so assistive technology announces the current portal cleanly, `/lab` should have a dedicated spoken summary (`L45-61`), and `highContrast` active copy (`L208`) should flow through `t(...)`.
- **Implementation State**: Visual active styling exists at `L262-304`, without `aria-current="page"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LAY-A11Y-F01` | **S3** | `[A11Y]` | `AccessibilityBar.tsx:45-61,208,258-308` | Active portal `<Link>` controls (`L258-308`) omit `aria-current="page"`; `handleToggleSpeech` (`L45-61`) lacks a dedicated `/lab` spoken summary; high-contrast active label (`L208`) bypasses `t(...)` translation in Hindi mode. |
| `FE-LAY-A11Y-F02` | **S4** | `[DOC]` | `AccessibilityBar.tsx:66-332` | Strong GIGW 3.0 compliance featuring explicit `type="button"`, `aria-pressed`, `role="toolbar"`, bilingual speech, and skip link landmarks. |

---

## Layer E: Unapplied Unified Diff Patches

*No S0–S2 defects identified; component clean apart from S3 `aria-current="page"` and `/lab` voice readout parity.*
