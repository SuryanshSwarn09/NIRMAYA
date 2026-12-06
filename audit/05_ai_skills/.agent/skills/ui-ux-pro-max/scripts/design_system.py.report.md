# Codebase Technical Audit Report: .agent/skills/ui-ux-pro-max/scripts/design_system.py

**Target File**: `.agent/skills/ui-ux-pro-max/scripts/design_system.py`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max Design System Generator & Persister  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agent/skills/ui-ux-pro-max/scripts/design_system.py` (1067 LOC) aggregates BM25 domain searches with `ui-reasoning.csv` rules to output ASCII/Markdown design specs and persist `MASTER.md` + `pages/*.md`.

Execution testing uncovered **two S2 functional defects**:
1. **Windows `cp1252` Crash (`L1056-1067`)**: Direct execution (`python design_system.py healthcare`) under default Windows `cp1252` fails with **`UnicodeEncodeError: 'charmap' codec can't encode character '\u26a1'`** (`returncode=1`) because `__main__` omits UTF-8 stdout/stderr stream wrapping.
2. **ASCII Box Framing Overflow & Path Traversal (`L281-360`, `L508`)**: Spacer lines (`"|" + " " * BOX_WIDTH + "|"`) measure **`92` chars** against `91`-char top/bottom borders (`w = BOX_WIDTH - 1`), `L328` prints unwrapped Google Fonts URLs up to `134` chars wide, and `persist_design_system` (`L508`) only replaces spaces in `project_slug`, leaving path separators (`/` / `..`) unsanitized.

**S3** notes dead/empty `typography = {}` and `unique_components = []` dicts and unused `style_name`/`best_for` locals (`L943-954, L1044`).

### Architectural Topology & Flow
```text
  search.py ──▶ scripts/design_system.py (`L1-1067`)
                  ├── __main__ (`L1056-1067`) -> Windows cp1252 UnicodeEncodeError crash
                  └── format_ascii_box / persist (`L281-360, L508`) -> 92/134-col overflow + slug traversal
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset / Python CLI registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–1067)**:
   - Implements `DesignSystemGenerator` (`L37-236`), `format_ascii_box`/`format_markdown` (`L242-458`), `persist_design_system`/`format_master_md`/`format_page_override_md` (`L491-911`), override inference (`L914-1052`), and CLI `__main__` (`L1056-1067`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Runtime Search & Path Consistency
- **Requirement**: Direct CLI execution must succeed under UTF-8/cp1252 terminals, respect `BOX_WIDTH`, and sanitize `project_slug` path names.
- **Implementation State**: Verified via full file inspection, RFC 4180 Python `csv.reader`, JSON duplicate-key inspection, and CLI runtime execution.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX-DES-F01` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/design_system.py:1056-1067` | Direct CLI execution crashes on Windows `cp1252` (`rc=1`, `UnicodeEncodeError` on `\u26a1`) due to missing UTF-8 stdout/stderr wrapper. |
| `SKL-UUX-DES-F02` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/design_system.py:281-360,328,508` | `format_ascii_box` spacer lines (`92` chars) overflow `91`-char borders, `L328` Google Fonts URL overflows up to `134` chars, and `project_slug` (`L508`) lacks path-traversal sanitization. |
| `SKL-UUX-DES-F03` | **S3** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/design_system.py:943-954,1044` | `_generate_intelligent_overrides` initializes unused `typography = {}` (`L943`) and `unique_components = []` (`L946`); `style_name`/`best_for` (`L952-954, L1044`) are unused. |
| `SKL-UUX-DES-F04` | **S4** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/design_system.py:491-911` | Clean Master + Page Overrides (`MASTER.md` / `pages/*.md`) persistence pattern with UTF-8 file writes (`L523, L531`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wrap UTF-8 Streams on `__main__`, Align ASCII Box Width & Wrap URL, and Sanitize `project_slug` (`SKL-UUX-DES-F01, SKL-UUX-DES-F02`)
```diff
--- a/.agent/skills/ui-ux-pro-max/scripts/design_system.py
+++ b/.agent/skills/ui-ux-pro-max/scripts/design_system.py
@@ -280,3 +280,3 @@
     lines.append("+" + "-" * w + "+")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -291,3 +291,3 @@
         lines.append(f"|       {i}. {section}".ljust(BOX_WIDTH) + "|")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -304,3 +304,3 @@
         lines.append(f"|     {perf_a11y}".ljust(BOX_WIDTH) + "|")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -316,3 +316,3 @@
             lines.append(line.ljust(BOX_WIDTH) + "|")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -327,6 +327,7 @@
     if typography.get("google_fonts_url"):
-        lines.append(f"|     Google Fonts: {typography.get('google_fonts_url', '')}".ljust(BOX_WIDTH) + "|")
+        for line in wrap_text(f"Google Fonts: {typography.get('google_fonts_url', '')}", "|     ", BOX_WIDTH):
+            lines.append(line.ljust(BOX_WIDTH) + "|")
     if typography.get("css_import"):
         lines.append(f"|     CSS Import: {typography.get('css_import', '')[:70]}...".ljust(BOX_WIDTH) + "|")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -337,3 +338,3 @@
             lines.append(line.ljust(BOX_WIDTH) + "|")
-        lines.append("|" + " " * BOX_WIDTH + "|")
+        lines.append("|" + " " * w + "|")
 
@@ -344,3 +345,3 @@
             lines.append(line.ljust(BOX_WIDTH) + "|")
-        lines.append("|" + " " * BOX_WIDTH + "|")
+        lines.append("|" + " " * w + "|")
 
@@ -359,3 +360,3 @@
         lines.append(f"|     {item}".ljust(BOX_WIDTH) + "|")
-    lines.append("|" + " " * BOX_WIDTH + "|")
+    lines.append("|" + " " * w + "|")
 
@@ -507,3 +508,3 @@
     project_name = design_system.get("project_name", "default")
-    project_slug = project_name.lower().replace(' ', '-')
+    project_slug = "".join(c if c.isalnum() or c == "-" else "-" for c in project_name.lower().replace(" ", "-")).strip("-") or "default"
     
@@ -1057,2 +1058,9 @@
     import argparse
+    import io
+    import sys
+
+    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
+        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
+    if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
+        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
 
```
