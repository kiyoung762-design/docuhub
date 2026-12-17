#!/usr/bin/env python3
"""forms/ 에 만든 자유 양식을 다시 읽어 구조가 깨지지 않았는지 확인합니다.

    python3 tools/verify_forms.py            # 요약 확인
    python3 tools/verify_forms.py --dump     # 셀·문단 내용까지 출력 (레이아웃 점검)
    python3 tools/verify_forms.py --json data/forms-report.json

xlsx  : 시트·병합·셀 값·수식·인쇄 설정 확인, 글자깨짐(대체문자) 검사
docx  : 용지(A4)·여백·문단·표 내용 확인, 글자깨짐 검사
"""
import argparse
import glob
import json
import os
import sys

from openpyxl import load_workbook
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS = os.path.join(ROOT, "forms")
BAD = ("\ufffd",)  # 대체문자(U+FFFD) = 글자 깨짐 신호


def check_xlsx(path, dump):
    wb = load_workbook(path)
    sheet = wb.active
    rows = []
    problem = []
    if sheet.sheet_view.showGridLines:
        problem.append("격자선이 켜져 있음")
    if sheet.page_setup.paperSize != 9:
        problem.append(f"용지가 A4가 아님 ({sheet.page_setup.paperSize})")
    if not sheet.sheet_properties.pageSetUpPr or not sheet.sheet_properties.pageSetUpPr.fitToPage:
        problem.append("페이지 맞춤(fitToPage) 미설정")
    texts = []
    formulas = 0
    for row in sheet.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                formulas += 1
            elif isinstance(c.value, str) and c.value.strip():
                texts.append(c.value)
                for ch in BAD:
                    if ch in c.value:
                        problem.append(f"{c.coordinate} 글자깨짐: {c.value!r}")
            if c.value is not None and c.font and c.font.name != "맑은 고딕":
                problem.append(f"{c.coordinate} 글꼴 다름: {c.font.name}")
    if dump:
        for row in sheet.iter_rows(min_row=1, max_row=sheet.max_row):
            cells = []
            for c in row:
                if c.value is not None and str(c.value).strip():
                    v = str(c.value).replace("\n", " / ")
                    cells.append(f"{c.coordinate}={v}")
            if cells:
                rows.append(" | ".join(cells))
    return {
        "file": os.path.basename(path),
        "kind": "xlsx",
        "sheet": sheet.title,
        "max_row": sheet.max_row,
        "max_col": sheet.max_column,
        "merged": len(sheet.merged_cells.ranges),
        "texts": len(texts),
        "formulas": formulas,
        "print_area": str(sheet.print_area),
        "problems": problem,
        "dump": rows,
    }


def body_order(doc):
    """본문에 놓인 순서대로 문단과 표를 돌려준다."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    out = []
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            out.append(("p", Paragraph(child, doc)))
        elif child.tag == qn("w:tbl"):
            out.append(("t", Table(child, doc)))
    return out


def check_docx(path, dump):
    d = Document(path)
    sec = d.sections[0]
    problem = []
    w = round(sec.page_width.cm, 2)
    h = round(sec.page_height.cm, 2)
    if (w, h) != (21.0, 29.7):
        problem.append(f"용지가 A4가 아님 ({w}x{h}cm)")
    lines = []
    texts = 0

    for kind, obj in body_order(d):
        if kind == "p":
            t = obj.text.strip()
            if not t:
                continue
            texts += 1
            for ch in BAD:
                if ch in t:
                    problem.append(f"문단 글자깨짐: {t!r}")
            if dump:
                lines.append(t)
        else:
            for row in obj.rows:
                cells = [c.text.strip().replace("\n", " / ") for c in row.cells]
                joined = " | ".join(cells).strip(" |")
                if not joined:
                    continue
                texts += sum(1 for c in cells if c)
                for ch in BAD:
                    if ch in joined:
                        problem.append(f"표 글자깨짐: {joined!r}")
                if dump:
                    lines.append(f"[표] {joined}")

    normal = d.styles["Normal"]
    return {
        "file": os.path.basename(path),
        "kind": "docx",
        "page_cm": [w, h],
        "margin_cm": [round(sec.left_margin.cm, 2), round(sec.top_margin.cm, 2)],
        "paragraphs": len(d.paragraphs),
        "tables": len(d.tables),
        "texts": texts,
        "font": normal.font.name,
        "size_pt": normal.font.size.pt if normal.font.size else None,
        "problems": problem,
        "dump": lines,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(FORMS, "*.xlsx")) + glob.glob(os.path.join(FORMS, "*.docx"))
                   + glob.glob(os.path.join(FORMS, "civil", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "civil", "*.docx"))
                   + glob.glob(os.path.join(FORMS, "service", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "service", "*.docx"))
                   + glob.glob(os.path.join(FORMS, "essential", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "essential", "*.docx"))
                   + glob.glob(os.path.join(FORMS, "event", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "event", "*.docx"))
                   + glob.glob(os.path.join(FORMS, "proposal", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "proposal", "*.docx"))
                   + glob.glob(os.path.join(FORMS, "bulk_forms", "*.xlsx"))
                   + glob.glob(os.path.join(FORMS, "bulk_forms", "*.docx")))
    if not files:
        print("forms/ 에 파일이 없습니다. tools/build_forms.py 를 먼저 실행하세요.")
        return 1

    report, bad = [], 0
    for path in files:
        try:
            r = check_xlsx(path, args.dump) if path.endswith(".xlsx") else check_docx(path, args.dump)
        except Exception as e:  # noqa: BLE001
            r = {"file": os.path.basename(path), "problems": [f"열기 실패: {e}"], "dump": []}
        if r["problems"]:
            bad += 1
        report.append(r)

        label = r["file"]
        size = os.path.getsize(path)
        extra = (f"시트={r.get('sheet')} 행={r.get('max_row')} 병합={r.get('merged')} "
                 f"수식={r.get('formulas')}" if r["kind"] == "xlsx" else
                 f"용지={r.get('page_cm')} 문단={r.get('paragraphs')} 표={r.get('tables')}") \
            if r.get("kind") else ""
        print(f"{'OK  ' if not r['problems'] else 'FAIL'} {label:26s} {size:7,d}B  {extra}")
        for p in r["problems"]:
            print(f"      ! {p}")
        if args.dump:
            print("      " + "-" * 60)
            for line in r["dump"]:
                print("      " + line)
            print()

    print(f"\n확인 {len(report)}개 · 문제 {bad}개")
    if args.json:
        os.makedirs(os.path.dirname(os.path.join(ROOT, args.json)), exist_ok=True)
        json.dump(report, open(os.path.join(ROOT, args.json), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("저장:", args.json)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
