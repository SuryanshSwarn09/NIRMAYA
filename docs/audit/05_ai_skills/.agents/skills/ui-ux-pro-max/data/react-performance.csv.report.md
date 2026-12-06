# Codebase Technical Audit Report: .agents/skills/ui-ux-pro-max/data/react-performance.csv

**Target File**: `.agents/skills/ui-ux-pro-max/data/react-performance.csv`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max React/Next.js Performance Dataset (.agents mirror)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agents/skills/ui-ux-pro-max/data/react-performance.csv` (45 LOC, 44 guidelines, 11 valid CSV columns/row, byte-identical to `.agent/` copy) documents async waterfall, bundle size, RSC, rerender, and JS perf optimizations.

Inspection confirms the **same S2 invalid JSX snippet defect (`L26, L28`)**: `Code Example Good` / `Code Example Bad` emit HTML `class=` attributes (`<div class='animate-spin'>`, `<div class='animate-pulse' />`) rather than React JSX `className=`. **S3** notes `<Activity>` (`L31` React 19 canary) and missing trailing `lucid` vs barrel caveats (`L7`) alongside `.agent/` duplication.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ .../data/react-performance.csv (`L1-45`)
                        └── Defect (`L26, L28`): Invalid HTML 'class=' inside React JSX snippets
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–45)**:
   - Catalogs 44 React/Next.js performance guidelines spanning `Promise.all` (`L3`), direct imports (`L7`), `next/dynamic` (`L8`), `React.cache` (`L12`), functional `setState` (`L23`), and `toSorted()` (`L43`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Script Path & Token Consistency
- **Requirement**: React/Next.js JSX code snippets must use valid `className=` attributes.
- **Implementation State**: Verified via full file inspection, cross-root parity checks, live frontend theme inspection, and RFC 4180 Python `csv.reader`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX2-RPF-F01` | **S2** | `[SKL]` | `.agents/skills/ui-ux-pro-max/data/react-performance.csv:26,28` | Rows `25` (`L26`) and `27` (`L28`) use invalid React JSX attribute `class='...'` instead of `className='...'` in TypeScript/React code examples. |
| `SKL-UUX2-RPF-F02` | **S3** | `[SKL]` | `.agents/skills/ui-ux-pro-max/data/react-performance.csv:7,31` | Direct `lucide-react/dist/esm/icons/check` deep import (`L7`) requires bundler/package-exports check, `L31` uses experimental `<Activity>`, and duplicates `.agent/skills/`. |
| `SKL-UUX2-RPF-F03` | **S4** | `[SKL]` | `.agents/skills/ui-ux-pro-max/data/react-performance.csv:1-25,27,29-45` | Schema-valid (`45` lines x `11` columns) with practical waterfall, RSC serialization (`L14`), and Map/Set lookup advice. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace Invalid HTML `class=` with `className=` in React Snippets (`L26, L28`) (`SKL-UUX2-RPF-F01`)
```diff
--- a/.agents/skills/ui-ux-pro-max/data/react-performance.csv
+++ b/.agents/skills/ui-ux-pro-max/data/react-performance.csv
@@ -25,5 +25,5 @@
 24,Rerender,Transitions,starttransition non-urgent,React/Next.js,Mark frequent non-urgent state updates as transitions,Use startTransition for non-urgent updates,Block UI on every state change,"startTransition(() => setScrollY(window.scrollY))","setScrollY(window.scrollY) // blocks on every scroll",Medium
-25,Rendering,SVG Animation Wrapper,svg animation wrapper div,React/Next.js,Wrap SVG in div and animate wrapper for hardware acceleration,Animate div wrapper around SVG,Animate SVG element directly,"<div class='animate-spin'><svg>...</svg></div>","<svg class='animate-spin'>...</svg>",Low
+25,Rendering,SVG Animation Wrapper,svg animation wrapper div,React/Next.js,Wrap SVG in div and animate wrapper for hardware acceleration,Animate div wrapper around SVG,Animate SVG element directly,"<div className='animate-spin'><svg>...</svg></div>","<svg className='animate-spin'>...</svg>",Low
 26,Rendering,Content Visibility,content-visibility auto,React/Next.js,Apply content-visibility: auto to defer off-screen rendering,Use content-visibility for long lists,Render all list items immediately,".item { content-visibility: auto; contain-intrinsic-size: 0 80px }","Render 1000 items without optimization",High
-27,Rendering,Hoist Static JSX,hoist static jsx element,React/Next.js,Extract static JSX outside components to avoid re-creation,Hoist static elements to module scope,Create static elements inside components,"const skeleton = <div class='animate-pulse' />; function C() { return skeleton }","function C() { return <div class='animate-pulse' /> }",Low
+27,Rendering,Hoist Static JSX,hoist static jsx element,React/Next.js,Extract static JSX outside components to avoid re-creation,Hoist static elements to module scope,Create static elements inside components,"const skeleton = <div className='animate-pulse' />; function C() { return skeleton }","function C() { return <div className='animate-pulse' /> }",Low
 28,Rendering,Hydration No Flicker,hydration mismatch flicker,React/Next.js,Use inline script to set client-only data before hydration,Inject sync script for client-only values,Use useEffect causing flash,"<script dangerouslySetInnerHTML={{ __html: 'el.className = localStorage.theme' }} />","useEffect(() => setTheme(localStorage.theme), []) // flickers",Medium
```
