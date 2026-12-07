# Codebase Technical Audit Report: scripts/generate_interim_report_doc.py

**Target File**: `scripts/generate_interim_report_doc.py`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Month 1 Interim DOCX Report Generator  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`scripts/generate_interim_report_doc.py` (435 LOC) programmatically generates the formatted Word deliverable `NIRMAYA_Interim_Project_Report_Month_1.docx` using `python-docx` and low-level `oxml` table shading/cell margin helpers. Verification confirmed `py_compile` success and `python-docx` presence inside `backend/.venv` (`VENV_DOCX_OK`), whereas system Python lacks `docx` (`ModuleNotFoundError`) and neither `backend/requirements.txt` nor a dedicated `scripts/requirements.txt` declares `python-docx`. Audit identified **zero S0/S1 defects**, **one S2 defect (`L151-188, L206, L222, L240, L245-246, L289, L318, L336, L430`)**: writes output straight into `os.path.abspath("NIRMAYA_Interim_Project_Report_Month_1.docx")` (`L430`, polluting repository root when invoked from workspace root without `--output` CLI flag), `style_table` indexes columns/widths blindly without length checks (`L154-185`), and embeds legacy Month 1 architectural drift (`Supabase Auth & Storage` at `L240,289,318`, `"3 versioned Alembic migrations"` at `L336`, `v0.1.0`, `151 / 151` tests) without archival bannering; plus **one S3 unused-import cleanup item (`L2, L6`)**.

### Architectural Topology & Flow
```text
  scripts/generate_interim_report_doc.py (L1-435)
   ├── L10-26: set_cell_background() / set_cell_margins() OOXML w:shd & w:tcMar
   ├── L45-188: layout helpers (add_title, add_heading_1..3, add_body, add_bullet, add_callout, style_table)
   ├── L190-429: hardcoded Month 1 review prose & 3 tables (admin, tech, schema, metrics)
   └── L430-432: doc.save(os.path.abspath("NIRMAYA_Interim_Project_Report_Month_1.docx"))
```

### Imports and Exports
- **Imports**: `os`, `docx` (`L2`, **unused**), `docx.Document` (`L3`), `docx.shared.{Inches, Pt, RGBColor}` (`L4`), `docx.enum.text.WD_ALIGN_PARAGRAPH` (`L5`), `docx.enum.table.{WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL (unused)}` (`L6`), `docx.oxml.OxmlElement` (`L7`), `docx.oxml.ns.qn` (`L8`).
- **Functions**: `set_cell_background`, `set_cell_margins`, `create_report` (with nested builders).

---

## Layer B: Plain-Language Developer Walkthrough

1. **OOXML Styling Primitives (`L10-26`)**: Directly appends `w:shd` fill shading and `w:tcMar` dxa cell padding XML nodes to Word table cells.
2. **Document Builder & Hardcoded Content (`L28-429`)**: Builds typography (`Arial`/`Calibri`), cover metadata table, 10 numbered Month 1 sections covering Weeks 1–4 (`Days 1–20`), 6 core database entity tables, HL7/ABDM mappings, concurrency notes, quantitative metrics table, and signature block.
3. **Output Persistence (`L430-432`)**: Saves the `.docx` artifact directly to the caller's current working directory and prints the path.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Clean Output Path Hygiene, Shape Validation, & Dependency Portability
- **Requirement**: Artifact generator scripts invoked inside monorepos must accept an `--output` CLI path (defaulting to a git-ignored `build/` / `artifacts/` target rather than repo root), assert matching dimensions in table builders (`len(row) == len(col_names) == len(col_widths)`), guard optional external packages cleanly (`python-docx`), and banner historical archival snapshots.
- **Implementation State**:
  - `L430` writes straight into the current working directory (`NIRMAYA_Interim_Project_Report_Month_1.docx`), risking untracked binary pollution in repo root (`S2`).
  - `style_table` (`L151-186`) performs unchecked indexing across `col_names`, `col_widths`, and `data` rows (`IndexError` hazard on schema edits), while undeclared `python-docx` fails under bare `python` (`S2`).
  - `L2, L6` leave unused `import docx` and `WD_ALIGN_VERTICAL` (`S3`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-IRD-01` | **S2** | `[CFG]` | `scripts/generate_interim_report_doc.py:151-188,430` | Writes `.docx` binary directly into CWD repo root without `argparse --output` support, omits `style_table` column/width length validation (`L151-186`), omits friendly `python-docx` install error handling (undeclared in requirements, failing under bare `python`), and leaves historical `Supabase Auth`/`3 migrations` prose un-bannered. |
| `CFG-IRD-02` | **S3** | `[CODE]` | `scripts/generate_interim_report_doc.py:1-8` | Unused imports `import docx` (`L2`) and `WD_ALIGN_VERTICAL` (`L6`), plus missing module docstring. |
| `CFG-IRD-03` | **S4** | `[BUILD]` | `scripts/generate_interim_report_doc.py:10-435` | Clean OOXML cell padding/shading helpers (`L10-26`), structured typographic hierarchy (`L45-149`), `py_compile` pass, and verified `python-docx` availability inside `backend/.venv` (`VENV_DOCX_OK`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Add `--output` CLI Flag, Validate Table Dimensions, Guard Missing `python-docx`, & Prune Unused Imports (`CFG-IRD-01`, `CFG-IRD-02`)
```diff
--- a/scripts/generate_interim_report_doc.py
+++ b/scripts/generate_interim_report_doc.py
@@ -1,11 +1,16 @@
+"""Generate Month 1 archival DOCX interim project report for NIRMAYA."""
+
+import argparse
 import os
-import docx
-from docx import Document
+try:
+    from docx import Document
+except ImportError as exc:  # pragma: no cover
+    raise SystemExit("python-docx is required (run via backend/.venv or pip install python-docx).") from exc
 from docx.shared import Inches, Pt, RGBColor
 from docx.enum.text import WD_ALIGN_PARAGRAPH
-from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
+from docx.enum.table import WD_TABLE_ALIGNMENT
 from docx.oxml import OxmlElement
 from docx.oxml.ns import qn
```
```diff
--- a/scripts/generate_interim_report_doc.py
+++ b/scripts/generate_interim_report_doc.py
@@ -26,7 +31,7 @@
     tcPr.append(tcMar)
 
-def create_report():
+def create_report(output_file: str = "artifacts/NIRMAYA_Interim_Project_Report_Month_1.docx"):
     doc = Document()
```
```diff
--- a/scripts/generate_interim_report_doc.py
+++ b/scripts/generate_interim_report_doc.py
@@ -150,6 +155,8 @@
     def style_table(tbl, col_widths, col_names, data):
+        if len(col_widths) != len(col_names) or any(len(r) != len(col_names) for r in data):
+            raise ValueError("Table col_widths, col_names, and every data row must have equal column count")
         tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
```
```diff
--- a/scripts/generate_interim_report_doc.py
+++ b/scripts/generate_interim_report_doc.py
@@ -427,6 +434,11 @@
-    output_path = os.path.abspath("NIRMAYA_Interim_Project_Report_Month_1.docx")
+    output_path = os.path.abspath(output_file)
+    os.makedirs(os.path.dirname(output_path), exist_ok=True)
     doc.save(output_path)
     print("SUCCESS: Document generated at", output_path)
 
 if __name__ == '__main__':
-    create_report()
+    parser = argparse.ArgumentParser(description="Generate Month 1 archival DOCX report")
+    parser.add_argument("-o", "--output", default="artifacts/NIRMAYA_Interim_Project_Report_Month_1.docx")
+    args = parser.parse_args()
+    create_report(output_file=args.output)
```
