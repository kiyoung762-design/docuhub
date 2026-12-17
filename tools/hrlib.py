#!/usr/bin/env python3
"""부서 서식(인사·총무·관리·건설·자재생산·구매·경영·품질) 공통 그리기 도구.

    from hrlib import S, KV, T, CK, TX, NT, SG, render, entry, write_index

- xlsx: 24칸 격자(A4) 위에 Ⅰ~ 블록(인적사항·표·체크·서술·결재)을 쌓아 만듭니다.
- docx: 통지서·회의록·보고서처럼 글이 중심인 서식.
- 두 번째 시트/장에는 '작성 안내'(목적·근거·순서·자주 틀리는 것·보존·결재선)를 붙입니다.
"""
import json
import os
import re
import time

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.page import PageMargins
from openpyxl.chart import BarChart, LineChart, Reference

import layouts  # noqa: E402  5가지 레이아웃(계약·보고·점검·대장·미니멀)

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "맑은 고딕"
INK = "1B2333"
NAVY = "1F2A44"
GRAY = "5A6478"
LINE = "B6BECF"
U = 24
COLW = 3.55

INK_RGB = RGBColor(0x1B, 0x23, 0x33)
NAVY_RGB = RGBColor(0x1F, 0x2A, 0x44)
GRAY_RGB = RGBColor(0x5A, 0x64, 0x78)
LIGHT_RGB = RGBColor(0x8A, 0x93, 0xA6)

THIN = Side(style="thin", color=LINE)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FILL_HEAD = PatternFill("solid", fgColor="E8EDF6")
FILL_LABEL = PatternFill("solid", fgColor="F4F6FA")
FILL_VALUE = PatternFill("solid", fgColor="FFFDF7")
FILL_TOTAL = PatternFill("solid", fgColor="FBF3E4")
FILL_NOTE = PatternFill("solid", fgColor="FBF6EA")
FILL_BAND = PatternFill("solid", fgColor=NAVY)
FILL_ZEBRA = PatternFill("solid", fgColor="FAFBFD")
GOLD = "C9A227"
GOLD_L = "E3C766"
SUM_FMT = ("#,##0", "0.0", '0"일"', "0.0%", "0")


def S(title, hint=""):
    return ("band", title, hint)


def KV(items):
    return ("kv", items)


def T(cols, rows=8, total=None, rowh=21, dv=None, note=None):
    return ("table", cols, rows, total, rowh, dv or [], note)


def CK(items, per_row=4, title=None):
    return ("check", items, per_row, title)


def TX(label, lines=4, hint=None, width=20):
    return ("text", label, lines, hint, width)


def NT(text):
    return ("note", text)


def SG(lines=("담당", "팀장", "부서장", "대표이사"), date=True):
    return ("sign", lines, date)


def BR(n=1):
    return ("gap", n)


# ---------------------------------------------------------------- xlsx
def _cell(ws, r, c1, c2, value=None, *, f=None, fill=None, border=True,
          align="center", wrap=True, fmt=None, height=None):
    for c in range(c1, c2 + 1):
        cell = ws.cell(row=r, column=c + 1)
        if border:
            cell.border = BOX
        if fill is not None:
            cell.fill = fill
    top = ws.cell(row=r, column=c1 + 1)
    top.value = value
    top.font = f or Font(name=FONT, size=9.6, color=INK)
    top.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
    if fmt:
        top.number_format = fmt
    if c2 > c1:
        ws.merge_cells(start_row=r, start_column=c1 + 1, end_row=r, end_column=c2 + 1)
    if height:
        ws.row_dimensions[r].height = height
    return top


def _setup(ws, orient, spec=None):
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = 9
    ws.page_setup.orientation = orient
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.5,
                                  header=0.25, footer=0.25)
    ws.print_options.horizontalCentered = True
    for i in range(U):
        ws.column_dimensions[get_column_letter(i + 1)].width = COLW
    ws.oddHeader.center.text = "서식왕 · " + ((spec or {}).get("dept", "") or "직접 제작") + " 서식"
    ws.oddHeader.center.size = 7.5
    ws.oddHeader.center.color = "A98F2E"
    ws.oddFooter.left.text = "서식왕 · 직접 제작한 부서 서식(참고용)"
    ws.oddFooter.left.size = 7.5
    ws.oddFooter.left.color = "8A93A6"
    ws.oddFooter.right.text = "&P / &N"
    ws.oddFooter.right.size = 7.5
    ws.oddFooter.right.color = "8A93A6"


def _head(ws, spec, r):
    _cell(ws, r, 0, U - 1, spec["name"], f=Font(name=FONT, size=20, bold=True, color=NAVY),
          border=False, height=38)
    r += 1
    _cell(ws, r, 0, U - 1, spec.get("sub", ""), f=Font(name=FONT, size=8.5, color=GRAY, italic=True),
          border=False, height=14)
    r += 1
    _cell(ws, r, 0, U - 1, None, border=False, height=4)
    for c in range(U):
        ws.cell(row=r, column=c + 1).border = Border(bottom=Side(style="medium", color="1F2A44"))
    r += 1
    _cell(ws, r, 0, U - 1, None, border=False, height=3)
    for c in range(U):
        ws.cell(row=r, column=c + 1).border = Border(bottom=Side(style="medium", color=GOLD))
    r += 1
    _cell(ws, r, 0, U - 1, spec.get("meta", "문서번호  □□□-□□□"), f=Font(name=FONT, size=8, color="8A93A6"),
          border=False, height=13, align="right")
    r += 1
    if spec.get("purpose"):
        _cell(ws, r, 0, U - 1, spec["purpose"], f=Font(name=FONT, size=9, color="3F4A5F"),
              border=False, height=13 * _lines(spec["purpose"], 48) + 4, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                       wrap_text=True, indent=1)
        r += 1
    return r + 1


def _approval(ws, r, roles=("담당", "팀장", "부서장", "대표")):
    """오른쪽 위 결재란 — 실무 서식처럼 칸을 나눠 서명 자리를 둡니다."""
    n = len(roles)
    width = 2
    start = U - n * width
    _cell(ws, r, start, start + 1, "결재", f=Font(name=FONT, size=8.2, bold=True, color="44506A"),
          fill=FILL_LABEL, height=18)
    for i, role in enumerate(roles):
        c1 = start + 2 + i * width
        _cell(ws, r, c1, c1 + width - 1, role, f=Font(name=FONT, size=8.2, bold=True, color=NAVY),
              fill=FILL_HEAD, height=18)
    r += 1
    _cell(ws, r, start, start + 1, "서명", f=Font(name=FONT, size=7.8, color="8A93A6"),
          fill=FILL_LABEL, height=28)
    for i in range(n):
        c1 = start + 2 + i * width
        _cell(ws, r, c1, c1 + width - 1, None, fill=FILL_VALUE, height=28)
    return r + 1


def _band(ws, spec, r, title, hint):
    _cell(ws, r, 0, U - 1, title, f=Font(name=FONT, size=10.5, bold=True, color="FFFFFF"),
          fill=FILL_BAND, height=22)
    ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    r += 1
    if hint:
        _cell(ws, r, 0, U - 1, hint, f=Font(name=FONT, size=8.3, color=GRAY, italic=True),
              border=False, height=12 * _lines(hint, 58) + 4, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                       wrap_text=True, indent=1)
        r += 1
    return r


def _kv(ws, r, items):
    """(라벨, 너비) 또는 (라벨, 너비, {"fmt": "#,##0"}) — 세 번째 값이 있으면 숫자 서식 칸이 됩니다."""
    used = 0
    for item in items:
        label, w = item[0], item[1]
        opt = item[2] if len(item) > 2 and isinstance(item[2], dict) else {}
        lw = 4 if len(label) <= 7 else 5
        if used + lw + w > U:
            r += 1
            used = 0
        _cell(ws, r, used, used + lw - 1, label, f=Font(name=FONT, size=8.8, bold=True, color="44506A"),
              fill=FILL_LABEL, height=24)
        _cell(ws, r, used + lw, min(U - 1, used + lw - 1 + w), opt.get("v"), fill=FILL_VALUE,
              align="right" if opt.get("fmt") else "left", height=24, fmt=opt.get("fmt"))
        used += lw + w
    return r + 1


def _fit(widths, total=U):
    """열 너비 비율을 24칸에 정확히 맞춥니다(합이 넘치거나 모자라지 않게)."""
    s = sum(widths) or 1
    raw = [w * total / s for w in widths]
    ints = [max(2, int(x)) for x in raw]
    order = sorted(range(len(raw)), key=lambda i: raw[i] - int(raw[i]), reverse=True)
    while sum(ints) > total:
        i = max(range(len(ints)), key=lambda k: ints[k])
        if ints[i] <= 1:
            break
        ints[i] -= 1
    k = 0
    while sum(ints) < total:
        ints[order[k % len(order)]] += 1
        k += 1
    return ints


def _lines(text, per_line):
    """글자 수로 대략적인 줄 수를 셉니다(행 높이 계산용)."""
    if not text:
        return 1
    n = 0
    for part in str(text).split("\n"):
        n += max(1, -(-len(part) // per_line))
    return n


def _table(ws, r, cols, rows, total, rowh, dv, note):
    widths = _fit([c[1] for c in cols])
    x = 0
    spans = []
    for w in widths:
        spans.append((x, x + w - 1))
        x += w
    for (c1, c2), col in zip(spans, cols):
        _cell(ws, r, c1, c2, col[0], f=Font(name=FONT, size=8.8, bold=True, color=NAVY),
              fill=FILL_HEAD, height=26)
    r += 1
    first = r

    def coll(label):
        """표 머리글 이름 → 그 칸이 시작하는 실제 열 글자 (병합 격자에 맞춘 값)."""
        for (c1, _c2), col in zip(spans, cols):
            if col[0] == label:
                return get_column_letter(c1 + 1)
        raise KeyError(f"표에 없는 열 이름: {label}")

    for k in range(rows):
        for (c1, c2), col in zip(spans, cols):
            opt = col[2] if len(col) > 2 else {}
            value = None
            if opt.get("f"):
                value = re.sub(r"\{c:([^}]+)\}", lambda m: coll(m.group(1)), opt["f"])
                value = value.replace("{r}", str(r))
            # 예시 줄: opt["ex"] = [첫째 줄 값, 둘째 줄 값, …] — 그 줄에 미리 채워 둡니다
            ex = opt.get("ex")
            if value is None and ex and k < len(ex) and ex[k] not in (None, ""):
                value = ex[k]
            _cell(ws, r, c1, c2, value,
                  f=Font(name=FONT, size=opt.get("size", 9.4), bold=opt.get("b", False),
                         color=opt.get("color", INK)),
                  fill=FILL_VALUE if opt.get("input", True) else FILL_ZEBRA,
                  align=opt.get("a", "center"), fmt=opt.get("fmt"), height=rowh)
        r += 1
    last = r - 1
    if total:
        label = total if isinstance(total, str) else "합계"
        for i, ((c1, c2), col) in enumerate(zip(spans, cols)):
            opt = col[2] if len(col) > 2 else {}
            value = None
            if i == 0:
                value = label
            elif opt.get("totalf"):
                value = opt["totalf"].replace("{f}", str(first)).replace("{l}", str(last))
            elif opt.get("sum") or opt.get("fmt") in SUM_FMT:
                L = get_column_letter(c1 + 1)
                value = f'=IF(COUNT({L}{first}:{L}{last})=0,"",SUM({L}{first}:{L}{last}))'
            _cell(ws, r, c1, c2, value, f=Font(name=FONT, size=9.2, bold=True),
                  fill=FILL_TOTAL, wrap=False,
                  align="right" if isinstance(value, str) and value.startswith("=") else "center",
                  fmt=opt.get("fmt"), height=22)
        r += 1
    for item in dv:
        pairs = item.items() if isinstance(item, dict) else [item]
        for col_i, opts in pairs:
            if opts.get("list"):
                c = spans[col_i][0]
                val = DataValidation(type="list", formula1='"' + opts["list"] + '"', allow_blank=True,
                                     showDropDown=False, errorTitle="선택", error="목록에서 고르세요.")
                ws.add_data_validation(val)
                val.add(f"{get_column_letter(c + 1)}{first}:{get_column_letter(c + 1)}{last}")
    if note:
        _cell(ws, r, 0, U - 1, note, f=Font(name=FONT, size=8, color=GRAY, italic=True),
              border=False, height=11 * _lines(note, 62) + 5, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
        r += 1
    return r, first, last


def _check(ws, r, items, per_row, title):
    if title:
        _cell(ws, r, 0, U - 1, title, f=Font(name=FONT, size=9.2, bold=True, color="FFFFFF"),
              fill=FILL_BAND, height=19, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
        r += 1
    width = U // per_row
    for i, item in enumerate(items):
        k = i % per_row
        if k == 0 and i:
            r += 1
        c1 = k * width
        _cell(ws, r, c1, min(U - 1, c1 + width - 1), "□  " + item,
              f=Font(name=FONT, size=9.2), border=False, height=19, align="left")
        ws.cell(row=r, column=c1 + 1).alignment = Alignment(horizontal="left", vertical="center")
    return r + 1


def _text(ws, r, label, lines, hint, width):
    _cell(ws, r, 0, 3, label, f=Font(name=FONT, size=8.8, bold=True, color="44506A"),
          fill=FILL_LABEL, height=max(22, 6 + lines * 17))
    _cell(ws, r, 4, U - 1, hint or None, f=Font(name=FONT, size=8.6, color="7A8398", italic=True),
          fill=FILL_VALUE, align="left", height=max(22, 6 + lines * 17))
    ws.cell(row=r, column=5).alignment = Alignment(horizontal="left", vertical="top",
                                                   wrap_text=True, indent=1)
    return r + 1


def _note(ws, r, text):
    _cell(ws, r, 0, U - 1, text, f=Font(name=FONT, size=8.6, color="6B5A2E"),
          fill=FILL_NOTE, height=12 * _lines(text, 52) + 5, align="left")
    ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                   wrap_text=True, indent=1)
    return r + 1


def _sign(ws, r, who, date):
    r += 1
    if date:
        _cell(ws, r, 0, U - 1, "20      년      월      일", f=Font(name=FONT, size=9.5),
              border=False, height=20)
        r += 1
    width = U // len(who)
    for i, role in enumerate(who):
        c1 = i * width
        _cell(ws, r, c1, c1 + width - 1, role, f=Font(name=FONT, size=8.6, bold=True, color="44506A"),
              fill=FILL_LABEL, height=22)
    r += 1
    for i in range(len(who)):
        c1 = i * width
        _cell(ws, r, c1, c1 + width - 1, "(서명)", f=Font(name=FONT, size=8.5, color="8A93A6"),
              height=34)
    return r + 1


def _guide(wb, spec):
    ws = wb.create_sheet("작성 안내")
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = 9
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    for i in range(7):
        ws.column_dimensions[get_column_letter(i + 1)].width = 3.0 if i == 0 else 14.0
    r = 1
    _cell(ws, r, 0, 6, spec["name"] + " — 작성 안내", f=Font(name=FONT, size=15, bold=True, color=NAVY),
          border=False, height=30, align="left")
    r += 1
    _cell(ws, r, 0, 6, "서식왕이 실무 관행을 기준으로 정리한 안내입니다. 회사 규정이 다르면 규정이 우선합니다.",
          f=Font(name=FONT, size=8.2, color=GRAY, italic=True), border=False, height=14, align="left")
    r += 2

    def block(title, lines):
        nonlocal r
        _cell(ws, r, 0, 6, title, f=Font(name=FONT, size=9.6, bold=True, color="FFFFFF"),
              fill=FILL_BAND, height=20, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
        r += 1
        for line in lines:
            _cell(ws, r, 0, 6, line, f=Font(name=FONT, size=8.9, color=INK), border=False,
                  height=14 + 12 * (len(line) // 58), align="left")
            ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                           wrap_text=True)
            r += 1
        r += 1

    block("1. 이 서식을 쓰는 상황", [spec.get("when", spec.get("purpose", ""))])
    if spec.get("law"):
        block("2. 근거와 확인할 것", ["· " + x for x in spec["law"]])
    if spec.get("steps"):
        block("3. 작성 순서", [f"{i + 1}) {s}" for i, s in enumerate(spec["steps"])])
    if spec.get("tips"):
        block("4. 자주 틀리는 것 / 실무 포인트", ["· " + x for x in spec["tips"]])
    block("5. 보존과 결재", [f"· 보존: {spec.get('retain', '3년')}",
                            "· 결재선: " + spec.get("line", "담당 → 팀장 → 부서장 → 대표이사"),
                            "· 개인정보가 들어가면 수집 목적과 파기 시점을 남기세요(개인정보보호법 제15조·제21조)."])
    if spec.get("related"):
        block("6. 함께 쓰는 서식", ["· " + x for x in spec["related"]])
    ws.print_area = f"A1:G{max(r, 30)}"
    return ws


def _charts(wb, src, spec, tables):
    """spec['charts'] = [{'kind':'bar'|'line','title':str,'cat':1,'cols':[2,3],'rows':(first,last)}]"""
    ch_ws = wb.create_sheet("그래프")
    ch_ws.sheet_view.showGridLines = False
    row = 1
    for c in spec["charts"]:
        first, last = tables[c.get("table", 0)]
        chart = BarChart() if c.get("kind", "bar") == "bar" else LineChart()
        chart.title = c.get("title", spec["name"])
        chart.height = c.get("height", 8)
        chart.width = c.get("width", 20)
        data = Reference(src, min_col=min(c["cols"]), max_col=max(c["cols"]),
                         min_row=first - 1, max_row=last)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(Reference(src, min_col=c.get("cat", 1), min_row=first, max_row=last))
        ch_ws.add_chart(chart, f"A{row}")
        row += 18
    ch_ws.column_dimensions["A"].width = 12


# ---------------------------------------------------------------- docx
def _rf():
    rfonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    return rfonts


def _dpara(doc, text="", size=10.2, bold=False, color=INK_RGB, align_="left", before=0, after=3,
           italic=False, indent=0.0):
    p = doc.add_paragraph()
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}[align_]
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.32
    if indent:
        pf.first_line_indent = Cm(indent)
    if text:
        run = p.add_run(text)
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
        run._element.get_or_add_rPr().append(_rf())
    return p


def _dcell(cell, text, size=9.4, bold=False, align_="center", fill=None, color=INK_RGB, italic=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align_]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.2
    run = p.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run._element.get_or_add_rPr().append(_rf())
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge in ("top", "bottom", "left", "right"):
        el = OxmlElement("w:%s" % edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "C8CEDC")
        borders.append(el)
    if fill:
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        tcPr.append(shd)


def _dfix(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        for i, w in enumerate(widths):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)


def _dtable(doc, cols, rows=5, total=None, dv=None):
    base = sum(c[1] if len(c) > 1 else 4 for c in cols)
    widths = [round(16.4 * (c[1] if len(c) > 1 else 4) / base, 2) for c in cols]
    table = doc.add_table(rows=1, cols=len(cols))
    _dfix(table, widths)
    for i, c in enumerate(cols):
        _dcell(table.rows[0].cells[i], c[0], size=8.8, bold=True, fill="E8EDF6", color=NAVY_RGB)
    for k in range(rows):
        cells = table.add_row().cells
        for i in range(len(cols)):
            col = cols[i]
            opt = col[2] if len(col) > 2 else {}
            ex = opt.get("ex") or []
            val = ex[k] if k < len(ex) and ex[k] not in (None, "") else ""
            _dcell(cells[i], str(val), size=opt.get("size", 9.2), bold=opt.get("b", False),
                   align_=opt.get("a", "center"), fill="FFFDF7")
        for c in cells:
            for p in c.paragraphs:
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(4)
    if total:
        cells = table.add_row().cells
        for i in range(len(cols)):
            _dcell(cells[i], ("합계" if i == 0 else ""), size=9, bold=True, fill="FBF3E4")
    _dpara(doc, "", size=3, after=4)
    return table


def _dkv(doc, items):
    """(라벨, 너비) — 두 번째 값은 xlsx 격자의 칸 너비라 docx 에서는 빈칸으로 둡니다.
    값 미리 채우기는 (라벨, 너비, {"v": "값"}) 으로 넘깁니다."""
    rows = []
    def val(item):
        v = item[1] if len(item) > 1 else ""
        if isinstance(v, dict):
            return "" if v.get("v") is None else v["v"]
        if isinstance(v, (int, float)):
            return ""
        return v
    for i in range(0, len(items), 2):
        pair = items[i:i + 2]
        row = [pair[0][0], val(pair[0])]
        if len(pair) > 1:
            row += [pair[1][0], val(pair[1])]
        else:
            row += ["", ""]
        rows.append(row)
    table = doc.add_table(rows=0, cols=4)
    _dfix(table, [3.1, 5.1, 3.1, 5.1])
    for row in rows:
        cells = table.add_row().cells
        for i, txt in enumerate(row):
            label = i % 2 == 0
            _dcell(cells[i], str(txt), size=8.8 if label else 9.6, bold=label,
                   fill="F4F6FA" if label else "FFFDF7", align_="center" if label else "left",
                   color=RGBColor(0x44, 0x50, 0x6A) if label else INK_RGB)
            for p in cells[i].paragraphs:
                p.paragraph_format.space_before = Pt(5)
                p.paragraph_format.space_after = Pt(5)
    _dpara(doc, "", size=3, after=4)


def _dsection(doc, title, hint, lines=3):
    p = _dpara(doc, title, size=10.5, bold=True, color=NAVY_RGB, before=8, after=2)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:color"), "C9A227")
    pbdr.append(bottom)
    pPr.append(pbdr)
    if hint:
        _dpara(doc, hint, size=8.4, color=GRAY_RGB, italic=True, after=3)
    for _ in range(lines):
        p = _dpara(doc, "", size=10)
        p.paragraph_format.space_after = Pt(10)
    return p


def _dchecks(doc, items, per_row=3):
    rows = (len(items) + per_row - 1) // per_row
    table = doc.add_table(rows=rows, cols=per_row)
    _dfix(table, [16.4 / per_row] * per_row)
    for i in range(rows):
        for k in range(per_row):
            idx = i * per_row + k
            cell = table.rows[i].cells[k]
            cell.text = ""
            if idx < len(items):
                run = cell.paragraphs[0].add_run("□  " + items[idx])
                run.font.name = FONT
                run.font.size = Pt(9.2)
                run._element.get_or_add_rPr().append(_rf())
    _dpara(doc, "", size=3, after=4)


def _dsign(doc, who, date):
    _dpara(doc, "", size=6, after=6)
    if date:
        _dpara(doc, "20      년      월      일", size=9.6, align_="center", before=6, after=8)
    table = doc.add_table(rows=2, cols=len(who))
    _dfix(table, [16.4 / len(who)] * len(who))
    for i, role in enumerate(who):
        _dcell(table.rows[0].cells[i], role, size=8.8, bold=True, fill="F4F6FA")
        _dcell(table.rows[1].cells[i], "(서명)", size=8.4, color=LIGHT_RGB)
    _dpara(doc, "", size=4, after=4)


def _dnotes(doc, notes):
    _dpara(doc, "", size=4, after=4)
    for line in notes:
        _dpara(doc, line, size=8.2, color=GRAY_RGB, after=2)


def _dguide(doc, spec):
    doc.add_page_break()
    p = doc.add_paragraph()
    run = p.add_run(spec["name"] + " — 작성 안내")
    run.font.name = FONT
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = NAVY_RGB
    run._element.get_or_add_rPr().append(_rf())
    _dpara(doc, "서식왕이 실무 관행을 기준으로 정리한 안내입니다. 회사 규정이 다르면 규정이 우선합니다.",
           size=8.2, color=GRAY_RGB, italic=True, after=8)

    def block(title, lines):
        _dpara(doc, title, size=10.2, bold=True, color=NAVY_RGB, before=8, after=3)
        for line in lines:
            _dpara(doc, line, size=9, after=2)

    block("1. 쓰는 상황", [spec.get("when", spec.get("purpose", ""))])
    if spec.get("law"):
        block("2. 근거와 확인할 것", ["· " + x for x in spec["law"]])
    if spec.get("steps"):
        block("3. 작성 순서", [f"{i + 1}) {s}" for i, s in enumerate(spec["steps"])])
    if spec.get("tips"):
        block("4. 자주 틀리는 것 / 실무 포인트", ["· " + x for x in spec["tips"]])
    block("5. 보존과 결재", [f"· 보존: {spec.get('retain', '3년')}",
                            "· 결재선: " + spec.get("line", "담당 → 팀장 → 부서장 → 대표이사")])


# ---------------------------------------------------------------- 렌더
def render_xlsx(spec, path):
    """5가지 레이아웃 중 하나로 그립니다.

    spec['layout'] 이 있으면 그것, 없으면 이름 키워드로 고릅니다(계약·보고·점검·대장·미니멀).
    레이아웃 모듈이 작성 안내 시트를 같은 워크북에 붙입니다.
    """
    return layouts.render_xlsx(spec, path, spec.get("layout") or layouts.pick(spec), guide=_guide)


def _render_xlsx_legacy(spec, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = spec.get("sheet", spec["name"][:26])
    _setup(ws, spec.get("orient", "portrait"), spec)
    r = _head(ws, spec, 1)
    if spec.get("approval"):
        r = _approval(ws, r, spec.get("approvalRoles") or ("담당", "팀장", "부서장", "대표"))
    tables = []
    for block in spec.get("blocks", []):
        kind = block[0]
        if kind == "band":
            r = _band(ws, spec, r, block[1], block[2])
        elif kind == "kv":
            r = _kv(ws, r, block[1])
        elif kind == "table":
            r, first, last = _table(ws, r, block[1], block[2], block[3], block[4], block[5], block[6])
            tables.append((first, last))
        elif kind == "check":
            r = _check(ws, r, block[1], block[2], block[3] if len(block) > 3 else None)
        elif kind == "text":
            r = _text(ws, r, block[1], block[2], block[3], block[4])
        elif kind == "note":
            r = _note(ws, r, block[1])
        elif kind == "sign":
            r = _sign(ws, r, block[1], block[2])
        elif kind == "gap":
            r += block[1]
    r += 1
    for line in spec.get("law", []):
        _cell(ws, r, 0, U - 1, "· " + line, f=Font(name=FONT, size=7.8, color="6B7488"),
              border=False, height=10 * _lines(line, 78) + 3, align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                       wrap_text=True, indent=1)
        r += 1
    for line in spec.get("notes", []):
        _cell(ws, r, 0, U - 1, "· " + line, f=Font(name=FONT, size=8.1, color=GRAY),
              border=False, height=12 + 10 * (len(line) // 90), align="left")
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center",
                                                       wrap_text=True, indent=1)
        r += 1
    _cell(ws, r, 0, U - 1,
          f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용) · 회사 규정에 맞게 고쳐 쓰세요",
          f=Font(name=FONT, size=7.5, color="8A93A6"), border=False, height=14)
    ws.print_area = f"A1:{get_column_letter(U)}{r}"
    ws.print_title_rows = "1:3"
    wb.properties.title = spec["name"]
    wb.properties.creator = "서식왕 (직접 제작한 부서 서식)"
    wb.properties.description = "법정 서식이 아닌 참고용 양식입니다."
    if spec.get("charts"):
        _charts(wb, ws, spec, tables)
    if spec.get("guide", True):
        _guide(wb, spec)
    wb.save(path)
    return path


def render_docx(spec, path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.7)
    sec.bottom_margin = Cm(1.5)
    sec.left_margin = Cm(2.1)
    sec.right_margin = Cm(2.1)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10.2)
    st.font.color.rgb = INK_RGB
    st.paragraph_format.space_after = Pt(3)
    st.paragraph_format.line_spacing = 1.32
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run("서식왕 · 직접 제작한 부서 서식(참고용) · 법정 서식이 아닙니다")
    run.font.name = FONT
    run.font.size = Pt(7.5)
    run.font.color.rgb = RGBColor(0x8A, 0x93, 0xA6)
    run._element.get_or_add_rPr().append(_rf())

    _dpara(doc, spec["name"], size=20, bold=True, color=NAVY_RGB, align_="center", before=6, after=2)
    if spec.get("sub"):
        _dpara(doc, spec["sub"], size=8.4, color=GRAY_RGB, italic=True, align_="center", after=2)
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:color"), "3F4A5F")
    pbdr.append(bottom)
    pPr.append(pbdr)
    _dpara(doc, spec.get("meta", "문서번호  □□□-□□□  ·  작성일  20□□.□□.□□"),
           size=7.8, color=LIGHT_RGB, align_="right", after=6)
    if spec.get("purpose"):
        _dpara(doc, spec["purpose"], size=9, color=RGBColor(0x3F, 0x4A, 0x5F), after=6)

    for block in spec.get("blocks", []):
        kind = block[0]
        if kind == "kv":
            _dkv(doc, block[1])
        elif kind == "band":
            _dpara(doc, block[1], size=10.6, bold=True, color=NAVY_RGB, before=10, after=2)
            if block[2]:
                _dpara(doc, block[2], size=8.4, color=GRAY_RGB, italic=True, after=3)
        elif kind == "text":
            _dsection(doc, block[1], block[3], block[2])
        elif kind == "table":
            _dtable(doc, block[1], block[2], block[3], block[5])
        elif kind == "check":
            if len(block) > 3 and block[3]:
                _dpara(doc, block[3], size=9, bold=True, color=RGBColor(0x44, 0x50, 0x6A), after=2)
            _dchecks(doc, block[1], block[2])
        elif kind == "para":
            for text in block[1]:
                _dpara(doc, text, size=10.2, after=3)
        elif kind == "note":
            _dpara(doc, block[1], size=8.6, color=RGBColor(0x6B, 0x5A, 0x2E), after=4)
        elif kind == "sign":
            _dsign(doc, block[1], block[2])
        elif kind == "gap":
            _dpara(doc, "", size=6, after=4)
    if spec.get("law"):
        _dnotes(doc, ["· " + x for x in spec["law"]])
    if spec.get("notes"):
        _dnotes(doc, ["· " + x for x in spec["notes"]])
    _dpara(doc, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)", size=7.4,
           color=LIGHT_RGB, align_="center", before=6, after=0)
    if spec.get("guide", True):
        _dguide(doc, spec)
    doc.core_properties.title = spec["name"]
    doc.core_properties.author = "서식왕"
    doc.save(path)
    return path


def render(spec, outdir):
    os.makedirs(outdir, exist_ok=True)
    ext = spec.get("kind", "xlsx")
    path = os.path.join(outdir, spec["id"] + "." + ext)
    (render_xlsx if ext == "xlsx" else render_docx)(spec, path)
    return path


# ---------------------------------------------------------------- 색인
def entry(spec, outdir, root=ROOT):
    ext = spec.get("kind", "xlsx")
    rel = os.path.relpath(os.path.join(outdir, spec["id"] + "." + ext), root).replace(os.sep, "/")
    label = {"xlsx": "엑셀", "docx": "워드(DOCX)"}.get(ext, ext.upper())
    return {
        "id": spec["id"],
        "name": spec["name"],
        "cat": spec["cat"],
        "agency": spec.get("agency", "서식왕 " + spec.get("dept", "")),
        "source": spec.get("source", "서식왕 (직접 제작)"),
        "basis": spec.get("basis") or (spec["law"][0] if spec.get("law") else "법정 서식 아님 · 서식왕 직접 제작"),
        "kw": spec.get("kw", []),
        "note": spec.get("note") or spec.get("purpose", ""),
        "formats": [{"type": ext, "url": rel, "size": os.path.getsize(os.path.join(root, rel)),
                     "filename": spec["id"] + "." + ext, "label": label}],
        "type": "civil",
        "xlsxTier": None,
        "dept": spec.get("dept", ""),
    }


def write_index(entries, cat, root=ROOT):
    src = open(os.path.join(root, "forms.js"), encoding="utf-8").read()
    old = json.loads(re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S).group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-14"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^]]*\]);", src).group(1))
    if cat not in cats:
        cats.insert(cats.index("민간·회사") if "민간·회사" in cats else 1, cat)

    ids = {e["id"] for e in entries}
    merged = [e for e in old if e.get("id") not in ids] + entries
    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {verified} KST\n"
            f'window.DOCUHUB_VERIFIED = "{verified}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(cats, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in merged)
    open(os.path.join(root, "forms.js"), "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(merged, open(os.path.join(root, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    civil_path = os.path.join(root, "data/civil.json")
    civil = json.load(open(civil_path, encoding="utf-8")) if os.path.isfile(civil_path) else []
    civil = [e for e in civil if e.get("id") not in ids] + entries
    json.dump(civil, open(civil_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    idx = os.path.join(root, "index.html")
    html = open(idx, encoding="utf-8").read()
    stamp = time.strftime("%Y%m%d%H%M")
    new = re.sub(r"forms\.js\?v=[0-9A-Za-z]+", "forms.js?v=" + stamp, html)
    if new != html:
        open(idx, "w", encoding="utf-8").write(new)
    return len(merged), len(cats), len(old)
