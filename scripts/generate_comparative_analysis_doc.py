#!/usr/bin/env python3
"""Generate publication-grade Word (.docx) export for the Master Comparative Analysis.

Reads ``docs/reports/nirmaya-comprehensive-comparative-analysis.md`` and embedded
assets under ``docs/reports/images/``, formatting wide comparison matrices with
``0.65in`` horizontal margins, ``w:cantSplit``, repeating ``w:tblHeader``,
callout panels, Consolas code blocks, and footer page numbering.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import List, Optional, Tuple

try:
    from docx import Document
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


def _set_cell_margins(cell, top: int = 65, bottom: int = 65, left: int = 85, right: int = 85) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table, border_color: str = "CBD5E1") -> None:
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
    font_name: str = "Calibri",
    font_size: float = 10.5,
    color: RGBColor = BLACK,
    bold: bool = False,
    italic: bool = False,
) -> None:
    text = _clean_math(text)
    pattern = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            r.font.name = font_name
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.italic = italic
        tok = m.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            r = paragraph.add_run(tok[3:-3])
            r.font.name, r.font.size, r.font.color.rgb = font_name, Pt(font_size), color
            r.font.bold, r.font.italic = True, True
        elif tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.font.name, r.font.size, r.font.color.rgb = font_name, Pt(font_size), color
            r.font.bold, r.font.italic = True, italic
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name, r.font.size, r.font.color.rgb = font_name, Pt(font_size), color
            r.font.bold, r.font.italic = bold, True
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(font_size - 1.0, 8.0))
            r.font.color.rgb = CHARCOAL
            r.font.bold = bold
            r.font.italic = italic
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name, r.font.size, r.font.color.rgb = font_name, Pt(font_size), color
        r.font.bold, r.font.italic = bold, italic


def _parse_table(lines: List[str], idx: int) -> Tuple[List[List[str]], int]:
    rows: List[List[str]] = []
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        cells = [c.strip() for c in lines[idx].strip().strip("|").split("|")]
        if not all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c):
            rows.append(cells)
        idx += 1
    return rows, idx


def _render_table(doc: Document, rows: List[List[str]], total_w: float = 7.2) -> None:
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
    elif cols >= 7:
        first_w = total_w * 0.20
        rest_w = (total_w - first_w) / (cols - 1)
        widths = [first_w] + [rest_w] * (cols - 1)
    else:
        widths = [total_w / cols] * cols

    font_sz = 8.4 if cols >= 6 else 9.2
    for r_i, r_vals in enumerate(rows):
        row = tbl.rows[r_i]
        _set_row_cant_split(row)
        is_hdr = r_i == 0
        if is_hdr:
            _set_row_header(row)
        bg = "1B365D" if is_hdr else ("F8FAFC" if r_i % 2 == 1 else "FFFFFF")
        for c_i in range(cols):
            val = r_vals[c_i] if c_i < len(r_vals) else ""
            cell = row.cells[c_i]
            cell.width = Inches(widths[c_i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            if is_hdr:
                _add_formatted_runs(p, val, "Arial", font_sz, WHITE, bold=True)
            else:
                _add_formatted_runs(p, val, "Calibri", font_sz, CHARCOAL)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _render_callout_or_code(doc: Document, text_lines: List[str], is_callout: bool = False) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.autofit = False
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    row = tbl.rows[0]
    _set_row_cant_split(row)
    cell = row.cells[0]
    cell.width = Inches(7.2)
    _set_cell_shading(cell, "EFF6FF" if is_callout else "F1F5F9")
    _set_cell_margins(cell, top=85, bottom=85, left=130, right=130)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{"1B365D" if is_callout else "2563EB"}"/>'
            f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
            f"</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    if is_callout:
        _add_formatted_runs(p, " ".join(text_lines), "Calibri", 9.6, CHARCOAL)
    else:
        r = p.add_run("\n".join(text_lines))
        r.font.name = "Consolas"
        r.font.size = Pt(8.3)
        r.font.color.rgb = CHARCOAL
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def _add_footer_page_number(section) -> None:
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("NIRMAYA Master Comparative Analysis & Benchmark Monograph  |  Page ")
    r1.font.name, r1.font.size, r1.font.color.rgb = "Calibri", Pt(8.5), MUTED
    for kind, txt in (("begin", None), ("instr", " PAGE "), ("separate", None), ("text", "1"), ("end", None)):
        r = p.add_run()
        if kind in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._r.append(fc)
        elif kind == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = txt
            r._r.append(it)
        else:
            r.text = txt
            r.font.name, r.font.size, r.font.color.rgb = "Calibri", Pt(8.5), MUTED


def build_docx(md_path: Path, out_path: Path) -> None:
    text = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.splitlines()
    doc = Document()

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11.0)
    sec.top_margin, sec.bottom_margin = Inches(0.75), Inches(0.75)
    sec.left_margin, sec.right_margin = Inches(0.65), Inches(0.65)
    _add_footer_page_number(sec)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.2)
    normal.font.color.rgb = BLACK

    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s or s == "---":
            i += 1
            continue

        # Code block
        if s.startswith("```"):
            lang = s[3:].strip()
            code: List[str] = [f"[{lang.upper()} Specification / Flowchart]" ] if lang else []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            _render_callout_or_code(doc, code, is_callout=False)
            i += 1
            continue

        # Blockquote
        if s.startswith("> "):
            q_lines = [s[2:].strip()]
            i += 1
            while i < len(lines) and lines[i].strip().startswith("> "):
                q_lines.append(lines[i].strip()[2:].strip())
                i += 1
            _render_callout_or_code(doc, q_lines, is_callout=True)
            continue

        # Image
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            img_file = md_path.parent / m_img.group(2)
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(4)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.keep_with_next = True
            if img_file.exists():
                p_img.add_run().add_picture(str(img_file), width=Inches(7.0))
            i += 1
            continue

        # Headings
        if s.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(10 if i > 0 else 0)
            p.paragraph_format.space_after = Pt(6)
            _add_formatted_runs(p, s[2:].strip(), "Arial", 15.5, NAVY, bold=True)
            i += 1
            continue
        if s.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            _add_formatted_runs(p, s[3:].strip(), "Arial", 12.5, BLUE, bold=True)
            i += 1
            continue
        if s.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, s[4:].strip(), "Arial", 10.8, NAVY, bold=True)
            i += 1
            continue

        # Figure caption
        if s.startswith("***Figure"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(8)
            _add_formatted_runs(p, s, "Calibri", 9.2, MUTED, bold=True, italic=True)
            i += 1
            continue

        # Table
        if s.startswith("|"):
            rows, next_i = _parse_table(lines, i)
            _render_table(doc, rows, total_w=7.2)
            i = next_i
            continue

        # Bullets / numbered items
        m_list = re.match(r"^(\s*)(-|1\.|\d+\.)\s+(.*)$", raw)
        if m_list:
            style_name = "List Bullet" if m_list.group(2) == "-" else "Normal"
            p = doc.add_paragraph(style=style_name)
            p.paragraph_format.left_indent = Inches(0.28)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            txt_item = m_list.group(3).strip() if m_list.group(2) == "-" else f"{m_list.group(2)} {m_list.group(3).strip()}"
            _add_formatted_runs(p, txt_item, "Calibri", 10.0, BLACK)
            i += 1
            continue

        # Paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.18
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _add_formatted_runs(p, s, "Calibri", 10.2, BLACK)
        i += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
    print(f"GENERATED: {out_path} ({out_path.stat().st_size} bytes, sha256={digest}...)")


def main() -> None:
    root = Path(__file__).parent.parent.absolute()
    parser = argparse.ArgumentParser(description="Build Master Comparative Analysis DOCX")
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
