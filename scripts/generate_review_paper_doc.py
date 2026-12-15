#!/usr/bin/env python3
"""Generate thesis-formatted NIRMAYA Academic Review Paper Word (.docx) export.

Reads ``docs/reports/nirmaya-review-paper.md`` and reuses the shared XML styling
helpers from ``scripts/generate_comparative_analysis_doc.py`` while applying the
user-approved override of Normal body text at 11 pt Times New Roman:
- A4 paper (210 mm x 297 mm), 1.5 in left binding margin, 1.0 in top/right/bottom
- Times New Roman, #000000 ink across Heading 1-4 (16/14/12/12 pt), Normal (11 pt,
  1.5 line spacing, justified, 6 pt space after), Caption (10.5 pt italic),
  Footnote Text (10 pt), Footer (11 pt)
- Unnumbered Cover/Title Page -> Roman front matter (native Word TOC, Abstract,
  Keywords) -> Next Page break -> Arabic page numbering (1+) from Section 5
- Dark Navy (#1F3864) table headers with w:cantSplit and repeating w:tblHeader
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_comparative_analysis_doc import (  # noqa: E402
    BLACK,
    HEADER_NAVY_HEX,
    _add_footer_page_number,
    _add_formatted_runs,
    _configure_section_margins,
    _configure_section_page_numbers,
    _configure_word_styles,
    _enable_auto_update_fields,
    _insert_native_word_toc,
    _parse_table,
    _render_table,
    _set_cell_margins,
    _set_cell_shading,
    _set_row_cant_split,
    _set_run_font,
    _set_table_borders,
)
from docx import Document  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Inches, Pt  # noqa: E402


BODY_PT = 11.0


def _apply_review_paper_overrides(doc: Document) -> None:
    """Apply explicit 11 pt Normal/List Bullet override per user review."""
    for style_name in ("Normal", "List Bullet"):
        if style_name not in doc.styles:
            continue
        st = doc.styles[style_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(BODY_PT)
        st.font.color.rgb = BLACK
        pf = st.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(6)


def _split_markdown_parts(md_text: str) -> Tuple[dict[str, str], List[Tuple[int, str]], List[str]]:
    """Extract cover metadata, Abstract/Keywords, TOC entries, and body lines."""
    lines = md_text.splitlines()
    title = lines[0].lstrip("# ").strip()
    meta: dict[str, str] = {"title": title}
    for line in lines[1:10]:
        s = line.strip()
        if s.startswith("**Authors:**"):
            meta["authors"] = s.replace("**Authors:**", "").strip()
        elif s.startswith("**Affiliation:**"):
            meta["affiliation"] = s.replace("**Affiliation:**", "").strip()
        elif s.startswith("**Corresponding Author:**"):
            meta["corresponding"] = s.replace("**Corresponding Author:**", "").strip()

    body_start = 0
    for i, line in enumerate(lines):
        if line.strip().startswith("## 5."):
            body_start = i
            break

    front_text = "\n".join(lines[:body_start])
    m_abs = re.search(r"(?s)## 3\. Abstract\s+(.*?)(?=\n## 4\.)", front_text)
    m_kw = re.search(r"(?s)## 4\. Keywords\s+(.*?)(?=\n---|\Z)", front_text)
    meta["abstract"] = m_abs.group(1).strip() if m_abs else ""
    meta["keywords"] = m_kw.group(1).strip() if m_kw else ""

    body_lines = lines[body_start:]
    toc_entries: List[Tuple[int, str]] = [
        (1, "ABSTRACT"),
        (1, "KEYWORDS"),
    ]
    for line in body_lines:
        s = line.strip()
        if s.startswith("## "):
            toc_entries.append((1, s[3:].strip()))
        elif s.startswith("### "):
            toc_entries.append((2, s[4:].strip()))

    return meta, toc_entries, body_lines


def _add_cover_page(doc: Document, meta: dict[str, str]) -> None:
    """Build unnumbered academic review paper title/cover page."""
    _configure_section_margins(doc.sections[0])
    doc.sections[0].different_first_page_header_footer = False
    _configure_section_page_numbers(doc.sections[0], fmt=None, start=None)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(36)
    spacer.paragraph_format.space_after = Pt(12)

    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_after = Pt(18)
    _add_formatted_runs(
        p_tag,
        "ACADEMIC REVIEW PAPER",
        "Times New Roman",
        12.0,
        BLACK,
        bold=True,
        all_caps=True,
    )

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.35
    p_title.paragraph_format.space_before = Pt(8)
    p_title.paragraph_format.space_after = Pt(28)
    _add_formatted_runs(
        p_title,
        meta["title"],
        "Times New Roman",
        18.0,
        BLACK,
        bold=True,
    )

    p_rule = doc.add_paragraph()
    p_rule.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rule.paragraph_format.space_after = Pt(24)
    _add_formatted_runs(p_rule, "________________________________________", "Times New Roman", 11.0, BLACK)

    p_auth_hdr = doc.add_paragraph()
    p_auth_hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth_hdr.paragraph_format.space_after = Pt(6)
    _add_formatted_runs(p_auth_hdr, "AUTHORS", "Times New Roman", 11.0, BLACK, bold=True)

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(10)
    p_auth.paragraph_format.line_spacing = 1.35
    _add_formatted_runs(p_auth, meta.get("authors", ""), "Times New Roman", 12.0, BLACK, bold=False)

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_after = Pt(8)
    p_aff.paragraph_format.line_spacing = 1.35
    _add_formatted_runs(p_aff, meta.get("affiliation", ""), "Times New Roman", 11.0, BLACK, italic=True)

    p_corr = doc.add_paragraph()
    p_corr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_corr.paragraph_format.space_after = Pt(36)
    _add_formatted_runs(
        p_corr,
        f"*Corresponding Author: {meta.get('corresponding', '')}",
        "Times New Roman",
        11.0,
        BLACK,
    )

    # Compact thesis-style metadata summary box
    rows = [
        ("Document Type", "Structured Multi-Database Academic Review Paper (13-Section Format)"),
        ("Primary Scope", "Patient Information Systems (EMR / EHR / PHR), HL7 FHIR R4, ABDM, DPDP Act 2023 & NIRMAYA"),
        ("Literature Horizon", "2015–2026 (36 Verified References; 31/36 = 86.1% Published 2016–2025)"),
        ("Citation Style", "IEEE Numbered Format ([1]–[36])"),
        ("Institution", "Bengal College of Engineering and Technology, Durgapur, West Bengal, India"),
        ("Year", "2026"),
    ]
    tbl = doc.add_table(rows=len(rows), cols=2)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, border_color="64748B")
    for idx, (label, value) in enumerate(rows):
        row = tbl.rows[idx]
        _set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(1.75)
        c1.width = Inches(4.00)
        _set_cell_shading(c0, HEADER_NAVY_HEX)
        _set_cell_shading(c1, "F8FAFC" if idx % 2 == 0 else "FFFFFF")
        _set_cell_margins(c0, top=60, bottom=60, left=80, right=80)
        _set_cell_margins(c1, top=60, bottom=60, left=80, right=80)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.space_after = Pt(0)
        _add_formatted_runs(p0, label, "Times New Roman", 10.0, BLACK, bold=True)
        p0.runs[0].font.color.rgb = _white_rgb()
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing = 1.15
        _add_formatted_runs(p1, value, "Times New Roman", 10.0, BLACK)


def _white_rgb():
    from docx.shared import RGBColor

    return RGBColor(0xFF, 0xFF, 0xFF)


def _add_front_matter(doc: Document, meta: dict[str, str], toc_entries: List[Tuple[int, str]]) -> None:
    """Insert Roman-numeral front matter: TOC, Abstract, and Keywords."""
    sec_fm = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec_fm)
    sec_fm.header.is_linked_to_previous = False
    sec_fm.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec_fm, fmt="lowerRoman", start=1)
    _add_footer_page_number(sec_fm, fmt="lowerRoman", start=1)

    _insert_native_word_toc(doc, toc_entries)
    doc.add_page_break()

    p_abs_h = doc.add_paragraph(style="Heading 1")
    _add_formatted_runs(p_abs_h, "Abstract", "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    p_abs = doc.add_paragraph(style="Normal")
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.5
    p_abs.paragraph_format.space_after = Pt(12)
    _add_formatted_runs(p_abs, meta["abstract"], "Times New Roman", BODY_PT, BLACK)

    p_kw_h = doc.add_paragraph(style="Heading 1")
    p_kw_h.paragraph_format.space_before = Pt(18)
    _add_formatted_runs(p_kw_h, "Keywords", "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    p_kw = doc.add_paragraph(style="Normal")
    p_kw.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_kw.paragraph_format.line_spacing = 1.5
    p_kw.paragraph_format.space_after = Pt(6)
    _add_formatted_runs(p_kw, meta["keywords"], "Times New Roman", BODY_PT, BLACK, italic=True)


def _render_body(doc: Document, body_lines: List[str]) -> None:
    """Render Arabic-numbered Sections 5-13 using strict thesis formatting."""
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec_body)
    sec_body.header.is_linked_to_previous = False
    sec_body.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec_body, fmt="decimal", start=1)
    _add_footer_page_number(sec_body, fmt="decimal", start=1)

    in_references = False
    idx = 0
    total = len(body_lines)
    while idx < total:
        raw = body_lines[idx]
        s = raw.strip()
        if not s or s == "---":
            idx += 1
            continue

        if s.startswith("## "):
            heading_txt = s[3:].strip()
            in_references = heading_txt.startswith("13.")
            if not heading_txt.startswith("5."):
                p_h = doc.add_paragraph(style="Heading 1")
                p_h.paragraph_format.space_before = Pt(14)
            else:
                p_h = doc.add_paragraph(style="Heading 1")
            _add_formatted_runs(p_h, heading_txt, "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)
            idx += 1
            continue

        if s.startswith("### "):
            p_h = doc.add_paragraph(style="Heading 2")
            _add_formatted_runs(p_h, s[4:].strip(), "Times New Roman", 14.0, BLACK, bold=True)
            idx += 1
            continue

        if s.startswith("#### "):
            p_h = doc.add_paragraph(style="Heading 3")
            _add_formatted_runs(p_h, s[5:].strip(), "Times New Roman", 12.0, BLACK, bold=True)
            idx += 1
            continue

        if re.match(r"^\*\*Table\s+\d+\.\d+:", s):
            cap_txt = s.strip("*")
            p_cap = doc.add_paragraph(style="Caption")
            p_cap.paragraph_format.keep_with_next = True
            _add_formatted_runs(p_cap, cap_txt, "Times New Roman", 10.5, BLACK, italic=True)
            idx += 1
            continue

        if s.startswith("|"):
            rows, idx = _parse_table(body_lines, idx)
            _render_table(doc, rows)
            continue

        if s.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(6)
            _add_formatted_runs(p, s[2:].strip(), "Times New Roman", BODY_PT, BLACK)
            idx += 1
            continue

        if re.match(r"^\d+\.\s+", s):
            p = doc.add_paragraph(style="Normal")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Inches(0.28)
            p.paragraph_format.first_line_indent = Inches(-0.22)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(6)
            _add_formatted_runs(p, s, "Times New Roman", BODY_PT, BLACK)
            idx += 1
            continue

        if in_references and re.match(r"^\[\d+\]\s", s):
            p = doc.add_paragraph(style="Normal")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Inches(0.36)
            p.paragraph_format.first_line_indent = Inches(-0.36)
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_after = Pt(4)
            _add_formatted_runs(p, s, "Times New Roman", BODY_PT, BLACK)
            idx += 1
            continue

        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        _add_formatted_runs(p, s, "Times New Roman", BODY_PT, BLACK)
        idx += 1


def build_docx(md_path: Path, out_paths: List[Path]) -> None:
    """Compile Markdown review paper into thesis-styled Word (.docx) copies."""
    md_text = md_path.read_text(encoding="utf-8")
    meta, toc_entries, body_lines = _split_markdown_parts(md_text)

    doc = Document()
    _configure_word_styles(doc)
    _apply_review_paper_overrides(doc)
    _enable_auto_update_fields(doc)

    _add_cover_page(doc, meta)
    _add_front_matter(doc, meta, toc_entries)
    _render_body(doc, body_lines)

    for out_p in out_paths:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(out_p))
        digest = hashlib.sha256(out_p.read_bytes()).hexdigest()[:12]
        print(f"Saved {out_p} ({out_p.stat().st_size} bytes, sha256={digest}...)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("docs/reports/nirmaya-review-paper.md"),
        help="Input Markdown review paper path.",
    )
    parser.add_argument(
        "--outputs",
        type=Path,
        nargs="+",
        default=[
            Path("docs/reports/nirmaya-review-paper.docx"),
            Path("NIRMAYA_Review_Paper.docx"),
        ],
        help="Output .docx paths.",
    )
    args = parser.parse_args()
    build_docx(args.input, args.outputs)


if __name__ == "__main__":
    main()
