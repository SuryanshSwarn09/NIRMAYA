# Codebase Technical Audit Report: .agent/skills/ui-ux-pro-max/scripts/core.py

**Target File**: `.agent/skills/ui-ux-pro-max/scripts/core.py`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max BM25 Core Search Engine  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agent/skills/ui-ux-pro-max/scripts/core.py` (253 LOC) implements stdlib BM25 tokenization, automatic domain routing (`detect_domain`), and CSV catalog queries (`search`, `search_stack`).

Live execution revealed **two S2 functional defects**:
1. **2-Char Token Drop (`L112`)**: `BM25.tokenize()` filters `[w for w in text.split() if len(w) > 2]`, discarding core 2-letter UI tokens (`ui`, `ux`, `3d`, `2d`, `ar`, `vr`, `ai`, `js`). Executing `core.search("ui ux")`, `core.search("3d")`, and `core.search_stack("nextjs", "nextjs")` all return **`count=0`** despite `detect_domain` (`L199-200`) routing `ui`/`ux` queries.
2. **Silent Invalid-Domain Fallback (`L217`)**: `search()` uses `CSV_CONFIG.get(domain, CSV_CONFIG["style"])`, silently searching `styles.csv` while echoing bogus `"domain": "prompt"` in the output instead of returning an explicit error dict like `search_stack()` (`L236-237`).

**S3** notes `self.avgdl` (`L150`) can divide by zero if a CSV corpus tokenizes to zero terms.

### Architectural Topology & Flow
```text
  search.py / design_system.py ──▶ scripts/core.py (`L1-253`)
                                     ├── BM25 (`L96-155`) -> L112 drops 'ui','ux','3d' (len<=2)
                                     └── search() (`L212-231`) -> L217 silent fallback on bad domain
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset / Python CLI registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–253)**:
   - Defines `CSV_CONFIG`/`STACK_CONFIG` (`L17-92`), `BM25` (`L96-155`), UTF-8 CSV loader `_load_csv` (`L159-162`), `detect_domain` (`L190-209`), `search` (`L212-231`), and `search_stack` (`L234-253`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Runtime Search & Path Consistency
- **Requirement**: Domain queries must validate `domain in CSV_CONFIG` and preserve 2-character UI/stack keywords (`ui`, `ux`, `3d`, `js`).
- **Implementation State**: Verified via full file inspection, RFC 4180 Python `csv.reader`, JSON duplicate-key inspection, and CLI runtime execution.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX-COR-F01` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/core.py:110-112` | `BM25.tokenize` filters `len(w) > 2`, dropping `ui`, `ux`, `3d`, `ai`, `js` and causing `search("ui ux")`, `search("3d")`, and `search_stack("nextjs", "nextjs")` to return `count=0`. |
| `SKL-UUX-COR-F02` | **S2** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/core.py:217` | `CSV_CONFIG.get(domain, CSV_CONFIG["style"])` silently searches `styles.csv` and echoes an invalid `domain` (e.g., `prompt`) instead of returning an error. |
| `SKL-UUX-COR-F03` | **S3** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/core.py:150` | `self.avgdl` division at `L150` lacks a zero-length guard if every indexed document tokenizes to empty. |
| `SKL-UUX-COR-F04` | **S4** | `[SKL]` | `.agent/skills/ui-ux-pro-max/scripts/core.py:1-92,159-187` | Zero-dependency pure-Python BM25 engine with explicit UTF-8 file reads and clean stack lookup validation. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Allow Domain 2-Char Tokens in `BM25.tokenize` and Validate `domain` in `search()` (`SKL-UUX-COR-F01, SKL-UUX-COR-F02`)
```diff
--- a/.agent/skills/ui-ux-pro-max/scripts/core.py
+++ b/.agent/skills/ui-ux-pro-max/scripts/core.py
@@ -108,6 +108,8 @@
 
+    _SHORT_ALLOW = {"ui", "ux", "3d", "2d", "ar", "vr", "ai", "js"}
+
     def tokenize(self, text):
-        """Lowercase, split, remove punctuation, filter short words"""
+        """Lowercase, split, remove punctuation, keep UI/domain 2-char tokens"""
         text = re.sub(r'[^\w\s]', ' ', str(text).lower())
-        return [w for w in text.split() if len(w) > 2]
+        return [w for w in text.split() if len(w) > 2 or w in self._SHORT_ALLOW]
 
@@ -216,3 +218,6 @@
 
-    config = CSV_CONFIG.get(domain, CSV_CONFIG["style"])
+    if domain not in CSV_CONFIG:
+        return {"error": f"Unknown domain: {domain}. Available: {', '.join(CSV_CONFIG.keys())}", "domain": domain}
+
+    config = CSV_CONFIG[domain]
     filepath = DATA_DIR / config["file"]
```
