# Codebase Technical Audit Report: src/app/globals.css

**Target File**: `frontend/src/app/globals.css`  
**Subsystem**: Frontend App Router / Tailwind v4 Theme Tokens, UX4G Overrides & Accessibility Styles  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/globals.css` configures Tailwind CSS v4 `@theme` design tokens, `:root` CSS variables, official UX4G sovereign color overrides (`#0B4D8C` Ashoka Blue, `#F47920` Saffron, `#046A38` Green), fluid clamp typography utilities (`.display-xl`–`.display-sm`), and WCAG AAA accessibility styles (`.skip-to-content`, `.touch-target`, font-size classes, and `html.high-contrast`). Two CSS-architecture defects stand out: applying `filter: contrast(110%)` directly on `html.high-contrast` creates a new containing block on `<html>` that breaks `position: fixed` modals/overlays across browsers, and `--ux4g-font-family-base` references `--font-noto-sans` / `--font-noto-devanagari` variables that are never declared in `layout.tsx`.

### Architectural Topology & Flow
```text
  @import "tailwindcss";
       │
       ├─ @theme tokens (--color-primary, --font-sans, --shadow-cal-*)
       ├─ :root UX4G sovereign color & font overrides (!important)
       ├─ Display Typography & Shadow Utilities (.display-*, .cal-hairline)
       └─ WCAG AAA Accessibility Overrides:
             ├── :focus-visible (3px #0891b2 outline)
             ├── html.font-size-{small,normal,large,xl}
             ├── html.high-contrast (filter: contrast(110%) breaks fixed positioning!)
             └── .skip-to-content
```

### Imports and Exports
- **Imports**: `@import "tailwindcss";`.
- **Token/Class Exports**: Tailwind `@theme` CSS variables, `:root` custom properties, `.display-*`, `.cal-*`, `.animate-pulse-subtle`, `.touch-target*`, `.skip-to-content`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Tailwind v4 `@theme` & UX4G Color Map (lines 1–120)**:
   - Maps design tokens matching Cal.com layout geometry paired with Government of India UX4G palette overrides and universal `* { border-color: var(--border); }`.
2. **Display Typography & Utility Helpers (lines 122–181)**:
   - Defines clamped responsive headings (`.display-xl` through `.display-sm`), borders/shadows (`.cal-hairline`, `.cal-shadow-sm`, `.cal-shadow-md`), and `.animate-pulse-subtle`.
3. **Accessibility Layer (lines 182–288)**:
   - Sets `:focus-visible`, 44px/48px touch targets, root font-size scaling classes (`87.5%` to `125%`), High Contrast palette overrides, and a keyboard `.skip-to-content` link.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: `position: fixed` Modal Integrity Under Accessibility Modes
- **Requirement**: Enabling High Contrast mode (`html.high-contrast`) must preserve viewport-relative `position: fixed` positioning for clinical alerts, confirmation dialogs, and Break-The-Glass overlays.
- **Implementation State**: Line 250 sets `filter: contrast(110%)` on `html.high-contrast`, which promotes `<html>` into a CSS containing block for `fixed` descendants—causing fixed modals in long scrolled pages to anchor relative to the document rather than the viewport.

### 2. Invariant: Typography CSS Variable Wiring
- **Requirement**: Font stacks referenced in `:root` custom properties must correspond to loaded `@font-face` / `next/font` CSS variables.
- **Implementation State**: Line 105 references `var(--font-noto-sans)` and `var(--font-noto-devanagari)`, neither of which is injected by `layout.tsx` or any CSS `@font-face` block.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-CSS-F01` | **S2** | `[COMP]` | `globals.css:243-251` | Applying `filter: contrast(110%)` on `html.high-contrast` creates a new containing block that breaks `position: fixed` clinical modals/overlays on scrolled pages. |
| `FE-APP-CSS-F02` | **S2** | `[QUAL]` | `globals.css:105,187-191` | `--ux4g-font-family-base` references undeclared `--font-noto-sans` and `--font-noto-devanagari` variables (omitted in `layout.tsx`), and `:focus-visible` uses `!important` cyan overriding component brand focus rings. |
| `FE-APP-CSS-F03` | **S3** | `[QUAL]` | `globals.css:226-240,262-268` | Font-size line-height expansion omits `textarea`, `select`, `a`, and table cells; high-contrast selectors rely on hardcoded Tailwind hex substrings (`text-[#6b7280]`) missing `text-gray-500` classes. |
| `FE-APP-CSS-F04` | **S4** | `[DOC]` | `globals.css:58-106,270-288` | UX4G sovereign color scale and skip-to-content pattern follow standard WCAG 2.1 navigation structure; `.touch-target` utilities are opt-in per element. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Move Contrast Filter Off Root Element & Expand Accessible Line-Height/Contrast Selectors (`FE-APP-CSS-F01`, `FE-APP-CSS-F02`, `FE-APP-CSS-F03`)
```diff
--- a/frontend/src/app/globals.css
+++ b/frontend/src/app/globals.css
@@ -102,7 +102,7 @@
   --ux4g-ring-color-primary: #0b4d8c !important;
 
   /* Typography Font Overrides */
-  --ux4g-font-family-base: var(--font-noto-sans), var(--font-noto-devanagari), "Noto Sans", system-ui, sans-serif !important;
+  --ux4g-font-family-base: "Noto Sans", "Noto Sans Devanagari", system-ui, sans-serif !important;
 }
 
 * {
@@ -228,15 +228,19 @@ html.font-size-large p,
 html.font-size-large span,
 html.font-size-large button,
 html.font-size-large input,
-html.font-size-large label {
+html.font-size-large label,
+html.font-size-large select,
+html.font-size-large textarea {
   line-height: 1.6;
 }
 
 html.font-size-xl p,
 html.font-size-xl span,
 html.font-size-xl button,
 html.font-size-xl input,
-html.font-size-xl label {
+html.font-size-xl label,
+html.font-size-xl select,
+html.font-size-xl textarea {
   line-height: 1.7;
 }
 
@@ -247,7 +251,6 @@ html.high-contrast {
   --color-muted: #1f2937;
   --color-hairline: #000000;
   --border: #000000;
-  filter: contrast(110%);
 }
 
 html.high-contrast :focus-visible {
@@ -262,7 +265,9 @@ html.high-contrast .border {
 html.high-contrast [class*="text-[#6b7280]"],
 html.high-contrast [class*="text-[#4b5563]"],
 html.high-contrast [class*="text-[#374151]"],
+html.high-contrast [class*="text-gray-500"],
+html.high-contrast [class*="text-gray-600"],
 html.high-contrast .text-muted-foreground {
   color: #000000 !important;
   font-weight: 500;
```
