#!/usr/bin/env python3
"""Generate BCET-formatted NIRMAYA Project 1 Report (.docx) from Markdown source.

Reads ``docs/reports/nirmaya-project-1-report.md`` and ``docs/reports/images/*``,
applies official BCET cover/front-matter geometry, injects dynamic Word
``PAGEREF`` bookmark fields for TOC/List pagination, enforces ``w:cantSplit``
and repeating ``w:tblHeader`` across page-spanning tables, and exports synchronized
``.docx`` copies to both ``docs/reports/nirmaya-project-1-report.docx`` and
``NIRMAYA_Project_1_Report.docx`` at the repository root.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "python-docx is required (run via backend/.venv or install python-docx)."
    ) from exc


NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x25, 0x63, 0xEB)
CHARCOAL = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
BLACK = RGBColor(0x11, 0x18, 0x27)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_color}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table, border_color: str = "94A3B8") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def _add_bookmark(paragraph, bm_id: int, bm_name: str) -> None:
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bm_id))
    start.set(qn("w:name"), bm_name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bm_id))
    p_elem = paragraph._p
    p_elem.insert(0, start)
    p_elem.append(end)


def _add_page_number_field(paragraph, fmt: str = "arabic", start: int = 1) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_val = paragraph.add_run("i" if fmt == "lowerRoman" else str(start))
    run_val.font.name = "Georgia"
    run_val.font.size = Pt(10.5)
    run_val.font.color.rgb = CHARCOAL

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _enable_auto_update_fields(doc: Document) -> None:
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        settings_el.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


def _configure_section_page_numbers(section, fmt: Optional[str], start: Optional[int]) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgNumType"))
    if existing is not None:
        sectPr.remove(existing)
    if fmt is not None:
        pgNum = OxmlElement("w:pgNumType")
        pgNum.set(qn("w:fmt"), fmt)
        if start is not None:
            pgNum.set(qn("w:start"), str(start))
        sectPr.append(pgNum)


def _add_pageref_field(paragraph, bm_name: str, fallback_text: str, bold: bool = False) -> None:
    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" PAGEREF {bm_name} \\h "
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_val = paragraph.add_run(fallback_text)
    run_val.font.name = "Calibri"
    run_val.font.size = Pt(10)
    run_val.font.bold = bold
    run_val.font.color.rgb = CHARCOAL

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _clean_math_symbols(text: str) -> str:
    replacements = {
        r"$\mathbb{F}_{2^{255}-19}$": "𝔽₂₂₅₅₋₁₉",
        r"$t_e = (t_o + 4t_m + t_p)/6$": "tₑ = (tₒ + 4tₘ + tₚ) / 6",
        r"$t_o$": "tₒ",
        r"$t_m$": "tₘ",
        r"$t_p$": "tₚ",
        r"$t_e$": "tₑ",
        r"$p$": "p",
        r"$< 0.001$": "< 0.001",
        r"$d$": "d",
        r"$O(n)$": "O(n)",
        r"$t$": "t",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def _add_formatted_runs(
    paragraph,
    text: str,
    base_font: str = "Georgia",
    base_size: float = 10.5,
    base_color: RGBColor = BLACK,
    default_bold: bool = False,
    default_italic: bool = False,
) -> None:
    text = _clean_math_symbols(text)
    pattern = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            r = paragraph.add_run(text[pos : match.start()])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.font.bold = default_bold
            r.font.italic = default_italic

        tok = match.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            r = paragraph.add_run(tok[3:-3])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.font.bold = True
            r.font.italic = True
        elif tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.font.bold = True
            r.font.italic = default_italic
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = base_font
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.font.bold = default_bold
            r.font.italic = True
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(base_size - 1.0, 8.5))
            r.font.color.rgb = CHARCOAL
            r.font.bold = default_bold
            r.font.italic = default_italic
        pos = match.end()

    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name = base_font
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color
        r.font.bold = default_bold
        r.font.italic = default_italic


def _apply_front_matter_placeholders(text: str, args: argparse.Namespace) -> str:
    text = text.replace(
        "NIRMAYA: A Unified Health Interoperability Network & Longitudinal Patient Health Vault",
        args.title,
    )
    text = text.replace("**Suryansh Swarn** — `[Reg. No.]`", f"**Suryansh Swarn** — {args.reg_suryansh}")
    text = text.replace("**Rishu Sah** — `[Reg. No.]`", f"**Rishu Sah** — {args.reg_rishu}")
    text = text.replace("**Sanchay** — `[Reg. No.]`", f"**Sanchay** — {args.reg_sanchay}")
    text = text.replace("**Sachin Kumar** — `[Reg. No.]`", f"**Sachin Kumar** — {args.reg_sachin}")
    text = text.replace("`[Roll Nos.]`", args.roll_nos)
    text = text.replace("`[Guide Name, Designation]`", args.guide)
    text = text.replace("`[HoD Name]`", args.hod)
    text = text.replace("`[HoD (IT) Name]`", args.hod)
    text = text.replace("`[Co-ordinator Name]`", args.coordinator)
    text = text.replace("Place: Durgapur", f"Place: {args.place}")
    text = text.replace("Date: __________", f"Date: {args.date}")
    return text


def _toc_label_to_bookmark(label: str) -> Optional[str]:
    low = label.lower()
    if low == "abstract":
        return "bm_abstract"
    if low == "list of tables":
        return "bm_lot"
    if low == "list of figures":
        return "bm_lof"
    if low == "list of symbols":
        return "bm_los"
    if low == "list of abbreviations":
        return "bm_loa"
    if low.startswith("references"):
        return "bm_refs"
    m_ch = re.match(r"chapter\s+(\d+)", low)
    if m_ch:
        return f"bm_ch_{m_ch.group(1)}"
    m_sec = re.search(r"(\d+\.\d+)", label)
    if m_sec:
        return "bm_sec_" + m_sec.group(1).replace(".", "_")
    return None


def _heading_to_bookmark(line: str) -> Optional[str]:
    clean = line.lstrip("#").replace("•", "").replace("◦", "").strip()
    low = clean.lower()
    if low == "abstract":
        return "bm_abstract"
    if low == "list of tables":
        return "bm_lot"
    if low == "list of figures":
        return "bm_lof"
    if low == "list of symbols":
        return "bm_los"
    if low == "list of abbreviations":
        return "bm_loa"
    if low.startswith("references"):
        return "bm_refs"
    m_ch = re.match(r"chapter\s+(\d+)", low)
    if m_ch:
        return f"bm_ch_{m_ch.group(1)}"
    m_sub = re.match(r"^(\d+\.\d+\.\d+|\d+\.\d+)\.", clean)
    if m_sub:
        return "bm_sec_" + m_sub.group(1).replace(".", "_")
    return None


def _parse_md_table(lines: List[str], start_idx: int) -> Tuple[List[List[str]], int]:
    rows: List[List[str]] = []
    idx = start_idx
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        raw = lines[idx].strip().strip("|")
        cells = [c.strip() for c in raw.split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c):
            rows.append(cells)
        idx += 1
    return rows, idx


def _render_table(
    doc: Document,
    rows: List[List[str]],
    avail_inches: float = 6.5,
    is_toc: bool = False,
    list_kind: Optional[str] = None,
    first_col_weights: Optional[List[float]] = None,
) -> None:
    if not rows:
        return
    num_cols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=num_cols)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    if first_col_weights and len(first_col_weights) == num_cols:
        widths = first_col_weights
    elif is_toc and num_cols == 2:
        widths = [avail_inches * 0.86, avail_inches * 0.14]
    elif list_kind in ("lot", "lof") and num_cols == 4:
        widths = [avail_inches * 0.15, avail_inches * 0.56, avail_inches * 0.19, avail_inches * 0.10]
    elif num_cols == 2:
        widths = [avail_inches * 0.28, avail_inches * 0.72]
    elif num_cols == 3:
        widths = [avail_inches * 0.24, avail_inches * 0.44, avail_inches * 0.32]
    elif num_cols == 4:
        widths = [avail_inches * 0.19, avail_inches * 0.27, avail_inches * 0.26, avail_inches * 0.28]
    elif num_cols == 7:
        widths = [
            avail_inches * 0.22,
            avail_inches * 0.16,
            avail_inches * 0.12,
            avail_inches * 0.13,
            avail_inches * 0.13,
            avail_inches * 0.12,
            avail_inches * 0.12,
        ]
    else:
        widths = [avail_inches / num_cols] * num_cols

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        _set_row_cant_split(row)
        is_hdr = r_idx == 0
        if is_hdr:
            _set_row_header(row)
        bg = "1B365D" if is_hdr else ("F8FAFC" if r_idx % 2 == 1 else "FFFFFF")
        for c_idx in range(num_cols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            val = val.replace("<br>", "\n")
            cell = row.cells[c_idx]
            cell.width = Inches(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12

            if is_toc and not is_hdr and c_idx == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                label_clean = re.sub(r"[*•◦`]", "", row_vals[0]).strip()
                bm = _toc_label_to_bookmark(label_clean)
                is_major = "**" in val or "CHAPTER" in label_clean.upper() or bm in (
                    "bm_abstract", "bm_lot", "bm_lof", "bm_los", "bm_loa", "bm_refs"
                )
                fallback = re.sub(r"[*`]", "", val).strip()
                if bm:
                    _add_pageref_field(p, bm, fallback, bold=is_major)
                else:
                    _add_formatted_runs(p, val, "Calibri", 9.5, CHARCOAL, default_bold=is_major)
            elif list_kind in ("lot", "lof") and not is_hdr and c_idx == 3:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                m_num = re.search(r"(\d+\.\d+)", row_vals[0])
                prefix = "bm_tbl_" if list_kind == "lot" else "bm_fig_"
                bm = prefix + m_num.group(1).replace(".", "_") if m_num else None
                fallback = val.strip()
                if bm:
                    _add_pageref_field(p, bm, fallback, bold=False)
                else:
                    _add_formatted_runs(p, val, "Calibri", 9.5, CHARCOAL)
            else:
                if is_hdr:
                    is_right = (is_toc and c_idx == 1) or (list_kind in ("lot", "lof") and c_idx == 3)
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_right else WD_ALIGN_PARAGRAPH.LEFT
                    _add_formatted_runs(p, val, "Arial", 9.5, WHITE, default_bold=True)
                else:
                    _add_formatted_runs(p, val, "Calibri", 9.5, CHARCOAL)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(5)


def _render_code_block(doc: Document, code_lines: List[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    row = tbl.rows[0]
    _set_row_cant_split(row)
    cell = row.cells[0]
    cell.width = Inches(6.5)
    _set_cell_shading(cell, "F1F5F9")
    _set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="18" w:space="0" w:color="2563EB"/>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("\n".join(code_lines))
    run.font.name = "Consolas"
    run.font.size = Pt(8.8)
    run.font.color.rgb = CHARCOAL
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def _configure_section_margins(sec, top: float, bottom: float, left: float, right: float) -> None:
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.top_margin = Inches(top)
    sec.bottom_margin = Inches(bottom)
    sec.left_margin = Inches(left)
    sec.right_margin = Inches(right)
    sec.header_distance = Inches(0.4)
    sec.footer_distance = Inches(0.4)


def _render_signature_table(doc: Document, reg_values: List[str], header_cols: List[str], is_cert: bool = False) -> None:
    if is_cert:
        tbl = doc.add_table(rows=2, cols=3)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [2.0, 2.0, 2.0]
        for row_idx in range(2):
            _set_row_cant_split(tbl.rows[row_idx])
            for c_idx in range(3):
                cell = tbl.rows[row_idx].cells[c_idx]
                cell.width = Inches(widths[c_idx])
                _set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if row_idx == 0:
                    r = p.add_run("\n\n_______________________\n")
                    r.font.name = "Georgia"
                    r.font.size = Pt(10.5)
                    r2 = p.add_run(header_cols[c_idx])
                    r2.font.name = "Georgia"
                    r2.font.size = Pt(10.5)
                    r2.font.bold = True
                else:
                    r3 = p.add_run(reg_values[c_idx])
                    r3.font.name = "Georgia"
                    r3.font.size = Pt(9.5)
                    r3.font.color.rgb = MUTED
        return

    names = ["Suryansh Swarn", "Rishu Sah", "Sanchay", "Sachin Kumar"]
    tbl = doc.add_table(rows=1 + len(names), cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, "334155")
    widths = [2.2, 2.2, 1.6]
    _set_row_cant_split(tbl.rows[0])
    _set_row_header(tbl.rows[0])
    for c_idx, title in enumerate(header_cols):
        cell = tbl.rows[0].cells[c_idx]
        cell.width = Inches(widths[c_idx])
        _set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(title)
        r.font.name = "Georgia"
        r.font.size = Pt(10.5)
        r.font.bold = True
    for r_idx, (sname, reg) in enumerate(zip(names, reg_values), start=1):
        _set_row_cant_split(tbl.rows[r_idx])
        for c_idx, val in enumerate((sname, reg, "")):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.width = Inches(widths[c_idx])
            _set_cell_margins(cell, top=65, bottom=65, left=90, right=90)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.name = "Georgia"
            r.font.size = Pt(10)


def build_report(args: argparse.Namespace) -> None:
    md_path = Path(args.md_source)
    img_dir = md_path.parent / "images"
    raw_text = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    raw_text = _apply_front_matter_placeholders(raw_text, args)
    sections_md = [s.strip() for s in raw_text.split("\n---\n") if s.strip()]

    doc = Document()
    _enable_auto_update_fields(doc)
    normal = doc.styles["Normal"]
    normal.font.name = "Georgia"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BLACK

    bm_counter = 1

    # Section 0: Cover Page (Page 1)
    sec0 = doc.sections[0]
    _configure_section_margins(sec0, top=0.90, bottom=0.40, left=1.25, right=1.25)
    _configure_section_page_numbers(sec0, None, None)

    cover_lines = [
        (args.title if args.title.startswith("“") else f"“{args.title}”", 16.0, True, False, 14),
        ("A", 12.0, True, False, 8),
        ("Project 1 Report", 14.0, True, False, 10),
        ("Submitted by", 11.5, True, True, 12),
        (f"Suryansh Swarn   {args.reg_suryansh}", 11.5, True, False, 2),
        (f"Rishu Sah        {args.reg_rishu}", 11.5, True, False, 2),
        (f"Sanchay          {args.reg_sanchay}", 11.5, True, False, 2),
        (f"Sachin Kumar     {args.reg_sachin}", 11.5, True, False, 14),
        ("In partial fulfilment for the award of the degree of", 11.5, True, True, 10),
        ("BACHELOR OF TECHNOLOGY", 13.0, True, False, 4),
        ("IN", 11.5, True, False, 4),
        ("INFORMATION TECHNOLOGY", 12.5, True, False, 8),
        ("At", 11.5, True, False, 6),
        ("BENGAL COLLEGE OF ENGINEERING AND TECHNOLOGY", 11.5, True, False, 6),
        ("UNDER THE GUIDANCE OF", 11.5, True, False, 8),
        (args.guide, 12.0, True, False, 14),
    ]
    for txt, sz, bld, itl, sa in cover_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(sa)
        r = p.add_run(txt)
        r.font.name = "Georgia"
        r.font.size = Pt(sz)
        r.font.bold = bld
        r.font.italic = itl
        r.font.color.rgb = BLACK

    crest_path = img_dir / "image1.jpeg"
    if crest_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(crest_path), width=Inches(1.55))

    reg_list = [args.reg_suryansh, args.reg_rishu, args.reg_sanchay, args.reg_sachin]

    # Section 1: Acknowledgements
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec1, top=1.10, bottom=0.50, left=1.25, right=1.25)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("Acknowledgements")
    r.font.name = "Georgia"
    r.font.size = Pt(16)
    r.font.bold = True

    ack_paras = [
        f"First and foremost, we would like to express our earnest gratitude and heartfelt indebtedness to our supervisor, {args.guide}, Department of Information Technology, for the privilege and the pleasure of allowing us to work under their guidance toward our Degree of Bachelor of Technology in Information Technology. Working under their supervision has been an enriching learning experience, and we sincerely thank them for all the encouragement and faith shown in our team.",
        f"We are thankful to {args.hod}, who has served as Head of the Department of Information Technology during the tenure of our studentship. We also extend our gratitude to the respected faculty members of the Department of Information Technology for their constant guidance and valuable academic feedback.",
    ]
    for para_txt in ack_paras:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.space_after = Pt(12)
        run = p.add_run(para_txt)
        run.font.name = "Georgia"
        run.font.size = Pt(11)

    for pd_txt in (f"Place: {args.place}", f"Date: {args.date}"):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14 if "Place" in pd_txt else 6)
        p.paragraph_format.space_after = Pt(18 if "Date" in pd_txt else 4)
        run = p.add_run(pd_txt)
        run.font.name = "Georgia"
        run.font.size = Pt(11)

    _render_signature_table(doc, reg_list, ["Student Name", "Registration No", "Sign"])

    # Section 2: Candidate's Declaration
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec2, top=1.10, bottom=0.50, left=1.25, right=1.25)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("Candidate’s Declaration")
    r.font.name = "Georgia"
    r.font.size = Pt(16)
    r.font.bold = True

    decl_p1 = doc.add_paragraph()
    decl_p1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    decl_p1.paragraph_format.line_spacing = 1.3
    decl_p1.paragraph_format.space_after = Pt(12)
    _add_formatted_runs(
        decl_p1,
        f"We, **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar**, bearing roll numbers **{args.roll_nos}**, hereby declare that the work presented in Project 1, entitled **“{args.title}”**, in partial fulfilment for the award of the degree of **“Bachelor of Technology”** in the Department of **Information Technology**, submitted to the Department of Information Technology, **Bengal College of Engineering and Technology**, {args.place}, is an authentic record of Project 1 work carried out under the guidance of **{args.guide}**, Department of Information Technology.",
        "Georgia",
        11.0,
        BLACK,
    )
    decl_p2 = doc.add_paragraph()
    decl_p2.paragraph_format.line_spacing = 1.3
    decl_p2.paragraph_format.space_after = Pt(24)
    _add_formatted_runs(
        decl_p2,
        "We have not submitted the matter presented in this work anywhere else for the award of any other degree or diploma.",
        "Georgia",
        11.0,
        BLACK,
    )
    for pd_txt in (f"Place: {args.place}", f"Date: {args.date}"):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(18 if "Date" in pd_txt else 6)
        run = p.add_run(pd_txt)
        run.font.name = "Georgia"
        run.font.size = Pt(11)
    _render_signature_table(doc, reg_list, ["Student Name", "Registration No", "Sign"])

    # Section 3: Certificate
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec3, top=1.10, bottom=0.50, left=1.25, right=1.25)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("Certificate")
    r.font.name = "Georgia"
    r.font.size = Pt(16)
    r.font.bold = True

    cert_p = doc.add_paragraph()
    cert_p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    cert_p.paragraph_format.line_spacing = 1.35
    cert_p.paragraph_format.space_after = Pt(14)
    _add_formatted_runs(
        cert_p,
        f"Certified that the Project Report entitled **“{args.title}”**, submitted by **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar** bearing roll numbers **{args.roll_nos}**, in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology of Bengal College of Engineering and Technology, {args.place}, is a record of the students’ own work carried out under my supervision and guidance. To the best of my knowledge, this Project 1 work has not been submitted to any institution other than Bengal College of Engineering and Technology or any affiliated university for the award of any degree.",
        "Georgia",
        11.0,
        BLACK,
    )
    cert_p2 = doc.add_paragraph()
    cert_p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    cert_p2.paragraph_format.line_spacing = 1.35
    cert_p2.paragraph_format.space_after = Pt(48)
    _add_formatted_runs(
        cert_p2,
        "It is further understood that by this certificate the undersigned does not endorse or approve of any statement made, opinion expressed, or conclusion drawn therein, but approves Project 1 solely for the academic purpose for which it is submitted.",
        "Georgia",
        11.0,
        BLACK,
    )
    _render_signature_table(
        doc,
        [args.coordinator, args.guide, args.hod],
        ["Co-Ordinator", "Guide", "HoD (IT)"],
        is_cert=True,
    )

    # Locate front matter blocks (TOC..ABBREVIATIONS) and body blocks (CHAPTER 1..REFERENCES)
    front_blocks: List[str] = []
    body_blocks: List[str] = []
    for block in sections_md:
        head_line = block.splitlines()[0].strip().upper()
        if any(
            head_line.startswith(k)
            for k in (
                "## TABLE OF CONTENTS",
                "# ABSTRACT",
                "# LIST OF TABLES",
                "# LIST OF FIGURES",
                "# LIST OF SYMBOLS",
                "# LIST OF ABBREVIATIONS",
            )
        ):
            front_blocks.append(block)
        elif head_line.startswith("# CHAPTER") or head_line.startswith("# REFERENCES"):
            body_blocks.append(block)

    def render_markdown_block(block_text: str, is_front: bool = False) -> None:
        nonlocal bm_counter
        lines = block_text.splitlines()
        i = 0
        while i < len(lines):
            raw = lines[i]
            s = raw.strip()
            if not s:
                i += 1
                continue

            # Code block
            if s.startswith("```"):
                code_lines: List[str] = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                _render_code_block(doc, code_lines)
                i += 1
                continue

            # Image
            m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
            if m_img:
                rel_img = m_img.group(2)
                img_file = md_path.parent / rel_img
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(6)
                p_img.paragraph_format.space_after = Pt(3)
                p_img.paragraph_format.keep_with_next = True
                if img_file.exists():
                    w_in = 6.2 if "image8" not in rel_img else 5.8
                    p_img.add_run().add_picture(str(img_file), width=Inches(w_in))
                i += 1
                continue

            # Headings (#, ##, ###)
            if s.startswith("# ") or s.startswith("## "):
                is_h1 = s.startswith("# ")
                text_clean = s.lstrip("#").strip()
                p = doc.add_paragraph()
                p.paragraph_format.keep_with_next = True
                if is_h1:
                    p.paragraph_format.space_before = Pt(4)
                    p.paragraph_format.space_after = Pt(10)
                    _add_formatted_runs(p, text_clean, "Georgia", 15.0, NAVY, default_bold=True)
                elif s.startswith("## TABLE OF CONTENTS"):
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(8)
                    _add_formatted_runs(p, text_clean, "Georgia", 14.0, NAVY, default_bold=True)
                else:
                    p.paragraph_format.space_before = Pt(10)
                    p.paragraph_format.space_after = Pt(5)
                    _add_formatted_runs(p, text_clean, "Georgia", 12.0, NAVY, default_bold=True)
                bm = _heading_to_bookmark(s)
                if bm:
                    _add_bookmark(p, bm_counter, bm)
                    bm_counter += 1
                i += 1
                continue

            if s.startswith("### "):
                text_clean = s[4:].strip()
                p = doc.add_paragraph()
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(4)
                _add_formatted_runs(p, text_clean, "Georgia", 11.0, BLUE, default_bold=True)
                bm = _heading_to_bookmark(s)
                if bm:
                    _add_bookmark(p, bm_counter, bm)
                    bm_counter += 1
                i += 1
                continue

            # Table caption (**Table X.Y: ...**)
            m_tbl_cap = re.match(r"^\*\*Table\s+(\d+\.\d+):\s*(.+)\*\*$", s)
            if m_tbl_cap:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.keep_with_next = True
                _add_formatted_runs(p, s, "Georgia", 9.8, NAVY, default_bold=True)
                _add_bookmark(p, bm_counter, "bm_tbl_" + m_tbl_cap.group(1).replace(".", "_"))
                bm_counter += 1
                i += 1
                continue

            # Figure caption (***Figure X.Y: ...***)
            m_fig_cap = re.match(r"^\*\*\*Figure\s+(\d+\.\d+):(.+)\*\*\*$", s)
            if m_fig_cap:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(8)
                _add_formatted_runs(p, s, "Georgia", 9.5, MUTED, default_bold=True, default_italic=True)
                _add_bookmark(p, bm_counter, "bm_fig_" + m_fig_cap.group(1).replace(".", "_"))
                bm_counter += 1
                i += 1
                continue

            # Markdown Table
            if s.startswith("|"):
                rows, next_i = _parse_md_table(lines, i)
                hdr0 = rows[0][0].upper() if rows and rows[0] else ""
                is_toc = "TABLE OF CONTENTS" in hdr0
                list_kind = "lot" if "TABLE NO." in hdr0 else ("lof" if "FIGURE NO." in hdr0 else None)
                _render_table(doc, rows, avail_inches=6.5, is_toc=is_toc, list_kind=list_kind)
                i = next_i
                continue

            # Bullet list item
            m_bul = re.match(r"^(\s*)-\s+(.*)$", raw)
            if m_bul:
                indent_spaces = len(m_bul.group(1))
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.left_indent = Inches(0.35 + (0.2 if indent_spaces >= 2 else 0.0))
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(3.5)
                p.paragraph_format.line_spacing = 1.18
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                _add_formatted_runs(p, m_bul.group(2).strip(), "Georgia", 10.2, BLACK)
                i += 1
                continue

            # Regular paragraph or Snapshot Detail italic block
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.22
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _add_formatted_runs(p, s, "Georgia", 10.3, BLACK)
            i += 1

    # Section 4: Front matter (Roman numerals starting at i)
    sec4 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec4, top=0.95, bottom=0.95, left=1.0, right=1.0)
    sec4.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec4, "lowerRoman", 1)
    _add_page_number_field(sec4.footer.paragraphs[0], fmt="lowerRoman", start=1)

    for idx, block in enumerate(front_blocks):
        if idx > 0:
            doc.add_page_break()
        render_markdown_block(block, is_front=True)

    # Section 5: Chapters 1-6 + References (Arabic numerals starting at 1)
    sec5 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec5, top=0.95, bottom=0.95, left=1.0, right=1.0)
    sec5.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec5, "decimal", 1)
    _add_page_number_field(sec5.footer.paragraphs[0], fmt="decimal", start=1)

    for idx, block in enumerate(body_blocks):
        if idx > 0:
            doc.add_page_break()
        render_markdown_block(block, is_front=False)

    outputs = [Path(args.output_docs), Path(args.output_root)]
    primary = outputs[0]
    primary.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(primary))
    for secondary in outputs[1:]:
        secondary.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(primary, secondary)
    for out in outputs:
        digest = hashlib.sha256(out.read_bytes()).hexdigest()[:16]
        print(f"GENERATED: {out} ({out.stat().st_size} bytes, sha256={digest}...)")


def parse_args() -> argparse.Namespace:
    root = Path(__file__).parent.parent.absolute()
    parser = argparse.ArgumentParser(description="Generate BCET NIRMAYA Project 1 .docx reports.")
    parser.add_argument(
        "--title",
        default="NIRMAYA: A Unified Health Interoperability Network & Longitudinal Patient Health Vault",
    )
    parser.add_argument("--reg-suryansh", default="[Reg. No.]")
    parser.add_argument("--reg-rishu", default="[Reg. No.]")
    parser.add_argument("--reg-sanchay", default="[Reg. No.]")
    parser.add_argument("--reg-sachin", default="[Reg. No.]")
    parser.add_argument("--roll-nos", default="[Roll Nos.]")
    parser.add_argument("--guide", default="[Guide Name, Designation]")
    parser.add_argument("--hod", default="[HoD Name]")
    parser.add_argument("--coordinator", default="[Co-ordinator Name]")
    parser.add_argument("--place", default="Durgapur")
    parser.add_argument("--date", default="__________")
    parser.add_argument(
        "--md-source",
        default=str(root / "docs" / "reports" / "nirmaya-project-1-report.md"),
    )
    parser.add_argument(
        "--output-docs",
        default=str(root / "docs" / "reports" / "nirmaya-project-1-report.docx"),
    )
    parser.add_argument(
        "--output-root",
        default=str(root / "NIRMAYA_Project_1_Report.docx"),
    )
    return parser.parse_args()


if __name__ == "__main__":
    build_report(parse_args())
