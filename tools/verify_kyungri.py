#!/usr/bin/env python3
"""경리부 서식 검증 — 만든 파일을 다시 읽어 구조·수식을 확인합니다 (빌드 도구, 배포물 아님).

    python3 tools/verify_kyungri.py            # 구조 + 표본 계산
    python3 tools/verify_kyungri.py --png      # 계산 결과를 채운 사본을 PNG 로도 남깁니다
    python3 tools/verify_kyungri.py --struct   # 구조 검사만

xlsx : A4·격자선 끔·맑은 고딕·글자깨짐·수식 개수·인쇄영역, 표본 값을 넣어 합계·잔액·판정 확인
docx : A4·여백·문단·표, 글자깨짐
"""
import argparse
import datetime
import re
import json
import os
import shutil
import sys

import openpyxl
import formulas
from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from docx import Document

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/kyungri")
TMP = os.path.join(ROOT, "tmp/kyungri-check")
BAD = ("\ufffd",)
# 계산식이 원래 없는 서식(신청서·기준표)은 수식 0개가 정상입니다
NO_FORMULA_OK = {"credit-application", "travel-allowance"}


# ---------------------------------------------------------------- 구조 검사
def struct_xlsx(path):
    wb = load_workbook(path)
    problems = []
    formulas_n = 0
    for ws in wb.worksheets:
        if ws.sheet_view.showGridLines:
            problems.append(f"{ws.title}: 격자선 켜짐")
        if ws.page_setup.paperSize != 9:
            problems.append(f"{ws.title}: A4 아님({ws.page_setup.paperSize})")
        if not ws.print_area:
            problems.append(f"{ws.title}: 인쇄영역 없음")
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                if isinstance(c.value, str) and c.value.startswith("="):
                    formulas_n += 1
                if isinstance(c.value, str):
                    for ch in BAD:
                        if ch in c.value:
                            problems.append(f"{ws.title}!{c.coordinate}: 글자깨짐")
                if c.font and c.font.name not in (None, "맑은 고딕"):
                    problems.append(f"{ws.title}!{c.coordinate}: 글꼴 {c.font.name}")
    if formulas_n == 0 and os.path.basename(path)[:-5] not in NO_FORMULA_OK:
        problems.append("수식이 하나도 없음")
    return problems, len(wb.worksheets), formulas_n, wb


def struct_docx(path):
    d = Document(path)
    problems = []
    sec = d.sections[0]
    if abs(sec.page_width.cm - 21.0) > 0.1 or abs(sec.page_height.cm - 29.7) > 0.1:
        problems.append("A4 아님")
    texts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                texts.append(c.text)
    body = "\n".join(texts).strip()
    if len(body) < 60:
        problems.append("내용이 너무 적음")
    for ch in BAD:
        if ch in body:
            problems.append("글자깨짐")
    return problems, len(d.tables), len(body)


# ---------------------------------------------------------------- 표본 계산
def col_of(ws, head_row, head):
    for c in range(1, ws.max_column + 1):
        if ws.cell(row=head_row, column=c).value == head:
            return c
    raise KeyError(head)


def find_header(ws, head):
    """머리글 줄을 찾습니다. 정보 줄에도 같은 글자가 있을 수 있어 칸이 가장 많은 줄을 고릅니다."""
    best, best_n = None, 0
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == head:
            n = sum(1 for c in range(1, ws.max_column + 1) if ws.cell(row=r, column=c).value not in (None, ""))
            if n >= best_n:
                best, best_n = r, n
    if best is None:
        raise KeyError("머리글 " + head)
    return best


def find_row(ws, label):
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == label:
            return r
    raise KeyError("줄 " + label)


def first_value_col(ws, row):
    for c in range(2, ws.max_column + 1):
        cell = ws.cell(row=row, column=c)
        if isinstance(cell, MergedCell):
            continue
        return c
    return 2


def cell_map(solution):
    out = {}
    for key, val in solution.items():
        s = str(key)
        if "!" not in s:
            continue
        cell = s.rsplit("!", 1)[1].strip("'")
        if ":" in cell:
            continue
        v = getattr(val, "value", val)
        try:
            v = v[0][0]
        except Exception:  # noqa: BLE001
            pass
        out[cell] = v
    return out


def close(a, b):
    try:
        return abs(float(a) - float(b)) < 0.6
    except (TypeError, ValueError):
        return a == b


def run_case(case, want_png):
    path = os.path.join(OUT, case["file"] + ".xlsx")
    work = os.path.join(TMP, case["file"] + ".xlsx")
    shutil.copy(path, work)
    wb = openpyxl.load_workbook(work)
    ws = wb[case["sheet"]]
    head_row = find_header(ws, case["head"])

    for label, value in (case.get("pre") or {}).items():
        ws.cell(row=find_row(ws, label), column=first_value_col(ws, find_row(ws, label))).value = value

    if case.get("rows"):
        for i, row in enumerate(case["rows"]):
            for head, value in row.items():
                ws.cell(row=head_row + 1 + i, column=col_of(ws, head_row, head)).value = value
    for label, values in (case.get("row_values") or {}).items():
        r = find_row(ws, label)
        for head, value in values.items():
            ws.cell(row=r, column=col_of(ws, head_row, head)).value = value
    for sheet, addr, value in (case.get("extra") or []):
        wb[sheet][addr].value = value
    for label, value in (case.get("summary_in") or {}).items():
        r = find_row(ws, label.split("|")[-1])
        ws.cell(row=r, column=first_value_col(ws, r)).value = value
    wb.save(work)

    solution = formulas.ExcelModel().loads(work).finish().calculate()
    vals = {}
    for key, val in solution.items():
        s = str(key)
        if "!" not in s:
            continue
        sheet = s.rsplit("!", 1)[0].split("[")[-1].split("]")[-1].strip("'")
        cell = s.rsplit("!", 1)[1].strip("'")
        if ":" in cell:
            continue
        v = getattr(val, "value", val)
        try:
            v = v[0][0]
        except Exception:  # noqa: BLE001
            pass
        vals[(sheet, cell)] = v

    ok = True
    lines = []
    for spec, expected in case["expect"].items():
        sheet, ref = spec.split("!")
        if ref.startswith("@"):
            # @라벨 : 라벨 줄의 첫 값 칸,  @라벨|헤더 : 라벨 줄에서 그 열
            ws2 = wb[sheet]
            label, _, head = ref[1:].partition("|")
            row = find_row(ws2, label)
            if head:
                ref = "%s%d" % (get_column_letter(col_of(ws2, head_row, head)), row)
            else:
                ref = "%s%d" % (get_column_letter(first_value_col(ws2, row)), row)
        else:
            ref = re.sub(r"\{first(\+(\d+))?\}",
                         lambda m: str(head_row + 1 + int(m.group(2) or 0)), ref)
            ref = ref.replace("{h}", str(head_row))
        got = vals.get((sheet, ref))
        good = close(got, expected)
        ok &= good
        lines.append(f"   {'OK ' if good else 'X  '} {spec}: {got!r} (기대 {expected!r})")

    bad = [f"{k}={v}" for k, v in vals.items() if isinstance(v, str) and v.startswith("#")]
    if bad:
        ok = False
        lines.append("   X   오류값: " + ", ".join(bad[:6]))

    print(f"{'OK  ' if ok else 'FAIL'} {case['file']:28s} {case.get('name', '')}")
    for line in lines:
        print(line)

    if want_png:
        wb2 = openpyxl.load_workbook(work)
        for ws2 in wb2.worksheets:
            for row in ws2.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        v = vals.get((ws2.title, c.coordinate))
                        if isinstance(v, float) and v.is_integer():
                            v = int(v)
                        c.value = "" if v is None else v
        filled = os.path.join(TMP, case["file"] + "-값.xlsx")
        wb2.save(filled)
        png = os.path.join(TMP, case["file"] + "-값.png")
        os.system(f"python3 {os.path.join(ROOT, 'tools/preview_xlsx.py')} {filled} {png} "
                  f"--width 1150 --sheet {case.get('png_sheet', 0)} >/dev/null 2>&1")
    return ok


def d(y, m, dd):
    return (datetime.date(y, m, dd) - datetime.date(1899, 12, 30)).days


def cases():
    sev_days = (datetime.date(2025, 12, 31) - datetime.date(2020, 1, 1)).days
    sev_pay = round(100000 * 30 * sev_days / 365)
    return [
        dict(file="cash-daybook", name="현금출납일계표", sheet="일계표", head="일",
             pre={"전일 이월 잔액": 100000},
             rows=[{"수입": 50000, "지출": 20000, "적요": "현금 판매"},
                   {"지출": 30000, "적요": "소모품 구입"}],
             expect={"일계표!H9": 130000, "일계표!H10": 100000,
                     "일계표!F40": 50000, "일계표!G41": 50000, "일계표!H42": 100000}),
        dict(file="bank-book", name="보통예금 입출금 대장", sheet="입출금", head="거래일자",
             pre={"전월 이월 잔액": 500000},
             rows=[{"입금": 200000, "적요": "매출 입금"}, {"출금": 100000, "적요": "임차료"}],
             expect={"입출금!H9": 700000, "입출금!H10": 600000, "입출금!H41": 600000}),
        dict(file="purchase-book", name="매입장(거래처별)", sheet="매입장", head="일자",
             pre={"전월 이월 미지급액": 0},
             rows=[{"공급가액": 1000000, "지급액": 500000, "적요": "원재료"}],
             expect={"매입장!E9": 100000, "매입장!F9": 1100000, "매입장!H9": 600000}),
        dict(file="journal", name="분개장", sheet="분개장", head="일자",
             rows=[{"차변 금액": 100000, "대변 금액": 100000, "적요": "현금 매출"}],
             expect={"분개장!E35": 0, "분개장!E36": "대차 일치"}),
        dict(file="cash-count", name="현금 시재조사표", sheet="시재조사", head="권종",
             rows=[{"수량": 10}, {"수량": 5}],
             summary_in={"장부상 현금 잔액 (직접 입력)": 550000},
             expect={"시재조사!D16": 550000, "시재조사!D18": 0, "시재조사!D19": "일치"}),
        dict(file="vat-summary", name="부가세 매출·매입 집계표", sheet="집계표", head="구분",
             row_values={"과세매출 · 세금계산서 발행": {"공급가액": 1000000},
                         "매입 · 세금계산서 수취": {"공급가액": 400000},
                         "불공제 매입(접대비·비영업용 승용차)": {"공급가액": 100000}},
             expect={"집계표!C8": 100000, "집계표!C13": 100000, "집계표!C18": 40000,
                     "집계표!C20": 30000, "집계표!C24": 70000, "집계표!C22": 100000}),
        dict(file="payroll-detail", name="월별 급여 산출표", sheet="급여산출", head="사번",
             rows=[{"사번": "A001", "성명": "홍길동", "기본급": 3000000, "식대": 200000,
                    "국민연금": 135000, "소득세": 50000}],
             expect={"급여산출!H8": 3200000, "급여산출!O8": 185000, "급여산출!P8": 3015000,
                     "급여산출!P30": 3015000, "급여산출!B31": 1}),
        dict(file="severance-estimate", name="퇴직금 추계표", sheet="퇴직금추계", head="성명",
             rows=[{"성명": "홍길동", "입사일": datetime.date(2020, 1, 1),
                    "퇴사(예정)일": datetime.date(2025, 12, 31),
                    "최근 3개월 급여총액": 9000000}],
             expect={"퇴직금추계!D8": sev_days, "퇴직금추계!F8": 100000,
                     "퇴직금추계!G8": sev_pay}),
        dict(file="bep", name="손익분기점 분석표", sheet="BEP", head="항목",
             rows=[{"금액": 10000000}, {"금액": 6000000}, {"금액": 2000000}, {}, {}, {},
                   {}, {"금액": 1000000}],
             expect={"BEP!B12": 0.6, "BEP!B13": 4000000, "BEP!B14": 0.4,
                     "BEP!B15": 5000000, "BEP!B17": 7500000, "BEP!B18": 0.5}),
        dict(file="trial-balance", name="시산표", sheet="시산표", head="계정과목",
             rows=[{"계정과목": "현금", "차변 합계": 100000, "대변 합계": 0},
                   {"계정과목": "매출", "차변 합계": 0, "대변 합계": 100000}],
             expect={"시산표!D8": 100000, "시산표!E9": 100000, "시산표!B37": 0,
                     "시산표!B38": "대차 일치"}),
        dict(file="pl-monthly", name="월별 손익관리표", sheet="월별 손익", head="월",
             rows=[{"매출액": 5000000, "매출원가": 3000000}],
             expect={"월별 손익!D8": 2000000, "월별 손익!E8": "",
                     "월별 손익!F8": 2000000, "월별 손익!I8": 2000000}),
        dict(file="cashflow-plan", name="자금수지표", sheet="자금수지", head="항목",
             pre={"기초 자금": 0},
             row_values={"매출 수금": {"1월": 3000000}, "매입 대금": {"1월": 1000000}},
             expect={"자금수지!B21": 3000000, "자금수지!B22": 1000000,
                     "자금수지!B23": 2000000, "자금수지!B24": 2000000}),
        dict(file="daily-worker-payroll", name="일용직 급여대장", sheet="일용급여", head="일자",
             rows=[{"일자": datetime.date(2026, 1, 5), "성명": "김일용", "일당": 200000,
                    "근무일수": 1}],
             expect={"일용급여!G8": 200000, "일용급여!H8": 1350, "일용급여!I8": 135,
                     "일용급여!J8": 198515}),
        dict(file="withholding", name="원천세 관리대장", sheet="원천세", head="귀속월",
             rows=[{"지급일": datetime.date(2026, 1, 15), "소득세": 100000}],
             expect={"원천세!G8": 10000, "원천세!H8": 110000, "원천세!I8": d(2026, 2, 10)}),
        dict(file="insurance-settle", name="4대보험 보험료 정산표", sheet="보험료정산",
             head="월", rows=[{"보수월액": 3000000}],
             expect={"보험료정산!H8": 0}),
        dict(file="expense-daily", name="경비일보", sheet="경비일보", head="일자",
             rows=[{"금액": 10000, "지급수단": "현금", "계정과목": "소모품비"},
                   {"금액": 20000, "지급수단": "법인카드", "계정과목": "접대비"}],
             expect={"경비일보!G25": 30000, "경비일보!G26": 10000, "경비일보!G27": 20000}),
        dict(file="account-ledger", name="계정별원장", sheet="계정별원장", head="일자",
             pre={"전기(전월) 이월 잔액": 100000},
             rows=[{"차변": 50000}, {"대변": 20000}],
             expect={"계정별원장!G9": 150000, "계정별원장!G10": 130000}),
        dict(file="receipt-voucher", name="입금표", sheet="입금표", head="구분",
             rows=[{"구분": "차변", "계정과목": "보통예금", "금액": 100000},
                   {"구분": "대변", "계정과목": "외상매출금", "금액": 100000}],
             expect={"입금표!@차변 합계": 100000, "입금표!@대변 합계": 100000, "입금표!@차액 (차변−대변)": 0,
                     "입금표!@확인": "대차 일치"}),
        dict(file="suspense-receipt", name="가수금 관리대장", sheet="가수금", head="일자",
             pre={"전월 이월 잔액": 100000},
             rows=[{"입금액": 50000}, {"상계(정리)액": 30000}],
             expect={"가수금!F{first}": 150000, "가수금!F{first+1}": 120000, "가수금!@잔액": 120000}),
        dict(file="bank-reconcile", name="통장·장부 대사표", sheet="대사표", head="항목",
             rows=[{"금액": 1000000}, {"금액": 900000}, {}, {"금액": 100000}],
             expect={"대사표!@차이 (은행 − 장부)": 100000, "대사표!@조정 후 차이": 0,
                     "대사표!@확인": "일치"}),
        dict(file="customer-sales-collection", name="거래처별 매출·수금", sheet="매출수금",
             head="거래처",
             rows=[{"거래처": "가나상사", "매출(공급가액)": 1000000, "매출(세액)": 100000,
                    "수금(통장)": 500000}],
             expect={"매출수금!J{first}": 600000}),
        dict(file="ar-aging", name="미수금 연령표", sheet="미수금 발생내역", head="거래처",
             rows=[{"거래처": "가나상사", "발생일": datetime.date.today() - datetime.timedelta(days=45),
                    "금액": 100000},
                   {"거래처": "다라상사", "발생일": datetime.date.today() - datetime.timedelta(days=120),
                    "금액": 50000}],
             extra=[("거래처별 요약", "A8", "가나상사"), ("거래처별 요약", "A9", "다라상사")],
             expect={"미수금 발생내역!F{first}": 45, "미수금 발생내역!G{first}": "31~60일",
                     "미수금 발생내역!G{first+1}": "90일 초과",
                     "미수금 발생내역!@90일 초과": 50000, "미수금 발생내역!@31~60일": 100000,
                     "거래처별 요약!B{first}": 100000, "거래처별 요약!D{first}": 100000,
                     "거래처별 요약!F{first+1}": 50000}),
        dict(file="notes-receivable", name="받을어음 관리대장", sheet="받을어음", head="어음번호",
             rows=[{"어음번호": "A-1001", "액면금액": 1000000,
                    "만기일": datetime.date.today() + datetime.timedelta(days=10)}],
             expect={"받을어음!K{first}": 10, "받을어음!@액면금액 계": 1000000, "받을어음!@만기 미도래": 1000000}),
        dict(file="credit-limit", name="여신한도 관리대장", sheet="여신한도", head="거래처",
             rows=[{"거래처": "가나상사", "여신 한도": 1000000, "전월 잔액": 950000}],
             expect={"여신한도!G{first}": 950000, "여신한도!H{first}": 50000, "여신한도!I{first}": "주의"}),
        dict(file="billing-statement", name="대금 청구서", sheet="청구서", head="품목",
             rows=[{"품목": "원자재", "수량": 2, "단가": 500000}],
             expect={"청구서!E{first}": 1000000, "청구서!F{first}": 100000, "청구서!G{first}": 1100000,
                     "청구서!@청구 금액": 1100000}),
        dict(file="fixed-asset-dep", name="고정자산 대장", sheet="고정자산", head="자산번호",
             rows=[{"자산번호": "A-01", "자산명": "복합기", "취득가액": 12000000,
                    "내용연수(년)": 5, "잔존가치": 0, "상각 개월": 12}],
             expect={"고정자산!H{first}": 200000, "고정자산!J{first}": 2400000, "고정자산!K{first}": 9600000}),
        dict(file="asset-disposal", name="불용품 폐기", sheet="불용폐기", head="관리번호",
             rows=[{"관리번호": "A-01", "장부가액": 100000, "처분가액": 30000}],
             expect={"불용폐기!J{first}": -70000}),
        dict(file="asset-count", name="자산 실사표", sheet="자산실사", head="관리번호",
             rows=[{"관리번호": "A-01", "장부 수량": 10, "실사 수량": 8}],
             expect={"자산실사!F{first}": -2, "자산실사!@차이 계": -2}),
        dict(file="supplies-stock", name="소모품 입출고", sheet="소모품", head="일자",
             pre={"이월 재고 수량": 100},
             rows=[{"입고": 50}, {"출고": 30}],
             expect={"소모품!F{first}": 150, "소모품!F{first+1}": 120, "소모품!@현재 재고": 120}),
        dict(file="trip-settlement", name="출장 경비 정산서", sheet="정산서", head="일자",
             rows=[{"금액": 200000, "구분": "교통비"}, {"금액": 100000, "구분": "숙박비"}],
             summary_in={"가지급금 (직접 입력)": 200000},
             expect={"정산서!@지출 합계": 300000, "정산서!@가지급금 (직접 입력)": 200000,
                     "정산서!@정산액 (지출−가지급)": 100000, "정산서!@판정": "추가 지급"}),
        dict(file="trip-advance", name="출장비 가지급·정산", sheet="출장정산", head="지급일",
             rows=[{"지급일": datetime.date(2026, 1, 5), "출장자": "홍길동",
                    "가지급액": 200000, "정산액": 250000}],
             expect={"출장정산!G{first}": 50000, "출장정산!H{first}": "추가 지급"}),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--struct", action="store_true")
    args = ap.parse_args()

    entries = json.load(open(os.path.join(ROOT, "data/kyungri.json"), encoding="utf-8"))
    os.makedirs(TMP, exist_ok=True)
    print("== 구조 검사 (%d종)" % len(entries))
    bad_files = []
    for e in entries:
        f = e["formats"][0]
        path = os.path.join(ROOT, f["url"])
        if f["type"] == "xlsx":
            problems, nsheets, nform, _ = struct_xlsx(path)
            print("  %-34s 시트 %d · 수식 %3d %s" % (e["name"], nsheets, nform,
                                                      "" if not problems else "· 문제 " + "; ".join(problems[:3])))
        else:
            problems, ntables, size = struct_docx(path)
            print("  %-34s 표 %d · 글자 %3d %s" % (e["name"], ntables, size,
                                                   "" if not problems else "· 문제 " + "; ".join(problems[:3])))
        if problems:
            bad_files.append(e["name"])

    if args.struct:
        return 0 if not bad_files else 1

    print("\n== 표본 계산")
    results = [run_case(c, args.png) for c in cases()]
    print("\n구조 문제 %d종 · 표본 %d건 통과 %d · 실패 %d"
          % (len(bad_files), len(results), sum(results), len(results) - sum(results)))
    return 0 if (not bad_files and all(results)) else 1


if __name__ == "__main__":
    sys.exit(main())
