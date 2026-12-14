#!/usr/bin/env python3
"""문서 허브 '자유 양식' 파일을 빌드 타임에 만듭니다.

    python3 tools/build_forms.py          # forms/ 에 8종 생성
    python3 tools/build_forms.py --only 견적서

법정 별지서식이 없는 문서(견적서·거래명세표·내용증명·위임장·재직증명서·사직서·
사업계획서 개요·차용증)를 xlsx / docx 로 만들어 forms/ 에 넣습니다.
파일은 모두 한글(맑은 고딕)과 A4 인쇄 설정을 갖춘 채로 저장됩니다.
만든 뒤에는 tools/verify_forms.py 로 다시 읽어 구조를 확인하세요.
"""
import argparse
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.page import PageMargins

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "forms")
FONT = "맑은 고딕"

# ---------------------------------------------------------------- 공통 (xlsx)
LINE = Side(style="thin", color="B6BECF")
BORDER = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)
THICK = Side(style="medium", color="3F4A5F")
OUTLINE = Border(left=THICK, right=THICK, top=THICK, bottom=THICK)
FILL_HEAD = PatternFill("solid", fgColor="EDF1F8")
FILL_BAND = PatternFill("solid", fgColor="F7F8FC")
FILL_TOTAL = PatternFill("solid", fgColor="FBF3E4")
GRAY = "5A6478"


def font(size=10, bold=False, color="1B2333", italic=False):
    return Font(name=FONT, size=size, bold=bold, color=color, italic=italic)


def align(h="center", v="center", wrap=True):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)


def paint(ws, rng, border=BORDER, fill=None, f=None, a=None, fmt=None):
    """범위의 모든 셀에 서식 적용 (병합 전에 호출)."""
    for row in ws[rng]:
        for c in row:
            if border is not None:
                c.border = border
            if fill is not None:
                c.fill = fill
            if f is not None:
                c.font = f
            if a is not None:
                c.alignment = a
            if fmt is not None:
                c.number_format = fmt


def put(ws, ref, value, f=None, a=None, border=None, fill=None, fmt=None, merge_to=None):
    """셀에 값·서식 지정. ref 가 'A1:C1' 범위면 자동으로 병합한다."""
    if ":" in ref:
        start, end = ref.split(":")
        ref = start
        if merge_to is None:
            merge_to = end
    cell = ws[ref]
    cell.value = value
    if f is not None:
        cell.font = f
    if a is not None:
        cell.alignment = a
    if fill is not None:
        cell.fill = fill
    if fmt is not None:
        cell.number_format = fmt
    if merge_to:
        ws.merge_cells(ref + ":" + merge_to)
        paint(ws, ref + ":" + merge_to, border=border, fill=fill, f=f, a=a)
    elif border is not None:
        cell.border = border
    return cell


def page_setup(ws, orientation="portrait", fit_height=0):
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = 9  # A4
    ws.page_setup.orientation = orientation
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = fit_height
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_margins = PageMargins(left=0.5, right=0.5, top=0.6, bottom=0.55,
                                  header=0.3, footer=0.3)
    ws.print_options.horizontalCentered = True
    ws.oddFooter.right.text = "서식왕 자유 양식 · 법정 서식 아님"
    ws.oddFooter.right.size = 8
    ws.oddFooter.right.color = GRAY


def title_row(ws, rng, text, sub=None):
    put(ws, rng.split(":")[0], text, f=font(22, True), a=align(), merge_to=rng.split(":")[1])
    ws.row_dimensions[ws[rng.split(":")[0]].row].height = 40


def q(ws, ref, label, frm="", value=None, bold_total=False, fill=None, fmt="#,##0"):
    """합계 계열 한 줄: 라벨(병합) + 금액칸."""
    put(ws, ref[0], label, f=font(10, bold_total), a=align("right"), fill=fill,
        border=BORDER)
    cell = ws[ref[1]]
    cell.value = value if value is not None else frm
    cell.font = font(11, bold_total)
    cell.alignment = align("right")
    cell.number_format = fmt
    cell.border = BORDER
    if fill is not None:
        cell.fill = fill


# ---------------------------------------------------------------- 견적서
def build_quote(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "견적서"
    widths = {"A": 9, "B": 24, "C": 13, "D": 13, "E": 11, "F": 14, "G": 10, "H": 16}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    page_setup(ws)

    title_row(ws, "A1:H1", "견 적 서")
    ws.row_dimensions[1].height = 44
    put(ws, "A2:H2", "QUOTATION", f=font(9, False, GRAY, italic=True), a=align())
    ws.row_dimensions[2].height = 16
    ws.row_dimensions[3].height = 8

    # 수신·견적 정보
    rows = [
        (4, "수신", "", "견적번호"),
        (5, "견적일자", "년    월    일", "유효기간"),
        (6, "담당자", "", "연락처"),
    ]
    for r, l1, v1, l2 in rows:
        put(ws, f"A{r}", l1, f=font(9.5, True, GRAY), a=align("left"), border=BORDER, fill=FILL_BAND)
        put(ws, f"B{r}:C{r}".split(":")[0], v1, f=font(10), a=align("left"), border=BORDER,
            merge_to=f"C{r}")
        put(ws, f"D{r}:E{r}".split(":")[0], "귀하" if r == 4 else "", f=font(10),
            a=align("right"), border=BORDER, merge_to=f"E{r}")
        put(ws, f"F{r}", l2, f=font(9.5, True, GRAY), a=align("left"), border=BORDER, fill=FILL_BAND)
        put(ws, f"G{r}:H{r}".split(":")[0], "", f=font(10), a=align("left"), border=BORDER,
            merge_to=f"H{r}")
        ws.row_dimensions[r].height = 22

    ws.row_dimensions[7].height = 8
    put(ws, "A8", "공 급 자", f=font(10, True), a=align("center"), border=BORDER, fill=FILL_HEAD,
        merge_to="H8")
    ws.row_dimensions[8].height = 20

    sup = [
        (9, "상호", "사업자등록번호"),
        (10, "대표자", "전화"),
        (12, "이메일", "계좌번호"),
    ]
    for r, l1, l2 in sup:
        put(ws, f"A{r}", l1, f=font(9, True, GRAY), a=align("left"), border=BORDER)
        put(ws, f"B{r}:C{r}".split(":")[0], "", f=font(10), a=align("left"), border=BORDER,
            merge_to=f"C{r}")
        put(ws, f"D{r}", l2, f=font(9, True, GRAY), a=align("left"), border=BORDER)
        put(ws, f"E{r}:H{r}".split(":")[0], "", f=font(10), a=align("left"), border=BORDER,
            merge_to=f"H{r}")
        ws.row_dimensions[r].height = 22
    put(ws, "A11", "주소", f=font(9, True, GRAY), a=align("left"), border=BORDER)
    put(ws, "B11", "", f=font(10), a=align("left"), border=BORDER, merge_to="H11")
    ws.row_dimensions[11].height = 22

    # 품목 표
    ws.row_dimensions[13].height = 10
    head = ["번호", "품목", "규격", "수량", "단가", "금액", "구분", "비고"]
    for i, h in enumerate(head, start=1):
        put(ws, f"{chr(64 + i)}14", h, f=font(9.5, True), a=align(), border=BORDER, fill=FILL_HEAD)
    ws.row_dimensions[14].height = 24

    first, last = 15, 26
    for r in range(first, last + 1):
        put(ws, f"A{r}", r - first + 1, f=font(9, False, GRAY), a=align())
        for col in "BCDEGH":
            put(ws, f"{col}{r}", None, f=font(10), a=align("left" if col in "BH" else "center"))
        cell = ws[f"D{r}"]
        cell.number_format = "#,##0.##"
        cell = ws[f"E{r}"]
        cell.number_format = "#,##0"
        cell = ws[f"F{r}"]
        cell.value = f'=IF(OR(D{r}="",E{r}=""),"",D{r}*E{r})'
        cell.font = font(10)
        cell.number_format = "#,##0"
        cell.alignment = align("right")
        ws.row_dimensions[r].height = 21

    dv = DataValidation(type="list", formula1='"자재,노무"', allow_blank=True,
                        showDropDown=False, errorTitle="구분",
                        error="자재 또는 노무 중에서 고르세요.")
    ws.add_data_validation(dv)
    dv.add(f"G{first}:G{last}")

    # 합계
    rng = f"F{first}:F{last}"
    g = f"G{first}:G{last}"
    ws.row_dimensions[27].height = 8
    put(ws, "A28:F28".split(":")[0], "소계 (자재비)", f=font(9.5, True, GRAY), a=align("right"),
        border=BORDER, fill=FILL_BAND, merge_to="E28")
    put(ws, "F28", f'=SUMIF({g},"자재",{rng})', f=font(10.5), a=align("right"), border=BORDER,
        fill=FILL_BAND, fmt="#,##0")
    put(ws, "G28:H28".split(":")[0], "원", f=font(9.5, True, GRAY), a=align("left"),
        border=BORDER, fill=FILL_BAND, merge_to="H28")

    put(ws, "A29:E29".split(":")[0], "소계 (노무비)", f=font(9.5, True, GRAY), a=align("right"),
        border=BORDER, fill=FILL_BAND, merge_to="E29")
    put(ws, "F29", f'=SUMIF({g},"노무",{rng})', f=font(10.5), a=align("right"), border=BORDER,
        fill=FILL_BAND, fmt="#,##0")
    put(ws, "G29:H29".split(":")[0], "원", f=font(9.5, True, GRAY), a=align("left"),
        border=BORDER, fill=FILL_BAND, merge_to="H29")

    put(ws, "A30:E30".split(":")[0], "공급가액", f=font(10, True), a=align("right"),
        border=BORDER, merge_to="E30")
    put(ws, "F30", "=F28+F29", f=font(11, True), a=align("right"), border=BORDER, fmt="#,##0")
    put(ws, "G30:H30".split(":")[0], "원", f=font(9.5, True, GRAY), a=align("left"),
        border=BORDER, merge_to="H30")

    put(ws, "A31:E31".split(":")[0], "부가세 (10%)", f=font(10, True), a=align("right"),
        border=BORDER, merge_to="E31")
    put(ws, "F31", "=ROUND(F30*0.1,0)", f=font(11, True), a=align("right"), border=BORDER,
        fmt="#,##0")
    put(ws, "G31:H31".split(":")[0], "원", f=font(9.5, True, GRAY), a=align("left"),
        border=BORDER, merge_to="H31")

    put(ws, "A32:E32".split(":")[0], "합    계", f=font(11, True), a=align("right"),
        border=BORDER, fill=FILL_TOTAL, merge_to="E32")
    put(ws, "F32", "=F30+F31", f=font(13, True), a=align("right"), border=BORDER,
        fill=FILL_TOTAL, fmt="#,##0")
    put(ws, "G32:H32".split(":")[0], "원", f=font(9.5, True, GRAY), a=align("left"),
        border=BORDER, fill=FILL_TOTAL, merge_to="H32")
    for r in range(28, 33):
        ws.row_dimensions[r].height = 20

    # 비고·결제조건
    ws.row_dimensions[33].height = 8
    put(ws, "A34", "비고", f=font(9.5, True, GRAY), a=align("center"), border=BORDER, fill=FILL_BAND)
    put(ws, "B34", "· 자재비와 노무비를 구분해 적으면 발주처 정산에 그대로 쓸 수 있습니다.\n"
                   "· 단가는 부가세 별도 기준입니다.", f=font(9.5), a=align("left", "top"),
        border=BORDER, merge_to="H35")
    ws.row_dimensions[34].height = 30
    ws.row_dimensions[35].height = 20

    put(ws, "A36", "결제조건", f=font(9.5, True, GRAY), a=align("center"), border=BORDER,
        fill=FILL_BAND)
    put(ws, "B36", "현금 / 어음 / 계좌이체  ·  납기 후    일 이내", f=font(9.5),
        a=align("left"), border=BORDER, merge_to="H36")
    ws.row_dimensions[36].height = 22

    ws.row_dimensions[37].height = 8
    put(ws, "A38:H38", "위와 같이 견적합니다.", f=font(10), a=align("center"))
    ws.row_dimensions[38].height = 22
    put(ws, "E39:H39", "공급자        (인)", f=font(10), a=align("center"))
    ws.row_dimensions[39].height = 26

    ws.print_area = "A1:H39"
    wb.save(path)
    return path


# ---------------------------------------------------------------- 견적서 (상세형)
def build_quote_detail(path):
    """공사·설비 현장용. 자재비·노무비·경비를 나눠 잡는 상세 견적서."""
    wb = Workbook()
    ws = wb.active
    ws.title = "견적서(상세)"
    for col, w in {"A": 6, "B": 9, "C": 22, "D": 13, "E": 7, "F": 6,
                   "G": 11, "H": 13, "I": 14}.items():
        ws.column_dimensions[col].width = w
    page_setup(ws)

    put(ws, "A1:I1", "공 사 견 적 서", f=font(22, True), a=align(), merge_to="I1")
    ws.row_dimensions[1].height = 42
    put(ws, "A2:I2", "DETAILED QUOTATION  ·  자재비 / 노무비 / 경비 구분형",
        f=font(9, False, GRAY, italic=True), a=align())
    ws.row_dimensions[2].height = 16
    ws.row_dimensions[3].height = 8

    info = [
        (4, "현장명", "공사기간"),
        (5, "발주처", "견적일자"),
        (6, "공사내용", "견적번호"),
        (7, "담당자", "유효기간"),
    ]
    for r, l1, l2 in info:
        put(ws, f"A{r}", l1, f=font(9, True, GRAY), a=align("left"), border=BORDER, fill=FILL_BAND,
            merge_to=f"B{r}")
        put(ws, f"C{r}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"F{r}")
        put(ws, f"G{r}", l2, f=font(9, True, GRAY), a=align("left"), border=BORDER, fill=FILL_BAND)
        put(ws, f"H{r}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"I{r}")
        ws.row_dimensions[r].height = 21

    ws.row_dimensions[8].height = 8
    put(ws, "A9:I9", "공 급 자", f=font(10, True), a=align(), border=BORDER, fill=FILL_HEAD)
    ws.row_dimensions[9].height = 20
    for r, l1, l2 in [(10, "상호", "사업자등록번호"), (11, "대표자", "전화")]:
        put(ws, f"A{r}", l1, f=font(9, True, GRAY), a=align("left"), border=BORDER,
            merge_to=f"B{r}")
        put(ws, f"C{r}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"D{r}")
        put(ws, f"E{r}", l2, f=font(9, True, GRAY), a=align("left"), border=BORDER,
            merge_to=f"F{r}")
        put(ws, f"G{r}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"I{r}")
        ws.row_dimensions[r].height = 21
    put(ws, "A12", "주소", f=font(9, True, GRAY), a=align("left"), border=BORDER, merge_to="B12")
    put(ws, "C12", "", f=font(10), a=align("left"), border=BORDER, merge_to="I12")
    ws.row_dimensions[12].height = 21
    put(ws, "A13", "계좌", f=font(9, True, GRAY), a=align("left"), border=BORDER, merge_to="B13")
    put(ws, "C13", "", f=font(10), a=align("left"), border=BORDER, merge_to="F13")
    put(ws, "G13", "이메일", f=font(9, True, GRAY), a=align("left"), border=BORDER)
    put(ws, "H13", "", f=font(10), a=align("left"), border=BORDER, merge_to="I13")
    ws.row_dimensions[13].height = 21

    ws.row_dimensions[14].height = 8
    head = ["번호", "구분", "품명", "규격", "수량", "단위", "단가", "금액", "비고"]
    for i, h in enumerate(head, start=1):
        put(ws, f"{chr(64 + i)}15", h, f=font(9.5, True), a=align(), border=BORDER, fill=FILL_HEAD)
    ws.row_dimensions[15].height = 24

    first, last = 16, 31
    for r in range(first, last + 1):
        put(ws, f"A{r}", r - first + 1, f=font(9, False, GRAY), a=align(), border=BORDER)
        put(ws, f"B{r}", None, f=font(9.5), a=align(), border=BORDER)
        put(ws, f"C{r}", None, f=font(10), a=align("left"), border=BORDER)
        put(ws, f"D{r}", None, f=font(10), a=align(), border=BORDER)
        put(ws, f"E{r}", None, f=font(10), a=align(), border=BORDER, fmt="#,##0.##")
        put(ws, f"F{r}", None, f=font(9.5), a=align(), border=BORDER)
        put(ws, f"G{r}", None, f=font(10), a=align("right"), border=BORDER, fmt="#,##0")
        put(ws, f"H{r}", f'=IF(OR(E{r}="",G{r}=""),"",E{r}*G{r})', f=font(10),
            a=align("right"), border=BORDER, fmt="#,##0")
        put(ws, f"I{r}", None, f=font(9.5), a=align("left"), border=BORDER)
        ws.row_dimensions[r].height = 21

    dv = DataValidation(type="list", formula1='"자재,노무,경비"', allow_blank=True,
                        showDropDown=False, errorTitle="구분",
                        error="자재 / 노무 / 경비 중에서 고르세요.")
    ws.add_data_validation(dv)
    dv.add(f"B{first}:B{last}")

    rng = f"H{first}:H{last}"
    g = f"B{first}:B{last}"
    totals = [
        (32, "소계 · 자재비", f'=SUMIF({g},"자재",{rng})', False, None),
        (33, "소계 · 노무비", f'=SUMIF({g},"노무",{rng})', False, None),
        (34, "소계 · 경비", f'=SUMIF({g},"경비",{rng})', False, None),
        (35, "공급가액", "=H32+H33+H34", True, None),
        (36, "부가세 (10%)", "=ROUND(H35*0.1,0)", True, None),
        (37, "합    계", "=H35+H36", True, FILL_TOTAL),
    ]
    for r, label, frm, bold, fill in totals:
        put(ws, f"A{r}", label, f=font(10, bold), a=align("right"),
            border=BORDER, fill=fill, merge_to=f"G{r}")
        put(ws, f"H{r}", frm, f=font(11 if not bold else 12, bold), a=align("right"),
            border=BORDER, fill=fill, fmt="#,##0")
        put(ws, f"I{r}", "원", f=font(9, False, GRAY), a=align("left"), border=BORDER, fill=fill)
        ws.row_dimensions[r].height = 20 if not bold else 22

    ws.row_dimensions[38].height = 8
    blocks = [
        (39, "시공 범위", "· 포함 범위:\n· 사용 자재:", 2),
        (41, "제외 항목", "· 별도 견적(미포함):\n· 발주처 지급 자재:", 2),
        (43, "견적 조건", "· 결제조건:            · 유효기간:      일\n· 하자보증:      년          · 특기사항:", 2),
    ]
    for r, label, guide, span in blocks:
        put(ws, f"A{r}", label, f=font(9.5, True, GRAY), a=align("center"), border=BORDER,
            fill=FILL_BAND, merge_to=f"B{r}")
        put(ws, f"C{r}", guide, f=font(9.5), a=align("left", "top"), border=BORDER,
            merge_to=f"I{r + span - 1}")
        for k in range(r, r + span):
            ws.row_dimensions[k].height = 19

    ws.row_dimensions[45].height = 6
    put(ws, "A46:I46", "위와 같이 견적합니다.", f=font(10), a=align())
    ws.row_dimensions[46].height = 22
    put(ws, "E47:I47", "공급자        (인)", f=font(10), a=align())
    ws.row_dimensions[47].height = 26

    ws.print_area = "A1:I47"
    wb.save(path)
    return path


# ---------------------------------------------------------------- 거래명세표
def build_statement(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "거래명세표"
    for col, w in {"A": 9, "B": 26, "C": 14, "D": 8, "E": 11, "F": 14, "G": 11, "H": 14}.items():
        ws.column_dimensions[col].width = w
    page_setup(ws)

    title_row(ws, "A1:H1", "거 래 명 세 표")

    # 공급자 / 공급받는자
    def party(top, name):
        put(ws, f"A{top}", name, f=font(10, True), a=align("center"), border=BORDER,
            fill=FILL_HEAD, merge_to=f"A{top + 3}")
        put(ws, f"B{top}:C{top}", "등록번호", f=font(9, True, GRAY), a=align("left"),
            border=BORDER, fill=FILL_BAND, merge_to=f"C{top}")
        put(ws, f"D{top}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"H{top}")
        put(ws, f"B{top + 1}:C{top + 1}", "상호 (법인명)", f=font(9, True, GRAY), a=align("left"),
            border=BORDER, fill=FILL_BAND, merge_to=f"C{top + 1}")
        put(ws, f"D{top + 1}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"E{top + 1}")
        put(ws, f"F{top + 1}", "성명", f=font(9, True, GRAY), a=align("left"), border=BORDER,
            fill=FILL_BAND)
        put(ws, f"G{top + 1}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"H{top + 1}")
        put(ws, f"B{top + 2}:C{top + 2}", "사업장 주소", f=font(9, True, GRAY), a=align("left"),
            border=BORDER, fill=FILL_BAND, merge_to=f"C{top + 2}")
        put(ws, f"D{top + 2}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"H{top + 2}")
        put(ws, f"B{top + 3}:C{top + 3}", "업태 / 종목", f=font(9, True, GRAY), a=align("left"),
            border=BORDER, fill=FILL_BAND, merge_to=f"C{top + 3}")
        put(ws, f"D{top + 3}", "", f=font(10), a=align("left"), border=BORDER, merge_to=f"H{top + 3}")
        for r in range(top, top + 4):
            ws.row_dimensions[r].height = 21

    party(3, "공급자")
    party(7, "공급\n받는자")

    ws.row_dimensions[11].height = 8
    head = ["월/일", "품목", "규격", "수량", "단가", "금액", "세액", "비고"]
    for i, h in enumerate(head, start=1):
        put(ws, f"{chr(64 + i)}12", h, f=font(9.5, True), a=align(), border=BORDER, fill=FILL_HEAD)
    ws.row_dimensions[12].height = 24

    first, last = 13, 24
    for r in range(first, last + 1):
        put(ws, f"A{r}", None, f=font(9), a=align(), fmt="m/d")
        for col in "BCH":
            put(ws, f"{col}{r}", None, f=font(10), a=align("left"))
        for col in "D":
            cell = ws[f"{col}{r}"]
            cell.font = font(10)
            cell.alignment = align()
            cell.number_format = "#,##0.##"
            cell.border = BORDER
        cell = ws[f"E{r}"]
        cell.font = font(10)
        cell.alignment = align("right")
        cell.number_format = "#,##0"
        cell.border = BORDER
        cell = ws[f"F{r}"]
        cell.value = f'=IF(OR(D{r}="",E{r}=""),"",D{r}*E{r})'
        cell.font = font(10)
        cell.alignment = align("right")
        cell.number_format = "#,##0"
        cell.border = BORDER
        cell = ws[f"G{r}"]
        cell.value = f'=IF(F{r}="","",ROUND(F{r}*0.1,0))'
        cell.font = font(10)
        cell.alignment = align("right")
        cell.number_format = "#,##0"
        cell.border = BORDER
        ws.row_dimensions[r].height = 21

    put(ws, "A25:D25", "합    계", f=font(10.5, True), a=align("center"), border=BORDER,
        fill=FILL_BAND, merge_to="D25")
    put(ws, "E25", "", f=font(10), border=BORDER, fill=FILL_BAND)
    put(ws, "F25", f"=SUM(F{first}:F{last})", f=font(11, True), a=align("right"), border=BORDER,
        fill=FILL_BAND, fmt="#,##0")
    put(ws, "G25", f"=SUM(G{first}:G{last})", f=font(11, True), a=align("right"), border=BORDER,
        fill=FILL_BAND, fmt="#,##0")
    put(ws, "H25", "", f=font(10), border=BORDER, fill=FILL_BAND)
    ws.row_dimensions[25].height = 22

    put(ws, "A26:D26", "합계금액 (금액 + 세액)", f=font(10, True), a=align("right"),
        border=BORDER, fill=FILL_TOTAL, merge_to="D26")
    put(ws, "E26:H26", None, f=font(13, True), a=align("right"), border=BORDER,
        fill=FILL_TOTAL, merge_to="H26", fmt='"₩" #,##0')
    ws["E26"] = "=F25+G25"
    ws.row_dimensions[26].height = 26

    ws.row_dimensions[27].height = 8
    put(ws, "A28", "비고", f=font(9.5, True, GRAY), a=align("center"), border=BORDER, fill=FILL_BAND)
    put(ws, "B28", "· 세액은 금액의 10%로 자동 계산됩니다(면세·영세율은 직접 고치세요).\n"
                   "· 월/일은 날짜를 넣으면 12/14 형식으로 표시됩니다.",
        f=font(9.5), a=align("left", "top"), border=BORDER, merge_to="H29")
    ws.row_dimensions[28].height = 28
    ws.row_dimensions[29].height = 16

    ws.row_dimensions[30].height = 8
    put(ws, "A31:H31", "위와 같이 거래하였음을 확인합니다.", f=font(10), a=align("center"))
    ws.row_dimensions[31].height = 22
    put(ws, "A32:D32", "인수자                                    (인)", f=font(10), a=align("center"),
        merge_to="D32")
    put(ws, "F32:H32", "(영 수)", f=font(12, True), a=align("center"), border=BORDER)
    ws.row_dimensions[32].height = 32

    ws.print_area = "A1:H32"
    wb.save(path)
    return path


# ---------------------------------------------------------------- 공통 (docx)
def _rfonts():
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:ascii"), FONT)
    rf.set(qn("w:hAnsi"), FONT)
    rf.set(qn("w:eastAsia"), FONT)
    rf.set(qn("w:cs"), FONT)
    return rf


def new_doc():
    d = Document()
    sec = d.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.6)
    sec.bottom_margin = Cm(1.5)
    sec.left_margin = Cm(2.1)
    sec.right_margin = Cm(2.1)

    st = d.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10.5)
    st.font.color.rgb = RGBColor(0x1B, 0x23, 0x33)
    pf = st.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.32
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)

    # 바닥글: 참고용 안내 (모든 페이지)
    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_p.paragraph_format.space_before = Pt(0)
    footer_p.paragraph_format.space_after = Pt(0)
    fr = footer_p.add_run("서식왕 자유 양식 · 법정 서식이 아닙니다 · 내용은 직접 확인해 주세요")
    fr.font.name = FONT
    fr.font.size = Pt(7.5)
    fr.font.color.rgb = RGBColor(0xA0, 0xA8, 0xB8)
    fr._element.get_or_add_rPr().append(_rfonts())

    # 맞춤법 검사 언어를 한국어로
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "ko-KR")
    lang.set(qn("w:eastAsia"), "ko-KR")
    rpr.append(lang)
    return d


def para(doc, text="", size=10.5, bold=False, color=None, align_="left",
         before=0, after=3, spacing=1.32, indent=None, underline=False):
    p = doc.add_paragraph()
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT,
                   "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}[align_]
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = spacing
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    if text:
        r = p.add_run(text)
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.underline = underline
        rPr = r._element.get_or_add_rPr()
        rf = rPr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rPr.append(rf)
        rf.set(qn("w:eastAsia"), FONT)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
    return p


def doc_title(doc, text, sub=None):
    p = para(doc, text, size=20, bold=True, align_="center", before=2, after=4)
    # 자간
    for r in p.runs:
        r._element.get_or_add_rPr().insert(0, OxmlElement("w:spacing"))
        r._element.rPr.find(qn("w:spacing")).set(qn("w:val"), "80")
    if sub:
        para(doc, sub, size=9, color="7A8397", align_="center", after=10)
    else:
        para(doc, "", size=6, after=8)
    return p


def _border(cell, edge="bottom", sz=6, color="9AA3B5", val="single"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), val)
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), color)
    borders.append(el)


def _no_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        borders.append(el)
    tblPr.append(borders)


def _cell_text(cell, text, size=10.5, bold=False, color=None, align_="left"):
    cell.paragraphs[0].text = ""
    p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align_]
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    rPr = r._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.append(rf)
    rf.set(qn("w:eastAsia"), FONT)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)


def configure_table(table, widths_cm, indent_cm=0.0):
    """표 폭·격자·테두리를 Word가 좋아하는 순서로 다시 박는다.

    python-docx 기본값은 tblW=auto + 격자 폭 불일치라, 페이지를 넘길 때
    Word가 표를 통째로 다음 장으로 미는 일이 생긴다.
    """
    tbl = table._tbl
    old = tbl.tblPr
    tblPr = OxmlElement("w:tblPr")

    tw = OxmlElement("w:tblW")
    tw.set(qn("w:type"), "dxa")
    tw.set(qn("w:w"), str(int(Cm(sum(widths_cm)).twips)))
    tblPr.append(tw)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "center")
    tblPr.append(jc)

    if indent_cm:
        ind = OxmlElement("w:tblInd")
        ind.set(qn("w:type"), "dxa")
        ind.set(qn("w:w"), str(int(Cm(indent_cm).twips)))
        tblPr.append(ind)

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        borders.append(el)
    tblPr.append(borders)

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    look = OxmlElement("w:tblLook")
    look.set(qn("w:val"), "04A0")
    look.set(qn("w:firstRow"), "1")
    look.set(qn("w:lastRow"), "0")
    look.set(qn("w:firstColumn"), "0")
    look.set(qn("w:lastColumn"), "0")
    look.set(qn("w:noHBand"), "0")
    look.set(qn("w:noVBand"), "1")
    tblPr.append(look)

    tbl.replace(old, tblPr)

    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for col, width in zip(grid.findall(qn("w:gridCol")), widths_cm):
            col.set(qn("w:w"), str(int(Cm(width).twips)))

    table.autofit = False
    for i, width in enumerate(widths_cm):
        if i < len(table.columns):
            table.columns[i].width = Cm(width)
    for row in table.rows:
        for cell, width in zip(row.cells, widths_cm):
            cell.width = Cm(width)


def field_table(doc, rows, label_w=3.2, value_w=4.6, label_color="4A5568"):
    """라벨 + 밑줄 입력칸 표. rows: [(라벨, 값), ...] 또는 [("row", [(라벨,값),(라벨,값)])]"""
    table = doc.add_table(rows=0, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _no_borders(table)
    for label, value in rows:
        cells = table.add_row().cells
        widths = [label_w, value_w, label_w, value_w]
        for c, w in zip(cells, widths):
            c.width = Cm(w)
        _cell_text(cells[0], label, size=9.5, bold=True, color=label_color)
        _cell_text(cells[1], value, size=10.5)
        _border(cells[1], "bottom", sz=6, color="AEB6C8")
        _cell_text(cells[2], "", size=9.5)
        _cell_text(cells[3], "", size=10.5)
        _border(cells[3], "bottom", sz=6, color="AEB6C8")
        for c in cells:
            c.paragraphs[0].paragraph_format.space_before = Pt(2)
            c.paragraphs[0].paragraph_format.space_after = Pt(2)
    return table


def kv_table(doc, pairs, widths=(3.4, 12.4), label_fill="F3F5FA"):
    """라벨칸 + 값칸 (테두리 있음). pairs: [(라벨, 값)]"""
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _no_borders(table)
    for label, value in pairs:
        cells = table.add_row().cells
        cells[0].width = Cm(widths[0])
        cells[1].width = Cm(widths[1])
        _cell_text(cells[0], label, size=9.5, bold=True, align_="center")
        _cell_text(cells[1], value, size=10.5)
        for edge in ("top", "bottom", "left", "right"):
            _border(cells[0], edge, sz=4, color="C8CEDC")
            _border(cells[1], edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), label_fill)
        cells[0]._tc.get_or_add_tcPr().append(shd)
        for c in cells:
            c.paragraphs[0].paragraph_format.space_before = Pt(1)
            c.paragraphs[0].paragraph_format.space_after = Pt(1)
            c.paragraphs[0].paragraph_format.line_spacing = 1.15
    configure_table(table, list(widths))
    return table


def write_lines(doc, n=2, indent=0.0, gap=None, spacing=None):
    """손으로 적는 점선 줄.

    빈 문단에 밑줄 테두리를 주면 Word가 연속된 문단의 테두리를 합쳐 버려
    줄이 하나로 보인다. 그래서 표의 각 줄에 밑변 테두리를 준다.
    """
    table = doc.add_table(rows=0, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    width = 16.8 - indent
    for _ in range(n):
        row = table.add_row()
        cell = row.cells[0]
        trPr = row._tr.get_or_add_trPr()
        tr_h = OxmlElement("w:trHeight")
        tr_h.set(qn("w:val"), str(int(Cm(0.68).twips)))
        tr_h.set(qn("w:hRule"), "atLeast")
        trPr.append(tr_h)
        tcPr = cell._tc.get_or_add_tcPr()
        mar = OxmlElement("w:tcMar")
        for edge in ("left", "right"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:w"), "0")
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        tcPr.append(mar)
        _border(cell, "bottom", sz=6, color="A9B1C4", val="dotted")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        # 문단 표시 글자를 작게해 줄 높이를 trHeight 로만 결정되게 한다
        pPr = p._p.get_or_add_pPr()
        rPr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "4")
        rPr.append(sz)
        pPr.append(rPr)
    configure_table(table, [width], indent_cm=indent)
    para(doc, "", size=3, after=2)
    return table


def heading(doc, text, size=11.5):
    return para(doc, text, size=size, bold=True, before=8, after=3)


def title_line(doc, gap=12):
    """제목을 적는 실선 한 줄 (폭 전체)."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(gap)
    p.paragraph_format.line_spacing = 1.4
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "8C96AA")
    bdr.append(bottom)
    pPr.append(bdr)
    return p


def group_table(doc, groups, widths=(2.0, 3.4, 11.0)):
    """왼쪽에 묶음 제목(세로 병합) + 항목 + 빈칸 구조의 표.

    groups: [("위임인", [("성명", ""), ...]), ("수임인", [...])]
    """
    table = doc.add_table(rows=0, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    spans = []
    for title, rows in groups:
        start = len(table.rows)
        for label, value in rows:
            cells = table.add_row().cells
            _cell_text(cells[1], label, size=9.5, bold=True, align_="center")
            _cell_text(cells[2], value, size=10.5)
            for idx in (1, 2):
                for edge in ("top", "bottom", "left", "right"):
                    _border(cells[idx], edge, sz=4, color="C8CEDC")
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F3F5FA")
            cells[1]._tc.get_or_add_tcPr().append(shd)
            for c in cells:
                c.paragraphs[0].paragraph_format.space_before = Pt(1)
                c.paragraphs[0].paragraph_format.space_after = Pt(1)
                c.paragraphs[0].paragraph_format.line_spacing = 1.15
        spans.append((start, len(table.rows) - 1, title))

    for start, end, title in spans:
        cell = table.cell(start, 0)
        if end > start:
            cell = cell.merge(table.cell(end, 0))
        _cell_text(cell, title, size=9.5, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(cell, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "EDF1F8")
        cell._tc.get_or_add_tcPr().append(shd)
        cell.paragraphs[0].paragraph_format.space_before = Pt(1)
        cell.paragraphs[0].paragraph_format.space_after = Pt(1)
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
    configure_table(table, list(widths))
    return table


def section_note(doc, lines, boxed=False):
    """문서 맨 아래 회색 안내문. boxed=False 면 테두리 없이 작은 글씨로만."""
    if not boxed:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        for i, line in enumerate(lines):
            r = p.add_run(line)
            r.font.name = FONT
            r.font.size = Pt(8)
            r.font.color.rgb = RGBColor(0x6B, 0x74, 0x88)
            rPr = r._element.get_or_add_rPr()
            rf = OxmlElement("w:rFonts")
            rf.set(qn("w:eastAsia"), FONT)
            rPr.append(rf)
            if i < len(lines) - 1:
                r.add_break()
        return p

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.25
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "4")
        el.set(qn("w:color"), "D8DEEA")
        bdr.append(el)
    pPr.append(bdr)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "FAFBFD")
    pPr.append(shd)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        r.font.name = FONT
        r.font.size = Pt(8)
        r.font.color.rgb = RGBColor(0x6B, 0x74, 0x88)
        rPr = r._element.get_or_add_rPr()
        rf = OxmlElement("w:rFonts")
        rf.set(qn("w:eastAsia"), FONT)
        rPr.append(rf)
        if i < len(lines) - 1:
            r.add_break()
    return p


def sign_block(doc, left="20   .    .    .", right="(인)", who=""):
    p = para(doc, left, size=10.5, align_="center", before=8, after=5)
    p2 = para(doc, f"{who}                         {right}", size=10.5, align_="center", after=6)
    return p2


# ---------------------------------------------------------------- 내용증명
def build_content_cert(path):
    d = new_doc()
    doc_title(d, "내 용 증 명 서", "CONTENT CERTIFIED MAIL")

    kv_table(d, [
        ("수신인", "성명(상호) :\n주소 :"),
        ("발신인", "성명(상호) :\n주소 :"),
        ("연락처", "전화 :                    이메일 :"),
    ], widths=(2.6, 13.6))

    heading(d, "제  목")
    title_line(d, gap=10)

    heading(d, "내  용")
    for i in range(1, 4):
        para(d, f"{i}. ", size=10.5, before=6, after=0)
        write_lines(d, 2, indent=0.6)

    para(d, "본 내용증명은 위와 같은 사실을 상대방에게 통지하기 위하여 발송합니다.",
         size=10.5, before=8, after=2)

    sign_block(d, who="발신인")

    section_note(d, [
        "· 사실관계·금액·기한은 직접 확인해 채우세요.",
        "· 우체국 내용증명 우편은 같은 내용 2통을 제출합니다(1통 보관·1통 배달). 접수증은 따로 보관하세요.",
    ])
    d.save(path)
    return path


# ---------------------------------------------------------------- 위임장
def build_attorney(path):
    d = new_doc()
    doc_title(d, "위 임 장")

    group_table(d, [
        ("위임인", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
        ("수임인", [("성명", ""), ("생년월일", ""), ("주소", ""), ("위임인과의 관계", "")]),
        ("위임 기간", [("기간", "______년 ____월 ____일   부터   ______년 ____월 ____일   까지")]),
    ], widths=(2.0, 3.4, 11.4))

    heading(d, "위임 사항")
    para(d, "본인은 위 수임인에게 아래 사항을 위임합니다.", size=10.5, after=4)
    for i in range(1, 3):
        para(d, f"{i}. ", size=10.5, before=2, after=2)
        write_lines(d, 2, indent=0.6)

    sign_block(d, who="위임인")

    para(d, "첨부: 위임인 신분증 사본 1부, (필요한 경우) 인감증명서 1부", size=9.5,
         color="4A5568", before=2, after=2)

    section_note(d, [
        "· 제출처(금융기관·관공서)가 정한 위임장 서식이 있으면 그것을 먼저 쓰세요.",
        "· 대리권 범위는 필요한 만큼만 적는 것이 안전합니다.",
    ])
    d.save(path)
    return path


# ---------------------------------------------------------------- 재직증명서
def build_employment_cert(path):
    d = new_doc()
    doc_title(d, "재 직 증 명 서")

    kv_table(d, [
        ("성명", ""),
        ("생년월일", ""),
        ("주소", ""),
        ("소속 · 부서", ""),
        ("직위", ""),
        ("담당 업무", ""),
        ("입사일", ""),
        ("재직 기간", "______년 ____월 ____일  ~  ______년 ____월 ____일"),
        ("용도", "                                        제출용"),
    ])

    para(d, "", size=8, after=10)
    para(d, "위 사람은 위와 같이 본 회사에 재직하고 있음을 증명합니다.", size=11,
         align_="center", before=8, after=16)

    para(d, "20    .     .     .", size=10.5, align_="center", before=16, after=14)
    para(d, "회  사  명 :                                        (직인)", size=10.5, align_="center", after=4)
    para(d, "대 표 자 :                                        (서명 또는 인)", size=10.5,
         align_="center", after=4)
    para(d, "사업자등록번호 :", size=9.5, color="4A5568", align_="center", after=2)
    para(d, "주소 :", size=9.5, color="4A5568", align_="center", after=2)
    para(d, "전화 :", size=9.5, color="4A5568", align_="center", after=4)

    section_note(d, [
        "· 은행·관공서는 발급일로부터 3개월 이내의 것을 요구하는 경우가 많습니다.",
        "· 회사 직인 또는 대표자 서명이 없으면 효력이 인정되지 않을 수 있습니다.",
    ])
    d.save(path)
    return path


# ---------------------------------------------------------------- 사직서
def build_resignation(path):
    d = new_doc()
    doc_title(d, "사 직 서")

    kv_table(d, [
        ("소속", ""),
        ("직위 · 직책", ""),
        ("성명", ""),
        ("입사일", ""),
        ("사직 예정일", ""),
    ])

    para(d, "", size=6, after=4)
    para(d, "존경하는 대표이사님 귀하", size=10.5, after=10)

    heading(d, "사 직 사 유")
    para(d, "1. ", size=10.5, after=2)
    write_lines(d, 2, indent=0.6)

    para(d, "본인은 위와 같은 사유로 ______년 ____월 ____일부로 사직하고자 합니다.",
         size=10.5, before=8, after=4)
    para(d, "그동안 베풀어 주신 지도와 배려에 감사드립니다.", size=10.5, after=6)
    para(d, "담당 업무의 인수인계는 사직일 전까지 마치겠습니다.", size=10.5, after=12)

    para(d, "20    .     .     .", size=10.5, align_="center", after=12)
    para(d, "작 성 자 :                          (서명 또는 인)", size=10.5, align_="center", after=6)

    section_note(d, [
        "· 회사가 정한 사직서 양식이 있으면 그것을 먼저 쓰세요.",
        "· 근로기준법상 사직은 서면(내용증명 포함)으로 통지하고 사본을 보관하는 것이 안전합니다.",
        "· 퇴직금·미사용 연차 정산을 위해 사직일과 인수인계 내용을 함께 남겨 두세요.",
    ])
    d.save(path)
    return path


# ---------------------------------------------------------------- 사업계획서 개요
def build_biz_plan(path):
    d = new_doc()
    doc_title(d, "사 업 계 획 서", "개요 · 목차형")

    kv_table(d, [
        ("사업명", ""),
        ("대표자", ""),
        ("업종 · 업태", ""),
        ("사업 형태", "개인사업자  ·  법인  ·  예비창업"),
        ("사업장 소재지", ""),
        ("연락처", ""),
        ("작성일", "20    .     .     ."),
    ])

    heading(d, "1. 사업 개요")
    para(d, "무엇을, 누구에게, 어떤 방식으로 제공하는 사업인지 세 문장 안에 정리합니다.",
         size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "2. 사업 아이템 및 차별성")
    para(d, "제품·서비스의 내용과 기존 방식과 다른 점(가격·속도·품질·접근성)을 적습니다.",
         size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "3. 시장 분석")
    para(d, "목표 고객, 규모, 경쟁 사업자, 진입 장벽을 적습니다.", size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "4. 마케팅 · 영업 계획")
    para(d, "고객을 만나는 경로(온라인·오프라인·제휴)와 가격 정책, 첫 3개월 실행안을 적습니다.",
         size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "5. 운영 계획")
    para(d, "인력, 설비·자재, 외주·협력사, 작업 절차를 적습니다.", size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "6. 자금 계획")
    table = d.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _no_borders(table)
    heads = ["구분", "금액(원)", "비고"]
    for i, h in enumerate(heads):
        c = table.rows[0].cells[i]
        c.width = Cm([4.2, 5.0, 7.2][i])
        _cell_text(c, h, size=9.5, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(c, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        c._tc.get_or_add_tcPr().append(shd)
    for label in ("시설·장비", "재료비", "인건비", "마케팅비", "운전자금", "합계"):
        cells = table.add_row().cells
        for i, c in enumerate(cells):
            c.width = Cm([4.2, 5.0, 7.2][i])
            _cell_text(c, label if i == 0 else "", size=10,
                       bold=(label == "합계"), align_="center" if i == 0 else "right")
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")

    heading(d, "7. 매출 · 손익 전망")
    para(d, "월별 매출, 원가, 고정비, 손익분기점을 적습니다.", size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    heading(d, "8. 추진 일정")
    table = d.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _no_borders(table)
    for i, h in enumerate(["기간", "내용", "담당"]):
        c = table.rows[0].cells[i]
        c.width = Cm([3.6, 9.8, 3.0][i])
        _cell_text(c, h, size=9.5, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(c, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        c._tc.get_or_add_tcPr().append(shd)
    for _ in range(4):
        cells = table.add_row().cells
        for i, c in enumerate(cells):
            c.width = Cm([3.6, 9.8, 3.0][i])
            _cell_text(c, "", size=10)
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")

    heading(d, "9. 위험 요인 및 대응")
    para(d, "자금·인력·수요·규제 측면의 위험과 대응 방안을 적습니다.", size=9.5, color="4A5568", after=2)
    write_lines(d, 3)

    section_note(d, [
        "· 지원사업·대출 심사는 기관이 정한 서식을 씁니다. 제출 전에 확인하세요.",
        "· 숫자는 근거 자료(견적서·시세·계약서)와 함께 두면 설득력이 올라갑니다.",
    ])
    d.save(path)
    return path


# ---------------------------------------------------------------- 차용증
def build_loan(path):
    d = new_doc()
    doc_title(d, "차 용 증")

    group_table(d, [
        ("채권자", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
        ("채무자", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
    ], widths=(2.4, 3.2, 11.2))

    heading(d, "차용 내용")
    kv_table(d, [
        ("제1조 (차용금액)", "금                      원정  (₩                      )"),
        ("제2조 (차용일)", "20    년     월     일"),
        ("제3조 (변제기일)", "20    년     월     일"),
        ("제4조 (이자)", "연        %   ·   지연손해금 연        %"),
        ("제5조 (변제 방법)", "채권자 지정 계좌로 이체 (은행            계좌 )"),
    ])

    heading(d, "제6조 (특약 사항)")
    write_lines(d, 2)

    para(d, "위 금액을 위 내용대로 차용하였음을 확인합니다.", size=11, align_="center",
         before=14, after=12)

    para(d, "20    년     월     일", size=10.5, align_="center", after=14)
    para(d, "채 무 자 :                          (서명 또는 인)", size=10.5, align_="center", after=8)
    para(d, "보 증 인 :                          (서명 또는 인)", size=10.5, align_="center", after=6)
    para(d, "연대보증 여부:   □ 연대보증       □ 일반보증       □ 없음", size=9.5,
         color="4A5568", align_="center", after=4)

    d.save(path)
    return path


# ---------------------------------------------------------------- 실행
BUILDERS = {
    "견적서": ("견적서-기본형.xlsx", build_quote),
    "견적서-상세형": ("견적서-상세형.xlsx", build_quote_detail),
    "거래명세표": ("거래명세표.xlsx", build_statement),
    "내용증명": ("내용증명.docx", build_content_cert),
    "위임장": ("위임장.docx", build_attorney),
    "재직증명서": ("재직증명서.docx", build_employment_cert),
    "사직서": ("사직서.docx", build_resignation),
    "사업계획서": ("사업계획서-개요.docx", build_biz_plan),
    "차용증": ("차용증.docx", build_loan),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="하나만 다시 만들 때 (예: 견적서)")
    ap.add_argument("--legacy", action="store_true", help="2026-12 이전 양식으로 만들기")
    args = ap.parse_args()
    if not args.legacy:
        # 자유 양식은 premium_free.py 의 실무형 양식이 기준입니다(문서번호·조건·작성요령 포함).
        try:
            import premium_free
        except ImportError:
            premium_free = None
        if premium_free is not None:
            argv = [sys.argv[0]] + (["--only", args.only] if args.only else [])
            old, sys.argv = sys.argv, argv
            try:
                return premium_free.main()
            finally:
                sys.argv = old

    os.makedirs(OUT, exist_ok=True)
    made = []
    for key, (name, fn) in BUILDERS.items():
        if args.only and args.only != key:
            continue
        path = os.path.join(OUT, name)
        fn(path)
        made.append((name, os.path.getsize(path)))
    for name, size in made:
        print(f"{size:8,d}  forms/{name}")
    print(f"{len(made)}개 생성 → {os.path.relpath(OUT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
