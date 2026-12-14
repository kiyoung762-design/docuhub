#!/usr/bin/env python3
"""⑤ 2027 월간 플래너·업무일지 — forms/premium/2027-월간플래너-업무일지.xlsx"""
import datetime
import os

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Border, Font, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from .common import (AUTO, BLUE, BOX, CREAM, DATE, DATE_DOW, GOLD, GOLD_BG, GOLD_D,
                     GOLD_SIDE, GREEN, INK, INPUT, LINE, MONEY, NAVY, NAVY2, PCT,
                     PURPLE, RED, SLATE, WHITE, align, data_cells, font,
                     mark_input, note, print_setup, put, section, solid, table_head,
                     title_bar, widths)

# 2027년 월력요항(우주항공청, 2026-06-29 발표) 관공서 공휴일
HOLIDAYS = [
    (1, 1, "신정"), (2, 6, "설날 연휴"), (2, 7, "설날"), (2, 8, "설날 연휴"),
    (2, 9, "대체공휴일(설날)"), (3, 1, "삼일절"), (5, 1, "노동절"), (5, 3, "대체공휴일(노동절)"),
    (5, 5, "어린이날"), (5, 13, "부처님오신날"), (6, 6, "현충일"), (7, 17, "제헌절"),
    (7, 19, "대체공휴일(제헌절)"), (8, 15, "광복절"), (8, 16, "대체공휴일(광복절)"),
    (9, 14, "추석 연휴"), (9, 15, "추석"), (9, 16, "추석 연휴"), (10, 3, "개천절"),
    (10, 4, "대체공휴일(개천절)"), (10, 9, "한글날"), (10, 11, "대체공휴일(한글날)"),
    (12, 25, "기독탄신일"), (12, 27, "대체공휴일(기독탄신일)"),
]

SCHEDULES = [
    ("2027-01-04", "09:30", "시무식·연간 목표 공유", "대회의실", "전 직원", "회의", "예정"),
    ("2027-01-15", "14:00", "1분기 예산 확정 회의", "회의실 A", "김민준", "회의", "예정"),
    ("2027-02-08", "10:00", "설 연휴 전 업무 마감", "각 부서", "전 직원", "업무", "예정"),
    ("2027-03-02", "13:00", "신입 온보딩", "교육장", "이서연", "업무", "예정"),
    ("2027-04-06", "", "1분기 실적 마감", "재무팀", "정하늘", "업무", "예정"),
    ("2027-05-04", "15:00", "상반기 채용 계획 회의", "회의실 B", "김민준", "회의", "예정"),
    ("2027-06-30", "", "상반기 결산", "재무팀", "정하늘", "업무", "예정"),
    ("2027-09-13", "11:00", "추석 선물 발송", "물류팀", "한지우", "업무", "예정"),
    ("2027-10-05", "", "2분기~3분기 성과 점검", "대회의실", "전 직원", "회의", "예정"),
    ("2027-12-15", "16:00", "2028년 사업계획 초안", "회의실 A", "김민준", "회의", "예정"),
]

MONTH_NAMES = ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"]


def head_spans(ws, row, spans, height=30):
    """(라벨, 시작열, 끝열) 목록으로 병합 머리글을 그립니다."""
    for label, c1, c2 in spans:
        for c in range(c1, c2 + 1):
            cell = ws.cell(row=row, column=c)
            cell.fill = solid(NAVY)
            cell.border = Border(bottom=GOLD_SIDE,
                                 left=Side(style="thin", color=NAVY2),
                                 right=Side(style="thin", color=NAVY2))
        cell = ws.cell(row=row, column=c1, value=label)
        cell.font = font(9, True, WHITE)
        cell.alignment = align("center")
        if c2 > c1:
            ws.merge_cells(start_row=row, start_column=c1, end_row=row, end_column=c2)
    ws.row_dimensions[row].height = height


def holiday_sheet(wb):
    ws = wb.create_sheet("공휴일")
    widths(ws, {"A": 14, "B": 7, "C": 24, "D": 20})
    title_bar(ws, 4, "2027년 공휴일",
              "2027년 월력요항(우주항공청 발표) 기준  ·  달력에 자동으로 붉게 표시됩니다")
    table_head(ws, 5, ["날짜", "요일", "명칭", "비고"])
    for i, (m, d, name) in enumerate(HOLIDAYS):
        r = 6 + i
        put(ws, f"A{r}", datetime.date(2027, m, d), fmt=DATE)
        put(ws, f"B{r}", f'=TEXT($A{r},"aaa")')
        put(ws, f"C{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"D{r}", "토·일 겹침 대체" if name.startswith("대체") else "", f=font(8.5, False, SLATE))
    data_cells(ws, 6, 29, 4, banded=True, height=23)
    for i, (m, d, name) in enumerate(HOLIDAYS):
        r = 6 + i
        put(ws, f"A{r}", datetime.date(2027, m, d), fmt=DATE)
        put(ws, f"B{r}", f'=TEXT($A{r},"aaa")')
        put(ws, f"C{r}", name, f=font(9.5, True, INK), a=align("left", indent=1))
        put(ws, f"D{r}", "토·일 겹침 대체" if name.startswith("대체") else "", f=font(8.5, False, SLATE))
    note(ws, 31, 4, "· 임시공휴일은 정부가 수시로 지정합니다. 이 목록에 직접 추가하면 달력에 바로 반영됩니다.", 8.5, SLATE, height=22)
    note(ws, 32, 4, "· 출처: 우주항공청 「2027년 월력요항」(2026-06-29 발표), 「관공서의 공휴일에 관한 규정」.", 8.5, SLATE, height=22)
    print_setup(ws, area="A1:D32")
    ws.sheet_properties.tabColor = SLATE
    return ws


def schedule_sheet(wb):
    ws = wb.create_sheet("일정")
    widths(ws, {"A": 6, "B": 13, "C": 6, "D": 8, "E": 30, "F": 14, "G": 10, "H": 9, "I": 9, "J": 20})
    title_bar(ws, 10, "2027년 전체 일정",
              "일자만 적으면 월·요일이 자동  ·  월간 플래너의 '핵심 일정'에 옮겨 적으세요")
    table_head(ws, 5, ["월", "일자", "요일", "시간", "일정", "장소", "담당", "구분", "상태", "메모"])
    first, last = 6, 105
    for i in range(100):
        r = first + i
        put(ws, f"A{r}", f'=IF($B{r}="","",MONTH($B{r}))', f=font(9, True, NAVY), fmt="0")
        put(ws, f"B{r}", None, fmt=DATE)
        put(ws, f"C{r}", f'=IF($B{r}="","",TEXT($B{r},"aaa"))', f=font(9, False, SLATE))
        put(ws, f"D{r}", None, fmt="hh:mm")
        put(ws, f"E{r}", None)
        put(ws, f"F{r}", None)
        put(ws, f"G{r}", None)
        put(ws, f"H{r}", None)
        put(ws, f"I{r}", None)
        put(ws, f"J{r}", None)
    data_cells(ws, first, last, 10, banded=False, height=22)
    for r in range(first, last + 1):
        for c in range(1, 11):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.alignment = align("center")
            cell.font = font(9)
        ws.row_dimensions[r].height = 22
        ws[f"A{r}"].font = font(9, True, NAVY)
        ws[f"C{r}"].font = font(9, False, SLATE)
    for i, (day, time, what, where, who, kind, status) in enumerate(SCHEDULES):
        r = first + i
        put(ws, f"B{r}", datetime.date.fromisoformat(day), fmt=DATE)
        if time:
            put(ws, f"D{r}", datetime.time.fromisoformat(time), fmt="hh:mm")
        put(ws, f"E{r}", what, f=font(9, True, INK), a=align("left", indent=1))
        put(ws, f"F{r}", where)
        put(ws, f"G{r}", who)
        put(ws, f"H{r}", kind)
        put(ws, f"I{r}", status)
    mark_input(ws, f"B{first}:J{last}")
    dv1 = DataValidation(type="list", formula1='"회의,업무,개인,휴가"', allow_blank=True)
    dv2 = DataValidation(type="list", formula1='"예정,완료,취소"', allow_blank=True)
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)
    dv1.add(f"H{first}:H{last}")
    dv2.add(f"I{first}:I{last}")
    ws.conditional_formatting.add(f"I{first}:I{last}", CellIsRule(
        operator="equal", formula=['"완료"'], font=Font(name="맑은 고딕", color="9AA3B2"),
        fill=solid("F0F2F5")))
    ws.conditional_formatting.add(f"I{first}:I{last}", CellIsRule(
        operator="equal", formula=['"취소"'], font=Font(name="맑은 고딕", color=RED, strike=True)))
    ws.freeze_panes = "A6"
    print_setup(ws, landscape=True, area=f"A1:J{last}")
    ws.sheet_properties.tabColor = NAVY
    return ws


def month_sheet(wb, month):
    ws = wb.create_sheet(MONTH_NAMES[month - 1])
    widths(ws, {"A": 12, "B": 12, "C": 12, "D": 12, "E": 12, "F": 12, "G": 12,
                "H": 2, "I": 12, "J": 15, "K": 11, "N": 3})
    title_bar(ws, 11, f"2027년 {month}월 업무 플래너",
              "날짜 칸 아래에 일정을, 오른쪽에 이 달의 목표를 적으세요  ·  공휴일은 자동 표시")
    # 요일 머리글
    days = ["일", "월", "화", "수", "목", "금", "토"]
    for i, d in enumerate(days):
        c = ws.cell(row=5, column=1 + i, value=d)
        c.font = font(9.5, True, WHITE if i not in (0, 6) else WHITE)
        c.fill = solid(NAVY if 0 < i < 6 else ("8E3B46" if i == 0 else "2F5FA8"))
        c.alignment = align("center")
        c.border = Border(bottom=GOLD_SIDE)
    ws.row_dimensions[5].height = 22

    # 날짜·메모 격자 (6주)
    base = "DATE(2027,$N$2,1)-WEEKDAY(DATE(2027,$N$2,1),1)+1"
    for week in range(6):
        drow = 6 + week * 2
        mrow = drow + 1
        for col in range(7):
            off = week * 7 + col
            cell = ws.cell(row=drow, column=1 + col)
            cell.value = f'=IF(MONTH({base}+{off})=$N$2,DAY({base}+{off}),"")'
            cell.font = font(10, True, INK)
            cell.alignment = align("right", "center", indent=1)
            cell.border = Border(left=Side(style="thin", color=LINE), right=Side(style="thin", color=LINE),
                                 top=Side(style="thin", color=LINE), bottom=Side(style="thin", color=LINE))
            memo = ws.cell(row=mrow, column=1 + col)
            memo.border = Border(left=Side(style="thin", color=LINE), right=Side(style="thin", color=LINE),
                                 top=Side(style="thin", color=LINE), bottom=Side(style="thin", color=LINE))
            memo.font = font(8.5, False, INK)
            memo.alignment = align("left", "top")
            memo.fill = solid(WHITE)
            if col == 0:
                cell.fill = solid("FDF3F3")
                memo.fill = solid("FDF3F3")
            elif col == 6:
                cell.fill = solid("F3F7FD")
                memo.fill = solid("F3F7FD")
        ws.row_dimensions[drow].height = 18
        ws.row_dimensions[mrow].height = 38

    # 오늘·공휴일 강조
    rng = "A6:G17"
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=['AND(ISNUMBER(A6),COUNTIF(HOLIDAY_RANGE,A6)>0)'],
        fill=solid("FBE3E1"), font=Font(name="맑은 고딕", size=10, bold=True, color=RED)))
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=['AND(ISNUMBER(A6),A6=TODAY())'],
        border=Border(left=Side(style="medium", color=GOLD), right=Side(style="medium", color=GOLD),
                      top=Side(style="medium", color=GOLD), bottom=Side(style="medium", color=GOLD)),
        font=Font(name="맑은 고딕", size=10, bold=True, color=GOLD_D)))

    # 오른쪽 패널
    put(ws, "I5:K5", "이 달의 목표", f=font(10, True, WHITE), fill=solid(NAVY), a=align("center"))
    goals = ["① ", "② ", "③ "]
    for i, g in enumerate(goals):
        r = 6 + i
        put(ws, f"I{r}:K{r}", g, f=font(9.5, False, INK), a=align("left", indent=1),
            fill=solid(GOLD_BG))
        ws.row_dimensions[r].height = 26
    put(ws, "I10:K10", "이 달의 메모", f=font(10, True, WHITE), fill=solid(NAVY), a=align("center"))
    ws.merge_cells("I11:K16")
    put(ws, "I11", "", f=font(9, False, INK), a=align("left", "top"),
        fill=solid(CREAM))
    for r in range(11, 17):
        for c in range(9, 12):
            ws.cell(row=r, column=c).border = BOX
    put(ws, "I18:K18", "다음 달 준비", f=font(10, True, WHITE), fill=solid(NAVY), a=align("center"))
    ws.merge_cells("I19:K21")
    put(ws, "I19", "", f=font(9, False, INK), a=align("left", "top"), fill=solid(CREAM))
    for r in range(19, 22):
        for c in range(9, 12):
            ws.cell(row=r, column=c).border = BOX

    # 이 달의 핵심 일정
    section(ws, 19, 7, "이 달의 핵심 일정", "일정 → 옮겨 적기")
    head_spans(ws, 20, [("날짜", 1, 1), ("요일", 2, 2), ("일정", 3, 5), ("장소", 6, 6), ("담당", 7, 7)])
    for i in range(10):
        r = 21 + i
        put(ws, f"A{r}", None, fmt=DATE)
        put(ws, f"B{r}", f'=IF($A{r}="","",TEXT($A{r},"aaa"))', f=font(9, False, SLATE))
        put(ws, f"C{r}", None, a=align("left", indent=1), merge_to=f"E{r}")
        put(ws, f"F{r}", None)
        put(ws, f"G{r}", None)
    data_cells(ws, 21, 30, 7, banded=False, height=24)
    for r in range(21, 31):
        for c in range(1, 8):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.font = font(9)
            cell.alignment = align("center")
        ws.row_dimensions[r].height = 24
        ws[f"C{r}"].alignment = align("left", indent=1)
        ws[f"B{r}"].font = font(9, False, SLATE)

    # 업무일지
    section(ws, 32, 7, "업무일지", "하루 5분")
    head_spans(ws, 33, [("날짜", 1, 1), ("요일", 2, 2), ("오늘 한 일", 3, 4), ("내일 할 일", 5, 6), ("메모", 7, 7)])
    for i in range(10):
        r = 34 + i
        put(ws, f"A{r}", None, fmt=DATE)
        put(ws, f"B{r}", f'=IF($A{r}="","",TEXT($A{r},"aaa"))', f=font(9, False, SLATE))
        put(ws, f"C{r}", None, a=align("left", "top"), merge_to=f"D{r}")
        put(ws, f"E{r}", None, a=align("left", "top"), merge_to=f"F{r}")
        put(ws, f"G{r}", None)
    data_cells(ws, 34, 43, 7, banded=True, height=30)
    for r in range(34, 44):
        ws[f"C{r}"].alignment = align("left", "top")
        ws[f"E{r}"].alignment = align("left", "top")
        ws[f"B{r}"].font = font(9, False, SLATE)

    # 월 번호(숨김 열)
    ws["N2"] = month
    ws.column_dimensions["N"].hidden = True
    ws.print_area = "A1:K43"
    print_setup(ws, area="A1:K43", margins=(0.3, 0.3, 0.4, 0.4))
    ws.sheet_properties.tabColor = GOLD if month % 2 else "B8860B"
    return ws


def overview_sheet(wb):
    ws = wb.create_sheet("2027 개요")
    widths(ws, {"A": 12, "B": 10, "C": 9, "D": 9, "E": 9, "F": 9, "G": 9,
                "H": 9, "I": 12, "J": 12, "K": 12})
    title_bar(ws, 11, "2027년 업무 플래너",
              "한 해의 목표를 세우고, 월별 플래너와 업무일지로 이어 가세요")
    section(ws, 5, 11, "올해의 목표", "1월 → 12월")
    for i, g in enumerate(["① ", "② ", "③ "]):
        r = 6 + i
        put(ws, f"A{r}:F{r}", g, f=font(10, False, INK), a=align("left", indent=1), fill=solid(GOLD_BG))
        ws.row_dimensions[r].height = 28
    put(ws, "G6:I6", "올해의 키워드", f=font(9.5, True, NAVY), fill=solid(GOLD_BG), a=align("center"))
    ws.merge_cells("G7:I8")
    put(ws, "G7", "", f=font(13, True, GOLD_D), a=align("center"), fill=solid(CREAM))
    for r in range(7, 9):
        for c in range(7, 10):
            ws.cell(row=r, column=c).border = BOX

    section(ws, 10, 11, "월별 한눈에 보기", "자동 계산")
    head_spans(ws, 11, [("월", 1, 1), ("일수", 2, 2), ("공휴일", 3, 3), ("일정 수", 4, 4),
                        ("이 달의 한 가지", 5, 8), ("상태", 9, 11)])
    for m in range(1, 13):
        r = 11 + m
        put(ws, f"A{r}", m, f=font(9.5, True, NAVY), fmt='0"월"')
        put(ws, f"B{r}", f"=DAY(EOMONTH(DATE(2027,$A{r},1),0))", fmt="0")
        put(ws, f"C{r}", f"=SUMPRODUCT((HOLIDAY_RANGE>=DATE(2027,$A{r},1))*(HOLIDAY_RANGE<=EOMONTH(DATE(2027,$A{r},1),0)))", fmt="0")
        put(ws, f"D{r}", f"=COUNTIFS(일정!$A$6:$A$105,$A{r})", fmt="0")
        put(ws, f"E{r}", None, a=align("left", indent=1), merge_to=f"H{r}")
        put(ws, f"I{r}", None, a=align("center"), merge_to=f"K{r}")
    data_cells(ws, 12, 23, 11, banded=False, height=26)
    for m in range(1, 13):
        r = 11 + m
        for c in range(1, 12):
            cell = ws.cell(row=r, column=c)
            cell.border = BOX
            cell.font = font(9.5)
            cell.alignment = align("center")
        ws.row_dimensions[r].height = 26
        ws[f"A{r}"].font = font(9.5, True, NAVY)
        ws[f"E{r}"].alignment = align("left", indent=1)
    ws.conditional_formatting.add("C12:C23", CellIsRule(
        operator="greaterThan", formula=["0"], fill=solid("FBE3E1"),
        font=Font(name="맑은 고딕", color=RED, bold=True)))

    section(ws, 25, 11, "분기 목표", "3개월 점검")
    head_spans(ws, 26, [("분기", 1, 1), ("핵심 과제", 2, 4), ("성과 지표", 5, 8), ("결과", 9, 11)])
    quarters = [("1분기", "겨울 비수기 매출 방어"), ("2분기", "신규 고객 20곳"), ("3분기", "추석 시즌 운영"), ("4분기", "2028년 준비")]
    for i, (q, task) in enumerate(quarters):
        r = 27 + i
        put(ws, f"A{r}", q, f=font(10, True, NAVY))
        put(ws, f"B{r}", task, a=align("left", indent=1), merge_to=f"D{r}")
        put(ws, f"E{r}", None, a=align("left", indent=1), merge_to=f"H{r}")
        put(ws, f"I{r}", None, a=align("left", indent=1), merge_to=f"K{r}")
    data_cells(ws, 27, 30, 11, banded=True, height=28)
    for i, (q, task) in enumerate(quarters):
        r = 27 + i
        put(ws, f"A{r}", q, f=font(10, True, NAVY))
        ws[f"B{r}"].alignment = align("left", indent=1)

    section(ws, 32, 11, "2027년 긴 연휴", "월력요항 기준")
    head_spans(ws, 33, [("연휴", 1, 1), ("날짜", 2, 3), ("쉬는 날", 4, 4), ("한 줄 계획", 5, 11)])
    holidays_note = [
        ("설 연휴", "2/6(토)~2/9(화)", "4일"),
        ("3·1절", "2/27(토)~3/1(월)", "3일"),
        ("노동절·어린이날", "5/1(토)~5/5(수)", "5일"),
        ("제헌절", "7/17(토)~7/19(월)", "3일"),
        ("광복절", "8/14(토)~8/16(월)", "3일"),
        ("추석", "9/14(화)~9/16(목)", "3일"),
        ("개천절", "10/2(토)~10/4(월)", "3일"),
        ("한글날", "10/9(토)~10/11(월)", "3일"),
        ("성탄절", "12/25(토)~12/27(월)", "3일"),
    ]
    for i, (name, span, days_n) in enumerate(holidays_note):
        r = 34 + i
        put(ws, f"A{r}", name, f=font(9, True, NAVY), a=align("left", indent=1))
        put(ws, f"B{r}", span, f=font(9), merge_to=f"C{r}")
        put(ws, f"D{r}", days_n)
        put(ws, f"E{r}", None, a=align("left", indent=1), merge_to=f"K{r}")
    data_cells(ws, 34, 42, 11, banded=True, height=23)
    for i, (name, span, days_n) in enumerate(holidays_note):
        r = 34 + i
        put(ws, f"A{r}", name, f=font(9, True, NAVY), a=align("left", indent=1))
        ws[f"E{r}"].alignment = align("left", indent=1)
    note(ws, 44, 11, "· 연휴는 토·일요일을 포함해 계산했습니다. 연차를 붙이면 더 길게 쉴 수 있습니다. 임시공휴일은 별도입니다.", 8.5, SLATE, height=22)
    print_setup(ws, landscape=True, area="A1:K45")
    ws.sheet_properties.tabColor = NAVY
    return ws


def guide_sheet(wb):
    ws = wb.create_sheet("사용 안내")
    widths(ws, {"A": 3, "B": 24, "C": 92})
    title_bar(ws, 3, "사용 안내 · 2027 월간 플래너",
              "달력은 자동, 칸만 채우면 됩니다")
    rows = [
        ("1", "2027 개요", "올해 목표 3가지와 분기 목표를 먼저 적습니다. 월별 일수·공휴일·일정 수는 자동입니다."),
        ("2", "일정", "연간 일정을 한곳에 적습니다. 월·요일이 자동으로 붙고, 구분·상태를 고를 수 있습니다."),
        ("3", "월간 플래너", "1월~12월 시트의 날짜 칸 아래에 그날 일정을 적습니다. 공휴일은 붉게, 오늘은 금색 테두리로 표시됩니다."),
        ("4", "핵심 일정·업무일지", "그 달에 꼭 챙길 일정 10개와, 하루 5분 업무일지를 아래에 적습니다."),
        ("5", "인쇄", "월 시트는 A4 한 장으로 인쇄됩니다. 벽에 붙여 두고 손으로 적어도 좋습니다."),
    ]
    r = 5
    for no, title, body in rows:
        put(ws, f"A{r}", no, f=font(14, True, GOLD), a=align("center"))
        put(ws, f"B{r}", title, f=font(10.5, True, NAVY), a=align("left", "top", indent=1))
        put(ws, f"C{r}", body, f=font(9.5, False, INK), a=align("left", "top", indent=1))
        ws.row_dimensions[r].height = 44
        r += 1
    r += 1
    note(ws, r, 3, "알아 두세요", 11, NAVY)
    r += 1
    for t in [
        "· 공휴일은 우주항공청 「2027년 월력요항」(2026-06-29) 기준입니다. 임시공휴일은 '공휴일' 시트에 추가하면 달력에 바로 반영됩니다.",
        "· 날짜 칸의 숫자는 수식입니다. 지우지 말고, 아래 메모 칸에만 일정을 적으세요.",
        "· 이 파일은 업무 기록용이며, 근태·연차 관리는 '2027 연차·휴가 관리대장'을 함께 쓰세요.",
    ]:
        note(ws, r, 3, t, 9, SLATE, height=30)
        r += 1
    print_setup(ws, area=f"A1:C{r}")
    ws.sheet_properties.tabColor = SLATE
    return ws


def build(out_dir):
    wb = Workbook()
    wb.remove(wb.active)
    overview_sheet(wb)
    for m in range(1, 13):
        month_sheet(wb, m)
    schedule_sheet(wb)
    holiday_sheet(wb)
    guide_sheet(wb)
    wb.defined_names.add(DefinedName("HOLIDAY_RANGE", attr_text="공휴일!$A$6:$A$40"))
    wb.properties.creator = "서식왕"
    wb.properties.lastModifiedBy = "서식왕"
    wb.properties.title = "2027 월간 플래너·업무일지"
    wb.properties.subject = "서식왕 프리미엄 · 연말 필수 팩"
    wb.properties.description = "달력·일정·업무일지 — 서식왕이 직접 만든 참고용 자동계산 양식"
    wb.properties.keywords = "서식왕, 프리미엄, 2027, 자동계산, 달력·일정·업무일지"
    wb.properties.category = "프리미엄·연말 필수"
    path = os.path.join(out_dir, "2027-월간플래너-업무일지.xlsx")
    wb.save(path)
    return path
