#!/usr/bin/env python3
"""서비스부·실생활 서식의 수식이 실제로 맞는지 예시 값으로 계산해 봅니다 (빌드 도구).

    python3 tools/verify_values_service.py            # 표본 계산 + 결과 출력
    python3 tools/verify_values_service.py --png      # 계산값을 채운 사본을 그림으로도 남김

openpyxl 은 수식을 계산하지 않으므로 formulas 엔진으로 계산합니다.
"""
import argparse
import os
import shutil
import sys

import formulas
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import essential_specs  # noqa: E402
import service_specs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = {"svc": "forms/service", "ess": "forms/essential"}
SPECS = {s["id"]: s for s in list(service_specs.SPECS) + list(essential_specs.SPECS)}
TMP = os.path.join(ROOT, "tmp/value-check-service")

# 표본: id, 채울 값(머리글→값, 줄 순서대로), 기대값 (머리글, 줄) 또는 ('합계', 머리글)
CASES = [
    dict(id="svc-extra-work", rows=[{"추가 항목": "배관 연장", "수량": 4, "단가": 15000},
                                    {"추가 항목": "타공", "수량": 2, "단가": 20000}],
         expect=[("금액", 0, 60000), ("금액", 1, 40000), ("합계", "금액", 100000)]),
    dict(id="svc-repair-quote", rows=[{"품명·작업": "실외기 팬모터", "수량": 1, "단가": 85000},
                                      {"품명·작업": "출장비", "수량": 1, "단가": 30000}],
         expect=[("금액", 0, 85000), ("합계", "금액", 115000)]),
    dict(id="svc-quote-standard", rows=[{"품명·작업": "벽걸이 1대", "수량": 2, "단가": 550000},
                                        {"품명·작업": "철거", "수량": 2, "단가": 30000}],
         expect=[("금액", 0, 1100000), ("합계", "금액", 1160000)]),
    dict(id="svc-job-profit", rows=[{"항목": "출동 인건비", "수량": 1.5, "단가": 40000},
                                    {"항목": "부품", "수량": 1, "단가": 20000}],
         expect=[("금액", 0, 60000), ("합계", "금액", 80000)]),
    dict(id="svc-free-paid",
         rows=[{"설치일": 46000, "보증기간(일)": 365, "접수일": 46100, "고장 원인": "부품 불량"},
               {"설치일": 45000, "보증기간(일)": 365, "접수일": 46000, "고장 원인": "부품 불량"},
               {"설치일": 46000, "보증기간(일)": 365, "접수일": 46100, "고장 원인": "사용자 과실"}],
         expect=[("경과일", 0, 100), ("판정", 0, "무상"), ("판정", 1, "유상"), ("판정", 2, "유상")]),
    dict(id="svc-material-calc", rows=[{"자재": "동관", "산출식": "거리×1.15", "계산 수량": 14.2},
                                       {"자재": "전선", "산출식": "거리", "계산 수량": 20}],
         expect=[("발주 수량", 0, 15), ("발주 수량", 1, 20)]),
    dict(id="svc-material-price", rows=[{"자재명": "동관", "규격": "Φ9.52", "매입 단가": 10000, "판매 단가": 13000}],
         expect=[("마진율", 0, 0.3)]),
    dict(id="ess-receipt", rows=[{"품목": "사무용 의자", "수량": 2, "단가": 120000},
                                 {"품목": "배송비", "수량": 1, "단가": 5000}],
         expect=[("금액", 0, 240000), ("합계", "금액", 245000)]),
]


def label_row(ws, label):
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == label:
            return r
    return None


def fill(ws, case):
    """표 머리글을 찾아 예시 값을 넣고, 데이터 첫 줄(들)의 행 번호를 돌려줍니다."""
    heads = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    first = None
    for r in range(1, ws.max_row + 1):
        if "고객" in str(ws.cell(row=r, column=1).value or ""):
            continue
    # 머리글 행: 표의 첫 열 머리글이 case 의 첫 키와 같은 행
    want = list(case["rows"][0].keys())
    for r in range(1, ws.max_row + 1):
        vals = [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
        if all(any(w == v for v in vals) for w in want):
            first = r + 1
            cols = {v: c for c, v in enumerate(vals, start=1) if v}
            break
    if not first:
        raise RuntimeError(f"{case['id']}: 머리글 행을 찾지 못했습니다")
    for i, row in enumerate(case["rows"]):
        for head, val in row.items():
            ws.cell(row=first + i, column=cols[head]).value = val
    return first, cols


def cell_map(solution, sheet):
    """첫 시트(본문)의 셀만 남깁니다 — '작성 안내' 시트와 셀 주소가 겹치기 때문입니다."""
    out = {}
    for key, val in solution.items():
        s = str(key)
        if "!" not in s:
            continue
        head, cell = s.rsplit("!", 1)
        name = head.rsplit("]", 1)[-1].strip("' ")
        if name.upper() != sheet.upper():
            continue
        cell = cell.strip("'")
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
    args = ap.parse_args()
    os.makedirs(TMP, exist_ok=True)
    ok_all = True
    for case in CASES:
        spec = SPECS[case["id"]]
        src = os.path.join(ROOT, FOLDERS[case["id"][:3]], case["id"] + ".xlsx")
        work = os.path.join(TMP, case["id"] + ".xlsx")
        shutil.copy(src, work)

        wb = openpyxl.load_workbook(work)
        ws = wb.active
        first, cols = fill(ws, case)
        wb.save(work)

        xl = formulas.ExcelModel().loads(work).finish()
        values = cell_map(xl.calculate(), ws.title)
        letter = openpyxl.utils.get_column_letter

        print(f"## {spec['name']} ({case['id']})")
        for exp in case["expect"]:
            if exp[0] == "합계":
                col, want = exp[1], exp[2]
                r = label_row(ws, "합계")
                got = values.get(f"{letter(cols[col])}{r}")
            else:
                col, i, want = exp
                got = values.get(f"{letter(cols[col])}{first + i}")
            try:
                good = got not in (None, "") and abs(float(got) - float(want)) < 0.01
            except (TypeError, ValueError):
                good = str(got) == str(want)
            ok_all &= good
            print(f"   {'OK ' if good else 'X  '} {exp}: {got!r}")
        if args.png:
            wb2 = openpyxl.load_workbook(work)
            ws2 = wb2.active
            for row in ws2.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        v = values.get(c.coordinate)
                        if isinstance(v, float) and v.is_integer():
                            v = int(v)
                        if v is not None:
                            c.value = v
            out = os.path.join(TMP, case["id"] + "-values.xlsx")
            wb2.save(out)
    print("\n" + ("전부 일치" if ok_all else "!! 불일치 있음"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
