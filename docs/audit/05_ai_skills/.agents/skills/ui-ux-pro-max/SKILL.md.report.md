# Codebase Technical Audit Report: .agents/skills/ui-ux-pro-max/SKILL.md

**Target File**: `.agents/skills/ui-ux-pro-max/SKILL.md`  
**Subsystem**: Phase 5 AI Skills / UI/UX Pro Max Design Intelligence Skill Guide (.agents mirror)  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`.agents/skills/ui-ux-pro-max/SKILL.md` (292 LOC, byte-identical to `.agent/skills/ui-ux-pro-max/SKILL.md`) instructs agents to query CSV design datasets via `search.py`.

Inspection confirms the **same S2 CLI path & inventory count defects**:
1. **Broken CLI Script Path (`L53, L64, L72, L81, L97, L115, L169, L178, L181, L187, L200, L203` — 12 places)**: All commands invoke `python3 skills/ui-ux-pro-max/scripts/search.py`, omitting the `.agents/` root prefix.
2. **Internal Count & Domain Mismatches (`L3, L7, L118, L137, L141-152`)**: Frontmatter (`L3`) claims `50 styles, 21 palettes, 50 font pairings, 20 charts, 9 stacks`, whereas body (`L7`) claims `67 styles, 96 palettes, 57 font pairings, 99 UX guidelines, 25 charts, 13 stacks`, while `Available Stacks` lists `10` (omitting `astro`, `nuxtjs`, `nuxt-ui`) and `Available Domains` lists removed `prompt`.

**S3** notes floating-navbar rule (`L253`), Vietnamese example (`L158`), and duplication across `.agent/` & `.agents/`.

### Architectural Topology & Flow
```text
  docs/SUMMARY.md ──▶ .agents/skills/ui-ux-pro-max/SKILL.md (`L1-292`)
                        ├── CLI Guide (`L53-203`): 12x broken skills/ui-ux-pro-max path
                        └── Metadata (`L3,7,118-152`): 9 vs 10 vs 13 stack contradictions
```

### Imports and Exports
- **AI Skill Asset**: Workspace skill guidance / CSV dataset registered in `docs/SUMMARY.md`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Asset Coverage (lines 1–292)**:
   - Documents Python setup (`L9-32`), 4-step design-system/search workflow (`L38-119`), domains & stacks (`L122-153`), walkthrough example (`L156-190`), and pre-delivery checklist (`L219-292`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: CSV Schema Integrity, Script Path & Token Consistency
- **Requirement**: CLI examples and dataset/stack inventories must match `.agents/skills/ui-ux-pro-max/` (13 stack CSVs) and `core.py`.
- **Implementation State**: Verified via full file inspection, cross-root parity checks, live frontend theme inspection, and RFC 4180 Python `csv.reader`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `SKL-UUX2-01-F01` | **S2** | `[SKL]` | `.agents/skills/ui-ux-pro-max/SKILL.md:3,7,53,64,72,81,97,115,118,141-152,169-203` | All 12 CLI invocations reference nonexistent `skills/ui-ux-pro-max/scripts/search.py` (missing `.agents/` prefix), and inventory counts contradict across `L3` (`9` stacks), `L7` (`13`), and `L118` (`10`). |
| `SKL-UUX2-01-F02` | **S3** | `[SKL]` | `.agents/skills/ui-ux-pro-max/SKILL.md:136-137,158,253,268` | Lists removed `--domain prompt` (`L137`), embeds Vietnamese example (`L158`), recommends floating `top-4` navbars (`L253`), and duplicates `.agent/skills/ui-ux-pro-max/SKILL.md`. |
| `SKL-UUX2-01-F03` | **S4** | `[SKL]` | `.agents/skills/ui-ux-pro-max/SKILL.md:67-91,219-292` | Well-structured `MASTER.md` hierarchical override pattern and pre-delivery accessibility checklist. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Fix `.agents/` Script Paths & Reconcile Stack/Dataset Counts (`SKL-UUX2-01-F01`)
```diff
--- a/.agents/skills/ui-ux-pro-max/SKILL.md
+++ b/.agents/skills/ui-ux-pro-max/SKILL.md
@@ -2,3 +2,3 @@
 name: ui-ux-pro-max
-description: UI/UX design intelligence. 50 styles, 21 palettes, 50 font pairings, 20 charts, 9 stacks.
+description: UI/UX design intelligence. 67 styles, 96 palettes, 57 font pairings, 25 charts, 13 stacks.
 ---
@@ -52,3 +52,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "<product_type> <industry> <keywords>" --design-system [-p "Project Name"]
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<product_type> <industry> <keywords>" --design-system [-p "Project Name"]
 ```
@@ -63,3 +63,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "beauty spa wellness service" --design-system -p "Serenity Spa"
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "beauty spa wellness service" --design-system -p "Serenity Spa"
 ```
@@ -71,3 +71,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name"
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name"
 ```
@@ -80,3 +80,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name" --page "dashboard"
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<query>" --design-system --persist -p "Project Name" --page "dashboard"
 ```
@@ -96,3 +96,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "<keyword>" --domain <domain> [-n <max_results>]
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<keyword>" --domain <domain> [-n <max_results>]
 ```
@@ -114,6 +114,6 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "<keyword>" --stack html-tailwind
-```
-
-Available stacks: `html-tailwind`, `react`, `nextjs`, `vue`, `svelte`, `swiftui`, `react-native`, `flutter`, `shadcn`, `jetpack-compose`
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "<keyword>" --stack html-tailwind
+```
+
+Available stacks (13): `html-tailwind`, `react`, `nextjs`, `vue`, `nuxtjs`, `nuxt-ui`, `svelte`, `astro`, `swiftui`, `react-native`, `flutter`, `shadcn`, `jetpack-compose`
 
@@ -168,3 +168,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "beauty spa wellness service elegant" --design-system -p "Serenity Spa"
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "beauty spa wellness service elegant" --design-system -p "Serenity Spa"
 ```
@@ -177,6 +177,6 @@
 # Get UX guidelines for animation and accessibility
-python3 skills/ui-ux-pro-max/scripts/search.py "animation accessibility" --domain ux
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "animation accessibility" --domain ux
 
 # Get alternative typography options if needed
-python3 skills/ui-ux-pro-max/scripts/search.py "elegant luxury serif" --domain typography
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "elegant luxury serif" --domain typography
 ```
@@ -186,3 +186,3 @@
 ```bash
-python3 skills/ui-ux-pro-max/scripts/search.py "layout responsive form" --stack html-tailwind
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "layout responsive form" --stack html-tailwind
 ```
@@ -199,6 +199,6 @@
 # ASCII box (default) - best for terminal display
-python3 skills/ui-ux-pro-max/scripts/search.py "fintech crypto" --design-system
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "fintech crypto" --design-system
 
 # Markdown - best for documentation
-python3 skills/ui-ux-pro-max/scripts/search.py "fintech crypto" --design-system -f markdown
+python3 .agents/skills/ui-ux-pro-max/scripts/search.py "fintech crypto" --design-system -f markdown
 ```
```
