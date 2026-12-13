#!/usr/bin/env python3
"""Generate clean GitBook Audit & Engineering Journey hubs and validate links.

Keeps ``docs/SUMMARY.md`` uncluttered while exposing 100% of existing audit
reports (``docs/audit/**/*.md``) inside a single one-click page
(``docs/audit/README.md``) and all daily/weekly journey logs (Months 1-5,
Days 1-95) inside ``docs/journey/overview.md``.
"""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


AUDIT_STATIC_EXCLUDES = {"README.md"}


def _first_heading(md_file: Path) -> str:
    """Extract the first Markdown H1/H2 heading from a file, or format its stem."""
    try:
        for line in md_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("# "):
                return s[2:].strip()
    except OSError:
        pass
    return md_file.stem.replace("-", " ").replace("_", " ").title()


def _natural_key(path_str: str) -> Tuple:
    """Sort paths naturally so day-2 comes before day-10 and week-2 before week-10."""
    parts = re.split(r"(\d+)", path_str.lower())
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts)


def _group_audit_report_files(report_files: List[str]) -> List[Tuple[str, List[str]]]:
    """Bucket ``*.report.md`` paths into readable GitBook accordion groups."""
    buckets: Dict[str, List[str]] = defaultdict(list)
    for rel in report_files:
        if rel.startswith("02_backend/alembic/"):
            buckets["Phase 2 · Backend Database & Alembic Migrations (`02_backend/alembic`)"] .append(rel)
        elif rel.startswith("02_backend/app/abdm/"):
            buckets["Phase 2 · Backend ABDM Client & Cryptography (`02_backend/app/abdm`)"] .append(rel)
        elif rel.startswith("02_backend/app/api/"):
            buckets["Phase 2 · Backend FastAPI Routers & Endpoints (`02_backend/app/api`)"] .append(rel)
        elif rel.startswith(("02_backend/app/core/", "02_backend/app/db/", "02_backend/app/fhir/", "02_backend/app/__init__")):
            buckets["Phase 2 · Backend Core, DB Session & HL7 FHIR R4 (`02_backend/app/core|db|fhir`)"] .append(rel)
        elif rel.startswith("02_backend/app/models/"):
            buckets["Phase 2 · Backend SQLAlchemy 2.0 ORM Models (`02_backend/app/models`)"] .append(rel)
        elif rel.startswith("02_backend/app/schemas/"):
            buckets["Phase 2 · Backend Pydantic v2 Schemas (`02_backend/app/schemas`)"] .append(rel)
        elif rel.startswith("02_backend/app/services/"):
            buckets["Phase 2 · Backend Domain Services (`02_backend/app/services`)"] .append(rel)
        elif rel.startswith("02_backend/"):
            buckets["Phase 2 · Backend Package & Entrypoint (`02_backend`)"] .append(rel)
        elif rel.startswith("03_frontend/src/app/"):
            buckets["Phase 3 · Frontend Next.js App Router Portals (`03_frontend/src/app`)"] .append(rel)
        elif rel.startswith("03_frontend/src/components/clinical/"):
            buckets["Phase 3 · Frontend Clinical, Admin & Lab Components (`03_frontend/components/clinical`)"] .append(rel)
        elif rel.startswith("03_frontend/src/components/patient/"):
            buckets["Phase 3 · Frontend Patient & Citizen Vault Components (`03_frontend/components/patient`)"] .append(rel)
        elif rel.startswith("03_frontend/"):
            buckets["Phase 3 · Frontend UI Primitives, Hooks, Context & API Lib (`03_frontend`)"] .append(rel)
        elif rel.startswith("04_docs/docs/journey/"):
            buckets["Phase 4 · Documentation Engineering Journey Audits (`04_docs/journey`)"] .append(rel)
        elif rel.startswith("04_docs/docs/reports/"):
            buckets["Phase 4 · Documentation Reports & Comparative Monograph Audits (`04_docs/reports`)"] .append(rel)
        elif rel.startswith("04_docs/"):
            buckets["Phase 4 · Root Docs, Architecture, Standards & Governance Audits (`04_docs`)"] .append(rel)
        elif rel.startswith("05_ai_skills/"):
            buckets["Phase 5 · AI Skills, Design Systems & Prompt Tooling Audits (`05_ai_skills`)"] .append(rel)
        elif rel.startswith("06_config_tests_infra/backend/tests/"):
            buckets["Phase 6 · Backend Pytest Suite Audits (`06_config_tests_infra/backend/tests`)"] .append(rel)
        else:
            buckets["Phase 6 · Root Infrastructure, Docker, Caddy, Lockfiles & Scripts (`06_config_tests_infra`)"] .append(rel)

    ordered = [
        "Phase 2 · Backend Core, DB Session & HL7 FHIR R4 (`02_backend/app/core|db|fhir`)",
        "Phase 2 · Backend SQLAlchemy 2.0 ORM Models (`02_backend/app/models`)",
        "Phase 2 · Backend Pydantic v2 Schemas (`02_backend/app/schemas`)",
        "Phase 2 · Backend Domain Services (`02_backend/app/services`)",
        "Phase 2 · Backend FastAPI Routers & Endpoints (`02_backend/app/api`)",
        "Phase 2 · Backend ABDM Client & Cryptography (`02_backend/app/abdm`)",
        "Phase 2 · Backend Database & Alembic Migrations (`02_backend/alembic`)",
        "Phase 2 · Backend Package & Entrypoint (`02_backend`)",
        "Phase 3 · Frontend Next.js App Router Portals (`03_frontend/src/app`)",
        "Phase 3 · Frontend Clinical, Admin & Lab Components (`03_frontend/components/clinical`)",
        "Phase 3 · Frontend Patient & Citizen Vault Components (`03_frontend/components/patient`)",
        "Phase 3 · Frontend UI Primitives, Hooks, Context & API Lib (`03_frontend`)",
        "Phase 4 · Root Docs, Architecture, Standards & Governance Audits (`04_docs`)",
        "Phase 4 · Documentation Reports & Comparative Monograph Audits (`04_docs/reports`)",
        "Phase 4 · Documentation Engineering Journey Audits (`04_docs/journey`)",
        "Phase 5 · AI Skills, Design Systems & Prompt Tooling Audits (`05_ai_skills`)",
        "Phase 6 · Root Infrastructure, Docker, Caddy, Lockfiles & Scripts (`06_config_tests_infra`)",
        "Phase 6 · Backend Pytest Suite Audits (`06_config_tests_infra/backend/tests`)",
    ]
    return [(title, sorted(buckets[title], key=_natural_key)) for title in ordered if buckets[title]]


def generate_audit_hub(docs_dir: Path) -> int:
    """Build single-page ``docs/audit/README.md`` indexing all markdown files in ``docs/audit``."""
    audit_dir = docs_dir / "audit"
    all_md = sorted(
        (
            str(p.relative_to(audit_dir)).replace("\\", "/")
            for p in audit_dir.rglob("*.md")
            if str(p.relative_to(audit_dir)).replace("\\", "/") not in AUDIT_STATIC_EXCLUDES
        ),
        key=_natural_key,
    )

    report_files = [f for f in all_md if f.endswith(".report.md")]
    groups = _group_audit_report_files(report_files)

    lines: List[str] = [
        "# NIRMAYA Codebase Technical Audit & Findings Hub",
        "",
        "All **781 repository audit documents** (`768` per-file source/documentation/infra reports, `5` Phase 1 baseline architecture reports, `5` layer synthesis reports, `1` chronological timeline, `00_MANIFEST.md`, and `PROGRESS.md`) are consolidated onto this single one-click index page to keep the GitBook left sidebar focused and clutter-free.",
        "",
        "---",
        "",
        "## 1. Executive Audit Scorecard",
        "",
        "| Metric | Observed Count | Status | Notes |",
        "| :--- | :---: | :--- | :--- |",
        "| **Total Tracked Files** | `789` | Complete | Full monorepo & docs inventory (`179,264` LOC audited) |",
        "| **Source & Doc Reports Audited** | `768 / 768` (`100.0%`) | Complete | `20` binary assets cataloged + `1` `.gitkeep` excluded |",
        "| **Severity Breakdown** | `3 S0` · `275 S1` · `723 S2` | Documented | Detailed remediation diffs tracked in [PROGRESS.md](PROGRESS.md) |",
        "| **Indexed Audit Markdown Files on This Page** | **`" + str(len(all_md)) + "`** | 100% Linked | Zero sidebar clutter; zero deleted audit reports |",
        "",
        "---",
        "",
        "## 2. Core Audit Baselines & Subsystem Layer Summaries (One-Click Access)",
        "",
        "| Category | Document | Scope |",
        "| :--- | :--- | :--- |",
        "| **Master Index** | [Audit Manifest & Complete File Inventory (`00_MANIFEST.md`)](00_MANIFEST.md) | `789`-file scope inventory & hotspot map |",
        "| **Findings Tracker** | [Audit Execution Progress & Severity Ledger (`PROGRESS.md`)](PROGRESS.md) | All `S0 / S1 / S2 / S3` audit findings & batch progress |",
        "| **Phase 1 Overview** | [System Component Architecture (`01_overview/architecture.md`)](01_overview/architecture.md) | Runtime request flows, async boundaries & planes |",
        "| **Phase 1 Overview** | [Technology Stack & Dependencies (`01_overview/stack.md`)](01_overview/stack.md) | Verified frameworks, cryptography & packages |",
        "| **Phase 1 Overview** | [Repository Folder Map (`01_overview/folder_map.md`)](01_overview/folder_map.md) | Monorepo structural breakdown |",
        "| **Phase 1 Overview** | [Execution, Build & Deployment (`01_overview/run_build_deploy.md`)](01_overview/run_build_deploy.md) | Local dev, Docker, Edge & Vercel builds |",
        "| **Phase 1 Overview** | [Early Static Security Sweep (`01_overview/early_security_sweep.md`)](01_overview/early_security_sweep.md) | Secrets, auth boundaries & static risk scan |",
        "| **Phase 2 Layer Summary** | [Backend Subsystem Synthesis (`02_backend/_layer_summary.md`)](02_backend/_layer_summary.md) | `243` backend API, ORM, FHIR & service files |",
        "| **Phase 3 Layer Summary** | [Frontend Subsystem Synthesis (`03_frontend/_layer_summary.md`)](03_frontend/_layer_summary.md) | `120` Next.js App Router, clinical & patient UI files |",
        "| **Phase 4 Layer Summary** | [Documentation & Governance Synthesis (`04_docs/_layer_summary.md`)](04_docs/_layer_summary.md) | `209` architecture, journey & report documents |",
        "| **Phase 5 Layer Summary** | [AI Skills & Tooling Synthesis (`05_ai_skills/_layer_summary.md`)](05_ai_skills/_layer_summary.md) | `65` agent skills, CSVs & generator scripts |",
        "| **Phase 6 Layer Summary** | [Config, Tests & Infrastructure Synthesis (`06_config_tests_infra/_layer_summary.md`)](06_config_tests_infra/_layer_summary.md) | `131` Docker, Caddy, scripts & pytest files |",
        "| **Cross-Cutting** | [Development Chronology & Milestone Timeline (`07_cross_cutting/dev_timeline.md`)](07_cross_cutting/dev_timeline.md) | Full cross-phase chronological timeline |",
        "",
        "---",
        "",
        "## 3. Complete Per-File Audit Reports (`" + str(len(report_files)) + "` Files Grouped by Subsystem)",
        "",
        "Expand any category below to open the individual audit report in one click.",
        "",
    ]

    for title, items in groups:
        lines.append("<details>")
        lines.append(f"<summary><strong>{title}</strong> — {len(items)} reports</summary>")
        lines.append("")
        for rel in items:
            # Strip trailing .report.md and any leading phase prefix for crisp readable labels
            label = rel[: -len(".report.md")]
            for prefix in (
                "02_backend/",
                "03_frontend/",
                "04_docs/",
                "05_ai_skills/",
                "06_config_tests_infra/",
            ):
                if label.startswith(prefix):
                    label = label[len(prefix) :]
                    break
            lines.append(f"- [`{label}`]({rel})")
        lines.append("")
        lines.append("</details>")
        lines.append("")

    (audit_dir / "README.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return len(all_md)


def update_journey_hub(docs_dir: Path) -> int:
    """Append an idempotent Section 4 index of all Months 1-5, Weeks & Days 1-95 to ``docs/journey/overview.md``."""
    journey_dir = docs_dir / "journey"
    overview_path = journey_dir / "overview.md"
    existing = overview_path.read_text(encoding="utf-8").replace("\r\n", "\n")

    marker = "## 4. Complete 95-Day Engineering Archive (Months 1–5)"
    base = existing.split(marker, 1)[0].rstrip()
    if base.endswith("---"):
        base = base[:-3].rstrip()

    lines: List[str] = [
        base,
        "",
        "---",
        "",
        marker,
        "",
        "All **Month 1–5 overviews, weekly plans, retrospectives, and Days 1–95 daily engineering logs** live directly below so you can browse any milestone in one click without cluttering the GitBook sidebar.",
        "",
    ]

    linked_count = 0
    for m_num in range(1, 6):
        m_dir = journey_dir / f"month-{m_num}"
        if not m_dir.exists():
            continue
        md_files = sorted(
            (p.name for p in m_dir.glob("*.md")),
            key=_natural_key,
        )
        overview_link = f"month-{m_num}/overview.md" if "overview.md" in md_files else None
        retro_files = [f for f in md_files if "retrospective" in f]
        week_files = [f for f in md_files if f.startswith("week-") or f in ("architecture-audit.md", "calcom-design-system-migration.md")]
        day_files = [f for f in md_files if f.startswith("day-")]

        m_title = _first_heading(m_dir / "overview.md") if overview_link else f"Month {m_num}"
        lines.append(f"### {m_title}")
        lines.append("")
        if overview_link:
            lines.append(f"- **Primary Overview:** [{m_title}]({overview_link})")
            linked_count += 1
        for rf in retro_files:
            r_title = _first_heading(m_dir / rf)
            lines.append(f"- **Retrospective:** [{r_title}](month-{m_num}/{rf})")
            linked_count += 1
        lines.append("")

        sub_items = [f for f in week_files if f not in retro_files] + day_files
        if sub_items:
            lines.append("<details>")
            lines.append(
                f"<summary><strong>Month {m_num} Weekly Plans, Reviews & Daily Micro-Commit Logs</strong> — {len(sub_items)} pages</summary>"
            )
            lines.append("")
            for fname in sub_items:
                f_title = _first_heading(m_dir / fname)
                lines.append(f"- [{f_title}](month-{m_num}/{fname})")
                linked_count += 1
            lines.append("")
            lines.append("</details>")
            lines.append("")

    overview_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return linked_count


def _extract_links(md_text: str) -> List[str]:
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", md_text)


def verify_all(docs_dir: Path) -> None:
    """Assert 100% link validity, zero ../ escapes in SUMMARY, and complete audit/journey coverage."""
    summary_path = docs_dir / "SUMMARY.md"
    summary_text = summary_path.read_text(encoding="utf-8")
    summary_links = _extract_links(summary_text)
    assert summary_links, "SUMMARY.md contains no links"
    for lnk in summary_links:
        assert not lnk.startswith(".."), f"Out-of-docs parent link in SUMMARY.md: {lnk}"
        assert (docs_dir / lnk).exists(), f"Broken SUMMARY link: {lnk}"
    assert len(summary_links) == len(set(summary_links)), "Duplicate links found in SUMMARY.md"
    assert len(summary_links) <= 40, f"Sidebar still cluttered ({len(summary_links)} links)"

    # Verify audit/README.md links and 100% file coverage
    audit_dir = docs_dir / "audit"
    audit_hub = audit_dir / "README.md"
    assert audit_hub.exists(), "docs/audit/README.md missing"
    audit_links = [l for l in _extract_links(audit_hub.read_text(encoding="utf-8")) if not l.startswith(("http", "#"))]
    for lnk in audit_links:
        assert (audit_dir / lnk).exists(), f"Broken link inside docs/audit/README.md: {lnk}"
    disk_audit = {
        str(p.relative_to(audit_dir)).replace("\\", "/")
        for p in audit_dir.rglob("*.md")
        if str(p.relative_to(audit_dir)).replace("\\", "/") not in AUDIT_STATIC_EXCLUDES
    }
    missing_audit = disk_audit - set(audit_links)
    assert not missing_audit, f"Unindexed audit files: {sorted(missing_audit)[:5]}"

    # Verify journey/overview.md links and 100% coverage of month-*/*.md
    journey_dir = docs_dir / "journey"
    journey_hub = journey_dir / "overview.md"
    j_links = [
        l.lstrip("./")
        for l in _extract_links(journey_hub.read_text(encoding="utf-8"))
        if not l.startswith(("http", "#")) and not l.startswith("../")
    ]
    for lnk in j_links:
        assert (journey_dir / lnk).exists(), f"Broken link inside docs/journey/overview.md: {lnk}"
    disk_journey = {
        str(p.relative_to(journey_dir)).replace("\\", "/")
        for p in journey_dir.glob("month-*/*.md")
    }
    missing_journey = disk_journey - set(j_links)
    assert not missing_journey, f"Unindexed journey files: {sorted(missing_journey)[:5]}"

    # Verify docs/README.md internal links
    readme_links = [l for l in _extract_links((docs_dir / "README.md").read_text(encoding="utf-8")) if not l.startswith(("http", "#"))]
    for lnk in readme_links:
        assert not lnk.startswith(".."), f"Out-of-docs link in docs/README.md: {lnk}"
        assert (docs_dir / lnk).exists(), f"Broken link in docs/README.md: {lnk}"

    print(
        f"VERIFIED GITBOOK HUBS: SUMMARY={len(summary_links)} links (0 escapes, 0 dupes, 0 broken), "
        f"AUDIT_HUB={len(disk_audit)}/{len(disk_audit)} files indexed (0 broken), "
        f"JOURNEY_HUB={len(disk_journey)}/{len(disk_journey)} month/week/day files indexed (0 broken)",
        flush=True,
    )


def main() -> None:
    root = Path(__file__).parent.parent.absolute()
    docs_dir = root / "docs"
    parser = argparse.ArgumentParser(description="Generate & validate GitBook Audit/Journey hubs.")
    parser.add_argument("--check", action="store_true", help="Only verify links and coverage without writing.")
    args = parser.parse_args()

    if not args.check:
        n_audit = generate_audit_hub(docs_dir)
        n_journey = update_journey_hub(docs_dir)
        print(f"GENERATED HUBS: docs/audit/README.md ({n_audit} audit files), docs/journey/overview.md ({n_journey} journey links)")

    verify_all(docs_dir)


if __name__ == "__main__":
    main()
