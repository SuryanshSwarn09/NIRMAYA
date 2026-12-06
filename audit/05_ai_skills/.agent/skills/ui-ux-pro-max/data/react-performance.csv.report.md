# Codebase Technical Audit Report: .agent/skills/ui-ux-pro-max/data/react-performance.csv

**Target File**: `.agent/skills/ui-ux-pro-max/data/react-performance.csv`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max React & Next.js Performance Dataset  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agent/skills/ui-ux-pro-max/data/react-performance.csv` (45 LOC, 44 guidelines, 11 valid CSV columns/row) documents React/Next.js performance optimizations.

One **S2 React JSX code-example defect** exists (`L26, L28, L31`): rows `25` (`L26`) and `27` (`L28`) print invalid React JSX using HTML `class=` instead of `className=` inside the `Code Example Good` column (`"<div class='animate-spin'>..."`, `"const skeleton = <div class='animate-pulse' />;"`), and row `30` (`L31`) recommends `<Activity>` (experimental canary React feature not available in stable React `19.1.0` used by `frontend/package.json`) without canary caveat.

**S3** notes references to uninstalled packages (`better-all`, `@vercel/analytics/react`, `swr`, `LRUCache` `L4, L9, L13, L17`).

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ .../data/react-performance.csv (`L1-45`)
                        ├── Rules 1–44 (`L2-45`): Async, Bundle, Server, Rerender, Rendering
                        └── Defect (`L26,28,31`): JSX class= attribute + experimental <Activity>
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–45)**:
   - Covers async waterfall avoidance (`L2-6`), bundle tree-shaking (`L7-11`), RSC caching (`L12-16`), client SWR/rerender rules (`L17-25`), DOM rendering (`L26-31`), and JS hot-path loops (`L32-45`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Script Path & Reference Consistency
- **Requirement**: React JSX `Code Example Good` strings must use valid `className=` attributes.
- **Implementation State**: Verified via full file inspection and RFC 4180 Python `csv.reader` column-count & filesystem path checks.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX-RPF-F01` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/data/react-performance.csv:26,28,31` | `Code Example Good` JSX snippets on `L26` and `L28` use invalid HTML `class=` instead of `className=`, and `L31` presents unshipped experimental `<Activity>` without stability caveat. |
| `SKL-UUX-RPF-F02` | **S3** | `[SKL]` | `.agent/skills/ui-ux-pro-max/data/react-performance.csv:4,9,13,17` | References third-party packages (`better-all`, `@vercel/analytics`, `swr`, `lru-cache`) not present in `frontend/package.json`. |
| `SKL-UUX-RPF-F03` | **S4** | `[SKL]` | `.agent/skills/ui-ux-pro-max/data/react-performance.csv:1-25,32-45` | High-value Next.js async waterfall, dynamic import, `content-visibility`, and O(1) Map lookup advice. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Replace HTML `class=` with `className=` in React JSX Snippets & Note `<Activity>` Status (`SKL-UUX-RPF-F01`)
```diff
--- a/.agent/skills/ui-ux-pro-max/data/react-performance.csv
+++ b/.agent/skills/ui-ux-pro-max/data/react-performance.csv
@@ -25,8 +25,8 @@
 24,Rerender,Transitions,starttransition non-urgent,React/Next.js,Mark frequent non-urgent state updates as transitions,Use startTransition for non-urgent updates,Block UI on every state change,"startTransition(() => setScrollY(window.scrollY))","setScrollY(window.scrollY) // blocks on every scroll",Medium
-25,Rendering,SVG Animation Wrapper,svg animation wrapper div,React/Next.js,Wrap SVG in div and animate wrapper for hardware acceleration,Animate div wrapper around SVG,Animate SVG element directly,"<div class='animate-spin'><svg>...</svg></div>","<svg class='animate-spin'>...</svg>",Low
+25,Rendering,SVG Animation Wrapper,svg animation wrapper div,React/Next.js,Wrap SVG in div and animate wrapper for hardware acceleration,Animate div wrapper around SVG,Animate SVG element directly,"<div className='animate-spin'><svg>...</svg></div>","<svg className='animate-spin'>...</svg>",Low
 26,Rendering,Content Visibility,content-visibility auto,React/Next.js,Apply content-visibility: auto to defer off-screen rendering,Use content-visibility for long lists,Render all list items immediately,".item { content-visibility: auto; contain-intrinsic-size: 0 80px }","Render 1000 items without optimization",High
-27,Rendering,Hoist Static JSX,hoist static jsx element,React/Next.js,Extract static JSX outside components to avoid re-creation,Hoist static elements to module scope,Create static elements inside components,"const skeleton = <div class='animate-pulse' />; function C() { return skeleton }","function C() { return <div class='animate-pulse' /> }",Low
+27,Rendering,Hoist Static JSX,hoist static jsx element,React/Next.js,Extract static JSX outside components to avoid re-creation,Hoist static elements to module scope,Create static elements inside components,"const skeleton = <div class='animate-pulse' />; function C() { return skeleton }","function C() { return <div className='animate-pulse' /> }",Low
 28,Rendering,Hydration No Flicker,hydration mismatch flicker,React/Next.js,Use inline script to set client-only data before hydration,Inject sync script for client-only values,Use useEffect causing flash,"<script dangerouslySetInnerHTML={{ __html: 'el.className = localStorage.theme' }} />","useEffect(() => setTheme(localStorage.theme), []) // flickers",Medium
 29,Rendering,Conditional Render,conditional render ternary,React/Next.js,Use ternary instead of && when condition can be 0 or NaN,Use explicit ternary for conditionals,Use && with potentially falsy numbers,"{count > 0 ? <Badge>{count}</Badge> : null}","{count && <Badge>{count}</Badge>} // renders '0'",Low
-30,Rendering,Activity Component,activity show hide preserve,React/Next.js,Use Activity component to preserve state/DOM for toggled components,Use Activity for expensive toggle components,Unmount/remount on visibility toggle,"<Activity mode={isOpen ? 'visible' : 'hidden'}><Menu /></Activity>","{isOpen && <Menu />} // loses state",Medium
+30,Rendering,Activity Component,activity show hide preserve,React/Next.js,Use experimental React Activity component (where available) to preserve state/DOM for toggled components,Use Activity for expensive toggle components,Unmount/remount on visibility toggle,"<Activity mode={isOpen ? 'visible' : 'hidden'}><Menu /></Activity>","{isOpen && <Menu />} // loses state",Medium
 31,JS Perf,Batch DOM CSS,batch dom css reflow,React/Next.js,Group CSS changes via classes or cssText to minimize reflows,Use class toggle or cssText,Change styles one property at a time,"element.classList.add('highlighted')","el.style.width='100px'; el.style.height='200px'",Medium
```
