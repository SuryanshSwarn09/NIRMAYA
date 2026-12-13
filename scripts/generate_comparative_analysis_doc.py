#!/usr/bin/env python3
"""Generate thesis-formatted Master Comparative Analysis Word (.docx) export.

Reads ``docs/reports/nirmaya-comprehensive-comparative-analysis.md`` and embedded
assets under ``docs/reports/images/``, enforcing the unified thesis spreadsheet format:
- A4 paper (210 mm x 297 mm) with 1.5 in left binding margin & 1.0 in top/right/bottom
- Times New Roman and #000000 Black ink across Heading 1-4, Normal (12 pt, 1.5 line
  spacing, justified, 6 pt space after), Caption (10.5 pt italic), Footnote Text, Footer
- Unnumbered Cover/Frontispiece showcasing the 1080p portal hero screenshot
- Roman numerals (i, ii...) on Front Matter (native Word TOC + Executive Summary)
- Next Page section break with unlinked header/footer & Arabic 1+ starting at Part I
- Spreadsheet Dark Navy (#1F3864) table headers, w:cantSplit, and repeating w:tblHeader
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import List, Optional, Tuple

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
    """Configure Word styles to match the thesis spreadsheet specification."""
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


def _enable_auto_update_fields(doc: Document) -> None:
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        settings_el.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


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


def _add_footer_page_number(section, fmt: str = "decimal", start: int = 1) -> None:
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    for kind, txt in (
        ("begin", None),
        ("instr", " PAGE "),
        ("separate", None),
        ("text", "i" if fmt == "lowerRoman" else str(start)),
        ("end", None),
    ):
        r = p.add_run()
        if kind in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            if kind == "begin":
                fc.set(qn("w:dirty"), "true")
            r._r.append(fc)
        elif kind == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = txt
            r._r.append(it)
        else:
            r.text = txt
            _set_run_font(r, "Times New Roman", 11.0, BLACK)


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_color}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top: int = 60, bottom: int = 60, left: int = 75, right: int = 75) -> None:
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


def _clean_math(text: str) -> str:
    repls = {
        "$P_{50}$": "P₅₀",
        "$P_{95}$": "P₉₅",
        "$P_{99}$": "P₉₉",
        "$n = 10,000$": "n = 10,000",
        r"$\bar{D}$": "D̄",
        "$p < 0.001$": "p < 0.001",
        "$p$-Value": "p-Value",
        r"$k$-anonymity": "k-anonymity",
        r"$k$-anonymized": "k-anonymized",
        r"$k \ge 10$": "k ≥ 10",
        "$z$": "z",
        "$d$": "d",
        "$O(N)$": "O(N)",
        r"$O(\log N)$": "O(log N)",
        "$14.8\\times$": "14.8×",
        "$9.53\\times$": "9.53×",
        "$X25519$": "X25519",
    }
    for k, v in repls.items():
        text = text.replace(k, v)
    return text.replace("$", "")


def _add_formatted_runs(
    paragraph,
    text: str,
    font_name: str = "Times New Roman",
    font_size: float = 12.0,
    color: RGBColor = BLACK,
    bold: bool = False,
    italic: bool = False,
    all_caps: bool = False,
) -> None:
    text = _clean_math(text)
    pattern = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            _set_run_font(r, font_name, font_size, color, bold=bold, italic=italic, all_caps=all_caps or None)
        tok = m.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            r = paragraph.add_run(tok[3:-3])
            _set_run_font(r, font_name, font_size, color, bold=True, italic=True, all_caps=all_caps or None)
        elif tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            _set_run_font(r, font_name, font_size, color, bold=True, italic=italic, all_caps=all_caps or None)
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            _set_run_font(r, font_name, font_size, color, bold=bold, italic=True, all_caps=all_caps or None)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            _set_run_font(r, font_name, font_size, color, bold=bold, italic=italic, all_caps=all_caps or None)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        _set_run_font(r, font_name, font_size, color, bold=bold, italic=italic, all_caps=all_caps or None)


def _insert_native_word_toc(doc: Document, toc_entries: List[Tuple[int, str]]) -> None:
    """Insert native Word TOC field (TOC \\o '1-4' \\h \\z \\u) populated from Heading 1-4 outline."""
    p_toc_title = doc.add_paragraph()
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.space_before = Pt(4)
    p_toc_title.paragraph_format.space_after = Pt(12)
    p_toc_title.paragraph_format.line_spacing = 1.15
    p_toc_title.paragraph_format.keep_with_next = True
    _add_formatted_runs(p_toc_title, "TABLE OF CONTENTS", "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)

    p_begin = doc.add_paragraph()
    p_begin.paragraph_format.space_before = Pt(0)
    p_begin.paragraph_format.space_after = Pt(2)
    p_begin.paragraph_format.line_spacing = 1.15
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

    for lvl, title_txt in toc_entries:
        p_e = doc.add_paragraph()
        p_e.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_e.paragraph_format.left_indent = Inches(0.0 if lvl == 1 else (0.22 if lvl == 2 else 0.42))
        p_e.paragraph_format.space_before = Pt(2 if lvl == 1 else 0)
        p_e.paragraph_format.space_after = Pt(2)
        p_e.paragraph_format.line_spacing = 1.25
        r_e = p_e.add_run(title_txt)
        _set_run_font(r_e, "Times New Roman", 11.0 if lvl == 1 else 10.5, BLACK, bold=(lvl <= 2))

    p_end = doc.add_paragraph()
    p_end.paragraph_format.space_before = Pt(0)
    p_end.paragraph_format.space_after = Pt(6)
    r_end = p_end.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def _parse_table(lines: List[str], idx: int) -> Tuple[List[List[str]], int]:
    rows: List[List[str]] = []
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        cells = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c):
            rows.append(cells)
        idx += 1
    return rows, idx


def _render_table(doc: Document, rows: List[List[str]], total_w: float = AVAIL_WIDTH_INCHES) -> None:
    if not rows:
        return
    cols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=cols)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    if cols == 2:
        widths = [total_w * 0.25, total_w * 0.75]
    elif cols == 3:
        widths = [total_w * 0.22, total_w * 0.43, total_w * 0.35]
    elif cols == 5:
        widths = [total_w * 0.16, total_w * 0.16, total_w * 0.20, total_w * 0.22, total_w * 0.26]
    elif cols >= 6:
        first_w = total_w * 0.20
        rest_w = (total_w - first_w) / (cols - 1)
        widths = [first_w] + [rest_w] * (cols - 1)
    else:
        widths = [total_w / cols] * cols

    font_sz = 8.5 if cols >= 6 else 10.0
    for r_i, r_vals in enumerate(rows):
        row = tbl.rows[r_i]
        _set_row_cant_split(row)
        is_hdr = r_i == 0
        if is_hdr:
            _set_row_header(row)
        bg = HEADER_NAVY_HEX if is_hdr else ("F8FAFC" if r_i % 2 == 1 else "FFFFFF")
        for c_i in range(cols):
            val = r_vals[c_i] if c_i < len(r_vals) else ""
            cell = row.cells[c_i]
            cell.width = Inches(widths[c_i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=55, bottom=55, left=65, right=65)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            if is_hdr:
                _add_formatted_runs(p, val, "Times New Roman", font_sz, WHITE, bold=True)
            else:
                _add_formatted_runs(p, val, "Times New Roman", font_sz, BLACK)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)
    sp.paragraph_format.line_spacing = 1.0


def _render_callout_or_code(doc: Document, text_lines: List[str], is_callout: bool = False) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    row = tbl.rows[0]
    _set_row_cant_split(row)
    cell = row.cells[0]
    cell.width = Inches(AVAIL_WIDTH_INCHES)
    _set_cell_shading(cell, "F8FAFC")
    _set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="16" w:space="0" w:color="{HEADER_NAVY_HEX}"/>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f"</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if is_callout else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.25 if is_callout else 1.15
    if is_callout:
        _add_formatted_runs(p, " ".join(text_lines), "Times New Roman", 11.0, BLACK)
    else:
        r = p.add_run("\n".join(text_lines))
        _set_run_font(r, "Consolas", 8.2, BLACK)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)
    sp.paragraph_format.line_spacing = 1.0


def build_docx(md_path: Path, out_path: Path) -> None:
    text = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.splitlines()

    doc = Document()
    _enable_auto_update_fields(doc)
    _configure_word_styles(doc)

    # Collect Headings 1-3 for fallback cached TOC display (Executive Summary..Part VI..Refs)
    toc_entries: List[Tuple[int, str]] = []
    seen_exec = False
    for raw in lines:
        st = raw.strip()
        if st.startswith("## Executive Summary"):
            seen_exec = True
            toc_entries.append((1, "EXECUTIVE SUMMARY & EVALUATION PROVENANCE"))
        elif st.startswith("# Part "):
            toc_entries.append((1, st[2:].strip().upper()))
        elif seen_exec and st.startswith("## "):
            title_t = _clean_math(st[3:].strip())
            lvl = 1 if st.startswith("## References") else 2
            toc_entries.append((lvl, title_t.upper() if lvl == 1 else title_t))
        elif seen_exec and st.startswith("### "):
            toc_entries.append((3, _clean_math(st[4:].strip())))
        elif seen_exec and st.startswith("#### "):
            toc_entries.append((4, _clean_math(st[5:].strip())))

    # Section 0: Unnumbered Cover / Frontispiece showcasing Title + Portal Hero Screenshot
    sec0 = doc.sections[0]
    _configure_section_margins(sec0, top=0.90, bottom=0.85, left=1.5, right=1.0)
    sec0.header.is_linked_to_previous = False
    sec0.footer.is_linked_to_previous = False
    _configure_section_page_numbers(sec0, None, None)

    in_front_matter = False
    in_body_chapters = False

    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s or s == "---":
            i += 1
            continue

        # Transition from Cover (Section 0) to Roman Front Matter (Section 1) before Executive Summary
        if s.startswith("## Executive Summary") and not in_front_matter:
            in_front_matter = True
            sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
            _configure_section_margins(sec1, top=1.0, bottom=1.0, left=1.5, right=1.0)
            sec1.header.is_linked_to_previous = False
            sec1.footer.is_linked_to_previous = False
            _configure_section_page_numbers(sec1, "lowerRoman", 1)
            _add_footer_page_number(sec1, fmt="lowerRoman", start=1)

            _insert_native_word_toc(doc, toc_entries)
            doc.add_page_break()

            p = doc.add_paragraph(style="Heading 1")
            _add_formatted_runs(p, "EXECUTIVE SUMMARY & EVALUATION PROVENANCE", "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)
            i += 1
            continue

        # Transition to Arabic Section 2 at Part I
        if s.startswith("# Part I:") and not in_body_chapters:
            in_body_chapters = True
            sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
            _configure_section_margins(sec2, top=1.0, bottom=1.0, left=1.5, right=1.0)
            sec2.header.is_linked_to_previous = False
            sec2.footer.is_linked_to_previous = False
            _configure_section_page_numbers(sec2, "decimal", 1)
            _add_footer_page_number(sec2, fmt="decimal", start=1)

        # Page breaks before Parts II-VI and References
        if re.match(r"^# Part (II|III|IV|V|VI):", s) or s.startswith("## References / Bibliography"):
            doc.add_page_break()

        # Code / Mermaid block
        if s.startswith("```"):
            lang = s[3:].strip()
            code: List[str] = [f"[{lang.upper()} Specification / Flowchart]"] if lang else []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            _render_callout_or_code(doc, code, is_callout=False)
            i += 1
            continue

        # Blockquote callout
        if s.startswith("> "):
            q_lines = [s[2:].strip()]
            i += 1
            while i < len(lines) and lines[i].strip().startswith("> "):
                q_lines.append(lines[i].strip()[2:].strip())
                i += 1
            _render_callout_or_code(doc, q_lines, is_callout=True)
            continue

        # Image (hero portal screenshot on Cover Page 1)
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            img_file = md_path.parent / m_img.group(2)
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(8)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.line_spacing = 1.0
            p_img.paragraph_format.keep_with_next = True
            if img_file.exists():
                p_img.add_run().add_picture(str(img_file), width=Inches(5.65))
            i += 1
            continue

        # Headings: Cover H1/H2 stay clean Cover typography; Part I..VI & Refs become Heading 1
        if s.startswith("# ") and not in_front_matter:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.keep_with_next = True
            _add_formatted_runs(p, s[2:].strip(), "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)
            i += 1
            continue

        if s.startswith("## ") and not in_front_matter:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(10)
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.keep_with_next = True
            _add_formatted_runs(p, s[3:].strip(), "Times New Roman", 13.0, BLACK, bold=True)
            i += 1
            continue

        if s.startswith("# ") or s.startswith("## References"):
            clean_h1 = s.lstrip("#").strip().upper()
            p = doc.add_paragraph(style="Heading 1")
            _add_formatted_runs(p, clean_h1, "Times New Roman", 16.0, BLACK, bold=True, all_caps=True)
            i += 1
            continue

        if s.startswith("## "):
            p = doc.add_paragraph(style="Heading 2")
            _add_formatted_runs(p, s[3:].strip(), "Times New Roman", 14.0, BLACK, bold=True)
            i += 1
            continue

        if s.startswith("### "):
            p = doc.add_paragraph(style="Heading 3")
            _add_formatted_runs(p, s[4:].strip(), "Times New Roman", 12.0, BLACK, bold=True)
            i += 1
            continue

        if s.startswith("#### "):
            p = doc.add_paragraph(style="Heading 4")
            _add_formatted_runs(p, s[5:].strip(), "Times New Roman", 12.0, BLACK, bold=True, italic=True)
            i += 1
            continue

        # Table or Figure captions (**Table ...** or ***Figure ...***)
        if re.match(r"^\*\*Table\s+", s):
            clean_cap = s.strip("*")
            p = doc.add_paragraph(style="Caption")
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            _add_formatted_runs(p, clean_cap, "Times New Roman", 10.5, BLACK, italic=True)
            i += 1
            continue

        if s.startswith("***Figure"):
            clean_cap = s.strip("*")
            p = doc.add_paragraph(style="Caption")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.15
            _add_formatted_runs(p, clean_cap, "Times New Roman", 10.5, BLACK, italic=True)
            i += 1
            continue

        # Table
        if s.startswith("|"):
            rows, next_i = _parse_table(lines, i)
            _render_table(doc, rows, total_w=AVAIL_WIDTH_INCHES)
            i = next_i
            continue

        # Bullet / numbered list item
        m_list = re.match(r"^(\s*)(-|1\.|\d+\.)\s+(.*)$", raw)
        if m_list:
            style_name = "List Bullet" if m_list.group(2) == "-" else "Normal"
            p = doc.add_paragraph(style=style_name)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Inches(0.32 if m_list.group(2) == "-" else 0.25)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            txt_item = m_list.group(3).strip() if m_list.group(2) == "-" else f"{m_list.group(2)} {m_list.group(3).strip()}"
            _add_formatted_runs(p, txt_item, "Times New Roman", 12.0, BLACK)
            i += 1
            continue

        # Cover metadata lines stay left-aligned cleanly on Page 1; body text follows Normal 12pt Justified 1.5
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if not in_front_matter else WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.35 if not in_front_matter else 1.5
        _add_formatted_runs(p, s, "Times New Roman", 12.0, BLACK)
        i += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
    print(f"GENERATED: {out_path} ({out_path.stat().st_size} bytes, sha256={digest}...)")


def main() -> None:
    root = Path(__file__).parent.parent.absolute()
    parser = argparse.ArgumentParser(description="Build thesis-formatted Master Comparative Analysis DOCX")
    parser.add_argument(
        "--input",
        default=str(root / "docs" / "reports" / "nirmaya-comprehensive-comparative-analysis.md"),
    )
    parser.add_argument(
        "--output",
        default=str(root / "docs" / "reports" / "nirmaya-comprehensive-comparative-analysis.docx"),
    )
    args = parser.parse_args()
    build_docx(Path(args.input), Path(args.output))


if __name__ == "__main__":
    main()
