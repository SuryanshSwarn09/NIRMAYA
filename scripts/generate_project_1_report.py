#!/usr/bin/env python3
"""Generate thesis-formatted NIRMAYA Project 1 Report (.docx) from Markdown source.

Reads ``docs/reports/nirmaya-project-1-report.md`` and ``docs/reports/images/*``,
enforces the spreadsheet formatting specification:
- A4 paper (210 mm x 297 mm) with 1.5 in bound left margin and 1.0 in top/right/bottom margins
- Times New Roman typography and #000000 Black ink across Headings 1-4, Normal, Captions, and Footers
- 1.5 line spacing, justified alignment, and 6 pt space after paragraphs for body text
- Real Word Heading 1-4 / Normal / Caption styles paired with a native Word TOC field
- Continuous Roman numerals (i, ii, iii...) on front pages (Acknowledgements through Abbreviations)
- Next Page section break with unlinked header/footer and Arabic numbering (1, 2, 3...) at Chapter 1
- Spreadsheet Dark Navy (#1F3864) table headers, w:cantSplit, and repeating w:tblHeader rows
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Mm, Pt, RGBColor
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "python-docx is required (run via E:\\NIRMAYA\\backend\\.venv or install python-docx)."
    ) from exc


BLACK = RGBColor(0x00, 0x00, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEADER_NAVY_HEX = "1F3864"
AVAIL_WIDTH_INCHES = 5.75  # A4 width (8.268 in) - 1.5 in left - 1.0 in right


def _apply_rfonts(rPr, font_name: str = "Times New Roman") -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), font_name)


def _set_run_font(
    run,
    font_name: str = "Times New Roman",
    size_pt: float = 12.0,
    color: RGBColor = BLACK,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    all_caps: Optional[bool] = None,
) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if all_caps is not None:
        run.font.all_caps = all_caps
    rPr = run._r.get_or_add_rPr()
    _apply_rfonts(rPr, font_name)


def _configure_word_styles(doc: Document) -> None:
    """Configure Word styles to match the spreadsheet specification strictly."""
    styles = doc.styles

    def ensure_style(name: str, base_name: str = "Normal"):
        if name in styles:
            return styles[name]
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        if base_name in styles:
            st.base_style = styles[base_name]
        return st

    def configure_para_style(
        style_obj,
        size_pt: float,
        bold: bool = False,
        italic: bool = False,
        all_caps: bool = False,
        align: Optional[int] = WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing: float = 1.5,
        space_before: float = 0.0,
        space_after: float = 6.0,
        keep_with_next: bool = False,
        outline_lvl: Optional[int] = None,
    ) -> None:
        style_obj.font.name = "Times New Roman"
        style_obj.font.size = Pt(size_pt)
        style_obj.font.bold = bold
        style_obj.font.italic = italic
        style_obj.font.all_caps = all_caps
        style_obj.font.color.rgb = BLACK
        rPr = style_obj._element.get_or_add_rPr()
        _apply_rfonts(rPr, "Times New Roman")
        # Strip built-in theme color attributes if any exist
        color_el = rPr.find(qn("w:color"))
        if color_el is not None:
            for attr in ("themeColor", "themeTint", "themeShade"):
                if qn(f"w:{attr}") in color_el.attrib:
                    del color_el.attrib[qn(f"w:{attr}")]

        pf = style_obj.paragraph_format
        if align is not None:
            pf.alignment = align
        pf.line_spacing = line_spacing
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.keep_with_next = keep_with_next

        if outline_lvl is not None:
            pPr = style_obj._element.get_or_add_pPr()
            existing_lvl = pPr.find(qn("w:outlineLvl"))
            if existing_lvl is not None:
                pPr.remove(existing_lvl)
            lvl_el = OxmlElement("w:outlineLvl")
            lvl_el.set(qn("w:val"), str(outline_lvl))
            pPr.append(lvl_el)

    configure_para_style(
        styles["Normal"],
        size_pt=12.0,
        bold=False,
        italic=False,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.5,
        space_before=0.0,
        space_after=6.0,
    )

    configure_para_style(
        ensure_style("Heading 1"),
        size_pt=16.0,
        bold=True,
        all_caps=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.15,
        space_before=4.0,
        space_after=12.0,
        keep_with_next=True,
        outline_lvl=0,
    )
    configure_para_style(
        ensure_style("Heading 2"),
        size_pt=14.0,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing=1.15,
        space_before=12.0,
        space_after=6.0,
        keep_with_next=True,
        outline_lvl=1,
    )
    configure_para_style(
        ensure_style("Heading 3"),
        size_pt=12.0,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing=1.15,
        space_before=8.0,
        space_after=4.0,
        keep_with_next=True,
        outline_lvl=2,
    )
    configure_para_style(
        ensure_style("Heading 4"),
        size_pt=12.0,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing=1.15,
        space_before=6.0,
        space_after=4.0,
        keep_with_next=True,
        outline_lvl=3,
    )
    configure_para_style(
        ensure_style("Caption"),
        size_pt=10.5,
        bold=False,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.15,
        space_before=4.0,
        space_after=6.0,
    )
    configure_para_style(
        ensure_style("Footnote Text"),
        size_pt=10.0,
        bold=False,
        italic=False,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.15,
        space_before=0.0,
        space_after=3.0,
    )
    if "Footer" in styles:
        configure_para_style(
            styles["Footer"],
            size_pt=11.0,
            bold=False,
            italic=False,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            line_spacing=1.0,
            space_before=0.0,
            space_after=0.0,
        )
    if "List Bullet" in styles:
        configure_para_style(
            styles["List Bullet"],
            size_pt=12.0,
            bold=False,
            italic=False,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
            line_spacing=1.5,
            space_before=0.0,
            space_after=6.0,
        )


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_color}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top: int = 70, bottom: int = 70, left: int = 100, right: int = 100) -> None:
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
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0

    run_begin = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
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
    _set_run_font(run_val, "Times New Roman", 11.0, BLACK, bold=False, italic=False)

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
    fld_begin.set(qn("w:dirty"), "true")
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
    _set_run_font(run_val, "Times New Roman", 10.0, BLACK, bold=bold)

    run_end = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def _insert_native_word_toc(doc: Document, toc_rows: List[List[str]]) -> None:
    """Insert a Word Heading-styles TOC field (TOC \\o '1-4' \\h \\z \\u) with clean fallback rows."""
    p_begin = doc.add_paragraph()
    p_begin.paragraph_format.space_before = Pt(2)
    p_begin.paragraph_format.space_after = Pt(2)
    p_begin.paragraph_format.line_spacing = 1.2
    r_begin = p_begin.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    r_begin._r.append(fld_begin)

    r_instr = p_begin.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r' TOC \o "1-4" \h \z \u '
    r_instr._r.append(instr)

    r_sep = p_begin.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    for r_idx, row_vals in enumerate(toc_rows):
        if r_idx == 0:
            continue
        raw_label = row_vals[0] if row_vals else ""
        label = re.sub(r"[*`•◦]", "", raw_label).strip()
        is_major = "**" in raw_label or label.upper().startswith(("CHAPTER", "ABSTRACT", "LIST OF", "REFERENCES"))
        fallback_pg = re.sub(r"[*`]", "", row_vals[1]).strip() if len(row_vals) > 1 else ""
        indent_in = 0.0 if is_major else (0.45 if re.match(r"^\d+\.\d+\.\d+", label) else 0.25)

        p_entry = doc.add_paragraph()
        p_entry.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_entry.paragraph_format.left_indent = Inches(indent_in)
        p_entry.paragraph_format.space_before = Pt(3 if is_major else 1)
        p_entry.paragraph_format.space_after = Pt(2)
        p_entry.paragraph_format.line_spacing = 1.25
        # Add right-aligned tab stop at right margin for dot leader in cached display
        tabs = p_entry.paragraph_format.tab_stops
        tabs.add_tab_stop(Inches(AVAIL_WIDTH_INCHES))

        r_lbl = p_entry.add_run(f"{label}\t{fallback_pg}")
        _set_run_font(r_lbl, "Times New Roman", 11.0 if is_major else 10.5, BLACK, bold=is_major)

    p_end = doc.add_paragraph()
    p_end.paragraph_format.space_before = Pt(0)
    p_end.paragraph_format.space_after = Pt(4)
    r_end = p_end.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def _clean_math_symbols(text: str) -> str:
    replacements = {
        r"$\mathbb{F}_{2^{255}-19}$": "F₂₂₅₅₋₁₉",
        r"$t_e = (t_o + 4t_m + t_p)/6$": "tₑ = (tₒ + 4tₘ + tₚ) / 6",
        r"$k$-anonymity": "k-anonymity",
        r"$k$-anonymized": "k-anonymized",
        r"$k \ge 10$": "k ≥ 10",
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
    base_font: str = "Times New Roman",
    base_size: float = 12.0,
    base_color: RGBColor = BLACK,
    default_bold: bool = False,
    default_italic: bool = False,
    all_caps: bool = False,
) -> None:
    text = _clean_math_symbols(text)
    pattern = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            r = paragraph.add_run(text[pos : match.start()])
            _set_run_font(r, base_font, base_size, base_color, bold=default_bold, italic=default_italic, all_caps=all_caps or None)

        tok = match.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            r = paragraph.add_run(tok[3:-3])
            _set_run_font(r, base_font, base_size, base_color, bold=True, italic=True, all_caps=all_caps or None)
        elif tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            _set_run_font(r, base_font, base_size, base_color, bold=True, italic=default_italic, all_caps=all_caps or None)
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            _set_run_font(r, base_font, base_size, base_color, bold=default_bold, italic=True, all_caps=all_caps or None)
        elif tok.startswith("`") and tok.endswith("`"):
            # Render code identifiers cleanly in spreadsheet Times New Roman #000000
            r = paragraph.add_run(tok[1:-1])
            _set_run_font(r, base_font, base_size, base_color, bold=default_bold, italic=default_italic, all_caps=all_caps or None)
        pos = match.end()

    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        _set_run_font(r, base_font, base_size, base_color, bold=default_bold, italic=default_italic, all_caps=all_caps or None)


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
    avail_inches: float = AVAIL_WIDTH_INCHES,
    list_kind: Optional[str] = None,
) -> None:
    if not rows:
        return
    num_cols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=num_cols)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    if list_kind in ("lot", "lof") and num_cols == 4:
        widths = [avail_inches * 0.16, avail_inches * 0.54, avail_inches * 0.20, avail_inches * 0.10]
    elif num_cols == 2:
        widths = [avail_inches * 0.28, avail_inches * 0.72]
    elif num_cols == 3:
        widths = [avail_inches * 0.24, avail_inches * 0.44, avail_inches * 0.32]
    elif num_cols == 4:
        widths = [avail_inches * 0.20, avail_inches * 0.24, avail_inches * 0.28, avail_inches * 0.28]
    elif num_cols == 7:
        widths = [
            avail_inches * 0.22,
            avail_inches * 0.15,
            avail_inches * 0.13,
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
        bg = HEADER_NAVY_HEX if is_hdr else ("F8FAFC" if r_idx % 2 == 1 else "FFFFFF")
        for c_idx in range(num_cols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            val = val.replace("<br>", "\n")
            cell = row.cells[c_idx]
            cell.width = Inches(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=65, bottom=65, left=85, right=85)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15

            if list_kind in ("lot", "lof") and not is_hdr and c_idx == 3:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                m_num = re.search(r"(\d+\.\d+)", row_vals[0])
                prefix = "bm_tbl_" if list_kind == "lot" else "bm_fig_"
                bm = prefix + m_num.group(1).replace(".", "_") if m_num else None
                fallback = val.strip()
                if bm:
                    _add_pageref_field(p, bm, fallback, bold=False)
                else:
                    _add_formatted_runs(p, val, "Times New Roman", 10.0, BLACK)
            elif is_hdr:
                is_right = list_kind in ("lot", "lof") and c_idx == 3
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_right else WD_ALIGN_PARAGRAPH.LEFT
                _add_formatted_runs(p, val, "Times New Roman", 10.0, WHITE, default_bold=True)
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                _add_formatted_runs(p, val, "Times New Roman", 10.0, BLACK)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)
    spacer.paragraph_format.line_spacing = 1.0


def _render_code_block(doc: Document, code_lines: List[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    row = tbl.rows[0]
    _set_row_cant_split(row)
    cell = row.cells[0]
    cell.width = Inches(AVAIL_WIDTH_INCHES)
    _set_cell_shading(cell, "F8FAFC")
    _set_cell_margins(cell, top=90, bottom=90, left=120, right=120)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="16" w:space="0" w:color="{HEADER_NAVY_HEX}"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run("\n".join(code_lines))
    _set_run_font(run, "Consolas", 8.5, BLACK)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)
    spacer.paragraph_format.line_spacing = 1.0


def _configure_section_margins(
    sec,
    top: float = 1.0,
    bottom: float = 1.0,
    left: float = 1.5,
    right: float = 1.0,
) -> None:
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Inches(top)
    sec.bottom_margin = Inches(bottom)
    sec.left_margin = Inches(left)
    sec.right_margin = Inches(right)
    sec.header_distance = Inches(0.45)
    sec.footer_distance = Inches(0.45)


def _render_signature_table(
    doc: Document,
    reg_values: List[str],
    header_cols: List[str],
    is_cert: bool = False,
) -> None:
    if is_cert:
        tbl = doc.add_table(rows=2, cols=3)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [1.9, 1.9, 1.9]
        for row_idx in range(2):
            _set_row_cant_split(tbl.rows[row_idx])
            for c_idx in range(3):
                cell = tbl.rows[row_idx].cells[c_idx]
                cell.width = Inches(widths[c_idx])
                _set_cell_margins(cell, top=55, bottom=55, left=70, right=70)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                if row_idx == 0:
                    r = p.add_run("\n\n____________________\n")
                    _set_run_font(r, "Times New Roman", 11.0, BLACK)
                    r2 = p.add_run(header_cols[c_idx])
                    _set_run_font(r2, "Times New Roman", 11.0, BLACK, bold=True)
                else:
                    r3 = p.add_run(reg_values[c_idx])
                    _set_run_font(r3, "Times New Roman", 10.5, BLACK)
        return

    names = ["Suryansh Swarn", "Rishu Sah", "Sanchay", "Sachin Kumar"]
    tbl = doc.add_table(rows=1 + len(names), cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, "334155")
    widths = [2.1, 2.1, 1.5]
    _set_row_cant_split(tbl.rows[0])
    _set_row_header(tbl.rows[0])
    for c_idx, title in enumerate(header_cols):
        cell = tbl.rows[0].cells[c_idx]
        cell.width = Inches(widths[c_idx])
        _set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
        _set_cell_shading(cell, HEADER_NAVY_HEX)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(title)
        _set_run_font(r, "Times New Roman", 10.5, WHITE, bold=True)
    for r_idx, (sname, reg) in enumerate(zip(names, reg_values), start=1):
        _set_row_cant_split(tbl.rows[r_idx])
        for c_idx, val in enumerate((sname, reg, "")):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.width = Inches(widths[c_idx])
            _set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(val)
            _set_run_font(r, "Times New Roman", 11.0, BLACK)


def build_report(args: argparse.Namespace) -> None:
    md_path = Path(args.md_source)
    img_dir = md_path.parent / "images"
    raw_text = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    raw_text = _apply_front_matter_placeholders(raw_text, args)
    sections_md = [s.strip() for s in raw_text.split("\n---\n") if s.strip()]

    doc = Document()
    _enable_auto_update_fields(doc)
    _configure_word_styles(doc)

    bm_counter = 1

    # Section 0: Cover Page (Page 1 - A4, 1.5 in bound left margin, unnumbered)
    sec0 = doc.sections[0]
    _configure_section_margins(sec0, top=0.90, bottom=0.65, left=1.5, right=1.0)
    sec0.footer.is_linked_to_previous = False
    sec0.header.is_linked_to_previous = False
    _configure_section_page_numbers(sec0, None, None)

    cover_lines = [
        (args.title if args.title.startswith("“") else f"“{args.title}”", 16.0, True, False, 14),
        ("A", 12.0, True, False, 8),
        ("Project 1 Report", 14.0, True, False, 10),
        ("Submitted by", 12.0, True, True, 12),
        (f"Suryansh Swarn   {args.reg_suryansh}", 12.0, True, False, 3),
        (f"Rishu Sah        {args.reg_rishu}", 12.0, True, False, 3),
        (f"Sanchay          {args.reg_sanchay}", 12.0, True, False, 3),
        (f"Sachin Kumar     {args.reg_sachin}", 12.0, True, False, 14),
        ("In partial fulfilment for the award of the degree of", 12.0, True, True, 10),
        ("BACHELOR OF TECHNOLOGY", 13.0, True, False, 4),
        ("IN", 12.0, True, False, 4),
        ("INFORMATION TECHNOLOGY", 12.5, True, False, 8),
        ("At", 12.0, True, False, 6),
        ("BENGAL COLLEGE OF ENGINEERING AND TECHNOLOGY", 12.0, True, False, 6),
        ("UNDER THE GUIDANCE OF", 12.0, True, False, 8),
        (args.guide, 12.0, True, False, 14),
    ]
    for txt, sz, bld, itl, sa in cover_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(sa)
        r = p.add_run(txt)
        _set_run_font(r, "Times New Roman", sz, BLACK, bold=bld, italic=itl)

    crest_path = img_dir / "image1.jpeg"
    if crest_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_after = Pt(0)
        p_img.add_run().add_picture(str(crest_path), width=Inches(1.5))

    reg_list = [args.reg_suryansh, args.reg_rishu, args.reg_sanchay, args.reg_sachin]

    # Section 1: Front Matter (Roman numerals i, ii, iii... covering Acknowledgements -> Declaration -> Certificate -> TOC -> Abstract -> Lists)
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec1, top=1.0, bottom=1.0, left=1.5, right=1.0)
    sec1.header.is_linked_to_previous = False
    sec1.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec1, "lowerRoman", 1)
    _add_page_number_field(sec1.footer.paragraphs[0], fmt="lowerRoman", start=1)

    # Acknowledgements (i)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("ACKNOWLEDGEMENTS")
    _set_run_font(r, "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    ack_paras = [
        f"First and foremost, we would like to express our earnest gratitude and heartfelt indebtedness to our supervisor, {args.guide}, Department of Information Technology, for the privilege and the pleasure of allowing us to work under their guidance toward our Degree of Bachelor of Technology in Information Technology. Working under their supervision has been an enriching learning experience, and we sincerely thank them for all the encouragement and faith shown in our team.",
        f"We are thankful to {args.hod}, who has served as Head of the Department of Information Technology during the tenure of our studentship. We also extend our gratitude to the respected faculty members of the Department of Information Technology for their constant guidance and valuable academic feedback.",
    ]
    for para_txt in ack_paras:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(para_txt)
        _set_run_font(run, "Times New Roman", 12.0, BLACK)

    for pd_txt in (f"Place: {args.place}", f"Date: {args.date}"):
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(6 if "Place" in pd_txt else 0)
        p.paragraph_format.space_after = Pt(12 if "Date" in pd_txt else 6)
        run = p.add_run(pd_txt)
        _set_run_font(run, "Times New Roman", 12.0, BLACK)

    _render_signature_table(doc, reg_list, ["Student Name", "Registration No", "Sign"])

    # Candidate's Declaration (ii)
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("CANDIDATE’S DECLARATION")
    _set_run_font(r, "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    decl_p1 = doc.add_paragraph(style="Normal")
    decl_p1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    decl_p1.paragraph_format.line_spacing = 1.5
    decl_p1.paragraph_format.space_after = Pt(6)
    _add_formatted_runs(
        decl_p1,
        f"We, **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar**, bearing roll numbers **{args.roll_nos}**, hereby declare that the work presented in Project 1, entitled **“{args.title}”**, in partial fulfilment for the award of the degree of **“Bachelor of Technology”** in the Department of **Information Technology**, submitted to the Department of Information Technology, **Bengal College of Engineering and Technology**, {args.place}, is an authentic record of Project 1 work carried out under the guidance of **{args.guide}**, Department of Information Technology.",
        "Times New Roman",
        12.0,
        BLACK,
    )
    decl_p2 = doc.add_paragraph(style="Normal")
    decl_p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    decl_p2.paragraph_format.line_spacing = 1.5
    decl_p2.paragraph_format.space_after = Pt(12)
    _add_formatted_runs(
        decl_p2,
        "We have not submitted the matter presented in this work anywhere else for the award of any other degree or diploma.",
        "Times New Roman",
        12.0,
        BLACK,
    )
    for pd_txt in (f"Place: {args.place}", f"Date: {args.date}"):
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(12 if "Date" in pd_txt else 6)
        run = p.add_run(pd_txt)
        _set_run_font(run, "Times New Roman", 12.0, BLACK)
    _render_signature_table(doc, reg_list, ["Student Name", "Registration No", "Sign"])

    # Certificate (iii)
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("CERTIFICATE")
    _set_run_font(r, "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    cert_p = doc.add_paragraph(style="Normal")
    cert_p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    cert_p.paragraph_format.line_spacing = 1.5
    cert_p.paragraph_format.space_after = Pt(6)
    _add_formatted_runs(
        cert_p,
        f"Certified that the Project Report entitled **“{args.title}”**, submitted by **Suryansh Swarn, Rishu Sah, Sanchay, and Sachin Kumar** bearing roll numbers **{args.roll_nos}**, in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology of Bengal College of Engineering and Technology, {args.place}, is a record of the students’ own work carried out under my supervision and guidance. To the best of my knowledge, this Project 1 work has not been submitted to any institution other than Bengal College of Engineering and Technology or any affiliated university for the award of any degree.",
        "Times New Roman",
        12.0,
        BLACK,
    )
    cert_p2 = doc.add_paragraph(style="Normal")
    cert_p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    cert_p2.paragraph_format.line_spacing = 1.5
    cert_p2.paragraph_format.space_after = Pt(32)
    _add_formatted_runs(
        cert_p2,
        "It is further understood that by this certificate the undersigned does not endorse or approve of any statement made, opinion expressed, or conclusion drawn therein, but approves Project 1 solely for the academic purpose for which it is submitted.",
        "Times New Roman",
        12.0,
        BLACK,
    )
    _render_signature_table(
        doc,
        [args.coordinator, args.cert_guide, args.hod],
        ["Co-Ordinator", "Guide", "HoD (IT)"],
        is_cert=True,
    )

    # Partition remaining markdown blocks into Front Matter vs Chapters 1-6 + References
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

    def render_markdown_block(block_text: str) -> None:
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
                p_img.paragraph_format.space_after = Pt(4)
                p_img.paragraph_format.line_spacing = 1.0
                p_img.paragraph_format.keep_with_next = True
                if img_file.exists():
                    w_in = 5.65 if "image8" not in rel_img else 5.65
                    p_img.add_run().add_picture(str(img_file), width=Inches(w_in))
                i += 1
                continue

            # Headings (#, ##, ###, ####)
            if s.startswith("## TABLE OF CONTENTS"):
                # Keep direct formatting so "TABLE OF CONTENTS" does not appear inside Word auto-TOC
                p_toc = doc.add_paragraph()
                p_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_toc.paragraph_format.space_before = Pt(4)
                p_toc.paragraph_format.space_after = Pt(12)
                p_toc.paragraph_format.line_spacing = 1.15
                p_toc.paragraph_format.keep_with_next = True
                _add_formatted_runs(p_toc, "TABLE OF CONTENTS", "Times New Roman", 16.0, BLACK, default_bold=True, all_caps=True)
                i += 1
                continue

            if s.startswith("# "):
                text_clean = s[2:].strip().upper()
                p = doc.add_paragraph(style="Heading 1")
                _add_formatted_runs(p, text_clean, "Times New Roman", 16.0, BLACK, default_bold=True, all_caps=True)
                bm = _heading_to_bookmark(s)
                if bm:
                    _add_bookmark(p, bm_counter, bm)
                    bm_counter += 1
                i += 1
                continue

            if s.startswith("## "):
                text_clean = s[3:].lstrip("•◦ ").strip()
                p = doc.add_paragraph(style="Heading 2")
                _add_formatted_runs(p, text_clean, "Times New Roman", 14.0, BLACK, default_bold=True)
                bm = _heading_to_bookmark(s)
                if bm:
                    _add_bookmark(p, bm_counter, bm)
                    bm_counter += 1
                i += 1
                continue

            if s.startswith("### "):
                text_clean = s[4:].lstrip("◦• ").strip()
                p = doc.add_paragraph(style="Heading 3")
                _add_formatted_runs(p, text_clean, "Times New Roman", 12.0, BLACK, default_bold=True)
                bm = _heading_to_bookmark(s)
                if bm:
                    _add_bookmark(p, bm_counter, bm)
                    bm_counter += 1
                i += 1
                continue

            if s.startswith("#### "):
                text_clean = s[5:].strip()
                p = doc.add_paragraph(style="Heading 4")
                _add_formatted_runs(p, text_clean, "Times New Roman", 12.0, BLACK, default_bold=True, default_italic=True)
                i += 1
                continue

            # Table caption (**Table X.Y: ...**)
            m_tbl_cap = re.match(r"^\*\*Table\s+(\d+\.\d+):\s*(.+)\*\*$", s)
            if m_tbl_cap:
                clean_cap = f"Table {m_tbl_cap.group(1)}: {m_tbl_cap.group(2)}"
                p = doc.add_paragraph(style="Caption")
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.keep_with_next = True
                _add_formatted_runs(p, clean_cap, "Times New Roman", 10.5, BLACK, default_italic=True)
                _add_bookmark(p, bm_counter, "bm_tbl_" + m_tbl_cap.group(1).replace(".", "_"))
                bm_counter += 1
                i += 1
                continue

            # Figure caption (***Figure X.Y: ...***)
            m_fig_cap = re.match(r"^\*\*\*Figure\s+(\d+\.\d+):(.+)\*\*\*$", s)
            if m_fig_cap:
                clean_cap = f"Figure {m_fig_cap.group(1)}:{m_fig_cap.group(2)}"
                p = doc.add_paragraph(style="Caption")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.15
                _add_formatted_runs(p, clean_cap, "Times New Roman", 10.5, BLACK, default_italic=True)
                _add_bookmark(p, bm_counter, "bm_fig_" + m_fig_cap.group(1).replace(".", "_"))
                bm_counter += 1
                i += 1
                continue

            # Markdown Table (or Word native TOC field)
            if s.startswith("|"):
                rows, next_i = _parse_md_table(lines, i)
                hdr0 = rows[0][0].upper() if rows and rows[0] else ""
                if "TABLE OF CONTENTS" in hdr0:
                    _insert_native_word_toc(doc, rows)
                else:
                    list_kind = "lot" if "TABLE NO." in hdr0 else ("lof" if "FIGURE NO." in hdr0 else None)
                    _render_table(doc, rows, avail_inches=AVAIL_WIDTH_INCHES, list_kind=list_kind)
                i = next_i
                continue

            # Bullet list item
            m_bul = re.match(r"^(\s*)-\s+(.*)$", raw)
            if m_bul:
                indent_spaces = len(m_bul.group(1))
                p = doc.add_paragraph(style="List Bullet")
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.left_indent = Inches(0.35 + (0.2 if indent_spaces >= 2 else 0.0))
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.5
                _add_formatted_runs(p, m_bul.group(2).strip(), "Times New Roman", 12.0, BLACK)
                i += 1
                continue

            # Regular body paragraph
            p = doc.add_paragraph(style="Normal")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            _add_formatted_runs(p, s, "Times New Roman", 12.0, BLACK)
            i += 1

    # Render Front Matter (TOC, ABSTRACT, LISTS) continuing Roman numerals in Section 1
    for block in front_blocks:
        doc.add_page_break()
        render_markdown_block(block)

    # Section 2: Next Page Section Break before Chapter 1 -> Unlink Header & Footer -> Arabic numerals starting at 1
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_section_margins(sec2, top=1.0, bottom=1.0, left=1.5, right=1.0)
    sec2.header.is_linked_to_previous = False
    sec2.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec2, "decimal", 1)
    _add_page_number_field(sec2.footer.paragraphs[0], fmt="decimal", start=1)

    for idx, block in enumerate(body_blocks):
        if idx > 0:
            doc.add_page_break()
        render_markdown_block(block)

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
    parser = argparse.ArgumentParser(description="Generate thesis-formatted NIRMAYA Project 1 .docx reports.")
    parser.add_argument(
        "--title",
        default="NIRMAYA: Networked Interoperable Records Medical Assets & Your Archives",
    )
    parser.add_argument("--reg-suryansh", default="231250110359")
    parser.add_argument("--reg-rishu", default="231250110325")
    parser.add_argument("--reg-sanchay", default="231250110333")
    parser.add_argument("--reg-sachin", default="231250110331")
    parser.add_argument("--roll-nos", default="12500223114, 12500223080, 12500223088, 12500223086")
    parser.add_argument("--guide", default="DR. SANTANU MODAK, HOD IT")
    parser.add_argument("--cert-guide", default="DR. SANTANU MODAK")
    parser.add_argument("--hod", default="DR. SANTANU MODAK")
    parser.add_argument("--coordinator", default="DR. SANGEETA SEN")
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
