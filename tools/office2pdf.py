#!/usr/bin/env python3
"""서식왕이 직접 만든 워드(.docx)·엑셀(.xlsx) 서식을 PDF로 렌더합니다.

    python3 tools/office2pdf.py forms/civil/board-minutes.docx out.pdf

LibreOffice가 없는 환경이라, 문서의 문단·표 구조를 그대로 읽어
reportlab 으로 A4에 다시 그립니다. 서식왕 서식은 모두 이 저장소의
build_civil.py DSL(제목 + 표)로 만들어져 있어 표·글자 크기·굵기·
병합·음영이면 원본과 같은 모양이 나옵니다. 원본 파일은 건드리지 않습니다.
"""
import os
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT_DIR = "/usr/share/fonts/pickle-hwp"
FONT_NAME = "NotoSansKR"


def register_fonts():
    regular = os.path.join(FONT_DIR, "NotoSansCJKkr-Regular.ttf")
    bold = os.path.join(FONT_DIR, "NotoSansCJKkr-Bold.ttf")
    if not os.path.exists(bold):
        bold = regular
    pdfmetrics.registerFont(TTFont(FONT_NAME, regular))
    pdfmetrics.registerFont(TTFont(FONT_NAME + "-Bold", bold))
    pdfmetrics.registerFontFamily(FONT_NAME, normal=FONT_NAME, bold=FONT_NAME + "-Bold")


def xml(el, tag):
    return el.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}" + tag)


def cell_shade(cell):
    tcPr = xml(cell._tc, "tcPr")
    if tcPr is None:
        return None
    shd = xml(tcPr, "shd")
    if shd is None:
        return None
    fill = shd.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill")
    if not fill or fill in ("auto", "FFFFFF", "ffffff"):
        return None
    return "#" + fill.upper()


def docx_story(path):
    import docx
    from docx.table import Table as DocxTable
    from docx.text.paragraph import Paragraph as DocxParagraph

    document = docx.Document(path)
    sec = document.sections[0]
    story = []
    body = document.element.body
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            para = DocxParagraph(child, document)
            text = para.text
            size = None
            bold = False
            for run in para.runs:
                if run.font.size:
                    size = max(size or 0, run.font.size.pt)
                bold = bold or bool(run.bold)
            if size is None:
                size = 10.5
            align = {0: TA_LEFT, 1: TA_CENTER, 2: TA_RIGHT}.get(para.alignment, TA_LEFT)
            if text.strip():
                story.append(Paragraph(
                    escape(text), ParagraphStyle(
                        "p", fontName=FONT_NAME + ("-Bold" if bold else ""),
                        fontSize=size, leading=size * 1.45, alignment=align,
                        spaceBefore=size * 0.35, spaceAfter=size * 0.2)))
            else:
                story.append(Spacer(1, size * 0.7))
        elif tag == "tbl":
            table = DocxTable(child, document)
            data, shades, spans, bolds, heights = [], [], [], [], []
            for r, row in enumerate(table.rows):
                line, sh_line, bo_line = [], [], []
                seen = set()
                for c, cell in enumerate(row.cells):
                    key = id(cell._tc)
                    if key in seen:
                        continue
                    seen.add(key)
                    line.append(cell.text.strip())
                    sh_line.append(cell_shade(cell))
                    size = None
                    bold = False
                    for p in cell.paragraphs:
                        for run in p.runs:
                            if run.font.size:
                                size = max(size or 0, run.font.size.pt)
                            bold = bold or bool(run.bold)
                    bo_line.append((size or 9.5, bold))
                data.append(line)
                shades.append(sh_line)
                bolds.append(bo_line)
                heights.append(row.height.pt * 0.3528 * mm if row.height else 0)
            if not data:
                continue
            ncols = max(len(r) for r in data)
            data = [r + [""] * (ncols - len(r)) for r in data]
            shades = [s + [None] * (ncols - len(s)) for s in shades]
            widths = []
            for col in table.columns:
                widths.append(col.width.pt * 0.3528 * mm if col.width else 1)
            total = sum(widths) or 1
            avail = (sec.page_width.mm - sec.left_margin.mm - sec.right_margin.mm) * mm
            widths = [avail * w / total for w in widths]
            cells = []
            cmds = [("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#8A8A8A")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
            for r, row in enumerate(data):
                out_row = []
                for c, val in enumerate(row):
                    size, bold = bolds[r][c] if c < len(bolds[r]) else (9.5, False)
                    style = ParagraphStyle(
                        "cell%d%d" % (r, c), fontName=FONT_NAME + ("-Bold" if bold else ""),
                        fontSize=size, leading=size * 1.42)
                    out_row.append(Paragraph(escape(val).replace("\n", "<br/>"), style))
                    if shades[r][c]:
                        cmds.append(("BACKGROUND", (c, r), (c, r), colors.HexColor(shades[r][c])))
                cells.append(out_row)
            row_heights = [h if h else 7.2 * mm for h in heights]
            t = Table(cells, colWidths=widths, rowHeights=row_heights, repeatRows=0)
            t.setStyle(TableStyle(cmds))
            story.append(Spacer(1, 3 * mm))
            story.append(t)
            story.append(Spacer(1, 2 * mm))
    return document, story


def xlsx_story(path):
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter

    wb = load_workbook(path, data_only=True)
    ws = wb.active
    story = []
    merged = {}
    for rng in ws.merged_cells.ranges:
        merged[(rng.min_row, rng.min_col)] = (rng.max_row - rng.min_row + 1, rng.max_col - rng.min_col + 1)
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                if (r, c) != (rng.min_row, rng.min_col):
                    merged[("skip", r, c)] = True
    max_row = ws.max_row or 1
    max_col = ws.max_column or 1
    data, cmds, bolds = [], [], []
    for r in range(1, max_row + 1):
        line = []
        for c in range(1, max_col + 1):
            if merged.get(("skip", r, c)):
                continue
            cell = ws.cell(row=r, column=c)
            val = cell.value
            if isinstance(val, float) and val.is_integer():
                val = int(val)
            line.append("" if val is None else str(val))
        data.append(line)
    widths = []
    for c in range(1, max_col + 1):
        dim = ws.column_dimensions.get(get_column_letter(c))
        widths.append((dim.width if dim and dim.width else 9) * 7.2)
    avail = A4[0] - 30 * mm
    total = sum(widths) or 1
    widths = [avail * w / total for w in widths]
    style = ParagraphStyle("c", fontName=FONT_NAME, fontSize=8.5, leading=11)
    cells = [[Paragraph(escape(v).replace("\n", "<br/>"), style) for v in row] for row in data]
    t = Table(cells, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B6BECF")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2F8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(t)
    return None, story


def escape(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def convert(src, dst):
    register_fonts()
    ext = os.path.splitext(src)[1].lower()
    if ext == ".docx":
        document, story = docx_story(src)
        sec = document.sections[0]
        margin = dict(
            leftMargin=sec.left_margin.mm * mm, rightMargin=sec.right_margin.mm * mm,
            topMargin=max(sec.top_margin.mm, 12) * mm, bottomMargin=max(sec.bottom_margin.mm, 12) * mm)
    elif ext == ".xlsx":
        document, story = xlsx_story(src)
        margin = dict(leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    else:
        raise SystemExit("지원하지 않는 형식: " + ext)
    doc = SimpleDocTemplate(dst, pagesize=A4, title=os.path.basename(src), **margin)
    if not story:
        story = [Spacer(1, 1)]
    doc.build(story)
    return dst


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: office2pdf.py input.docx|input.xlsx output.pdf")
    convert(sys.argv[1], sys.argv[2])
    print("ok", sys.argv[2], os.path.getsize(sys.argv[2]))
