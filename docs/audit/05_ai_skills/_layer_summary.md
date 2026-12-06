# Phase 5 Layer Summary: AI Skills & Prompting Resources (`05_ai_skills`)

> **Phase Scope**: `.agent/skills/*` (`32` files) and `.agents/skills/*` (`33` files)  
> **Coverage**: **65 / 65 AI Skill & Dataset Files Audited (100% of `05_ai_skills`)** across 4 Execution Batches (`B5-01` – `B5-04`)  
> **Severity Aggregate (`B5-01`–`B5-04`)**: **S0 = 0** | **S1 = 0** | **S2 = 27** | **S3 = 65** | **S4 = 65** | **Total = 157 Findings**

---

## 1. Executive Synthesis

Phase 5 completed an exhaustive audit of all 65 AI agent skills, academic writing guides, Cal.com design system tokens, UI/UX CSV catalogs, and Python BM25 search/generation scripts under `.agent/skills/` and `.agents/skills/`.

Cross-verification combining RFC 4180 `csv.reader` parsing, JSON `object_pairs_hook` key-uniqueness checks, SHA-256 dual-tree parity comparison, Windows `cp1252` CLI execution, and live UX4G theme checks identified **six systemic S2 defect classes across duplicated skill trees**:

1. **Dual-Tree Duplication & Broken Skill CLI Paths (`S2` across both `ui-ux-pro-max/SKILL.md` copies)**:
   - Both `.agent/skills/ui-ux-pro-max/` (`28` files) and `.agents/skills/ui-ux-pro-max/` (`28` files) are 100% byte-identical (`SHA-256` match), creating parallel maintenance surface, while `academic-research-writer/` (`4` files) duplicates across both roots with CRLF/LF drift and `calcom-design-system/` (`1` file) exists only under `.agents/`.
   - All `12` CLI examples in both `ui-ux-pro-max/SKILL.md` files invoke nonexistent `python3 skills/ui-ux-pro-max/scripts/search.py` (missing `.agent/` / `.agents/` prefix) and conflict internally on stack counts (`9` frontmatter vs `13` body vs `10` table rows) and the removed `prompt` domain.
2. **CSV Schema & Quoting Corruptions (`S2` in `landing.csv`, `astro.csv`, `web-interface.csv` across both roots)**:
   - `landing.csv` (`L28–31`) has an unclosed opening quote on row `27` (`Horizontal Scroll Journey`), swallowing rows `28–30` inside row `27` (`27` data rows parsed instead of `30`).
   - `astro.csv` (`L36`, row `35`) contains `9/10` columns (missing trailing comma).
   - `web-interface.csv` (`L20`, `L27`, `L28`) omits the `"Don't"` column on 3 rows (`10/11` columns), shifting code examples left and producing `Severity=None` under `csv.DictReader`.
3. **Silent JSON Key Overwrite Data Loss (`S2` in `ui-reasoning.csv` across both roots)**:
   - `72/100` rows in `ui-reasoning.csv` declare duplicate `"must_have"` keys in `Decision_Rules` JSON strings (e.g., `L10`: `{"must_have": "wcag-aaa", "must_have": "keyboard-navigation"}`), causing `json.loads()` in `design_system.py` (`L107`) to overwrite and silently drop the first mandatory rule.
4. **Python BM25 Search & Windows CLI Failures (`S2` in `core.py`, `design_system.py`, `search.py` across both roots)**:
   - `core.py`: `BM25.tokenize` (`L112`) drops `len(w) <= 2` tokens (`ui`, `ux`, `3d`, `js`), returning `0` results for `core.search("ui ux")`, `core.search("3d")`, and `core.search_stack("nextjs", "nextjs")`; `search()` (`L217`) silently falls back to `styles.csv` while echoing invalid `domain` values.
   - `design_system.py`: Direct CLI runs crash on Windows `cp1252` (`rc=1`, `UnicodeEncodeError: 'charmap' codec can't encode '\u26a1'`); `format_ascii_box` spacer lines (`92` chars) overflow `91`-char borders; `L328` prints unwrapped Google Fonts URLs (`111–134` chars); and `project_slug` (`L508`) lacks traversal sanitization.
   - `search.py`: `--persist` without `-p` prints `design-system/default/` (`L88`) while `design_system.py` creates `design-system/<query-slug>/MASTER.md` on disk, and docstring/help (`L9-10`, `L60`) still list `prompt` and `3/13` stacks.
5. **UI Code Snippet & UTF-8 Corruption Defects (`S2` in `react-performance.csv` & `jetpack-compose.csv` across both roots)**:
   - `react-performance.csv` (`L26, L28`) emits HTML `class=` inside React JSX examples; `jetpack-compose.csv` (`L26`) corrupts `→` arrows into `Box ? Column ? Box ? Row`.
6. **Pre-UX4G Design Token & Statutory Drift (`S2` in `.agents/skills/calcom-design-system/SKILL.md`)**:
   - Prescribes superseded `#111111` primary CTAs, unloaded `Cal Sans` font (`Cal Sans=False` across `globals.css`/`layout.tsx`/`page.tsx`/`Footer.tsx`), `#101010` dark footer, and repealed `DISHA` links instead of NIRMAYA's active UX4G `#0b4d8c` / `Noto Sans` / `#051c33` GIGW 3.0 + DPDP Act 2023 theme.

---

## 2. Batch & Subsystem Coverage Matrix

| Batch | Focus Area | Files Audited | S0 | S1 | S2 | S3 | S4 | Total |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B5-01`** | `.agent/skills/academic-research-writer/*` & `ui-ux-pro-max` Pt 1 | 15 | 0 | 0 | 5 | 15 | 15 | 35 |
| **`B5-02`** | `.agent/skills/ui-ux-pro-max` Stack CSVs Pt 2, Core CSVs & Scripts | 17 | 0 | 0 | 8 | 17 | 17 | 42 |
| **`B5-03`** | `.agents/skills/academic-research-writer/*`, `calcom-design-system`, `ui-ux` Pt 1 | 15 | 0 | 0 | 5 | 15 | 15 | 35 |
| **`B5-04`** | `.agents/skills/ui-ux-pro-max` Stack CSVs Pt 2, Core CSVs & Scripts | 18 | 0 | 0 | 9 | 18 | 18 | 45 |
| **PHASE 5 TOTAL (`05_ai_skills`)** | **`B5-01` – `B5-04`** | **65** | **0** | **0** | **27** | **65** | **65** | **157** |

---

## 3. Prioritized Remediation Roadmap (`05_ai_skills`)

All `27` S2 findings include ready-to-apply `difflib` patches inside their `*.report.md` files under `audit/05_ai_skills/`:

1. **Priority P1 — Deduplicate `.agent/` vs `.agents/` Trees & Fix CLI Paths (`S2`)**:
   - Consolidate shared skill definitions to one canonical root, update `SKILL.md` invocations from `skills/ui-ux-pro-max/scripts/search.py`, and reconcile `9`/`10`/`13` stack counts and `--domain` docs.
   - Align `.agents/skills/calcom-design-system/SKILL.md` NIRMAYA overrides with UX4G `#0b4d8c`, `Noto Sans`, `#051c33`, and DPDP Act 2023.
2. **Priority P1 — Fix CSV Schemas & Duplicate `must_have` JSON Keys (`S2`)**:
   - Apply Layer E patches to `landing.csv` (`L28–31`), `astro.csv` (`L36`), `web-interface.csv` (`L20, L27, L28`), and convert all 72 duplicate `"must_have"` keys in `ui-reasoning.csv` into arrays.
3. **Priority P2 — Patch Python Search & Generator CLIs (`S2`)**:
   - Allow 2-char domain tokens (`ui`, `ux`, `3d`, `js`) and validate `domain` in `core.py`; add Windows `cp1252` UTF-8 wrapping, `91`-col box alignment, wrapped URLs, and slug sanitization in `design_system.py`; fix `--persist` path output and help text in `search.py`; fix `className=` (`react-performance.csv`) and `→` (`jetpack-compose.csv`).

---

## 4. Phase Transition Status

- **Phase 5 (`05_ai_skills`) Status**: **100% COMPLETE** (`65 / 65` files + `_layer_summary.md`).
- **Next Active Phase**: **Phase 6 (`06_config_tests_infra`) — Batch B6-01** (`.dockerignore` through `backend/requirements.txt`).
