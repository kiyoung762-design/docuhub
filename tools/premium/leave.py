#!/usr/bin/env python3
"""③ 2027 연차·휴가 관리대장 — forms/premium/2027-연차휴가-관리대장.xlsx"""
import datetime
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Border, Font
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from .common import (AUTO, BLUE, BOX, CREAM, DATE, DATE_DOW, GOLD, GOLD_BG, GOLD_D,
                     GOLD_SIDE, GREEN, HOURS, INK, INPUT, LINE, MONEY, NAVY, NAVY2,
                     PCT, PURPLE, RED, SLATE, WHITE, align, data_cells, font,
                     mark_auto, mark_input, note, print_setup, put, section, solid,
                     table_head, title_bar, widths)

PEOPLE = [
    ("E001", "김민준", "인사팀", "2021-03-02"),
    ("E002", "이서연", "영업팀", "2024-07-01"),
    ("E003", "박지훈", "매장팀", "2025-05-12"),
    ("E004", "최수아", "매장팀", "2026-01-05"),
    ("E005", "정하늘", "물류팀", "2019-11-18"),
    ("E006", "한지우", "물류팀", "2023-04-03"),
    ("E007", "윤도현", "영업팀", "2027-03-02"),
    ("E008", "서지안", "매장팀", "2027-09-01"),
]

TYPES = [("연차", 1, "하루 종일 쉬는 연차"), ("반차", 0.5, "4시간(半天)"),
         ("반반차", 0.25, "2시간"), ("병가", 0, "연차에서 차감하지 않음(회사 규정)"),
         ("공가", 0, "예비군·선거 등 공적 사유(회사 규정)")]


def base_sheet(wb):
    ws = wb.create_sheet("기준·안내")
    widths(ws, {"A": 24, "B": 22, "C": 58, "D": 30})
    title_bar(ws, 4, "연차 발생 규칙 · 기준",
              "입사일과 기준일만 있으면 발생 연차가 자동 계산됩니다  ·  근로기준법 제60조")
    section(ws, 5, 4, "1. 연차 발생 규칙", "근로기준법 제60조")
    table_head(ws, 6, ["구분", "발생 일수", "설명", "근거"])
    rows = [
        ("1년 미만", "1개월 개근 시 1일", "최초 1년 동안 최대 11일까지 발생합니다.", "제60조제2항·제7항"),
        ("1년 이상", "15일", "1년간 80% 이상 출근하면 15일이 발생합니다.", "제60조제1항"),
        ("3년 이상", "+1일씩 가산", "최초 1년을 초과하는 계속근로 2년마다 1일을 더합니다.", "제60조제4항"),
        ("가산 포함 최대", "25일", "가산휴가를 포함해 25일을 넘지 않습니다.", "제60조제4항"),
        ("주 15시간 미만", "적용 제외", "4주 평균 1주 소정근로시간이 15시간 미만이면 연차 규정이 적용되지 않습니다.", "제18조제3항"),
    ]
    for i, (a, b, c, d) in enumerate(rows):
        r = 7 + i
        put(ws, f"A{r}", a, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", b, f=font(10, True, INK))
        put(ws, f"C{r}", c, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"D{r}", d, f=font(8.5, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 7, 11, 4, banded=True, height=30)
    for i, (a, b, c, d) in enumerate(rows):
        r = 7 + i
        put(ws, f"A{r}", a, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", b, f=font(10, True, INK))
        put(ws, f"C{r}", c, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"D{r}", d, f=font(8.5, False, SLATE), a=align("left", indent=1))

    section(ws, 13, 4, "2. 사용 구분과 차감 일수", "드롭다운으로 고릅니다")
    table_head(ws, 14, ["구분", "차감 일수", "설명", "근거"])
    for i, (name, days, desc) in enumerate(TYPES):
        r = 15 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", days, f=font(10, True, INK), fmt="0.00")
        put(ws, f"C{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"D{r}", "회사 취업규칙에서 정한 바에 따름", f=font(8, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 15, 19, 4, banded=True, height=24)
    for i, (name, days, desc) in enumerate(TYPES):
        r = 15 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", days, f=font(10, True, INK), fmt="0.00")
        put(ws, f"C{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"D{r}", "회사 취업규칙에서 정한 바에 따름", f=font(8, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "B15:B19", "0.00")

    section(ws, 21, 4, "3. 기준일", "회계연도 기준이면 12월 31일")
    put(ws, "A22", "연차 계산 기준일", f=font(9.5, True, NAVY), a=align("left", indent=1))
    put(ws, "B22", datetime.date(2027, 12, 31), f=font(11, True, INK), fmt=DATE)
    put(ws, "C22", "입사일 기준이면 12월 31일, 회계연도 기준이면 회계연도 말일을 넣으세요.", f=font(8.5, False, SLATE), a=align("left", indent=1))
    put(ws, "D22", "이 날까지의 근속으로 발생분을 계산", f=font(8, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "B22:B22", DATE)
    ws.row_dimensions[22].height = 28

    note(ws, 24, 4, "4. 주의", 10, NAVY)
    for i, t in enumerate([
        "· 1년 미만 근로자의 연차는 매월 개근 여부를 확인해야 정확합니다. 이 서식은 근속 개월 수로 자동 계산하고, 실제 개근 여부는 사용내역과 인사 기록으로 확인하세요.",
        "· 입사일 기준과 회계연도 기준은 회사 취업규칙에 따릅니다. 회계연도 기준이면 직원별 발생일이 달라지므로 수동조정(I열)에 그 차이를 적으세요.",
        "· 사용자가 연차 사용을 촉진하지 않으면 미사용 연차를 보상해야 할 수 있습니다(근로기준법 제61조). 연말 전에 잔여 연차를 확인해 촉진 절차를 밟으세요.",
        "· 이 파일은 실무 참고용이며 법률 자문이 아닙니다. 취업규칙과 단체협약이 이 서식보다 우선합니다.",
    ]):
        note(ws, 25 + i, 4, t, 8.5, SLATE, height=34)
    print_setup(ws, area="A1:D28")
    ws.sheet_properties.tabColor = GOLD
    return ws


def staff_sheet(wb):
    ws = wb.create_sheet("직원별연차")
    widths(ws, {"A": 8, "B": 10, "C": 9, "D": 12, "E": 12, "F": 9, "G": 9, "H": 10,
                "I": 9, "J": 9, "K": 10, "L": 10, "M": 9, "N": 9, "O": 16})
    title_bar(ws, 15, "직원별 연차 현황",
              "입사일만 있으면 발생·잔여가 자동  ·  사용내역에 적으면 사용일수와 잔여가 바로 바뀝니다")
    section(ws, 5, 15, "2027년 연차 발생·사용·잔여", "이월·조정 직접 입력")
    heads = ["사번", "성명", "부서", "입사일", "기준일", "근속\n연수", "근속\n개월",
             "발생\n연차", "수동\n조정", "이월", "총 보유", "사용\n일수", "잔여\n연차", "소진율", "비고"]
    table_head(ws, 6, heads, height=40, size=9)
    first, last = 7, 26
    for i in range(20):
        r = first + i
        put(ws, f"A{r}", None)
        put(ws, f"B{r}", None)
        put(ws, f"C{r}", None)
        put(ws, f"D{r}", None, fmt=DATE)
        put(ws, f"E{r}", f'=IF($A{r}="","",LEAVE_DATE)', fmt=DATE)
        put(ws, f"F{r}", f'=IF($D{r}="","",YEAR($E{r})-YEAR($D{r})-IF(DATE(YEAR($E{r}),MONTH($D{r}),DAY($D{r}))>$E{r},1,0))', fmt="0")
        put(ws, f"G{r}", f'=IF($D{r}="","",(YEAR($E{r})-YEAR($D{r}))*12+MONTH($E{r})-MONTH($D{r})-IF(DAY($E{r})<DAY($D{r}),1,0))', fmt="0")
        put(ws, f"H{r}", f'=IF($D{r}="","",IF($F{r}<1,MIN(MAX($G{r},0),11),MIN(15+INT(($F{r}-1)/2),25)))', fmt="0.0")
        put(ws, f"I{r}", 0, fmt="0.0")
        put(ws, f"J{r}", 0, fmt="0.0")
        put(ws, f"K{r}", f'=IF($A{r}="","",$H{r}+$I{r}+$J{r})', fmt="0.0")
        put(ws, f"L{r}", f'=IF($A{r}="","",SUMIF(사용내역!$C$8:$C$207,$B{r},사용내역!$E$8:$E$207))', fmt="0.0")
        put(ws, f"M{r}", f'=IF($A{r}="","",$K{r}-$L{r})', fmt="0.0")
        put(ws, f"N{r}", f'=IF(OR($A{r}="",$K{r}=0),"",$L{r}/$K{r})', fmt=PCT)
        put(ws, f"O{r}", None)
    data_cells(ws, first, last, 15, banded=False, height=24)
    for r in range(first, last + 1):
        for c in range(1, 16):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.alignment = align("center")
            cell.font = font(9)
        ws.row_dimensions[r].height = 24
        ws[f"A{r}"].font = font(9.5, True, NAVY)
        ws[f"B{r}"].font = font(9.5, True, INK)
        ws[f"H{r}"].font = font(11, True, NAVY)
        ws[f"K{r}"].font = font(10, True, NAVY)
        ws[f"L{r}"].font = font(9.5, True, PURPLE)
        ws[f"M{r}"].font = font(12, True, GREEN)
        ws[f"N{r}"].font = font(9, False, SLATE)
    for i, (no, name, dept, hired) in enumerate(PEOPLE):
        r = first + i
        put(ws, f"A{r}", no, f=font(9.5, True, NAVY))
        put(ws, f"B{r}", name, f=font(9.5, True, INK))
        put(ws, f"C{r}", dept)
        put(ws, f"D{r}", datetime.date.fromisoformat(hired), fmt=DATE)
    mark_input(ws, "A7:D26")
    mark_input(ws, "I7:J26", "0.0")
    mark_input(ws, "O7:O26")
    mark_auto(ws, "E7:H26")
    mark_auto(ws, "K7:N26")
    for r in range(first, last + 1):
        ws[f"H{r}"].font = font(11, True, NAVY)
        ws[f"M{r}"].font = font(12, True, GREEN)
    ws.conditional_formatting.add("M7:M26", CellIsRule(
        operator="lessThan", formula=["0"], fill=solid("FBE0DC"),
        font=Font(name="맑은 고딕", color=RED, bold=True)))
    ws.conditional_formatting.add("M7:M26", FormulaRule(
        formula=['AND($A7<>"",$M7>=0,$M7<=3)'], fill=solid("FFF1CF")))
    ws.conditional_formatting.add("N7:N26", DataBarRule(
        start_type="num", start_value=0, end_type="num", end_value=1, color="E0B64A", showValue=True))
    note(ws, 28, 15, "· 발생 연차: 1년 미만은 개근 월수(최대 11일), 1년 이상은 15일, 3년 이상은 2년마다 1일 가산(최대 25일)입니다(근로기준법 제60조).", 8.5, SLATE, height=22)
    note(ws, 29, 15, "· 잔여가 3일 이하면 노란색, 마이너스면 빨간색입니다. 연말 전에 사용 촉진(제61조) 대상자를 확인하세요.", 8.5, SLATE, height=22)
    ws.freeze_panes = "C7"
    print_setup(ws, landscape=True, area="A1:O29")
    ws.sheet_properties.tabColor = NAVY
    return ws


def log_sheet(wb):
    ws = wb.create_sheet("사용내역")
    widths(ws, {"A": 14, "B": 6, "C": 10, "D": 10, "E": 9, "F": 26, "G": 9, "H": 18})
    title_bar(ws, 8, "2027년 연차 사용 내역",
              "일자·성명·구분만 적으면 차감 일수가 자동  ·  병가·공가는 차감하지 않습니다")
    note(ws, 5, 8, "구분 = 연차 / 반차 / 반반차 / 병가 / 공가  ·  사용일수는 기준·안내 시트의 표에서 자동으로 가져옵니다.", 8.5, SLATE, height=20)
    heads = ["일자 (요일)", "월", "성명", "구분", "차감\n일수", "사유", "승인", "비고"]
    table_head(ws, 7, heads, height=38, size=9)
    first, last = 8, 207
    for i in range(200):
        r = first + i
        put(ws, f"A{r}", None, fmt=DATE_DOW)
        put(ws, f"B{r}", f'=IF($A{r}="","",MONTH($A{r}))', fmt="0")
        put(ws, f"C{r}", None)
        put(ws, f"D{r}", None)
        put(ws, f"E{r}", f'=IF($D{r}="","",IFERROR(VLOOKUP($D{r},LEAVE_TYPE,2,FALSE),0))', f=font(9.5, True, PURPLE), fmt="0.00")
        put(ws, f"F{r}", None)
        put(ws, f"G{r}", None)
        put(ws, f"H{r}", None)
    data_cells(ws, first, last, 8, banded=False, height=22)
    for r in range(first, last + 1):
        for c in range(1, 9):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.alignment = align("center")
            cell.font = font(9)
        ws.row_dimensions[r].height = 22
        ws[f"B{r}"].font = font(9, False, SLATE)
        ws[f"E{r}"].font = font(9.5, True, PURPLE)
    mark_input(ws, f"A{first}:D{last}")
    mark_input(ws, f"F{first}:H{last}")
    mark_auto(ws, f"E{first}:E{last}", "0.00")
    samples = [
        ("2027-01-04", "김민준", "연차", "개인 사정", "승인"),
        ("2027-01-11", "이서연", "반차", "병원 진료(오후)", "승인"),
        ("2027-01-18", "박지훈", "연차", "가족 행사", "승인"),
        ("2027-02-01", "최수아", "반반차", "은행 업무(2시간)", "승인"),
        ("2027-02-15", "정하늘", "연차", "개인 사정", "승인"),
        ("2027-03-02", "김민준", "연차", "이사", "승인"),
        ("2027-04-05", "이서연", "연차", "봄 휴가", "승인"),
        ("2027-05-03", "박지훈", "연차", "개인 사정", "승인"),
        ("2027-06-07", "정하늘", "반차", "오전 병원", "승인"),
        ("2027-07-12", "김민준", "연차", "여름 휴가", "승인"),
        ("2027-08-09", "최수아", "연차", "개인 사정", "승인"),
        ("2027-09-20", "이서연", "연차", "개인 사정", "승인"),
        ("2027-10-05", "한지우", "병가", "독감", "승인"),
        ("2027-11-15", "박지훈", "연차", "개인 사정", "승인"),
        ("2027-12-20", "정하늘", "연차", "연말 정리", "승인"),
    ]
    for i, (day, name, kind, reason, ok) in enumerate(samples):
        r = first + i
        put(ws, f"A{r}", datetime.date.fromisoformat(day), fmt=DATE_DOW)
        put(ws, f"C{r}", name, f=font(9.5, True, INK))
        put(ws, f"D{r}", kind)
        put(ws, f"F{r}", reason, f=font(9, False, INK), a=align("left", indent=1))
        put(ws, f"G{r}", ok)
    dv = DataValidation(type="list", formula1='"연차,반차,반반차,병가,공가"', allow_blank=True)
    dv.add(f"D{first}:D{last}")
    ws.add_data_validation(dv)
    ws.conditional_formatting.add(f"E{first}:E{last}", CellIsRule(
        operator="equal", formula=["0"], font=Font(name="맑은 고딕", color=SLATE)))
    ws.freeze_panes = "A8"
    print_setup(ws, landscape=True, area=f"A1:H{last}")
    ws.sheet_properties.tabColor = "2F5FA8"
    return ws


def dashboard_sheet(wb):
    ws = wb.create_sheet("대시보드", 0)
    widths(ws, {"A": 13, "B": 11, "C": 11, "D": 11, "E": 11, "F": 6,
                "H": 12, "I": 12, "J": 12, "K": 12})
    title_bar(ws, 11, "연차 대시보드",
              "직원별연차·사용내역에 입력하면 잔여와 소진율이 바로 바뀝니다")
    section(ws, 5, 11, "한눈에 보기")
    cards = [
        ("A6:B6", "A7:B7", "총 발생 연차", "=SUM(직원별연차!H7:H26)", '0.0"일"', NAVY, 15),
        ("C6:D6", "C7:D7", "총 사용", "=SUM(직원별연차!L7:L26)", '0.0"일"', PURPLE, 15),
        ("E6:F6", "E7:F7", "총 잔여", "=SUM(직원별연차!M7:M26)", '0.0"일"', GREEN, 15),
        ("H6:I6", "H7:I7", "평균 소진율", "=IFERROR(C7/A7,0)", PCT, GOLD_D, 15),
        ("J6:K6", "J7:K7", "잔여 3일 이하", '=SUMPRODUCT((직원별연차!A7:A26<>"")*(직원별연차!M7:M26<=3))', '0"명"', RED, 15),
    ]
    for lab, val, title, formula, fmt, color, size in cards:
        put(ws, lab, title, f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
        put(ws, val, formula, f=font(size, True, color), a=align("left", indent=1), fmt=fmt,
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    ws.row_dimensions[6].height = 28
    ws.row_dimensions[7].height = 30

    section(ws, 9, 11, "직원별 현황", "2027년 누적")
    table_head(ws, 10, ["성명", "부서", "발생", "사용", "잔여", "소진율"])
    for i, (_, name, dept, _h) in enumerate(PEOPLE):
        r = 11 + i
        put(ws, f"A{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"B{r}", dept)
        put(ws, f"C{r}", f"=직원별연차!H{7 + i}", fmt="0.0")
        put(ws, f"D{r}", f"=직원별연차!L{7 + i}", fmt="0.0")
        put(ws, f"E{r}", f"=직원별연차!M{7 + i}", f=font(10, True, GREEN), fmt="0.0")
        put(ws, f"F{r}", f"=IFERROR(D{r}/C{r},0)", fmt=PCT)
    data_cells(ws, 11, 18, 6, banded=True, height=24)
    for i, (_, name, dept, _h) in enumerate(PEOPLE):
        r = 11 + i
        put(ws, f"A{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"B{r}", dept)
        put(ws, f"E{r}", f"=직원별연차!M{7 + i}", f=font(10, True, GREEN), fmt="0.0")

    section(ws, 20, 11, "부서별 잔여", "2027년")
    table_head(ws, 21, ["부서", "인원", "발생", "잔여"])
    for i, dept in enumerate(["인사팀", "영업팀", "매장팀", "물류팀"]):
        r = 22 + i
        put(ws, f"A{r}", dept, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"B{r}", f'=COUNTIF(직원별연차!$C$7:$C$26,$A{r})', fmt="0")
        put(ws, f"C{r}", f'=SUMIF(직원별연차!$C$7:$C$26,$A{r},직원별연차!$H$7:$H$26)', fmt="0.0")
        put(ws, f"D{r}", f'=SUMIF(직원별연차!$C$7:$C$26,$A{r},직원별연차!$M$7:$M$26)', f=font(9.5, True, GREEN), fmt="0.0")
    data_cells(ws, 22, 25, 4, banded=True, height=24)
    for i, dept in enumerate(["인사팀", "영업팀", "매장팀", "물류팀"]):
        r = 22 + i
        put(ws, f"A{r}", dept, f=font(9.5, True, INK), a=align("left", indent=1))
        ws[f"D{r}"].font = font(9.5, True, GREEN)

    section(ws, 27, 11, "월별 사용", "2027년")
    table_head(ws, 28, ["월", "사용 건수", "사용 일수"])
    for m in range(1, 13):
        r = 28 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"')
        put(ws, f"B{r}", f"=COUNTIF(사용내역!$B$8:$B$207,$A{r})", fmt="0")
        put(ws, f"C{r}", f"=SUMIF(사용내역!$B$8:$B$207,$A{r},사용내역!$E$8:$E$207)", f=font(9.5, True, PURPLE), fmt="0.0")
    data_cells(ws, 29, 40, 3, banded=True, height=22)
    for m in range(1, 13):
        r = 28 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"', a=align("center"))
        ws[f"C{r}"].font = font(9.5, True, PURPLE)
    put(ws, "A41", "합계", f=font(10, True, WHITE), fill=solid(NAVY))
    for col in ("B", "C"):
        put(ws, f"{col}41", f"=SUM({col}29:{col}40)", f=font(10, True, NAVY), fill=solid(GOLD_BG),
            fmt="0" if col == "B" else "0.0")

    bar = BarChart()
    bar.type = "bar"
    bar.style = 10
    bar.title = "직원별 잔여 연차"
    bar.x_axis.title = "일"
    data = Reference(ws, min_col=5, min_row=10, max_row=18)
    cats = Reference(ws, min_col=1, min_row=11, max_row=18)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.height = 7
    bar.width = 15
    bar.series[0].graphicalProperties.solidFill = "1E7B4F"
    ws.add_chart(bar, "H9")

    bar2 = BarChart()
    bar2.type = "col"
    bar2.style = 10
    bar2.title = "월별 사용 일수"
    data2 = Reference(ws, min_col=3, min_row=28, max_row=40)
    cats2 = Reference(ws, min_col=1, min_row=29, max_row=40)
    bar2.add_data(data2, titles_from_data=True)
    bar2.set_categories(cats2)
    bar2.height = 7
    bar2.width = 15
    bar2.series[0].graphicalProperties.solidFill = "5B3ECF"
    ws.add_chart(bar2, "H27")

    print_setup(ws, landscape=True, area="A1:K60")
    ws.sheet_properties.tabColor = GOLD
    return ws


def guide_sheet(wb):
    ws = wb.create_sheet("사용 안내")
    widths(ws, {"A": 3, "B": 24, "C": 92})
    title_bar(ws, 3, "사용 안내 · 연차 관리대장",
              "입사일만 정확하면 발생 연차는 자동입니다")
    rows = [
        ("1", "직원 입력", "'직원별연차' 시트에 사번·성명·부서·입사일을 넣습니다. 기준일은 12월 31일로 두었습니다."),
        ("2", "발생 확인", "근속 연수에 따라 1년 미만은 개근 월수, 1년 이상은 15일, 3년 이상은 2년마다 1일이 자동으로 붙습니다."),
        ("3", "사용 기록", "'사용내역'에 일자·성명·구분만 적으면 차감 일수가 붙고, 잔여가 바로 줄어듭니다."),
        ("4", "조정", "이월된 연차는 J열, 회사 규정에 따른 가감은 I열에 직접 넣으세요."),
        ("5", "연말 점검", "잔여 3일 이하가 노란색입니다. 사용 촉진(근로기준법 제61조) 대상자를 확인하세요."),
    ]
    r = 5
    for no, title, body in rows:
        put(ws, f"A{r}", no, f=font(14, True, GOLD), a=align("center"))
        put(ws, f"B{r}", title, f=font(10.5, True, NAVY), a=align("left", "top", indent=1))
        put(ws, f"C{r}", body, f=font(9.5, False, INK), a=align("left", "top", indent=1))
        ws.row_dimensions[r].height = 42
        r += 1
    r += 1
    note(ws, r, 3, "근거 조문", 11, NAVY)
    r += 1
    for t in [
        "· 근로기준법 제60조제1항: 1년간 80퍼센트 이상 출근한 근로자에게 15일의 유급휴가.",
        "· 제60조제2항·제7항: 1년 미만 근로자는 1개월 개근 시 1일, 최초 1년간 최대 11일.",
        "· 제60조제4항: 3년 이상 계속근로자는 최초 1년을 초과하는 2년마다 1일을 가산하되 총 25일 한도.",
        "· 제18조제3항: 4주 평균 1주 소정근로시간이 15시간 미만이면 제55조·제60조를 적용하지 않음.",
        "· 제61조: 연차 사용 촉진 절차. 촉진을 하지 않으면 미사용 연차를 보상해야 할 수 있습니다.",
        "· 이 파일은 실무 참고용이며 법률 자문이 아닙니다. 취업규칙·단체협약이 우선합니다.",
    ]:
        note(ws, r, 3, t, 9, SLATE, height=30)
        r += 1
    print_setup(ws, area=f"A1:C{r}")
    ws.sheet_properties.tabColor = SLATE
    return ws


def build(out_dir):
    wb = Workbook()
    wb.remove(wb.active)
    dashboard_sheet(wb)
    staff_sheet(wb)
    log_sheet(wb)
    base_sheet(wb)
    guide_sheet(wb)
    wb.defined_names.add(DefinedName("LEAVE_DATE", attr_text="'기준·안내'!$B$22"))
    wb.defined_names.add(DefinedName("LEAVE_TYPE", attr_text="'기준·안내'!$A$15:$B$19"))
    wb.properties.creator = "서식왕"
    wb.properties.lastModifiedBy = "서식왕"
    wb.properties.title = "2027 연차·휴가 관리대장"
    wb.properties.subject = "서식왕 프리미엄 · 연말 필수 팩"
    wb.properties.description = "연차 발생·사용·잔여 자동계산 — 서식왕이 직접 만든 참고용 자동계산 양식"
    wb.properties.keywords = "서식왕, 프리미엄, 2027, 자동계산, 연차 발생·사용·잔여 자동계산"
    wb.properties.category = "프리미엄·연말 필수"
    path = os.path.join(out_dir, "2027-연차휴가-관리대장.xlsx")
    wb.save(path)
    return path
