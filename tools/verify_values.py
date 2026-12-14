#!/usr/bin/env python3
"""만든 xlsx 양식에 예시 값을 넣어 수식이 실제로 맞는지 계산해 봅니다 (빌드 도구, 배포물 아님).

    python3 tools/verify_values.py            # 준비된 표본 전부 계산 + PNG
    python3 tools/verify_values.py --png      # PNG 도 tmp/preview 에 남깁니다

openpyxl 로는 수식이 계산되지 않으므로, formulas 엔진으로 계산한 값을
임시 사본에 채운 뒤 tools/preview_xlsx.py 로 그림을 그립니다.
확인 항목(합계·판정 등)이 기대값과 다르면 종료 코드 1.
"""
import argparse
import json
import os
import shutil
import sys

import formulas
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_civil2 import specs2  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/civil")
TMP = os.path.join(ROOT, "tmp/value-check")

# 표본: 파일, 채울 값(행 dict 는 열 머리글→값), 기대값(셀 또는 라벨→값)
CASES = [
    dict(
        file="staff-shift",
        rows=[
            {"성명": "김사장", "월": "오픈", "화": "미들", "수": "마감", "목": "휴무", "금": "오픈", "토": "미들", "일": "마감"},
            {"성명": "이알바", "월": "마감", "화": "휴무", "수": "오픈", "목": "미들", "금": "마감", "토": "오픈", "일": "휴무"},
            {"성명": "박알바", "월": "미들", "화": "마감", "수": "휴무", "목": "오픈", "금": "미들", "토": "마감", "일": "오픈"},
        ],
        expect={"근무일수": [6, 5, 6], "총 근무일수": 17},
    ),
    dict(
        file="daily-sales-closing",
        col_values=[("결제 수단", "현금", {"금액": 150000}), ("결제 수단", "카드", {"금액": 820000}),
                    ("결제 수단", "간편결제", {"금액": 210000}), ("결제 수단", "상품권", {"금액": 30000}),
                    ("결제 수단", "외상", {"금액": 50000})],
        summary_values={"현금 시재 (직접 입력)": 150000},
        expect={"총매출": 1260000, "현금 매출": 150000, "차액 (시재−현금매출)": 0},
    ),
    dict(
        file="part-time-payroll",
        rows=[{"성명": "이알바", "시급": 10030, "주당 근무시간": 20, "공제액": 0}],
        expect={"주휴수당(주)": 40120, "월 근무 급여": 871607, "월 주휴수당": 174321, "실지급액": 1045928},
    ),
    dict(
        file="process-inspection",
        col_values=[("검사 항목", "두께", {"하한": 9.8, "상한": 10.2, "측정값": 10.0}),
                    ("검사 항목", "두께", {"하한": 9.8, "상한": 10.2, "측정값": 10.5}),
                    ("검사 항목", "두께", {"하한": 9.8, "상한": 10.2, "측정값": 9.7})],
        expect={"합격": 1, "불량": 2},
    ),
    dict(
        file="quote-comparison",
        rows=[{"품명": "A4 용지", "수량": 10, "A사 단가": 1000, "B사 단가": 900, "C사 단가": 1100}],
        expect={"A사 합계": 10000, "B사 합계": 9000, "C사 합계": 11000, "최저 견적": 9000},
    ),
    dict(
        file="recipe-cost",
        rows=[{"재료명": "돈육", "사용량": 100, "단가": 10}, {"재료명": "양념", "사용량": 200, "단가": 5}],
        summary_values={"인건비 (1인분, 직접 입력)": 500, "기타 비용 (포장·소스 등)": 300,
                        "판매가 (직접 입력)": 8000},
        expect={"재료비 합계": 2000, "총원가": 2800, "원가율": 0.35},
    ),
    dict(
        file="trip-expense-settlement",
        rows=[{"구분": "교통비", "금액": 50000}, {"구분": "숙박비", "금액": 80000}],
        summary_values={"가지급금 (직접 입력)": 100000},
        expect={"지출 합계": 130000, "정산액 (지출−가지급)": 30000},
    ),
]


def find_layout(ws, spec):
    """머리글 행과 데이터 첫 행을 찾습니다."""
    head = spec["cols"][0]["h"]
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == head:
            return r
    raise RuntimeError(f"머리글 '{head}' 을 찾지 못했습니다")


def put_values(ws, spec, case, first):
    heads = [c["h"] for c in spec["cols"]]
    nrows = spec.get("rows", 15)
    if case.get("rows"):
        for i, row in enumerate(case["rows"]):
            for head, val in row.items():
                ws.cell(row=first + i, column=heads.index(head) + 1).value = val
    if case.get("col_values"):
        for i, (head, key, vals) in enumerate(case["col_values"]):
            r = first + i
            ws.cell(row=r, column=heads.index(head) + 1).value = key
            for h, v in vals.items():
                ws.cell(row=r, column=heads.index(h) + 1).value = v
    if case.get("summary_values"):
        start = first + nrows
        for r in range(start, ws.max_row + 1):
            label = ws.cell(row=r, column=1).value
            if isinstance(label, str) and label in case["summary_values"]:
                # 라벨이 병합된 줄은 라벨 오른쪽 첫 칸이 계산 칸입니다
                c = 2
                while ws.cell(row=r, column=c).value is None and c < ws.max_column:
                    c += 1
                ws.cell(row=r, column=max(2, c)).value = case["summary_values"][label]


def cell_map(solution):
    """계산 결과를 (시트, 셀) → 값 으로 풀어 둡니다."""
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


def run_case(case, want_png):
    spec = next(s for s in specs2() if s["slug"] == case["file"])
    os.makedirs(TMP, exist_ok=True)
    src = os.path.join(OUT, spec["slug"] + ".xlsx")
    work = os.path.join(TMP, spec["slug"] + ".xlsx")
    shutil.copy(src, work)

    wb = openpyxl.load_workbook(work)
    ws = wb.active
    first = find_layout(ws, spec)
    put_values(ws, spec, case, first + 1)
    wb.save(work)

    xl = formulas.ExcelModel().loads(work).finish()
    values = cell_map(xl.calculate())

    # 기대값 확인
    ok = True
    lines = []
    heads = [c["h"] for c in spec["cols"]]
    for col, expect in case["expect"].items():
        if col in heads:
            idx = heads.index(col) + 1
            exp = expect if isinstance(expect, list) else [expect]
            got = [values.get(f"{openpyxl.utils.get_column_letter(idx)}{first + 1 + i}") for i in range(len(exp))]
            good = all(g not in (None, "") and abs(float(g) - float(e)) < 0.6 for g, e in zip(got, exp))
            ok &= good
            lines.append(f"   {'OK ' if good else 'X  '} {col}: {got} (기대 {expect})")
        else:
            cell = None
            for r in range(first, ws.max_row + 1):
                if ws.cell(row=r, column=1).value == col:
                    cell = r
                    break
            if cell is None:
                ok = False
                lines.append(f"   X   {col}: 줄을 찾지 못함")
                continue
            idx = 2
            while ws.cell(row=cell, column=idx).value is None and idx < ws.max_column:
                idx += 1
            got = values.get(f"{openpyxl.utils.get_column_letter(idx)}{cell}")
            try:
                good = abs(float(got) - float(expect)) < 0.6
            except (TypeError, ValueError):
                good = False
            ok &= good
            lines.append(f"   {'OK ' if good else 'X  '} {col}: {got} (기대 {expect})")

    # 계산값을 셀에 채운 사본을 만들어 그림 확인용으로 남깁니다
    if want_png:
        wb2 = openpyxl.load_workbook(work)
        ws2 = wb2.active
        for row in ws2.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    v = values.get(c.coordinate)
                    if isinstance(v, float) and v.is_integer():
                        v = int(v)
                    c.value = "" if v is None else v
        filled = os.path.join(TMP, spec["slug"] + "-값.xlsx")
        wb2.save(filled)
        png = os.path.join(TMP, spec["slug"] + "-값.png")
        os.system(f"python3 {os.path.join(ROOT, 'tools/preview_xlsx.py')} {filled} {png} >/dev/null 2>&1")

    # 오류값(#VALUE! 등)이 남았는지
    bad = [f"{k}={v}" for k, v in values.items()
           if isinstance(v, str) and v.startswith("#")]
    if bad:
        ok = False
        lines.append("   X   오류값: " + ", ".join(bad[:5]))

    print(f"{'OK  ' if ok else 'FAIL'} {spec['slug']:26s} {spec['name']}")
    for line in lines:
        print(line)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    args = ap.parse_args()
    results = [run_case(c, args.png) for c in CASES]
    print(f"\n표본 {len(results)}종 · 통과 {sum(results)} · 실패 {len(results) - sum(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
