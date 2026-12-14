#!/usr/bin/env python3
"""서식왕 프리미엄 팩 — 공통 서식 도구 (빌드 도구, 배포물 아님).

색·글꼴·표·인쇄 설정을 한곳에 모아 두어 여섯 파일이 같은 '프리미엄' 인상을
갖도록 합니다. build_premium.py 가 이 모듈을 불러 씁니다.
"""
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.page import PageMargins

FONT = "맑은 고딕"

# ---- 브랜드 색 -------------------------------------------------------------
NAVY = "1F2A44"        # 표지·머리글 짙은 남색
NAVY2 = "2C3A5A"
GOLD = "C9A227"        # 포인트 금색
GOLD_D = "8A6D12"      # 진한 금색 글자
GOLD_BG = "FFF6DF"     # 금색 옅은 배경
CREAM = "FBF8F1"       # 종이색
LINE = "D6DCE6"        # 표 테두리
SLATE = "5B6577"       # 보조 글자
INK = "1B2333"         # 본문
WHITE = "FFFFFF"
INPUT = "FFF3C4"       # 직접 입력 칸 (노랑)
AUTO = "F1F4F9"        # 자동 계산 칸 (회색)
RED = "C0392B"
GREEN = "1E7B4F"
BLUE = "2F5FA8"
PURPLE = "5B3ECF"

MONEY = '#,##0;[Red]-#,##0'
MONEY2 = '#,##0.00;[Red]-#,##0.00'
PCT = '0.0%'
DATE = 'yyyy-mm-dd'
DATE_DOW = 'yyyy-mm-dd (aaa)'
HOURS = '0.0'


def solid(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def font(size=10, bold=False, color=INK, italic=False, underline=None):
    return Font(name=FONT, size=size, bold=bold, color=color, italic=italic,
                underline=underline)


def align(h="center", v="center", wrap=True, indent=0):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap, indent=indent)


THIN = Side(style="thin", color=LINE)
MED = Side(style="medium", color=NAVY)
GOLD_SIDE = Side(style="medium", color=GOLD)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def box(color=LINE, style="thin"):
    s = Side(style=style, color=color)
    return Border(left=s, right=s, top=s, bottom=s)


def paint(ws, rng, fill=None, f=None, a=None, border=BOX, fmt=None):
    """범위의 모든 칸에 서식을 입힙니다 (병합 전에 호출)."""
    for row in ws[rng]:
        for c in row:
            if fill is not None:
                c.fill = fill
            if f is not None:
                c.font = f
            if a is not None:
                c.alignment = a
            if border is not None:
                c.border = border
            if fmt is not None:
                c.number_format = fmt


def put(ws, ref, value=None, f=None, a=None, fill=None, border=BOX, fmt=None,
        merge_to=None):
    """한 칸(또는 'A1:C1' 범위)에 값과 서식을 넣습니다."""
    if ":" in ref:
        start, end = ref.split(":")
        if merge_to is None:
            merge_to = end
        ref = start
    cell = ws[ref]
    if value is not None:
        cell.value = value
    if f is not None:
        cell.font = f
    if a is not None:
        cell.alignment = a
    if fill is not None:
        cell.fill = fill
    if border is not None:
        cell.border = border
    if fmt is not None:
        cell.number_format = fmt
    if merge_to:
        ws.merge_cells(ref + ":" + merge_to)
    return cell


def widths(ws, spec):
    """{'A': 6, 'B': 12, ...} 또는 [('A',6), ...]"""
    items = spec.items() if isinstance(spec, dict) else spec
    for col, w in items:
        ws.column_dimensions[col].width = w


def title_bar(ws, ncols, title, sub="", right=""):
    """1~3행 머리글 띠. 3행은 금색 괘선."""
    last = get_column_letter(ncols)
    ws.merge_cells(f"A1:{last}1")
    c = ws["A1"]
    c.value = title
    c.font = font(17, True, WHITE)
    c.fill = solid(NAVY)
    c.alignment = align("left", indent=1)
    ws.row_dimensions[1].height = 40

    ws.merge_cells(f"A2:{last}2")
    c = ws["A2"]
    c.value = sub
    c.font = font(9.5, False, "D9C58A")
    c.fill = solid(NAVY2)
    c.alignment = align("left", indent=1)
    ws.row_dimensions[2].height = 22
    if right:
        c.value = sub + ("    " + right if sub else right)

    for col in range(1, ncols + 1):
        ws.cell(row=3, column=col).fill = solid(GOLD)
    ws.row_dimensions[3].height = 3


def section(ws, row, ncols, text, hint=""):
    """금색 옅은 띠의 구역 제목."""
    last = get_column_letter(ncols - 1 if hint else ncols)
    ws.merge_cells(f"A{row}:{last}{row}")
    c = ws.cell(row=row, column=1, value=text)
    c.font = font(11.5, True, NAVY)
    c.fill = solid(GOLD_BG)
    c.alignment = align("left", indent=1)
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = solid(GOLD_BG)
        cell.border = Border(bottom=GOLD_SIDE)
    ws.row_dimensions[row].height = 26
    if hint:
        h = ws.cell(row=row, column=ncols)
        h.value = hint
        h.font = font(8.5, False, GOLD_D)
        h.alignment = align("right", indent=1)
        h.fill = solid(GOLD_BG)
        h.border = Border(bottom=GOLD_SIDE)


def table_head(ws, row, headers, height=32, size=9.5):
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = font(size, True, WHITE)
        c.fill = solid(NAVY)
        c.alignment = align("center")
        c.border = Border(left=Side(style="thin", color=NAVY2),
                          right=Side(style="thin", color=NAVY2),
                          top=Side(style="thin", color=NAVY2),
                          bottom=Side(style="medium", color=GOLD))
    ws.row_dimensions[row].height = height


def data_cells(ws, r1, r2, ncols, banded=True, size=9.5, height=24):
    """표 본문 기본 서식 (얇은 테두리 + 한 줄 걸러 옅은 바탕)."""
    for r in range(r1, r2 + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.font = font(size)
            cell.alignment = align("center")
            if banded and (r - r1) % 2 == 1:
                cell.fill = solid("FAFBFD")
        ws.row_dimensions[r].height = height


def mark_input(ws, rng, fmt=None):
    for row in ws[rng]:
        for c in row:
            c.fill = solid(INPUT)
            c.border = Border(left=Side(style="thin", color="E8C96A"),
                              right=Side(style="thin", color="E8C96A"),
                              top=Side(style="thin", color="E8C96A"),
                              bottom=Side(style="thin", color="E8C96A"))
            if fmt:
                c.number_format = fmt


def mark_auto(ws, rng, fmt=None):
    for row in ws[rng]:
        for c in row:
            c.fill = solid(AUTO)
            if fmt:
                c.number_format = fmt


def note(ws, row, ncols, text, size=9, color=SLATE, height=None):
    last = get_column_letter(ncols)
    ws.merge_cells(f"A{row}:{last}{row}")
    c = ws.cell(row=row, column=1, value=text)
    c.font = font(size, False, color)
    c.alignment = align("left", "top", indent=1)
    if height:
        ws.row_dimensions[row].height = height


def print_setup(ws, landscape=False, fit_width=1, area=None, margins=(0.4, 0.4, 0.5, 0.5)):
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = fit_width
    ws.page_setup.fitToHeight = 0
    l, r, t, b = margins
    ws.page_margins = PageMargins(left=l, right=r, top=t, bottom=b,
                                  header=0.2, footer=0.25)
    if area:
        ws.print_area = area
    ws.oddFooter.center.text = "서식왕 프리미엄 · &A · &P / &N"
    ws.oddFooter.center.size = 8
    ws.oddFooter.center.color = "808080"


def kpi(ws, ref, label, value, fmt=MONEY, merge_to=None, color=NAVY, big=16):
    """대시보드 지표 카드 한 장 (라벨 + 큰 숫자)."""
    put(ws, ref, label, f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE,
                                         top=GOLD_SIDE, bottom=GOLD_SIDE),
        merge_to=merge_to)
    row = ws[ref].row + 1
    col = ws[ref].column
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = font(big, True, color)
    cell.number_format = fmt
    cell.alignment = align("left", "center", indent=1)
    cell.fill = solid(WHITE)
    cell.border = Border(left=GOLD_SIDE, right=GOLD_SIDE,
                         top=GOLD_SIDE, bottom=GOLD_SIDE)
