#!/usr/bin/env python3
"""② 2027 시간외근무수당 관리대장 — forms/premium/2027-시간외근무수당-관리대장.xlsx"""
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

KINDS = ["연장", "야간", "연장+야간", "휴일(8시간 이내)", "휴일(8시간 초과)", "정규(소정 내)"]

PEOPLE = [
    ("E001", "김민준", 3400000, "월급제"),
    ("E002", "이서연", 2900000, "월급제"),
    ("E003", "박지훈", 2156880, "시급 10,320원 × 209"),
    ("E004", "최수아", 2156880, "시급 10,320원 × 209"),
    ("E005", "정하늘", 3850000, "월급제"),
    ("E006", "한지우", 2700000, "월급제"),
]


def base_sheet(wb):
    ws = wb.create_sheet("기준·안내")
    widths(ws, {"A": 24, "B": 16, "C": 16, "D": 50, "E": 34})
    title_bar(ws, 5, "가산율 · 기준",
              "구분을 고르면 지급 배율이 자동으로 붙습니다  ·  근로기준법 제56조 기준")
    section(ws, 5, 5, "1. 근무 구분별 가산율", "고치면 전체 반영")
    table_head(ws, 6, ["근무 구분", "법정 총 배율\n(기본+가산)", "이 서식 지급 배율", "설명", "근거"])
    rows = [
        ("연장", 1.5, 1.5, "소정근로시간을 넘겨 일한 시간. 월급에 포함되지 않아 전액 지급합니다.", "근로기준법 제56조제1항(100분의 50 가산)"),
        ("야간", 1.5, 0.5, "22:00~06:00 근로. 기본급은 월급에 이미 포함되어 가산분 50%만 더 줍니다.", "근로기준법 제56조제1항"),
        ("연장+야간", 2.0, 2.0, "연장이면서 야간인 시간. 가산이 겹쳐 2배입니다.", "근로기준법 제56조제1항(가산 중복)"),
        ("휴일(8시간 이내)", 1.5, 1.5, "휴일 근로 8시간까지. 휴일은 무급일이라 전액 지급합니다.", "근로기준법 제56조제2항제1호(50% 가산)"),
        ("휴일(8시간 초과)", 2.0, 2.0, "휴일 근로 8시간을 넘긴 시간. 100%를 더 가산합니다.", "근로기준법 제56조제2항제2호(100% 가산)"),
        ("정규(소정 내)", 1.0, 0.0, "소정근로시간 안의 정상 근무. 월급에 포함되어 별도 지급이 없습니다.", "근로기준법 제50조(소정근로시간)"),
    ]
    for i, (kind, total, pay, desc, law) in enumerate(rows):
        r = 7 + i
        put(ws, f"A{r}", kind, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", total, fmt="0.0", f=font(10, True, SLATE))
        put(ws, f"C{r}", pay, fmt="0.0", f=font(11, True, INK))
        put(ws, f"D{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", law, f=font(8, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 7, 12, 5, banded=True, height=34)
    for i, (kind, total, pay, desc, law) in enumerate(rows):
        r = 7 + i
        put(ws, f"A{r}", kind, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", total, fmt="0.0", f=font(10, True, SLATE))
        put(ws, f"C{r}", pay, fmt="0.0", f=font(11, True, INK))
        put(ws, f"D{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", law, f=font(8, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "C7:C12", "0.0")

    section(ws, 14, 5, "2. 계산 기준", "통상시급이 기준입니다")
    table_head(ws, 15, ["항목", "값", "단위", "설명", "근거"])
    base = [
        ("월 소정근로시간", 209, "시간", "월급제 통상시급 = 월 통상임금 ÷ 209", "고용노동부 최저임금 고시(주 40시간·주휴 8시간)"),
        ("야간 근로 시간대", "22:00~06:00", "-", "이 시간대의 근로는 야간 가산 대상", "근로기준법 제56조제1항"),
        ("주 연장근로 한도", 12, "시간", "이를 넘으면 근로기준법 위반이 될 수 있습니다", "근로기준법 제53조제1항"),
        ("1일 근로시간", 8, "시간", "휴일 8시간 초과 여부를 가르는 기준", "근로기준법 제50조제2항"),
    ]
    for i, (name, val, unit, desc, law) in enumerate(base):
        r = 16 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", val, f=font(10, True, INK))
        put(ws, f"C{r}", unit, f=font(9, False, SLATE))
        put(ws, f"D{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", law, f=font(8, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 16, 19, 5, banded=True, height=30)
    for i, (name, val, unit, desc, law) in enumerate(base):
        r = 16 + i
        put(ws, f"A{r}", name, f=font(9.5, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", val, f=font(10, True, INK))
        put(ws, f"C{r}", unit, f=font(9, False, SLATE))
        put(ws, f"D{r}", desc, f=font(8.5, False, SLATE), a=align("left", indent=1))
        put(ws, f"E{r}", law, f=font(8, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "B16:C19")

    note(ws, 21, 5, "3. 쓰는 법과 주의", 10, NAVY)
    notes = [
        "· 하루에 연장과 야간이 섞이면 줄을 나눠 적으세요. 예: 18:00~02:00 근무는 '연장 4시간(18~22)'과 '연장+야간 4시간(22~02)' 두 줄로 나눕니다.",
        "· 휴일 근무가 8시간을 넘으면 '휴일(8시간 이내)' 8시간과 '휴일(8시간 초과)' 나머지를 따로 적으세요.",
        "· 통상임금은 기본급과 매달 고정으로 주는 수당을 더한 금액입니다(근로기준법 시행령 제6조). 식대·차량지원 등은 회사 규정과 판례에 따라 다르니 노무사 확인을 권합니다.",
        "· 5인 미만 사업장은 가산 규정이 적용되지 않을 수 있습니다. 이 서식은 5인 이상 사업장 기준입니다.",
        "· 이 파일은 실무 참고용이며 법률 자문이 아닙니다.",
    ]
    for i, t in enumerate(notes):
        note(ws, 22 + i, 5, t, 8.5, SLATE, height=32)
    print_setup(ws, area="A1:E27")
    ws.sheet_properties.tabColor = GOLD
    return ws


def payrate_sheet(wb):
    ws = wb.create_sheet("통상시급")
    widths(ws, {"A": 9, "B": 12, "C": 16, "D": 14, "E": 22, "F": 4, "G": 18, "H": 16, "I": 4})
    title_bar(ws, 5, "통상시급",
              "통상임금을 넣으면 통상시급이 자동 계산됩니다  ·  시급제는 시급×209를 월 통상임금에 넣으세요")
    section(ws, 5, 5, "1. 통상시급 계산기", "월 통상임금 ÷ 209")
    put(ws, "A6:B6", "월 통상임금 (기본급+고정수당)", f=font(9, True, SLATE), a=align("left", indent=1))
    put(ws, "C6", 3400000, f=font(11, True, INK), fmt=MONEY)
    put(ws, "A7:B7", "월 소정근로시간", f=font(9, True, SLATE), a=align("left", indent=1))
    put(ws, "C7", 209, f=font(11, True, INK), fmt="0")
    put(ws, "A8:B8", "통상시급 (자동)", f=font(9, True, SLATE), a=align("left", indent=1), fill=solid(AUTO))
    put(ws, "C8", "=ROUND(C6/C7,0)", f=font(14, True, GOLD_D), fmt=MONEY, fill=solid(AUTO))
    mark_input(ws, "C6:C7")
    for r in (6, 7, 8):
        ws.row_dimensions[r].height = 28
    note(ws, 10, 5, "2. 직원별 통상시급 — 근무기록의 성명을 고르면 여기 값이 자동으로 붙습니다", 10, NAVY)
    table_head(ws, 11, ["사번", "성명", "월 통상임금", "통상시급", "비고"])
    people = PEOPLE
    for i, (no, name, pay, memo) in enumerate(people):
        r = 12 + i
        put(ws, f"A{r}", no, f=font(9.5, True, NAVY))
        put(ws, f"B{r}", name, f=font(9.5, True, INK))
        put(ws, f"C{r}", pay, fmt=MONEY)
        put(ws, f"D{r}", f"=IF($C{r}=\"\",0,ROUND($C{r}/209,0))", f=font(10, True, BLUE), fmt=MONEY)
        put(ws, f"E{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    data_cells(ws, 12, 21, 5, banded=True, height=25)
    for i, (no, name, pay, memo) in enumerate(people):
        r = 12 + i
        put(ws, f"A{r}", no, f=font(9.5, True, NAVY))
        put(ws, f"B{r}", name, f=font(9.5, True, INK))
        put(ws, f"C{r}", pay, fmt=MONEY)
        put(ws, f"D{r}", f"=IF($C{r}=\"\",0,ROUND($C{r}/209,0))", f=font(10, True, BLUE), fmt=MONEY)
        put(ws, f"E{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    mark_input(ws, "A12:C21")
    mark_auto(ws, "D12:D21", MONEY)
    note(ws, 23, 5, "· 통상시급은 원 단위로 반올림했습니다. 회사 규정이 원 미만을 살리면 D열 수식을 ROUND(...,1)로 바꾸세요.", 8.5, SLATE, height=22)
    note(ws, 24, 5, "· 월 통상임금에 상여·식대·연장수당처럼 매달 고정이 아닌 항목은 넣지 않습니다(근로기준법 시행령 제6조).", 8.5, SLATE, height=22)
    print_setup(ws, area="A1:E24")
    ws.sheet_properties.tabColor = NAVY
    return ws


def log_sheet(wb):
    ws = wb.create_sheet("근무기록")
    widths(ws, {"A": 15, "B": 6, "C": 10, "D": 18, "E": 8, "F": 8, "G": 8, "H": 9,
                "I": 8, "J": 10, "K": 12, "L": 20})
    title_bar(ws, 12, "2027년 시간외근무 기록",
              "일자·성명·구분·시작·종료만 적으면 근무시간과 수당이 자동 계산됩니다  ·  휴게는 시간 단위(30분=0.5)")
    note(ws, 5, 12, "구분 = 연장 / 야간 / 연장+야간 / 휴일(8시간 이내) / 휴일(8시간 초과) / 정규(소정 내)  ·  자정을 넘는 근무도 시작·종료만 적으면 됩니다.", 8.5, SLATE, height=20)
    heads = ["일자 (요일)", "월", "성명", "근무 구분", "시작", "종료", "휴게\n(시간)", "근무시간",
             "지급\n배율", "통상시급", "수당", "비고"]
    table_head(ws, 7, heads, height=40, size=9)
    first, last = 8, 207
    for i in range(200):
        r = first + i
        put(ws, f"A{r}", None, fmt=DATE_DOW)
        put(ws, f"B{r}", f'=IF($A{r}="","",MONTH($A{r}))', f=font(9, False, SLATE), fmt="0")
        put(ws, f"C{r}", None)
        put(ws, f"D{r}", None)
        put(ws, f"E{r}", None, fmt="hh:mm")
        put(ws, f"F{r}", None, fmt="hh:mm")
        put(ws, f"G{r}", None, fmt="0.0")
        put(ws, f"H{r}", f'=IF(OR($E{r}="",$F{r}=""),"",ROUND(($F{r}-$E{r}+IF($F{r}<$E{r},1,0))*24-$G{r},2))', f=font(9.5, True, INK), fmt=HOURS)
        put(ws, f"I{r}", f'=IF($D{r}="","",IFERROR(VLOOKUP($D{r},RATE_TABLE,3,FALSE),0))', f=font(9.5, True, PURPLE), fmt="0.0")
        put(ws, f"J{r}", f'=IF($C{r}="","",IFERROR(VLOOKUP($C{r},PAY_TABLE,3,FALSE),0))', f=font(9.5, False, SLATE), fmt=MONEY)
        put(ws, f"K{r}", f'=IF(OR($H{r}="",$J{r}=""),0,ROUND($H{r}*$J{r}*$I{r},0))', f=font(10, True, NAVY), fmt=MONEY)
        put(ws, f"L{r}", None)
    data_cells(ws, first, last, 12, banded=False, height=22)
    for r in range(first, last + 1):
        for c in range(1, 13):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.alignment = align("center")
            if cell.font is None or not cell.font.bold:
                cell.font = font(9)
        ws.row_dimensions[r].height = 22
        ws[f"B{r}"].font = font(9, False, SLATE)
        ws[f"H{r}"].font = font(9.5, True, INK)
        ws[f"I{r}"].font = font(9.5, True, PURPLE)
        ws[f"J{r}"].font = font(9.5, False, SLATE)
        ws[f"K{r}"].font = font(10, True, NAVY)
    mark_input(ws, f"A{first}:G{last}")
    mark_auto(ws, f"H{first}:I{last}")
    mark_input(ws, f"L{first}:L{last}")
    samples = [
        ("2027-01-05", "김민준", "연장", "18:00", "21:00", 0, "월말 결산"),
        ("2027-01-06", "이서연", "야간", "22:00", "06:00", 1, "야간 당직"),
        ("2027-01-09", "박지훈", "휴일(8시간 이내)", "09:00", "15:00", 0, "토요일 매장"),
        ("2027-01-10", "정하늘", "휴일(8시간 초과)", "09:00", "21:00", 1, "재고 실사"),
        ("2027-01-12", "김민준", "연장+야간", "18:00", "23:00", 0, "마감 후 정리"),
        ("2027-01-13", "최수아", "정규(소정 내)", "09:00", "18:00", 1, "정상 근무(지급 없음)"),
        ("2027-01-15", "이서연", "연장", "17:00", "20:00", 0, "거래처 대응"),
        ("2027-01-18", "박지훈", "연장", "18:00", "22:00", 0, "매장 정리"),
        ("2027-01-20", "정하늘", "야간", "22:00", "02:00", 0, "새벽 입고"),
        ("2027-01-22", "김민준", "휴일(8시간 이내)", "10:00", "16:00", 0, "행사 지원"),
        ("2027-01-25", "최수아", "연장", "18:00", "20:00", 0, "재고 정리"),
        ("2027-02-02", "김민준", "연장", "18:00", "21:00", 0, "2월 결산"),
    ]
    for i, (day, name, kind, start, end, break_h, memo) in enumerate(samples):
        r = first + i
        put(ws, f"A{r}", datetime.date.fromisoformat(day), fmt=DATE_DOW)
        put(ws, f"C{r}", name, f=font(9.5, True, INK))
        put(ws, f"D{r}", kind)
        put(ws, f"E{r}", datetime.time.fromisoformat(start), fmt="hh:mm")
        put(ws, f"F{r}", datetime.time.fromisoformat(end), fmt="hh:mm")
        put(ws, f"G{r}", break_h, fmt="0.0")
        put(ws, f"L{r}", memo, f=font(8.5, False, SLATE), a=align("left", indent=1))
    dv = DataValidation(type="list", formula1='"' + ",".join(KINDS) + '"', allow_blank=True,
                        showDropDown=False)
    dv.add(f"D{first}:D{last}")
    ws.add_data_validation(dv)
    ws.conditional_formatting.add(f"H{first}:H{last}", CellIsRule(
        operator="greaterThan", formula=["12"], fill=solid("FBE0DC"),
        font=Font(name="맑은 고딕", color=RED, bold=True)))
    ws.conditional_formatting.add(f"K{first}:K{last}", DataBarRule(
        start_type="num", start_value=0, end_type="max", color=GOLD, showValue=True))
    ws.freeze_panes = "A8"
    print_setup(ws, landscape=True, area=f"A1:L{last}")
    ws.sheet_properties.tabColor = "2F5FA8"
    return ws


def dashboard_sheet(wb):
    ws = wb.create_sheet("대시보드", 0)
    widths(ws, {"A": 12, "B": 11, "C": 11, "D": 11, "E": 11, "F": 14, "G": 3,
                "H": 12, "I": 12, "J": 12, "K": 12})
    title_bar(ws, 11, "시간외근무수당 대시보드",
              "근무기록에 입력하면 월별·직원별 수당이 자동으로 집계됩니다")
    section(ws, 5, 11, "한눈에 보기")
    cards = [
        ("A6:B6", "A7:B7", "총 지급 수당", "=SUM('근무기록'!K8:K207)", MONEY, NAVY, 15),
        ("C6:D6", "C7:D7", "근무 기록", "=COUNT('근무기록'!A8:A207)", '0"건"', SLATE, 15),
        ("E6:F6", "E7:F7", "연장 시간", '=SUMIF(\'근무기록\'!D8:D207,"연장",\'근무기록\'!H8:H207)+SUMIF(\'근무기록\'!D8:D207,"연장+야간",\'근무기록\'!H8:H207)', '0.0"시간"', PURPLE, 13),
        ("H6:I6", "H7:I7", "야간 시간", '=SUMIF(\'근무기록\'!D8:D207,"야간",\'근무기록\'!H8:H207)+SUMIF(\'근무기록\'!D8:D207,"연장+야간",\'근무기록\'!H8:H207)', '0.0"시간"', BLUE, 13),
        ("J6:K6", "J7:K7", "휴일 시간", '=SUMIF(\'근무기록\'!D8:D207,"휴일(8시간 이내)",\'근무기록\'!H8:H207)+SUMIF(\'근무기록\'!D8:D207,"휴일(8시간 초과)",\'근무기록\'!H8:H207)', '0.0"시간"', GREEN, 13),
    ]
    for lab, val, title, formula, fmt, color, size in cards:
        put(ws, lab, title, f=font(9, True, SLATE), a=align("left", "bottom", indent=1),
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
        put(ws, val, formula, f=font(size, True, color), a=align("left", indent=1), fmt=fmt,
            fill=solid(WHITE), border=Border(left=GOLD_SIDE, right=GOLD_SIDE, top=GOLD_SIDE, bottom=GOLD_SIDE))
    ws.row_dimensions[6].height = 28
    ws.row_dimensions[7].height = 30

    section(ws, 9, 11, "직원별 요약", "2027년 누적")
    table_head(ws, 10, ["성명", "연장 시간", "야간 시간", "휴일 시간", "수당 합계"])
    for i, (_, name, _, _) in enumerate(PEOPLE):
        r = 11 + i
        put(ws, f"A{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"B{r}", f'=SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장")+SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장+야간")', fmt=HOURS)
        put(ws, f"C{r}", f'=SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"야간")+SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장+야간")', fmt=HOURS)
        put(ws, f"D{r}", f'=SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"휴일(8시간 이내)")+SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$D$8:$D$207,"휴일(8시간 초과)")', fmt=HOURS)
        put(ws, f"E{r}", f'=SUMIF(\'근무기록\'!$C$8:$C$207,$A{r},\'근무기록\'!$K$8:$K$207)', f=font(10, True, NAVY), fmt=MONEY)
    data_cells(ws, 11, 16, 5, banded=True, height=24)
    for i, (_, name, _, _) in enumerate(PEOPLE):
        r = 11 + i
        put(ws, f"A{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
    put(ws, "A17", "합계", f=font(10, True, WHITE), fill=solid(NAVY))
    for col in ("B", "C", "D", "E"):
        put(ws, f"{col}17", f"=SUM({col}11:{col}16)", f=font(10, True, NAVY), fill=solid(GOLD_BG),
            fmt=MONEY if col == "E" else HOURS)

    section(ws, 19, 11, "월별 수당", "2027년")
    table_head(ws, 20, ["월", "기록 수", "연장 시간", "야간 시간", "수당 합계"])
    for m in range(1, 13):
        r = 20 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"')
        put(ws, f"B{r}", f"=COUNTIF('근무기록'!$B$8:$B$207,$A{r})", fmt="0")
        put(ws, f"C{r}", f'=SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$B$8:$B$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장")+SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$B$8:$B$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장+야간")', fmt=HOURS)
        put(ws, f"D{r}", f'=SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$B$8:$B$207,$A{r},\'근무기록\'!$D$8:$D$207,"야간")+SUMIFS(\'근무기록\'!$H$8:$H$207,\'근무기록\'!$B$8:$B$207,$A{r},\'근무기록\'!$D$8:$D$207,"연장+야간")', fmt=HOURS)
        put(ws, f"E{r}", f"=SUMIF('근무기록'!$B$8:$B$207,$A{r},'근무기록'!$K$8:$K$207)", f=font(9.5, True, NAVY), fmt=MONEY)
    data_cells(ws, 21, 32, 5, banded=True, height=23)
    for m in range(1, 13):
        r = 20 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"', a=align("center"))
        ws[f"E{r}"].font = font(9.5, True, NAVY)
    put(ws, "A33", "합계", f=font(10, True, WHITE), fill=solid(NAVY))
    for col in ("B", "C", "D", "E"):
        put(ws, f"{col}33", f"=SUM({col}21:{col}32)", f=font(10, True, NAVY), fill=solid(GOLD_BG),
            fmt=MONEY if col == "E" else HOURS)

    bar = BarChart()
    bar.type = "bar"
    bar.style = 10
    bar.title = "직원별 수당"
    bar.x_axis.title = "원"
    data = Reference(ws, min_col=5, min_row=10, max_row=16)
    cats = Reference(ws, min_col=1, min_row=11, max_row=16)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.height = 6.4
    bar.width = 15
    bar.series[0].graphicalProperties.solidFill = "1F2A44"
    ws.add_chart(bar, "A36")

    bar2 = BarChart()
    bar2.type = "col"
    bar2.style = 10
    bar2.title = "월별 수당"
    data2 = Reference(ws, min_col=5, min_row=20, max_row=32)
    cats2 = Reference(ws, min_col=1, min_row=21, max_row=32)
    bar2.add_data(data2, titles_from_data=True)
    bar2.set_categories(cats2)
    bar2.height = 6.4
    bar2.width = 15
    bar2.series[0].graphicalProperties.solidFill = "C9A227"
    ws.add_chart(bar2, "H36")

    print_setup(ws, landscape=True, area="A1:K52")
    ws.sheet_properties.tabColor = GOLD
    return ws


def guide_sheet(wb):
    ws = wb.create_sheet("사용 안내")
    widths(ws, {"A": 3, "B": 24, "C": 92})
    title_bar(ws, 3, "사용 안내 · 시간외근무수당 관리대장",
              "매달 근무기록만 쌓으면 대시보드와 직원별 요약이 자동으로 맞춰집니다")
    rows = [
        ("1", "통상시급 확인", "'통상시급' 시트에서 직원별 월 통상임금을 넣습니다. 시급제는 시급×209를 넣으면 통상시급이 시급 그대로 나옵니다."),
        ("2", "근무기록 입력", "일자·성명·구분·시작·종료·휴게를 적습니다. 구분은 드롭다운에서 고르고, 지급 배율과 수당은 자동입니다."),
        ("3", "자정 넘는 근무", "시작 22:00, 종료 06:00처럼 적으면 8시간으로 계산됩니다(휴게는 따로 뺍니다)."),
        ("4", "확인", "근무시간이 12시간을 넘으면 빨갛게 표시됩니다. 연장·야간이 섞인 날은 줄을 나눠 적었는지 확인하세요."),
        ("5", "마감", "대시보드에서 직원별·월별 수당을 확인하고, 급여대장의 연장·야간·휴일 수당 칸에 옮겨 적습니다."),
    ]
    r = 5
    for no, title, body in rows:
        put(ws, f"A{r}", no, f=font(14, True, GOLD), a=align("center"))
        put(ws, f"B{r}", title, f=font(10.5, True, NAVY), a=align("left", "top", indent=1))
        put(ws, f"C{r}", body, f=font(9.5, False, INK), a=align("left", "top", indent=1))
        ws.row_dimensions[r].height = 44
        r += 1
    r += 1
    note(ws, r, 3, "근거 조문", 11, NAVY)
    r += 1
    for t in [
        "· 근로기준법 제56조제1항: 연장근로·야간근로(22:00~06:00)에는 통상임금의 100분의 50 이상을 가산합니다.",
        "· 근로기준법 제56조제2항: 휴일근로는 8시간 이내 100분의 50, 8시간 초과 100분의 100을 가산합니다.",
        "· 근로기준법 제53조제1항: 연장근로는 1주 12시간을 한도로 합니다.",
        "· 근로기준법 시행령 제6조: 통상임금은 정기적·일률적으로 지급하는 임금으로 산정합니다.",
        "· 이 파일은 실무 참고용이며 법률 자문이 아닙니다. 실제 지급 전 노무사 확인을 권합니다.",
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
    log_sheet(wb)
    payrate_sheet(wb)
    base_sheet(wb)
    guide_sheet(wb)
    wb.defined_names.add(DefinedName("RATE_TABLE", attr_text="'기준·안내'!$A$7:$C$12"))
    wb.defined_names.add(DefinedName("PAY_TABLE", attr_text="'통상시급'!$B$12:$D$21"))
    wb.properties.creator = "서식왕"
    wb.properties.lastModifiedBy = "서식왕"
    wb.properties.title = "2027 시간외근무수당 관리대장"
    wb.properties.subject = "서식왕 프리미엄 · 연말 필수 팩"
    wb.properties.description = "연장·야간·휴일 가산 자동계산 — 서식왕이 직접 만든 참고용 자동계산 양식"
    wb.properties.keywords = "서식왕, 프리미엄, 2027, 자동계산, 연장·야간·휴일 가산 자동계산"
    wb.properties.category = "프리미엄·연말 필수"
    path = os.path.join(out_dir, "2027-시간외근무수당-관리대장.xlsx")
    wb.save(path)
    return path
