# Codebase Technical Audit Report: scripts/validate_ieee_latex.py

**Target File**: `scripts/validate_ieee_latex.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Academic IEEE LaTeX & BibTeX Validator  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`scripts/validate_ieee_latex.py` (178 LOC) deterministically checks structural and citation integrity of `docs/academic/latex/nirmaya_ieee_manuscript.tex` against `references.bib`. Live execution succeeded cleanly (`exit 0`, validating `26` BibTeX entries, `36` in-text citations, balanced environments, mandatory IEEE sections, `8` tables, and `3` algorithms). However, inspection surfaced **zero S0/S1 defects** and **one S2 defect (`L9, L25, L45, L66, L87-170`)**: module docstring Check #5 specifies **"Balanced curly braces outside verbatim/comments"**, yet `validate_manuscript` (`L87-170`) **implements zero curly-brace balance validation** (allowing unbalanced `{`/`}` syntax errors to report `100% syntactically valid`); AND both comment strippers (`line.split("%")[0]` at `L45` and `L66`) truncate lines on escaped literal percent signs (`\%`), dropping trailing citations or `\end{...}` tags on any line containing percentages (`95\%`); plus `parse_bibtex_keys` (`L25`) omits `@comment`/`@preamble`/`@string` filtering and requires CLI flags instead of hardcoded paths.

### Architectural Topology & Flow
```text
  scripts/validate_ieee_latex.py (L1-178)
   ├── parse_bibtex_keys() (L19-31) -> @type{key, line-start regex
   ├── extract_citations_from_tex() (L34-54) -> split("%")[0] BUG on \% (L45)
   ├── check_balanced_environments() (L57-84) -> split("%")[0] BUG on \% (L66)
   └── validate_manuscript() (L87-169) -> NO curly brace balance check despite L9 contract!
```

### Imports and Exports
- **Imports**: `os`, `re`, `sys`, `typing.{Dict (unused!), List, Set, Tuple}` (`L16`).
- **Functions**: `parse_bibtex_keys`, `extract_citations_from_tex`, `check_balanced_environments`, `validate_manuscript`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **BibTeX Key Extraction (`L19-31`)**: Scans `references.bib` line-by-line with `@\w+\s*\{\s*([a-zA-Z0-9_\-]+)\s*,` to gather defined citation keys and checks `len(bib_keys) >= 25`.
2. **LaTeX Citation & Environment Checks (`L34-84`)**: Strips `%` comments via naive `.split("%")[0]`, verifies all `\cite{...}` keys exist in `bib_keys`, and validates matching `\begin{env}` / `\end{env}` nesting using a LIFO stack.
3. **Mandatory Structural Checklist (`L118-169`)**: Verifies literal IEEE `\section{...}` strings (`L122-132`), 8 `\label{tab:...}` tables (`L140-149`), and 3 `\label{alg:...}` algorithms (`L157-161`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Docstring Check Parity, Escaped `\%` Safety, & Verbatim Block Awareness
- **Requirement**: Every check promised by the validator docstring must execute deterministically; LaTeX comment stripping must preserve escaped `\%` tokens using lookbehind `(?<!\\)%`; and BibTeX parsing must ignore non-entry directives (`@comment`, `@preamble`, `@string`).
- **Implementation State**:
  - Docstring `L9` claims curly-brace checking, which is completely absent from `validate_manuscript` (`L87-170`), creating false-positive syntactic confidence (`S2`).
  - `L45` and `L66` call `.split("%")[0]`, corrupting any TeX line containing `\%` (such as performance accuracy percentages paired with `\cite{...}` or table closures) (`S2`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-VIL-01` | **S2** | `[TEST]` | `scripts/validate_ieee_latex.py:9,25,45,66,87-170` | Fails to implement curly-brace balance validation promised at `L9`; `line.split("%")[0]` (`L45, L66`) truncates lines on escaped literal `\%` hiding trailing citations/`\end{...}`; `parse_bibtex_keys` lacks non-entry filtering; and paths/section titles are hardcoded without CLI flags. |
| `CFG-VIL-02` | **S3** | `[CODE]` | `scripts/validate_ieee_latex.py:16` | Unused `Dict` import in `from typing import Dict, List, Set, Tuple`. |
| `CFG-VIL-03` | **S4** | `[TEST]` | `scripts/validate_ieee_latex.py:87-178` | Live execution passed cleanly (`exit 0`), verifying `26` BibTeX entries, `36` citation instances (`26` unique), balanced `\begin`/`\end` tags, `5` IEEE sections, `8` tables (`Tables I-VIII`), and `3` algorithms. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix Escaped `\%` Comment Stripping, Implement Brace Balance Check, & Prune `Dict` (`CFG-VIL-01`, `CFG-VIL-02`)
```diff
--- a/scripts/validate_ieee_latex.py
+++ b/scripts/validate_ieee_latex.py
@@ -13,9 +13,13 @@
 import os
 import re
 import sys
-from typing import Dict, List, Set, Tuple
+from typing import List, Set, Tuple
 
 
+def _strip_tex_comment(line: str) -> str:
+    return re.split(r"(?<!\\)%", line, maxsplit=1)[0]
+
+
 def parse_bibtex_keys(bib_path: str) -> Set[str]:
     """Extract all citation keys from references.bib."""
     if not os.path.exists(bib_path):
@@ -42,7 +46,7 @@
     with open(tex_path, "r", encoding="utf-8") as f:
         content = f.read()
 
     # Remove comments
-    lines = [line.split("%")[0] for line in content.splitlines()]
+    lines = [_strip_tex_comment(line) for line in content.splitlines()]
     clean_content = "\n".join(lines)
 
     for match in cite_pattern.finditer(clean_content):
@@ -63,7 +67,7 @@
     with open(tex_path, "r", encoding="utf-8") as f:
         for line_no, raw_line in enumerate(f, 1):
-            line = raw_line.split("%")[0]
+            line = _strip_tex_comment(raw_line)
             for b_match in begin_pat.finditer(line):
                 stack.append((b_match.group(1), line_no))
             for e_match in end_pat.finditer(line):
@@ -83,6 +87,25 @@
 
     return errors
 
+
+def check_balanced_braces(tex_path: str) -> List[str]:
+    """Verify unescaped curly braces balance outside comments."""
+    depth = 0
+    errors: List[str] = []
+    with open(tex_path, "r", encoding="utf-8") as f:
+        for line_no, raw_line in enumerate(f, 1):
+            cleaned = re.sub(r"\\[{}]", "", _strip_tex_comment(raw_line))
+            for ch in cleaned:
+                if ch == "{":
+                    depth += 1
+                elif ch == "}":
+                    depth -= 1
+                    if depth < 0:
+                        errors.append(f"Line {line_no}: Unexpected closing brace '}}'")
+                        return errors
+    if depth != 0:
+        errors.append(f"EOF: {depth} unclosed opening brace(s) '{{'")
+    return errors
+
 
 def validate_manuscript(tex_path: str, bib_path: str) -> bool:
     """Run complete validation suite."""
@@ -115,6 +138,12 @@
         return False
     print("[OK] All LaTeX \\begin and \\end environments are strictly balanced.")
 
+    brace_errors = check_balanced_braces(tex_path)
+    if brace_errors:
+        print(f"[ERROR] Curly brace balancing errors ({len(brace_errors)}): {brace_errors[0]}")
+        return False
+    print("[OK] All unescaped curly braces are strictly balanced.")
+
     # 4. Mandatory manuscript sections
     with open(tex_path, "r", encoding="utf-8") as f:
         content = f.read()
```
