#!/usr/bin/env python3
"""④ 2027 인사평가 관리 프로그램 — forms/premium/2027-인사평가-관리프로그램.xlsx"""
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Border, Font
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from .common import (AUTO, BLUE, BOX, CREAM, DATE, GOLD, GOLD_BG, GOLD_D, GOLD_SIDE,
                     GREEN, INK, INPUT, LINE, MONEY, NAVY, NAVY2, PCT, PURPLE, RED,
                     SLATE, WHITE, align, data_cells, font, mark_auto, mark_input,
                     note, print_setup, put, section, solid, table_head, title_bar,
                     widths)

ITEMS = ["업무성과", "직무역량", "협업·소통", "주도성·문제해결", "고객·품질", "규율·성실"]
WEIGHTS = [0.30, 0.20, 0.15, 0.15, 0.10, 0.10]

PEOPLE = [
    ("E001", "김민준", "인사팀", "대리", [4, 4, 4, 4, 4, 4], [5, 4, 4, 5, 4, 4]),
    ("E002", "이서연", "영업팀", "사원", [4, 4, 4, 4, 4, 4], [4, 4, 4, 3, 4, 4]),
    ("E003", "박지훈", "매장팀", "파트너", [3, 3, 3, 3, 3, 3], [3, 3, 4, 3, 4, 3]),
    ("E004", "최수아", "매장팀", "파트너", [4, 4, 4, 4, 4, 4], [5, 5, 5, 5, 5, 5]),
    ("E005", "정하늘", "물류팀", "주임", [4, 4, 4, 4, 4, 4], [4, 4, 4, 4, 4, 4]),
    ("E006", "한지우", "물류팀", "사원", [3, 3, 3, 3, 3, 3], [4, 4, 4, 4, 4, 4]),
    ("E007", "윤도현", "영업팀", "사원", [3, 3, 3, 3, 3, 3], [3, 3, 3, 3, 3, 3]),
    ("E008", "서지안", "매장팀", "파트너", [3, 3, 3, 3, 3, 3], [4, 3, 3, 3, 3, 3]),
]

DEPTS = ["인사팀", "영업팀", "매장팀", "물류팀"]


def settings_sheet(wb):
    ws = wb.create_sheet("설정")
    widths(ws, {"A": 16, "B": 14, "C": 13, "D": 15, "E": 15, "F": 13, "G": 13})
    title_bar(ws, 7, "평가 설정",
              "항목 가중치와 평가자 비중을 고치면 종합점수·등급이 다시 계산됩니다")
    section(ws, 5, 7, "1. 평가항목과 가중치", "합계 100%")
    put(ws, "A6", "가중치", f=font(9, True, WHITE), fill=solid(NAVY), a=align("center"),
        border=Border(bottom=GOLD_SIDE))
    for i, item in enumerate(ITEMS):
        c = ws.cell(row=6, column=2 + i, value=item)
        c.font = font(9, True, WHITE)
        c.fill = solid(NAVY)
        c.alignment = align("center")
        c.border = Border(bottom=GOLD_SIDE, left=Side_thin(), right=Side_thin())
    for i, w in enumerate(WEIGHTS):
        c = ws.cell(row=7, column=2 + i, value=w)
        c.font = font(11, True, INK)
        c.number_format = PCT
        c.alignment = align("center")
        c.border = BOX
        c.fill = solid(INPUT)
    put(ws, "A7", "가중치", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "A8", "합계", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B8", "=SUM(B7:G7)", f=font(11, True, NAVY), fmt=PCT, fill=solid(AUTO))
    put(ws, "C8", '=IF(ROUND(B8,4)=1,"OK · 100%","합계를 100%로 맞추세요")', f=font(9, True, GREEN),
        fill=solid(AUTO), a=align("left", indent=1), merge_to="G8")
    ws.row_dimensions[6].height = 30
    ws.row_dimensions[7].height = 28
    mark_input(ws, "B7:G7", PCT)

    section(ws, 10, 7, "2. 평가자 비중", "합계 100%")
    put(ws, "A11", "자기평가", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B11", 0.2, f=font(11, True, INK), fmt=PCT)
    put(ws, "A12", "상사평가", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B12", 0.8, f=font(11, True, INK), fmt=PCT)
    put(ws, "A13", "합계", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B13", "=SUM(B11:B12)", f=font(11, True, NAVY), fmt=PCT, fill=solid(AUTO))
    for r in (11, 12):
        ws[f"A{r}"].border = BOX
        ws[f"B{r}"].border = BOX
        ws[f"B{r}"].fill = solid(INPUT)
        ws.row_dimensions[r].height = 26
    ws["A13"].border = BOX
    ws["B13"].border = BOX
    mark_input(ws, "B11:B12", PCT)

    section(ws, 15, 7, "3. 등급 기준", "최소 점수")
    table_head(ws, 16, ["최소 점수", "등급", "의미"])
    grades = [(0, "D", "미흡"), (60, "C", "보통"), (70, "B", "양호"), (80, "A", "우수"), (90, "S", "탁월")]
    for i, (score, g, mean) in enumerate(grades):
        r = 17 + i
        put(ws, f"A{r}", score, f=font(10, True, INK), fmt="0")
        put(ws, f"B{r}", g, f=font(11, True, NAVY))
        put(ws, f"C{r}", mean, f=font(9, False, SLATE), a=align("left", indent=1), merge_to=f"G{r}")
    data_cells(ws, 17, 21, 7, banded=True, height=24)
    for i, (score, g, mean) in enumerate(grades):
        r = 17 + i
        put(ws, f"A{r}", score, f=font(10, True, INK), fmt="0")
        put(ws, f"B{r}", g, f=font(11, True, NAVY))
        put(ws, f"C{r}", mean, f=font(9, False, SLATE), a=align("left", indent=1), merge_to=f"G{r}")

    section(ws, 23, 7, "4. 평가 개요", "")
    put(ws, "A24", "평가 기간", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B24", "2027.1.1 ~ 2027.12.31", f=font(9.5), a=align("left", indent=1), merge_to="D24")
    put(ws, "E24", "평가자", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "F24", "인사팀장", f=font(9.5), a=align("left", indent=1), merge_to="G24")
    put(ws, "A25", "평가 척도", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B25", "5점 만점 (1 매우 미흡 ~ 5 매우 우수)", f=font(9.5), a=align("left", indent=1), merge_to="G25")
    mark_input(ws, "B24:D24")
    mark_input(ws, "F24:G24")
    for r in (24, 25):
        ws.row_dimensions[r].height = 24

    note(ws, 27, 7, "· 가중치는 6개 항목의 합이 100%가 되어야 합니다. 합계가 다르면 C8이 빨갛게 바뀝니다.", 8.5, SLATE, height=22)
    note(ws, 28, 7, "· 자기평가·상사평가 비중도 합이 100%여야 합니다. 예: 자기 20% + 상사 80%.", 8.5, SLATE, height=22)
    note(ws, 29, 7, "· 등급 기준은 회사 규정에 맞게 고치세요. 점수는 최소 점수 기준으로 자동 판정됩니다.", 8.5, SLATE, height=22)
    print_setup(ws, area="A1:G29")
    ws.sheet_properties.tabColor = GOLD
    return ws


def Side_thin():
    from openpyxl.styles import Side
    return Side(style="thin", color=NAVY2)


def input_sheet(wb):
    ws = wb.create_sheet("평가표")
    widths(ws, {"A": 8, "B": 10, "C": 9, "D": 9, "E": 7, "F": 7, "G": 7, "H": 7,
                "I": 7, "J": 7, "K": 7, "L": 7, "M": 7, "N": 7, "O": 7, "P": 7,
                "Q": 26})
    title_bar(ws, 17, "2027년 인사평가 입력표",
              "항목마다 자기평가·상사평가를 1~5점으로 적습니다  ·  종합점수와 등급은 '종합' 시트에서 자동")
    note(ws, 5, 17, "점수는 1(매우 미흡) ~ 5(매우 우수) 정수입니다. 상사평가는 1차·2차 평가자를 합의한 점수 하나로 적으세요.", 8.5, SLATE, height=20)
    put(ws, "A6", "기본 정보", f=font(9, True, WHITE), fill=solid(NAVY), a=align("center"),
        merge_to="D6")
    for i, item in enumerate(ITEMS):
        c1 = 5 + i * 2
        ws.merge_cells(start_row=6, start_column=c1, end_row=6, end_column=c1 + 1)
        c = ws.cell(row=6, column=c1, value=item)
        c.font = font(9, True, WHITE)
        c.fill = solid(NAVY)
        c.alignment = align("center")
        for cc in range(c1, c1 + 2):
            ws.cell(row=6, column=cc).fill = solid(NAVY)
            ws.cell(row=6, column=cc).border = Border(bottom=GOLD_SIDE,
                                                      left=Side_thin(), right=Side_thin())
    put(ws, "Q6", "평가 메모", f=font(9, True, WHITE), fill=solid(NAVY), a=align("center"), merge_to="Q6")
    for col, name in ((1, "사번"), (2, "성명"), (3, "부서"), (4, "직급")):
        c = ws.cell(row=7, column=col, value=name)
        c.font = font(9, True, WHITE)
        c.fill = solid(NAVY)
        c.alignment = align("center")
        c.border = Border(bottom=GOLD_SIDE, left=Side_thin(), right=Side_thin())
    for i in range(6):
        for j, lab in enumerate(("자기", "상사")):
            c = ws.cell(row=7, column=5 + i * 2 + j, value=lab)
            c.font = font(8.5, True, WHITE)
            c.fill = solid(NAVY2 if j == 0 else NAVY)
            c.alignment = align("center")
            c.border = Border(bottom=GOLD_SIDE, left=Side_thin(), right=Side_thin())
    ws.row_dimensions[6].height = 28
    ws.row_dimensions[7].height = 24
    first, last = 8, 17
    for i in range(10):
        r = first + i
        for c in range(1, 18):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.alignment = align("center")
            cell.font = font(9)
        ws.row_dimensions[r].height = 26
    for i, (no, name, dept, rank, self_scores, boss_scores) in enumerate(PEOPLE):
        r = first + i
        put(ws, f"A{r}", no, f=font(9.5, True, NAVY))
        put(ws, f"B{r}", name, f=font(9.5, True, INK))
        put(ws, f"C{r}", dept)
        put(ws, f"D{r}", rank)
        for j in range(6):
            put(ws, ws.cell(row=r, column=5 + j * 2).coordinate, self_scores[j])
            put(ws, ws.cell(row=r, column=6 + j * 2).coordinate, boss_scores[j])
        put(ws, f"Q{r}", "", a=align("left", indent=1))
    mark_input(ws, "A8:D17")
    mark_input(ws, "E8:P17")
    mark_input(ws, "Q8:Q17")
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5",
                        allow_blank=True, errorTitle="1~5점",
                        error="1점부터 5점까지 정수로 적어 주세요.", showErrorMessage=True)
    dv.add("E8:P17")
    ws.add_data_validation(dv)
    ws.conditional_formatting.add("E8:P17", CellIsRule(
        operator="lessThan", formula=["3"], fill=solid("FBEAE5")))
    ws.conditional_formatting.add("E8:P17", CellIsRule(
        operator="equal", formula=["5"], fill=solid("E8F5EC")))
    note(ws, 19, 17, "· 회색 칸은 비워 두면 종합점수가 비어 있습니다. 평가가 끝난 직원부터 채워 넣으세요.", 8.5, SLATE, height=20)
    note(ws, 20, 17, "· 점수는 참고용입니다. 인사평가의 기준·절차는 취업규칙과 사내 규정을 따르고, 평가자 간 편차를 줄이는 캘리브레이션을 권합니다.", 8.5, SLATE, height=20)
    ws.freeze_panes = "E8"
    print_setup(ws, landscape=True, area="A1:Q20")
    ws.sheet_properties.tabColor = NAVY
    return ws


def summary_sheet(wb):
    ws = wb.create_sheet("종합")
    widths(ws, {"A": 8, "B": 10, "C": 9, "D": 8, "E": 8, "F": 8, "G": 8, "H": 8,
                "I": 8, "J": 8, "K": 10, "L": 7, "M": 7})
    title_bar(ws, 13, "종합 점수 · 등급",
              "자기평가·상사평가를 비중대로 합쳐 100점으로 환산하고 등급을 자동 판정합니다")
    note(ws, 5, 13, "환산점수 = (자기점수 × 자기비중 + 상사점수 × 상사비중) ÷ 5 × 100  ·  종합점수 = 6개 항목 환산점수의 가중 평균", 8.5, SLATE, height=20)
    heads = ["사번", "성명", "부서"] + ITEMS + ["종합점수", "등급", "석차"]
    table_head(ws, 7, heads, height=34, size=9)
    first, last = 8, 17
    for i in range(10):
        r = first + i
        put(ws, f"A{r}", f"=IF(평가표!$B{r}=\"\",\"\",평가표!$A{r})", f=font(9.5, True, NAVY))
        put(ws, f"B{r}", f"=IF(평가표!$B{r}=\"\",\"\",평가표!$B{r})", f=font(9.5, True, INK))
        put(ws, f"C{r}", f"=IF(평가표!$B{r}=\"\",\"\",평가표!$C{r})")
        for j in range(6):
            self_col = 5 + j * 2
            boss_col = 6 + j * 2
            from openpyxl.utils import get_column_letter as _gl
            sc = _gl(self_col)
            bc = _gl(boss_col)
            put(ws, ws.cell(row=r, column=4 + j).coordinate,
                f"=IF(평가표!$B{r}=\"\",\"\",ROUND((평가표!{sc}{r}*SELF_W+평가표!{bc}{r}*BOSS_W)/5*100,1))",
                fmt="0.0")
        put(ws, f"J{r}", f"=IF($B{r}=\"\",\"\",ROUND(SUMPRODUCT($D{r}:$I{r},설정!$B$7:$G$7),1))",
            f=font(11, True, NAVY), fmt="0.0")
        put(ws, f"K{r}", f'=IF($J{r}="","",VLOOKUP($J{r},GRADE_TABLE,2,TRUE))',
            f=font(12, True, GOLD_D))
        put(ws, f"L{r}", f"=IF($J{r}=\"\",\"\",RANK($J{r},$J$8:$J$17,0))", fmt="0")
    data_cells(ws, first, last, 13, banded=True, height=26)
    for i in range(10):
        r = first + i
        ws[f"A{r}"].font = font(9.5, True, NAVY)
        ws[f"B{r}"].font = font(9.5, True, INK)
        ws[f"J{r}"].font = font(11, True, NAVY)
        ws[f"K{r}"].font = font(12, True, GOLD_D)
    put(ws, "A18", "항목 평균", f=font(9.5, True, WHITE), fill=solid(NAVY), a=align("center"), merge_to="C18")
    for j in range(6):
        from openpyxl.utils import get_column_letter as _gl
        col = _gl(4 + j)
        put(ws, f"{col}18", f'=IFERROR(ROUND(AVERAGE({col}8:{col}17),1),"")',
            f=font(10, True, NAVY), fill=solid(GOLD_BG), fmt="0.0")
    put(ws, "J18", "=IFERROR(ROUND(AVERAGE(J8:J17),1),\"\")", f=font(11, True, GOLD_D),
        fill=solid(GOLD_BG), fmt="0.0")
    for col in ("K", "L"):
        put(ws, f"{col}18", "", fill=solid(GOLD_BG))
    ws.conditional_formatting.add("K8:K17", CellIsRule(
        operator="equal", formula=['"S"'], fill=solid("FFF1C9"),
        font=Font(name="맑은 고딕", size=12, bold=True, color="8A6D12")))
    ws.conditional_formatting.add("K8:K17", CellIsRule(
        operator="equal", formula=['"A"'], fill=solid("E8F5EC"),
        font=Font(name="맑은 고딕", size=12, bold=True, color=GREEN)))
    ws.conditional_formatting.add("D8:I17", ColorScaleRule(
        start_type="num", start_value=40, start_color="FBE0DC",
        mid_type="num", mid_value=70, mid_color="FFF6DF",
        end_type="num", end_value=100, end_color="D6F0E3"))
    print_setup(ws, landscape=True, area="A1:M18")
    ws.sheet_properties.tabColor = "2F5FA8"
    return ws


def dashboard_sheet(wb):
    ws = wb.create_sheet("대시보드", 0)
    widths(ws, {"A": 12, "B": 12, "C": 12, "D": 12, "E": 12, "F": 5,
                "H": 12, "I": 12, "J": 12, "K": 12})
    title_bar(ws, 11, "인사평가 대시보드",
              "평가표를 채우면 종합점수·등급·분포가 자동으로 그려집니다")
    section(ws, 5, 11, "한눈에 보기")
    cards = [
        ("A6:B6", "A7:B7", "평가 인원", "=COUNT(종합!J8:J17)", '0"명"', NAVY, 15),
        ("C6:D6", "C7:D7", "평균 종합점수", '=IFERROR(ROUND(AVERAGE(종합!J8:J17),1),0)', '0.0', GOLD_D, 15),
        ("E6:F6", "E7:F7", "최고 점수", "=IFERROR(MAX(종합!J8:J17),0)", '0.0', GREEN, 15),
        ("H6:I6", "H7:I7", "S·A 비율", '=IFERROR((COUNTIF(종합!K8:K17,"S")+COUNTIF(종합!K8:K17,"A"))/COUNTIF(종합!J8:J17,">=0"),0)', PCT, PURPLE, 13),
        ("J6:K6", "J7:K7", "등급 편차", "=IFERROR(MAX(종합!J8:J17)-MIN(종합!J8:J17),0)", '0.0', SLATE, 13),
    ]
    for lab, val, title, formula, fmt, color, size in cards:
        put(ws, lab, title, f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
        put(ws, val, formula, f=font(size, True, color), a=align("left", indent=1), fmt=fmt,
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    ws.row_dimensions[6].height = 28
    ws.row_dimensions[7].height = 30

    section(ws, 9, 11, "등급 분포", "종합 등급")
    table_head(ws, 10, ["등급", "인원", "비율"])
    for i, g in enumerate(["S", "A", "B", "C", "D"]):
        r = 11 + i
        put(ws, f"A{r}", g, f=font(11, True, NAVY))
        put(ws, f"B{r}", f'=COUNTIF(종합!$K$8:$K$17,$A{r})', fmt="0")
        put(ws, f"C{r}", f"=IFERROR(B{r}/SUM($B$11:$B$15),0)", fmt=PCT)
    data_cells(ws, 11, 15, 3, banded=True, height=24)

    section(ws, 17, 11, "부서별 평균", "종합점수")
    table_head(ws, 18, ["부서", "인원", "평균 점수"])
    for i, dept in enumerate(DEPTS):
        r = 19 + i
        put(ws, f"A{r}", dept, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"B{r}", f'=COUNTIF(종합!$C$8:$C$17,$A{r})', fmt="0")
        put(ws, f"C{r}", f'=IFERROR(ROUND(AVERAGEIF(종합!$C$8:$C$17,$A{r},종합!$J$8:$J$17),1),"")', f=font(10, True, NAVY), fmt="0.0")
    data_cells(ws, 19, 22, 3, banded=True, height=24)

    section(ws, 24, 11, "항목별 평균", "100점 환산")
    table_head(ws, 25, ["항목", "평균"])
    for i, item in enumerate(ITEMS):
        r = 26 + i
        put(ws, f"A{r}", item, f=font(9, True, INK), a=align("left", indent=1))
        from openpyxl.utils import get_column_letter as _gl
        put(ws, f"B{r}", f"=IFERROR(ROUND(AVERAGE(종합!{_gl(4 + i)}8:{_gl(4 + i)}17),1),\"\")", f=font(10, True, NAVY), fmt="0.0")
    data_cells(ws, 26, 31, 2, banded=True, height=22)

    pie = PieChart()
    pie.title = "등급 분포"
    data = Reference(ws, min_col=2, min_row=10, max_row=15)
    cats = Reference(ws, min_col=1, min_row=11, max_row=15)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(cats)
    pie.height = 6.8
    pie.width = 11
    pie.dLbls = DataLabelList()
    pie.dLbls.showPercent = True
    ws.add_chart(pie, "E9")

    bar = BarChart()
    bar.type = "bar"
    bar.style = 10
    bar.title = "항목별 평균"
    bar.x_axis.title = "점"
    data2 = Reference(ws, min_col=2, min_row=25, max_row=31)
    cats2 = Reference(ws, min_col=1, min_row=26, max_row=31)
    bar.add_data(data2, titles_from_data=True)
    bar.set_categories(cats2)
    bar.height = 7
    bar.width = 15
    bar.series[0].graphicalProperties.solidFill = "1F2A44"
    ws.add_chart(bar, "H24")

    print_setup(ws, landscape=True, area="A1:K46")
    ws.sheet_properties.tabColor = GOLD
    return ws


def guide_sheet(wb):
    ws = wb.create_sheet("사용 안내")
    widths(ws, {"A": 3, "B": 24, "C": 92})
    title_bar(ws, 3, "사용 안내 · 인사평가 관리",
              "가중치만 정하면 점수 계산과 등급 판정은 자동입니다")
    rows = [
        ("1", "설정", "'설정' 시트에서 평가항목 가중치(합 100%)와 자기·상사 비중(합 100%), 등급 기준을 회사 규정에 맞게 고칩니다."),
        ("2", "평가표", "직원별로 항목마다 자기평가·상사평가를 1~5점으로 적습니다. 3점 미만은 붉게, 5점은 초록으로 표시됩니다."),
        ("3", "종합", "'종합' 시트에서 항목별 환산점수(100점), 종합점수, 등급, 석차가 자동으로 나옵니다."),
        ("4", "대시보드", "등급 분포·부서별 평균·항목별 평균을 보고, 평가 편차가 큰 항목을 찾아 다음 분기 과제로 삼으세요."),
        ("5", "보관", "평가 결과는 인사 기록으로 보관하세요. 개인별 평가 점수는 민감정보이므로 접근 권한을 제한하는 것이 좋습니다."),
    ]
    r = 5
    for no, title, body in rows:
        put(ws, f"A{r}", no, f=font(14, True, GOLD), a=align("center"))
        put(ws, f"B{r}", title, f=font(10.5, True, NAVY), a=align("left", "top", indent=1))
        put(ws, f"C{r}", body, f=font(9.5, False, INK), a=align("left", "top", indent=1))
        ws.row_dimensions[r].height = 46
        r += 1
    r += 1
    note(ws, r, 3, "알아 두세요", 11, NAVY)
    r += 1
    for t in [
        "· 인사평가는 법정 서식이 아닙니다. 평가 기준·절차·이의신청 방법을 취업규칙이나 인사규정에 정해 두어야 분쟁을 줄일 수 있습니다.",
        "· 평가 점수는 근로계약·임금·승진과 연결되므로, 평가자 1인이 아니라 복수 평가자와 캘리브레이션으로 편차를 줄이세요.",
        "· 개인정보보호법상 평가 결과는 민감한 인사정보입니다. 보관 기간과 열람 권한을 정하고, 평가표를 외부에 공유하지 마세요.",
        "· 이 파일은 실무 참고용이며 법률 자문이 아닙니다.",
    ]:
        note(ws, r, 3, t, 9, SLATE, height=32)
        r += 1
    print_setup(ws, area=f"A1:C{r}")
    ws.sheet_properties.tabColor = SLATE
    return ws


def build(out_dir):
    wb = Workbook()
    wb.remove(wb.active)
    dashboard_sheet(wb)
    input_sheet(wb)
    summary_sheet(wb)
    settings_sheet(wb)
    guide_sheet(wb)
    wb.defined_names.add(DefinedName("SELF_W", attr_text="설정!$B$11"))
    wb.defined_names.add(DefinedName("BOSS_W", attr_text="설정!$B$12"))
    wb.defined_names.add(DefinedName("GRADE_TABLE", attr_text="설정!$A$17:$B$21"))
    wb.properties.creator = "서식왕"
    wb.properties.lastModifiedBy = "서식왕"
    wb.properties.title = "2027 인사평가 관리 프로그램"
    wb.properties.subject = "서식왕 프리미엄 · 연말 필수 팩"
    wb.properties.description = "가중치·등급 자동 산출 — 서식왕이 직접 만든 참고용 자동계산 양식"
    wb.properties.keywords = "서식왕, 프리미엄, 2027, 자동계산, 가중치·등급 자동 산출"
    wb.properties.category = "프리미엄·연말 필수"
    path = os.path.join(out_dir, "2027-인사평가-관리프로그램.xlsx")
    wb.save(path)
    return path
