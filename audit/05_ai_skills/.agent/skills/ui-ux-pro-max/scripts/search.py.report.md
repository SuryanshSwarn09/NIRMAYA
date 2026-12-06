# Codebase Technical Audit Report: .agent/skills/ui-ux-pro-max/scripts/search.py

**Target File**: `.agent/skills/ui-ux-pro-max/scripts/search.py`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max CLI Entrypoint  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agent/skills/ui-ux-pro-max/scripts/search.py` (114 LOC) provides the CLI wrapper for `--domain`, `--stack`, `--design-system`, and `--persist`.

Live CLI testing revealed **two S2 functional & documentation defects**:
1. **Misleading `--persist` Output Path (`L87-97`)**: When `--persist` is used without `--project-name` (`-p`), `search.py` prints `design-system/default/MASTER.md` (`L88`), whereas `DesignSystemGenerator.generate` (`design_system.py:198`) defaults `project_name` to `query.upper()`, writing to `design-system/<query-slug>/MASTER.md` (verified writing `design-system/healthcare/MASTER.md` while printing `design-system/default/MASTER.md`).
2. **Docstring & `--stack` Help Drift (`L9-10`, `L60`)**: Docstring lists non-existent domain `prompt` (rejected by `--domain` choices on `L59`) while omitting `icons`, `react`, `web`, and lists only 3 of 13 stacks on `L10`/`L60`.

**S3** notes unused `persist_design_system` import (`L21`) and inline `import json` (`L103, L111`).

### Architectural Topology & Flow
```text
  CLI user ──▶ scripts/search.py (`L1-114`)
                 ├── L9-10, L60 -> stale 'prompt' domain & 3/13 stack list
                 └── L87-97 --persist -> prints 'default/' while disk writes '<query>/' 
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset / Python CLI registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–114)**:
   - Configures Windows UTF-8 stdout/stderr wrappers (`L24-27`), formats token-bounded search output (`L30-53`), parses CLI arguments (`L57-72`), and dispatches to `generate_design_system`, `search_stack`, or `search` (`L75-114`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Runtime Search & Path Consistency
- **Requirement**: Printed persistence paths and CLI help choices must match actual disk output and `core.py` registries.
- **Implementation State**: Verified via full file inspection, RFC 4180 Python `csv.reader`, JSON duplicate-key inspection, and CLI runtime execution.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX-SRC-F01` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/search.py:87-97` | When `-p` is omitted with `--persist`, `L88` prints `design-system/default/` even though `design_system.py` actually creates `design-system/<query-slug>/MASTER.md`. |
| `SKL-UUX-SRC-F02` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/search.py:9-10,60` | Docstring advertises removed `prompt` domain (rejected by `L59`), omits `icons`/`react`/`web`, and `L10`/`L60` list only 3 of 13 stacks in `AVAILABLE_STACKS`. |
| `SKL-UUX-SRC-F03` | **S3** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/search.py:21,103,111` | Imports unused `persist_design_system` (`L21`) and repeats inline `import json` inside `__main__` (`L103, L111`). |
| `SKL-UUX-SRC-F04` | **S4** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/search.py:24-27,30-53` | Reconfigures Windows `cp1252` streams to UTF-8 proactively (`L24-27`) and bounds output field lengths (`L48-49`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Sync `--persist` Output Slug with `design_system.py` and Update Domain/Stack Help (`SKL-UUX-SRC-F01, SKL-UUX-SRC-F02`)
```diff
--- a/.agent/skills/ui-ux-pro-max/scripts/search.py
+++ b/.agent/skills/ui-ux-pro-max/scripts/search.py
@@ -8,4 +8,4 @@
 
-Domains: style, prompt, color, chart, landing, product, ux, typography
-Stacks: html-tailwind, react, nextjs
+Domains: style, color, chart, landing, product, ux, typography, icons, react, web
+Stacks: html-tailwind, react, nextjs, astro, vue, nuxtjs, nuxt-ui, svelte, swiftui, react-native, flutter, shadcn, jetpack-compose
 
@@ -59,3 +59,3 @@
     parser.add_argument("--domain", "-d", choices=list(CSV_CONFIG.keys()), help="Search domain")
-    parser.add_argument("--stack", "-s", choices=AVAILABLE_STACKS, help="Stack-specific search (html-tailwind, react, nextjs)")
+    parser.add_argument("--stack", "-s", choices=AVAILABLE_STACKS, help=f"Stack-specific search ({', '.join(AVAILABLE_STACKS)})")
     parser.add_argument("--max-results", "-n", type=int, default=MAX_RESULTS, help="Max results (default: 3)")
@@ -87,3 +87,4 @@
         if args.persist:
-            project_slug = args.project_name.lower().replace(' ', '-') if args.project_name else "default"
+            effective_name = args.project_name or args.query.upper()
+            project_slug = "".join(c if c.isalnum() or c == "-" else "-" for c in effective_name.lower().replace(" ", "-")).strip("-") or "default"
             print("\n" + "=" * 60)
```
