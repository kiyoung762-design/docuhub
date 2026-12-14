#!/usr/bin/env python3
"""다시 만든 서식의 수식이 실제로 맞는지 표본 값을 넣어 계산해 봅니다 (빌드 도구).

    python3 tools/verify_premium.py            # 계산 + 결과 표
    python3 tools/verify_premium.py --png      # 계산값을 채운 사본 PNG 도 tmp/ 에

openpyxl 은 수식을 계산하지 않으므로 formulas 엔진으로 계산한 뒤 기대값과 비교합니다.
합계·잔액·판정이 하나라도 틀리면 종료 코드 1.
"""
import argparse
import os
import shutil
import sys

import formulas
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/civil")
TMP = os.path.join(ROOT, "tmp/premium-check")

# file, 머리글 첫 칸, 채울 값(행 dict: 머리글→값), 기대값(머리글 또는 라벨→값)
CASES = [
    dict(file="cash-book", head="일자", skip=1,
         rows=[{"일자": "2026-12-01", "적요": "매출", "수입": 500000},
               {"일자": "2026-12-02", "적요": "소모품", "지출": 120000},
               {"일자": "2026-12-03", "적요": "매출", "수입": 300000, "지출": 50000}],
         prev={"잔액": 100000},          # 전월 이월 줄
         expect={"잔액": [600000, 480000, 730000], "기말 잔액": 730000,
                 "수입 합계": 800000, "지출 합계": 170000}),
    dict(file="payroll-statement", head="지급 항목", start=1,
         labels={"기본급": 3000000, "식대": 200000},
         right={"국민연금": 135000, "소득세": 52000},
         expect={"지급 합계": 3200000, "공제 합계": 187000, "실지급액": 3013000}),
    dict(file="severance-calc", head="구분", start=1,
         labels={"최근 3개월 임금 총액": 9000000, "최근 3개월 상여금": 1500000,
                 "최근 3개월 연차수당": 500000, "재직일수": 1826},
         expect={"3개월 임금 합계": 11000000, "1일 평균임금": 119565,
                 "퇴직금": 17944577, "예상 퇴직금": 17944577}),
    dict(file="stock-ledger", head="품목코드", start=1,
         rows=[{"품목코드": "A-01", "품명": "볼트", "전월 재고": 100, "입고": 50,
                "출고": 30, "실사 수량": 118, "단가": 1000}],
         expect={"재고": [120], "차이": [-2], "재고금액": [120000],
                 "재고금액 합계": 120000}),
    dict(file="fixed-asset-ledger", head="자산번호", start=1,
         rows=[{"자산번호": "FA-01", "자산명": "노트북", "취득가액": 1200000,
                "내용연수": 5, "상각누계액": 480000}],
         expect={"연 감가상각": [240000], "장부가액": [720000],
                 "취득가액 합계": 1200000, "장부가액 합계": 720000}),
    dict(file="expense-voucher", head="계정과목", start=1,
         rows=[{"계정과목": "소모품비", "적요": "원두", "공급가액": 100000, "부가세": 10000}],
         expect={"합계": [110000], "공급가액 합계": 100000,
                 "부가세 합계": 10000, "지출 합계": 110000}),
    dict(file="weekly-report", head="구분", start=1,
         rows=[{"구분": "영업", "업무": "A", "진행 상태": "완료"},
               {"구분": "영업", "업무": "B", "진행 상태": "진행중"},
               {"구분": "총무", "업무": "C", "진행 상태": "완료"}],
         expect={"완료": 2, "진행중": 1}),
    dict(file="quote-request", head="번호", start=1,
         rows=[{"번호": 1, "품명": "A4", "수량": 10}, {"번호": 2, "품명": "볼펜", "수량": 5}],
         expect={"총 수량": 15}),
]


def header_row(ws, head):
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == head:
            return r
    raise RuntimeError(f"머리글 '{head}' 없음")


def find_label(ws, label):
    """라벨이 적힌 (행, 열). 왼쪽 라벨과 오른쪽 라벨(지급/공제 2단) 모두 찾습니다.

    합계 줄은 표 아래에 있으므로 아래에서 위로 찾습니다(입력값과 헷갈리지 않게).
    """
    for r in range(ws.max_row, 0, -1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and v.strip() == label:
                return r, c
    raise RuntimeError(f"'{label}' 줄 없음")


def formula_cell(ws, r, c):
    """라벨 오른쪽에서 수식이 들어 있는 첫 칸."""
    for cc in range(c + 1, ws.max_column + 1):
        v = ws.cell(row=r, column=cc).value
        if isinstance(v, str) and v.startswith("="):
            return cc
    return None


def calc(path):
    xl = formulas.ExcelModel().loads(path).finish()
    out = {}
    for key, val in xl.calculate().items():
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--only", nargs="*", help="서식 파일 이름만 골라 확인")
    args = ap.parse_args()
    os.makedirs(TMP, exist_ok=True)
    bad = 0
    for case in CASES:
        if args.only and case["file"] not in args.only:
            continue
        src = os.path.join(OUT, case["file"] + ".xlsx")
        work = os.path.join(TMP, case["file"] + ".xlsx")
        shutil.copy(src, work)
        wb = openpyxl.load_workbook(work)
        ws = wb.active
        head = header_row(ws, case["head"])
        heads = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=head, column=c).value
            if v:
                heads[str(v)] = c
        first = head + 1
        skip = case.get("skip", 0)          # 표 첫 줄이 '전월 이월' 이면 1
        for i, row in enumerate(case.get("rows", [])):
            for h, v in row.items():
                ws.cell(row=first + skip + i, column=heads[h]).value = v
        for label, v in (case.get("labels") or {}).items():
            r, c = find_label(ws, label)
            ws.cell(row=r, column=c + 1).value = v
        for label, v in (case.get("right") or {}).items():
            r, c = find_label(ws, label)
            ws.cell(row=r, column=c + 1).value = v
        for h, v in (case.get("prev") or {}).items():
            ws.cell(row=first, column=heads[h]).value = v
        wb.save(work)
        vals = calc(work)
        print(case["file"])
        for label, expect in case["expect"].items():
            if isinstance(expect, list):
                got = [vals.get(f"{openpyxl.utils.get_column_letter(heads[label])}{first + skip + i}")
                       for i in range(len(expect))]
                ok = all(g not in (None, "") and abs(float(g) - float(e)) < 1
                         for g, e in zip(got, expect))
            else:
                r, c = find_label(ws, label)
                col = formula_cell(ws, r, c)
                got = vals.get(f"{openpyxl.utils.get_column_letter(col)}{r}") if col else None
                try:
                    ok = abs(float(got) - float(expect)) < 1
                except (TypeError, ValueError):
                    ok = False
            bad += 0 if ok else 1
            print(f"   {'OK ' if ok else 'X  '} {label}: {got} (기대 {expect})")
        errors = [f"{k}={v}" for k, v in vals.items() if isinstance(v, str) and v.startswith("#")]
        if errors:
            bad += 1
            print("   X  수식 오류:", errors[:6])
        if args.png:
            wb2 = openpyxl.load_workbook(work)
            ws2 = wb2.active
            for row in ws2.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        v = vals.get(c.coordinate)
                        c.value = "" if v is None else (int(v) if isinstance(v, float) and v.is_integer() else v)
            filled = os.path.join(TMP, case["file"] + "-값.xlsx")
            wb2.save(filled)
            os.system(f"python3 {os.path.join(ROOT, 'tools/preview_xlsx.py')} "
                      f"{filled} {os.path.join(TMP, case['file'] + '-값.png')} >/dev/null 2>&1")
    print(("모두 통과" if not bad else f"확인 필요 {bad}건"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
