#!/usr/bin/env python3
"""프리미엄 팩 품질 게이트 — 값·수식·구조를 실제로 계산해 확인합니다.

    python3 tools/verify_premium.py

openpyxl 은 수식을 계산하지 않으므로 formulas 엔진으로 계산한 값과 기대값을
비교합니다. 하나라도 다르면 종료 코드 1. 배포 파일은 건드리지 않습니다.
"""
import os
import sys

import formulas
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/premium")

# (파일, 시트, 셀, 기대값) — 숫자는 ±0.6, 문자열은 정확히
CHECKS = [
    # ① 급여관리
    ("2027-급여관리-프로그램.xlsx", "급여대장", "E7", 3200000),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "F7", 0),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "L7", 3400000),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "M7", 152000),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "N7", 115040),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "O7", 15116),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "P7", 28800),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "S7", 310956),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "T7", 3089044),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "E9", 896808),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "F9", 179362),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "L9", 1176170),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "M9", 51118),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "V12", 0),   # 2026년 퇴사자 → 2027년 지급 없음
    ("2027-급여관리-프로그램.xlsx", "급여대장", "M12", 0),   # 지급 없는 달은 보험료 0
    ("2027-급여관리-프로그램.xlsx", "급여대장", "S12", 0),
    ("2027-급여관리-프로그램.xlsx", "급여대장", "T12", 0),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "A7", 146799564),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "C7", 13390452),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "E7", 133409112),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "G7", 14699544),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "I7", 5),
    ("2027-급여관리-프로그램.xlsx", "대시보드", "C23", 146799564),
    # ② 시간외근무수당
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "H8", 3),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K8", 73206),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "H9", 7),   # 22:00~06:00 휴게 1시간
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K9", 48566),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K10", 92880),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K11", 405262),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K12", 162680),
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K13", 0),  # 정규(소정 내)
    ("2027-시간외근무수당-관리대장.xlsx", "근무기록", "K16", 36842),
    ("2027-시간외근무수당-관리대장.xlsx", "대시보드", "A7", 1194376),
    ("2027-시간외근무수당-관리대장.xlsx", "대시보드", "C7", 12),
    ("2027-시간외근무수당-관리대장.xlsx", "대시보드", "E7", 20),
    ("2027-시간외근무수당-관리대장.xlsx", "대시보드", "H7", 16),
    ("2027-시간외근무수당-관리대장.xlsx", "대시보드", "J7", 23),
    # ③ 연차
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "F7", 6),
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "H7", 17),
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "M7", 14),
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "H8", 16),
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "M8", 13.5),
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "H13", 9),   # 2027-03-02 입사 → 9일
    ("2027-연차휴가-관리대장.xlsx", "직원별연차", "H14", 3),   # 2027-09-01 입사 → 3일
    ("2027-연차휴가-관리대장.xlsx", "대시보드", "A7", 109),
    ("2027-연차휴가-관리대장.xlsx", "대시보드", "C7", 12.25),
    ("2027-연차휴가-관리대장.xlsx", "대시보드", "E7", 96.75),
    ("2027-연차휴가-관리대장.xlsx", "대시보드", "J7", 1),
    # ④ 인사평가
    ("2027-인사평가-관리프로그램.xlsx", "종합", "J8", 87.2),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "K8", "A"),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "J11", 96),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "K11", "S"),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "J14", 60),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "K14", "C"),
    ("2027-인사평가-관리프로그램.xlsx", "종합", "J18", 75.7),
    ("2027-인사평가-관리프로그램.xlsx", "대시보드", "A7", 8),
    ("2027-인사평가-관리프로그램.xlsx", "대시보드", "C7", 75.7),
    ("2027-인사평가-관리프로그램.xlsx", "대시보드", "H7", 0.375),
    # ⑤ 플래너 (2027년 달력)
    ("2027-월간플래너-업무일지.xlsx", "1월", "F6", 1),    # 2027-01-01 금요일
    ("2027-월간플래너-업무일지.xlsx", "1월", "A16", 31),
    ("2027-월간플래너-업무일지.xlsx", "2월", "B6", 1),    # 2027-02-01 월요일
    ("2027-월간플래너-업무일지.xlsx", "12월", "D6", 1),   # 2027-12-01 수요일
    ("2027-월간플래너-업무일지.xlsx", "2027 개요", "B12", 31),
    ("2027-월간플래너-업무일지.xlsx", "2027 개요", "C12", 1),
    ("2027-월간플래너-업무일지.xlsx", "2027 개요", "C13", 4),   # 설 연휴 4일
    ("2027-월간플래너-업무일지.xlsx", "2027 개요", "B20", 30),  # 9월
    ("2027-월간플래너-업무일지.xlsx", "2027 개요", "C20", 3),   # 추석 연휴 3일
]


def cell_map(path):
    xl = formulas.ExcelModel().loads(path).finish()
    out = {}
    for key, val in xl.calculate().items():
        s = str(key)
        if "!" not in s:
            continue
        book, rest = s.split("]", 1) if "]" in s else ("", s)
        sheet, cell = rest.rsplit("!", 1)
        sheet = sheet.strip("'")
        cell = cell.strip("'")
        if ":" in cell:
            continue
        v = getattr(val, "value", val)
        try:
            v = v[0][0]
        except Exception:  # noqa: BLE001
            pass
        out[(sheet, cell)] = v
    return out


def main():
    results = []
    cache = {}
    for fname, sheet, cell, expect in CHECKS:
        path = os.path.join(OUT, fname)
        if fname not in cache:
            cache[fname] = cell_map(path)
        got = cache[fname].get((sheet, cell))
        if isinstance(expect, str):
            ok = str(got) == expect
        else:
            try:
                ok = got is not None and abs(float(got) - float(expect)) < 0.6
            except (TypeError, ValueError):
                ok = False
        results.append(ok)
        print(f"{'OK  ' if ok else 'FAIL'} {fname:34s} {sheet}!{cell:5s} = {got!r}  (기대 {expect!r})")

    # 오류값 점검
    for fname in cache:
        bad = [(k, v) for k, v in cache[fname].items()
               if isinstance(v, str) and v.startswith("#")]
        if bad:
            results.append(False)
            print(f"FAIL {fname}: 오류값 {bad[:5]}")
        else:
            print(f"OK   {fname}: #N/A·#VALUE! 없음")

    # 정의된 이름
    names = {
        "2027-급여관리-프로그램.xlsx": ["NP_RATE", "HI_RATE", "LTC_RATE", "EI_RATE", "WEEKS", "BASE_DATE"],
        "2027-시간외근무수당-관리대장.xlsx": ["RATE_TABLE", "PAY_TABLE"],
        "2027-연차휴가-관리대장.xlsx": ["LEAVE_DATE", "LEAVE_TYPE"],
        "2027-인사평가-관리프로그램.xlsx": ["SELF_W", "BOSS_W", "GRADE_TABLE"],
        "2027-월간플래너-업무일지.xlsx": ["HOLIDAY_RANGE"],
    }
    for fname, wants in names.items():
        wb = openpyxl.load_workbook(os.path.join(OUT, fname))
        have = set(wb.defined_names.keys())
        missing = [w for w in wants if w not in have]
        results.append(not missing)
        print(f"{'OK  ' if not missing else 'FAIL'} {fname}: 이름 정의 {len(wants) - len(missing)}/{len(wants)}")

    # 사업계획서 구조
    from docx import Document
    doc = Document(os.path.join(OUT, "2027-신년도-사업계획서.docx"))
    heads = [p.text for p in doc.paragraphs if p.style.name == "Heading 1"]
    want_heads = ["사업 개요", "결산", "시장", "핵심 전략", "로드맵", "예산", "리스크", "부록"]
    missing = [w for w in want_heads if not any(w in h for h in heads)]
    results.append(not missing and len(doc.tables) >= 8)
    print(f"{'OK  ' if not missing else 'FAIL'} 2027-신년도-사업계획서.docx: 제목 {len(heads)}개, 표 {len(doc.tables)}개, 빠진 제목 {missing}")
    budget = None
    for t in doc.tables:
        cells = [c.text.strip() for r in t.rows for c in r.cells]
        if "인건비" in cells and "합계" in cells:
            budget = t
            break
    if budget:
        rows = {r.cells[0].text.strip(): r.cells[1].text.strip() for r in budget.rows}
        total = rows.get("합계")
        ok = total == "240,000,000"
        results.append(ok)
        print(f"{'OK  ' if ok else 'FAIL'} 사업계획서 예산 합계 = {total} (기대 240,000,000)")
    else:
        results.append(False)
        print("FAIL 사업계획서 예산 표를 찾지 못함")

    print(f"\n점검 {len(results)}항목 · 통과 {sum(results)} · 실패 {len(results) - sum(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
