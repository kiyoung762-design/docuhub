#!/usr/bin/env python3
"""① 2027 급여관리 엑셀 프로그램 — forms/premium/2027-급여관리-프로그램.xlsx"""
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from .common import (AUTO, BLUE, BOX, CREAM, DATE, GOLD, GOLD_BG, GOLD_D, GOLD_SIDE,
                     GREEN, HOURS, INK, INPUT, LINE, MONEY, MONEY2, NAVY, NAVY2,
                     PCT, PURPLE, RED, SLATE, WHITE, align, box, data_cells, font,
                     kpi, mark_auto, mark_input, note, paint, print_setup, put,
                     section, solid, table_head, title_bar, widths)

NCOL = 6


def rate_sheet(wb):
    ws = wb.create_sheet("요율·기준")
    widths(ws, {"A": 24, "B": 13, "C": 13, "D": 28, "E": 40, "F": 32})
    title_bar(ws, NCOL, "요율 · 기준",
              "노란 칸만 고치면 급여대장·대시보드가 다시 계산됩니다  ·  2026년 고시 요율 기준")
    section(ws, 5, NCOL, "1. 4대보험 요율 (근로자·사업주 부담)", "2026년 1월 기준 고시값")
    table_head(ws, 6, ["구분", "근로자", "사업주", "계산 기준", "근거", "비고"])
    rates = [
        ("국민연금", 0.0475, 0.0475, "기준소득월액", "국민연금법 제90조·부칙(2026년 총 9.5%)", "상한 659만·하한 41만(26.7~27.6)"),
        ("건강보험", 0.03595, 0.03595, "보수월액", "국민건강보험법 시행령 제44조(총 7.19%)", "노사 각 50%"),
        ("장기요양보험", 0.1314, 0.1314, "건강보험료", "노인장기요양보험법 시행령 제4조(0.9448%)", "건강보험료의 13.14%"),
        ("고용보험(실업급여)", 0.009, 0.009, "보수월액", "고용보험법(총 1.8%)", "노사 각 0.9%"),
        ("고용안정·직능개발", 0.0, 0.0025, "보수월액", "고용보험법 시행령(150인 미만 0.25%)", "사업주 전액"),
        ("산재보험", 0.0, 0.007, "보수월액", "산업재해보상보험법(업종별 요율)", "사업주 전액 · 업종별로 수정"),
    ]
    for i, (name, emp, own, base, law, memo) in enumerate(rates):
        r = 7 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        for col, val in (("B", emp), ("C", own)):
            c = ws[f"{col}{r}"]
            c.value = val
            c.number_format = "0.0000%"
            c.font = font(10, True, INK)
            c.alignment = align("center")
        put(ws, f"D{r}", base, f=font(9), a=align("center"))
        put(ws, f"E{r}", law, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"F{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
        ws.row_dimensions[r].height = 26
    data_cells(ws, 7, 12, 6, banded=True, size=9.5, height=26)
    # 다시 값·서식 (data_cells 가 덮어쓴 부분 복원)
    for i, (name, emp, own, base, law, memo) in enumerate(rates):
        r = 7 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        ws[f"B{r}"].value = emp
        ws[f"C{r}"].value = own
        for col in ("B", "C"):
            ws[f"{col}{r}"].number_format = "0.0000%"
            ws[f"{col}{r}"].font = font(10, True, INK)
            ws[f"{col}{r}"].alignment = align("center")
        put(ws, f"D{r}", base, f=font(9), a=align("center"))
        put(ws, f"E{r}", law, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"F{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "B7:C12", "0.0000%")

    section(ws, 14, NCOL, "2. 계산에 쓰는 기준값", "2027년 고시 전까지 이 값")
    table_head(ws, 15, ["항목", "값", "단위", "근거", "설명"])
    basics = [
        ("월 평균 주수", 4.345, "주", "1년 365일 ÷ 7 ÷ 12", "시급제 월 급여 환산"),
        ("월 소정근로시간", 209, "시간", "고용노동부 최저임금 고시(주 40시간·주휴 8시간)", "월급제 통상시급 = 월 통상임금 ÷ 209"),
        ("최저임금(2026년)", 10320, "원/시간", "고용노동부 고시 제2025-47호", "2027년 고시 전까지 적용"),
        ("국민연금 기준소득 하한", 410000, "원", "2026.7.1~2027.6.30 적용", "이보다 적으면 하한으로 계산"),
        ("국민연금 기준소득 상한", 6590000, "원", "2026.7.1~2027.6.30 적용", "이보다 많으면 상한으로 계산"),
        ("급여 기준일", None, "날짜", "재직·퇴사 판정 기준", "2027-12-31"),
    ]
    import datetime
    for i, (name, val, unit, law, memo) in enumerate(basics):
        r = 16 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", val if name != "급여 기준일" else datetime.date(2027, 12, 31),
            f=font(10, True, INK), a=align("center"),
            fmt=DATE if name == "급여 기준일" else "#,##0.###")
        put(ws, f"C{r}", unit, f=font(9, False, SLATE), a=align("center"))
        put(ws, f"D{r}", law, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 16, 21, 5, banded=True, height=24)
    for i, (name, val, unit, law, memo) in enumerate(basics):
        r = 16 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", val if name != "급여 기준일" else datetime.date(2027, 12, 31),
            f=font(10, True, INK), a=align("center"),
            fmt=DATE if name == "급여 기준일" else "#,##0.###")
        put(ws, f"C{r}", unit, f=font(9, False, SLATE), a=align("center"))
        put(ws, f"D{r}", law, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "B16:B21")

    note(ws, 23, NCOL, "3. 출처와 주의", 10, NAVY)
    lines = [
        "· 4대보험 요율은 국민연금공단·4대사회보험 정보연계센터(2026년 기준)와 각 법령 조문을 확인해 넣었습니다. 2027년 요율은 2026년 말 고시되면 B7:C12에서 고치세요.",
        "· 2026년 연금개혁으로 국민연금 총 요율이 2026년 9.5%를 시작으로 매년 0.5%p씩 올라 2033년 13%가 됩니다. 2027년에는 10.0%가 될 예정이니 고시 후 확인하세요.",
        "· 소득세는 국세청 「근로소득 간이세액표」로 사람마다 달라 자동 계산하지 않습니다. 급여대장 Q열에 직접 넣으면 지방소득세(소득세의 10%)는 자동입니다.",
        "· 산재보험은 업종별 요율이 달라 예시 0.7%로 두었습니다. 근로복지공단 고시에서 우리 업종 요율을 확인해 C12에 넣으세요.",
        "· 이 파일은 회계·노무 자문이 아닌 실무 참고용입니다. 급여 지급 전 노무사·세무사 확인을 권합니다.",
    ]
    for i, t in enumerate(lines):
        note(ws, 24 + i, NCOL, t, 8.5, SLATE, height=30)
    print_setup(ws, area="A1:F29")
    ws.sheet_properties.tabColor = GOLD
    return ws


def staff_sheet(wb):
    ws = wb.create_sheet("직원명부")
    widths(ws, {"A": 8, "B": 10, "C": 10, "D": 9, "E": 10, "F": 11.5, "G": 11.5,
                "H": 9, "I": 12, "J": 12, "K": 9, "L": 11, "M": 11, "N": 12,
                "O": 13, "P": 9, "Q": 11, "R": 14, "S": 10, "T": 10})
    title_bar(ws, 20, "직원 명부",
              "노란 칸만 채우면 급여대장·대시보드가 자동으로 따라옵니다  ·  시급제는 시급과 주 소정근로시간을 적으세요")
    section(ws, 5, 20, "직원 정보", "퇴사일 → 재직상태 자동")
    heads = ["사번", "성명", "부서", "직급", "고용형태", "입사일", "퇴사일", "재직상태",
             "기본급(월)", "고정수당(월)", "시급", "주 소정\n근로시간", "통상시급",
             "월 주휴수당", "월 예상 지급액", "4대보험", "식대(월)", "비고",
             "급여\n시작월", "급여\n종료월"]
    table_head(ws, 6, heads, height=40)
    people = [
        ("E001", "김민준", "인사팀", "대리", "월급제", "2021-03-02", None, 3200000, 200000, None, None, "가입", 200000, "연봉계약"),
        ("E002", "이서연", "영업팀", "사원", "월급제", "2024-07-01", None, 2800000, 100000, None, None, "가입", 150000, ""),
        ("E003", "박지훈", "매장팀", "파트너", "시급제", "2025-05-12", None, None, None, 10320, 20, "가입", 100000, "주 20시간"),
        ("E004", "최수아", "매장팀", "파트너", "시급제", "2026-01-05", None, None, None, 10320, 15, "가입", 100000, "주 15시간"),
        ("E005", "정하늘", "물류팀", "주임", "월급제", "2019-11-18", None, 3600000, 250000, None, None, "가입", 200000, ""),
        ("E006", "한지우", "물류팀", "사원", "월급제", "2023-04-03", "2026-12-31", 2600000, 100000, None, None, "가입", 150000, "2026년 말 퇴사"),
    ]
    import datetime
    for i, p in enumerate(people):
        r = 7 + i
        put(ws, f"A{r}", p[0], f=font(9.5, True, NAVY))
        put(ws, f"B{r}", p[1], f=font(9.5, True, INK))
        put(ws, f"C{r}", p[2])
        put(ws, f"D{r}", p[3])
        put(ws, f"E{r}", p[4])
        put(ws, f"F{r}", datetime.date.fromisoformat(p[5]), fmt=DATE)
        if p[6]:
            put(ws, f"G{r}", datetime.date.fromisoformat(p[6]), fmt=DATE)
        put(ws, f"I{r}", p[7], fmt=MONEY)
        put(ws, f"J{r}", p[8], fmt=MONEY)
        put(ws, f"K{r}", p[9], fmt=MONEY)
        put(ws, f"L{r}", p[10], fmt="0")
        put(ws, f"P{r}", p[11])
        put(ws, f"Q{r}", p[12], fmt=MONEY)
        put(ws, f"R{r}", p[13])
    data_cells(ws, 7, 26, 20, banded=True, height=25)
    for i, p in enumerate(people):
        r = 7 + i
        put(ws, f"A{r}", p[0], f=font(9.5, True, NAVY))
        put(ws, f"B{r}", p[1], f=font(9.5, True, INK))
        put(ws, f"C{r}", p[2])
        put(ws, f"D{r}", p[3])
        put(ws, f"E{r}", p[4])
        put(ws, f"F{r}", datetime.date.fromisoformat(p[5]), fmt=DATE)
        if p[6]:
            put(ws, f"G{r}", datetime.date.fromisoformat(p[6]), fmt=DATE)
        put(ws, f"I{r}", p[7], fmt=MONEY)
        put(ws, f"J{r}", p[8], fmt=MONEY)
        put(ws, f"K{r}", p[9], fmt=MONEY)
        put(ws, f"L{r}", p[10], fmt="0")
        put(ws, f"P{r}", p[11])
        put(ws, f"Q{r}", p[12], fmt=MONEY)
        put(ws, f"R{r}", p[13])
    rng = "A7:R26"
    mark_input(ws, "A7:J26")
    mark_input(ws, "P7:R26")
    mark_input(ws, "K7:L26", "0")
    # 자동 계산 칸
    for r in range(7, 27):
        put(ws, f"H{r}", f'=IF($A{r}="","",IF($G{r}="","재직",IF($G{r}<=BASE_DATE,"퇴사","재직")))')
        put(ws, f"M{r}", f'=IF($A{r}="","",IF($E{r}="시급제",$K{r},IFERROR(ROUND(($I{r}+$J{r})/MONTH_HOURS,0),0)))', fmt=MONEY)
        put(ws, f"N{r}", f'=IF($A{r}="","",IF(AND($E{r}="시급제",$L{r}>=15),ROUND($K{r}*8*MIN($L{r},40)/40*WEEKS,0),0))', fmt=MONEY)
        put(ws, f"O{r}", f'=IF($A{r}="","",IF($E{r}="시급제",ROUND($K{r}*$L{r}*WEEKS,0)+$N{r},$I{r}+$J{r}))', fmt=MONEY)
        put(ws, f"S{r}", f'=IF($A{r}="","",IF($F{r}="",1,IF(YEAR($F{r})<2027,1,MONTH($F{r}))))', fmt="0")
        put(ws, f"T{r}", f'=IF($A{r}="","",IF($G{r}="",12,IF(YEAR($G{r})>2027,12,IF(YEAR($G{r})<2027,0,MONTH($G{r})))))', fmt="0")
        ws.row_dimensions[r].height = 25
    mark_auto(ws, "H7:H26")
    mark_auto(ws, "M7:O26")
    mark_auto(ws, "S7:T26")
    for r in range(7, 27):
        ws[f"H{r}"].font = font(9.5, True, BLUE)
        ws[f"O{r}"].font = font(9.5, True, NAVY)
    ws.conditional_formatting.add("H7:H26", FormulaRule(
        formula=['$H7="퇴사"'], fill=solid("F3E3E1"), font=Font(name="맑은 고딕", color=RED, bold=True)))
    dv1 = DataValidation(type="list", formula1='"월급제,시급제"', allow_blank=True)
    dv2 = DataValidation(type="list", formula1='"가입,미가입"', allow_blank=True)
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)
    dv1.add("E7:E26")
    dv2.add("P7:P26")
    note(ws, 28, 20, "· 통상시급은 월급제이면 (기본급+고정수당)÷209, 시급제이면 시급 그대로입니다. 주휴수당은 1주 소정근로 15시간 이상일 때 시급×8×(주 시간÷40)×4.345로 계산합니다(근로기준법 제55조·제18조제3항).", 8.5, SLATE, height=28)
    note(ws, 29, 20, "· 4대보험을 '미가입'으로 두면 그 직원의 보험료 공제가 0이 됩니다. 식대는 월 20만원까지 비과세(소득세법 시행령 제17조의2)이므로 보험료·소득세 기준에서 빠집니다.", 8.5, SLATE, height=28)
    print_setup(ws, landscape=True, area="A1:T29")
    ws.freeze_panes = "C7"
    ws.sheet_properties.tabColor = NAVY
    return ws


def ledger_sheet(wb):
    ws = wb.create_sheet("급여대장")
    widths(ws, {"A": 5.5, "B": 8, "C": 10, "D": 10, "E": 12, "F": 10, "G": 9, "H": 9,
                "I": 9, "J": 10, "K": 10, "L": 12.5, "M": 11, "N": 11, "O": 10,
                "P": 10, "Q": 10, "R": 10, "S": 11, "T": 12.5, "U": 10, "V": 7})
    title_bar(ws, 21, "2027년 급여대장",
              "기본급·주휴수당·4대보험은 자동  ·  연장·야간·휴일·상여·소득세만 노란 칸에 입력하세요")
    note(ws, 5, 21, "노란 칸 = 직접 입력 / 회색 칸 = 자동 계산 / 사번을 바꾸면 직원명부에서 이름·급여가 따라옵니다. 12개월 × 10명까지 담을 수 있습니다.", 8.5, SLATE, height=20)
    note(ws, 5, 21, "", 8.5, SLATE)
    heads = ["월", "사번", "성명", "부서", "기본급", "주휴수당", "연장\n수당", "야간\n수당",
             "휴일\n수당", "상여", "식대\n(비과세)", "지급 합계", "국민연금", "건강보험",
             "장기요양", "고용보험", "소득세\n(입력)", "지방\n소득세", "공제 합계", "실지급액", "비고"]
    table_head(ws, 6, heads, height=44, size=9)
    import datetime
    V = "직원명부!$A$7:$T$26"
    first = 7
    last = 126
    for i in range(120):
        r = first + i
        month = i // 10 + 1
        emp = f"E{(i % 10) + 1:03d}"
        put(ws, f"A{r}", month, f=font(9.5, True, NAVY), fmt="0")
        put(ws, f"B{r}", emp, f=font(9.5, False, SLATE))
        put(ws, f"C{r}", f'=IF($B{r}="","",IFERROR(VLOOKUP($B{r},{V},2,FALSE),""))', f=font(9.5, True, INK))
        put(ws, f"D{r}", f'=IF($B{r}="","",IFERROR(VLOOKUP($B{r},{V},3,FALSE),""))', f=font(9))
        put(ws, f"V{r}", f'=IF($B{r}="",0,IFERROR(IF(OR($A{r}<VLOOKUP($B{r},{V},19,FALSE),$A{r}>VLOOKUP($B{r},{V},20,FALSE)),0,1),0))', fmt="0")
        put(ws, f"E{r}", f'=IF($V{r}=0,0,IFERROR(IF(VLOOKUP($B{r},{V},5,FALSE)="시급제",ROUND(VLOOKUP($B{r},{V},11,FALSE)*VLOOKUP($B{r},{V},12,FALSE)*WEEKS,0),VLOOKUP($B{r},{V},9,FALSE)),0))', fmt=MONEY)
        put(ws, f"F{r}", f'=IF($V{r}=0,0,IFERROR(IF(AND(VLOOKUP($B{r},{V},5,FALSE)="시급제",VLOOKUP($B{r},{V},12,FALSE)>=15),ROUND(VLOOKUP($B{r},{V},11,FALSE)*8*MIN(VLOOKUP($B{r},{V},12,FALSE),40)/40*WEEKS,0),0),0))', fmt=MONEY)
        for col in ("G", "H", "I", "J"):
            put(ws, f"{col}{r}", 0, fmt=MONEY)
        put(ws, f"K{r}", f'=IF($V{r}=0,0,IFERROR(VLOOKUP($B{r},{V},17,FALSE),0))', fmt=MONEY)
        put(ws, f"L{r}", f'=IF($B{r}="",0,SUM($E{r}:$K{r}))', f=font(9.5, True, NAVY), fmt=MONEY)
        put(ws, f"M{r}", f'=IF($B{r}="",0,IF(($L{r}-$K{r})<=0,0,IFERROR(IF(VLOOKUP($B{r},{V},16,FALSE)="가입",ROUNDDOWN(ROUND(MIN(MAX($L{r}-$K{r},NP_MIN),NP_MAX)*NP_RATE,6),0),0),0)))', fmt=MONEY)
        put(ws, f"N{r}", f'=IF($B{r}="",0,ROUNDDOWN(ROUND(($L{r}-$K{r})*HI_RATE,6),0))', fmt=MONEY)
        put(ws, f"O{r}", f'=IF($B{r}="",0,ROUNDDOWN(ROUND($N{r}*LTC_RATE,6),0))', fmt=MONEY)
        put(ws, f"P{r}", f'=IF($B{r}="",0,ROUNDDOWN(ROUND(($L{r}-$K{r})*EI_RATE,6),0))', fmt=MONEY)
        put(ws, f"Q{r}", 0, fmt=MONEY)
        put(ws, f"R{r}", f'=IF($B{r}="",0,ROUNDDOWN(ROUND($Q{r}*0.1,6),0))', fmt=MONEY)
        put(ws, f"S{r}", f'=IF($B{r}="",0,SUM($M{r}:$R{r}))', f=font(9.5, True, RED), fmt=MONEY)
        put(ws, f"T{r}", f'=IF($B{r}="",0,$L{r}-$S{r})', f=font(10, True, NAVY), fmt=MONEY)
        put(ws, f"U{r}", None)
    data_cells(ws, first, last, 21, banded=False, height=22)
    # 서식 다시 입히기
    for i in range(120):
        r = first + i
        month = i // 10 + 1
        emp = f"E{(i % 10) + 1:03d}"
        ws[f"A{r}"].value = month
        ws[f"A{r}"].font = font(9.5, True, NAVY)
        ws[f"A{r}"].number_format = "0"
        ws[f"B{r}"].value = emp
        ws[f"B{r}"].font = font(9.5, False, SLATE)
        for c in range(1, 23):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.font = font(9)
            cell.alignment = align("center")
        ws.row_dimensions[r].height = 22
    # 자동/입력 칸 표시 (수식은 위에서 넣은 값 유지)
    mark_input(ws, "G7:J126", MONEY)
    ws.column_dimensions["V"].hidden = True
    mark_input(ws, "Q7:Q126", MONEY)
    mark_input(ws, "A7:B126")
    mark_auto(ws, "E7:F126", MONEY)
    mark_auto(ws, "M7:P126", MONEY)
    mark_auto(ws, "R7:T126", MONEY)
    for r in range(first, last + 1):
        ws[f"L{r}"].font = font(9.5, True, NAVY)
        ws[f"S{r}"].font = font(9.5, True, RED)
        ws[f"T{r}"].font = font(10, True, NAVY)
        ws[f"B{r}"].font = font(9.5, False, SLATE)
        ws[f"C{r}"].font = font(9.5, True, INK)
        ws[f"A{r}"].font = font(9.5, True, NAVY)
    # 조건부 서식
    ws.conditional_formatting.add(f"T{first}:T{last}", CellIsRule(
        operator="lessThan", formula=["0"], fill=solid("FBE0DC")))
    ws.conditional_formatting.add(f"Q{first}:Q{last}", FormulaRule(
        formula=[f'AND($L{first}>0,$Q{first}=0)'], fill=solid("FFE8E4"),
        font=Font(name="맑은 고딕", color=RED, bold=True)))
    ws.conditional_formatting.add(f"M{first}:P{last}", FormulaRule(
        formula=[f'$L{first}=0'], font=Font(name="맑은 고딕", color="C8CED8")))
    ws.conditional_formatting.add(f"L{first}:L{last}", DataBarRule(
        start_type="num", start_value=0, end_type="max", color=GOLD, showValue=True))
    ws.freeze_panes = "C7"
    print_setup(ws, landscape=True, fit_width=2, area=f"A1:U{last}")
    ws.sheet_properties.tabColor = "2F5FA8"
    return ws


def dashboard_sheet(wb, first_ledger=7, last_ledger=126):
    ws = wb.create_sheet("대시보드", 0)
    widths(ws, {"A": 9, "B": 10, "C": 15, "D": 14, "E": 15, "F": 14, "G": 14,
                "H": 4, "I": 12, "J": 12, "K": 12, "L": 12, "M": 12, "N": 12})
    title_bar(ws, 14, "2027년 인건비 대시보드",
              "급여대장에 입력하면 이 화면이 바로 바뀝니다  ·  회사 부담은 4대보험 + 고용안정 + 산재(예시 요율)")
    section(ws, 5, 14, "한눈에 보기")
    put(ws, "A6:B6", "2027년 지급 총액", f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "A7:B7", f"=SUM('급여대장'!L{first_ledger}:L{last_ledger})", f=font(16, True, NAVY),
        a=align("left", indent=1), fmt=MONEY, fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "C6:D6", "공제 총액", f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "C7:D7", f"=SUM('급여대장'!S{first_ledger}:S{last_ledger})", f=font(16, True, RED),
        a=align("left", indent=1), fmt=MONEY, fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "E6:F6", "실지급 총액", f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "E7:F7", f"=SUM('급여대장'!T{first_ledger}:T{last_ledger})", f=font(16, True, GREEN),
        a=align("left", indent=1), fmt=MONEY, fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "G6:H6", "회사 부담\n(4대보험+산재)", f=font(9, True, SLATE), a=align("left", "center", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "G7:H7", "=F23",
        f=font(13, True, PURPLE), a=align("left", indent=1), fmt=MONEY, fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "I6:J6", "재직 인원", f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "I7:J7", '=COUNTIF(직원명부!H7:H26,"재직")', f=font(16, True, NAVY),
        a=align("left", indent=1), fmt='0"명"', fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "K6:L6", "1인 평균 실지급\n(월)", f=font(9, True, SLATE), a=align("left", "center", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "K7:L7", "=ROUND(IFERROR(E7/12/MAX(I7,1),0),0)", f=font(14, True, NAVY),
        a=align("left", indent=1), fmt=MONEY, fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "M6:N6", "퇴사 포함\n연인원", f=font(9, True, SLATE), a=align("left", "center", indent=1),
        fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    put(ws, "M7:N7", f"=SUMPRODUCT(('급여대장'!L{first_ledger}:L{last_ledger}>0)*1)", f=font(16, True, SLATE),
        a=align("left", indent=1), fmt='0"건"', fill=solid(WHITE),
        border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    ws.row_dimensions[6].height = 32
    ws.row_dimensions[7].height = 30

    section(ws, 9, 14, "월별 요약", "전월 대비는 실지급액 기준")
    table_head(ws, 10, ["월", "인원", "지급 총액", "공제 총액", "실지급 총액", "회사 부담", "전월 대비"])
    for m in range(1, 13):
        r = 10 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"')
        put(ws, f"B{r}", f"=SUMPRODUCT(('급여대장'!$A${first_ledger}:$A${last_ledger}=$A{r})*('급여대장'!$L${first_ledger}:$L${last_ledger}>0))", fmt='0')
        put(ws, f"C{r}", f"=SUMIF('급여대장'!$A${first_ledger}:$A${last_ledger},$A{r},'급여대장'!$L${first_ledger}:$L${last_ledger})", fmt=MONEY)
        put(ws, f"D{r}", f"=SUMIF('급여대장'!$A${first_ledger}:$A${last_ledger},$A{r},'급여대장'!$S${first_ledger}:$S${last_ledger})", fmt=MONEY)
        put(ws, f"E{r}", f"=SUMIF('급여대장'!$A${first_ledger}:$A${last_ledger},$A{r},'급여대장'!$T${first_ledger}:$T${last_ledger})", fmt=MONEY)
        put(ws, f"F{r}", f"=ROUND(SUMPRODUCT(('급여대장'!$A${first_ledger}:$A${last_ledger}=$A{r})*('급여대장'!$M${first_ledger}:$M${last_ledger}+'급여대장'!$N${first_ledger}:$N${last_ledger}+'급여대장'!$O${first_ledger}:$O${last_ledger}+'급여대장'!$P${first_ledger}:$P${last_ledger}))+SUMPRODUCT(('급여대장'!$A${first_ledger}:$A${last_ledger}=$A{r})*('급여대장'!$L${first_ledger}:$L${last_ledger}-'급여대장'!$K${first_ledger}:$K${last_ledger}))*(EI_STAB+WC_RATE),0)", fmt=MONEY)
        put(ws, f"G{r}", '="-" ' if m == 1 else f"=IFERROR(E{r}/E{r-1}-1,0)", fmt=PCT)
    r = 23
    put(ws, f"A{r}", "합계", f=font(10, True, WHITE), fill=solid(NAVY), a=align("center"))
    for col in ("B", "C", "D", "E", "F"):
        put(ws, f"{col}{r}", f"=SUM({col}11:{col}22)", f=font(10, True, NAVY), fill=solid(GOLD_BG), fmt=MONEY if col != "B" else '0')
    put(ws, f"G{r}", "", fill=solid(GOLD_BG))
    data_cells(ws, 11, 22, 7, banded=True, height=23)
    for m in range(1, 13):
        rr = 10 + m
        put(ws, f"A{rr}", m, f=font(9.5, True, NAVY), fmt='0"월"', a=align("center"))
        for col, fmt in (("B", '0'), ("C", MONEY), ("D", MONEY), ("E", MONEY), ("F", MONEY), ("G", PCT)):
            cell = ws[f"{col}{rr}"]
            cell.font = font(9.5, False, INK)
            cell.number_format = fmt
            cell.alignment = align("right" if col != "B" else "center", indent=0)
    ws[f"E{23}"].font = font(10, True, GREEN)
    ws[f"C{23}"].font = font(10, True, NAVY)
    ws.conditional_formatting.add("E11:E22", DataBarRule(
        start_type="num", start_value=0, end_type="max", color="9DC3A0", showValue=True))
    ws.conditional_formatting.add("G11:G22", CellIsRule(
        operator="lessThan", formula=["0"], font=Font(name="맑은 고딕", color=BLUE, bold=True)))

    section(ws, 25, 14, "지급 항목 구성", "2027년 합계")
    table_head(ws, 26, ["항목", "금액", "비중"])
    items = [("기본급", "E"), ("주휴수당", "F"), ("연장수당", "G"), ("야간수당", "H"),
             ("휴일수당", "I"), ("상여", "J"), ("식대(비과세)", "K")]
    for i, (name, col) in enumerate(items):
        r = 27 + i
        put(ws, f"A{r}", name, f=font(9.5, False, INK), a=align("left", indent=1))
        put(ws, f"B{r}", f"=SUM('급여대장'!{col}{first_ledger}:{col}{last_ledger})", fmt=MONEY)
        put(ws, f"C{r}", f"=IFERROR(B{r}/$B$34,0)", fmt=PCT)
    put(ws, "A34", "합계", f=font(10, True, WHITE), fill=solid(NAVY), a=align("center"))
    put(ws, "B34", "=SUM(B27:B33)", f=font(10, True, NAVY), fill=solid(GOLD_BG), fmt=MONEY)
    put(ws, "C34", "=SUM(C27:C33)", f=font(10, True, NAVY), fill=solid(GOLD_BG), fmt=PCT)
    data_cells(ws, 27, 33, 3, banded=True, height=23)

    # 그래프
    bar = BarChart()
    bar.type = "col"
    bar.style = 10
    bar.title = "월별 지급·실지급"
    bar.y_axis.title = "원"
    bar.y_axis.numFmt = "#,##0"
    data = Reference(ws, min_col=3, max_col=3, min_row=10, max_row=22)
    data2 = Reference(ws, min_col=5, max_col=5, min_row=10, max_row=22)
    cats = Reference(ws, min_col=1, min_row=11, max_row=22)
    bar.add_data(data, titles_from_data=True)
    bar.add_data(data2, titles_from_data=True)
    bar.set_categories(cats)
    bar.height = 7.6
    bar.width = 16
    bar.series[0].graphicalProperties.solidFill = "1F2A44"
    bar.series[1].graphicalProperties.solidFill = "C9A227"
    bar.dLbls = DataLabelList()
    bar.dLbls.showVal = False
    ws.add_chart(bar, "A37")

    pie = PieChart()
    pie.title = "지급 항목 비중"
    pdata = Reference(ws, min_col=2, min_row=26, max_row=33)
    pcats = Reference(ws, min_col=1, min_row=27, max_row=33)
    pie.add_data(pdata, titles_from_data=True)
    pie.set_categories(pcats)
    pie.height = 7.6
    pie.width = 12
    ws.add_chart(pie, "I37")

    print_setup(ws, landscape=True, area="A1:N55")
    ws.sheet_properties.tabColor = GOLD
    return ws


def guide_sheet(wb):
    ws = wb.create_sheet("사용 안내")
    widths(ws, {"A": 4, "B": 26, "C": 90})
    title_bar(ws, 3, "사용 안내 · 2027 급여관리 프로그램",
              "처음 한 번만 직원명부를 채우면, 매달 급여대장만 채우면 됩니다")
    rows = [
        ("1", "직원명부 채우기", "사번·성명·부서·고용형태·입사일·기본급(또는 시급)을 넣습니다. 퇴사자는 퇴사일을 적으면 재직상태가 '퇴사'로 바뀝니다."),
        ("2", "요율 확인", "'요율·기준' 시트에서 2027년 고시 요율이 나오면 B7:C12를 고칩니다. 산재보험은 우리 업종 요율로 바꿉니다."),
        ("3", "매달 급여대장", "해당 월 줄의 연장·야간·휴일·상여와 소득세만 입력합니다. 나머지(기본급·주휴·4대보험·지방소득세·실지급)는 자동입니다."),
        ("4", "확인", "Q열 소득세가 비어 있으면 빨갛게 표시됩니다. 국세청 근로소득 간이세액표에서 확인해 넣으세요."),
        ("5", "대시보드", "월별 인건비·회사 부담·지급 항목 비중이 자동으로 그려집니다. 인쇄하거나 PDF로 저장해 사장님 보고에 쓰세요."),
    ]
    r = 5
    for no, title, body in rows:
        put(ws, f"A{r}", no, f=font(14, True, GOLD), a=align("center"))
        put(ws, f"B{r}", title, f=font(10.5, True, NAVY), a=align("left", "top", indent=1))
        put(ws, f"C{r}", body, f=font(9.5, False, INK), a=align("left", "top", indent=1))
        ws.row_dimensions[r].height = 44
        r += 1
    r += 1
    note(ws, r, 3, "계산 근거", 11, NAVY)
    r += 1
    laws = [
        "· 주휴수당: 근로기준법 제55조(유급휴일), 제18조제3항(주 15시간 미만은 제55조·제60조 적용 제외). 1주 소정근로 15시간 이상이면 시급×8×(주 소정근로÷40)을 주휴 1일분으로 지급합니다.",
        "· 4대보험: 국민연금법 제90조(2026년 총 9.5%, 근로자 4.75%), 국민건강보험법 시행령 제44조(총 7.19%), 노인장기요양보험법 시행령 제4조(보수월액의 0.9448%), 고용보험법(실업급여 1.8%).",
        "· 소득세: 소득세법 제134조(근로소득 간이세액표). 지방소득세: 지방세법 제103조의13제1항(원천징수 소득세의 100분의 10).",
        "· 임금대장: 근로기준법 제48조. 이 파일을 임금대장으로 쓸 때는 근로자별 임금·근로시간·공제 내역을 3년간 보존하세요.",
        "· 이 파일은 실무 참고용이며 법률·세무 자문이 아닙니다. 실제 신고·지급 전에 노무사·세무사 확인을 권합니다.",
    ]
    for t in laws:
        note(ws, r, 3, t, 9, SLATE, height=40)
        r += 1
    print_setup(ws, area=f"A1:C{r}")
    ws.sheet_properties.tabColor = SLATE
    return ws


def build(out_dir):
    wb = Workbook()
    wb.remove(wb.active)
    dashboard_sheet(wb)
    ledger_sheet(wb)
    staff_sheet(wb)
    rate_sheet(wb)
    guide_sheet(wb)

    # 이름 정의
    def dn(name, ref):
        wb.defined_names.add(DefinedName(name, attr_text=ref))

    dn("NP_RATE", "'요율·기준'!$B$7")
    dn("HI_RATE", "'요율·기준'!$B$8")
    dn("LTC_RATE", "'요율·기준'!$B$9")
    dn("EI_RATE", "'요율·기준'!$B$10")
    dn("EI_STAB", "'요율·기준'!$C$11")
    dn("WC_RATE", "'요율·기준'!$C$12")
    dn("WEEKS", "'요율·기준'!$B$16")
    dn("MONTH_HOURS", "'요율·기준'!$B$17")
    dn("MIN_WAGE", "'요율·기준'!$B$18")
    dn("NP_MIN", "'요율·기준'!$B$19")
    dn("NP_MAX", "'요율·기준'!$B$20")
    dn("BASE_DATE", "'요율·기준'!$B$21")

    wb.properties.creator = "서식왕"
    wb.properties.lastModifiedBy = "서식왕"
    wb.properties.title = "2027 급여관리 엑셀 프로그램"
    wb.properties.subject = "서식왕 프리미엄 · 연말 필수 팩"
    wb.properties.description = "급여대장·4대보험 자동계산 — 서식왕이 직접 만든 참고용 자동계산 양식"
    wb.properties.keywords = "서식왕, 프리미엄, 2027, 자동계산, 급여대장·4대보험 자동계산"
    wb.properties.category = "프리미엄·연말 필수"
    path = os.path.join(out_dir, "2027-급여관리-프로그램.xlsx")
    wb.save(path)
    return path
