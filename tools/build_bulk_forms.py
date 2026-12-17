#!/usr/bin/env python3
"""1,000종 확장과 함께 넣는 직접 제작 서식 62종을 만들고 색인에 반영합니다.

    python3 tools/build_bulk_forms.py --dry
    python3 tools/build_bulk_forms.py
    python3 tools/build_bulk_forms.py --only sv-

- 파일: forms/bulk_forms/*.xlsx·docx (hrlib 로 그림 — 문서번호·결재란·머리글·인쇄영역 포함)
- 색인은 add-only. data/civil.json 은 건드리지 않습니다.
"""
import argparse
import importlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import openpyxl  # noqa: E402
from docx import Document  # noqa: E402

import hrlib  # noqa: E402
from build_service import merge_index  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = ["bulk1_specs", "bulk2_specs", "bulk3_specs", "bulk4_specs"]
OUT = os.path.join(ROOT, "forms/bulk_forms")


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/]", "", s).lower()


def verify(path, spec):
    if path.endswith(".xlsx"):
        wb = openpyxl.load_workbook(path)
        ws = wb[wb.sheetnames[0]]
        if ws.max_row < 6:
            return "행이 너무 적음"
        if "작성 안내" not in wb.sheetnames:
            return "작성 안내 시트 없음"
        if not ws.print_area:
            return "인쇄 영역 없음"
        text = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
        if "\ufffd" in text:
            return "깨진 글자 의심"
    else:
        d = Document(path)
        if len(d.paragraphs) < 4:
            return "문단이 너무 적음"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--force", action="store_true", help="이미 색인에 있는 id 도 다시 만듭니다(같은 이름만)")
    args = ap.parse_args()

    specs = []
    for name in MODULES:
        specs += list(importlib.import_module(name).SPECS)

    ids = [s["id"] for s in specs]
    assert len(ids) == len(set(ids)), "id 중복"
    names = [norm(s["name"]) for s in specs]
    assert len(names) == len(set(names)), "이름 중복"

    old = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    old_ids = {e["id"] for e in old}
    old_names = {norm(e["name"]) for e in old}
    old_by_id = {e["id"]: e for e in old}
    clash_id = [i for i in ids if i in old_ids and not args.force]
    clash_name = [s["name"] for s in specs
                  if norm(s["name"]) in old_names and not (args.force and s["id"] in old_ids)]
    if clash_id or clash_name:
        print("!! 기존 색인과 겹침:", clash_id[:5], clash_name[:5])
        return 1

    print(f"정의 {len(specs)}종 · 기존 색인 {len(old)}종")
    if args.dry:
        for s in specs:
            print(f"  {s.get('kind', 'xlsx'):4s} {s['id']:26s} {s['cat']:8s} {s['name']}")
        return 0

    os.makedirs(OUT, exist_ok=True)
    made, problems, entries = [], [], []
    for s in specs:
        if args.only and args.only not in s["id"] and args.only not in s["name"]:
            continue
        path = hrlib.render(s, OUT)
        err = verify(path, s)
        if err:
            problems.append((s["id"], err))
        made.append((s, path))
        e = hrlib.entry(s, OUT)
        if s.get("subcat"):
            e["subcat"] = s["subcat"]
        entries.append(e)

    if problems:
        print("!! 검증 실패:")
        for i, e in problems:
            print("   ", i, e)
        return 1
    print(f"파일 {len(made)}개 (xlsx {sum(1 for s, _ in made if s.get('kind', 'xlsx') == 'xlsx')} · "
          f"docx {sum(1 for s, _ in made if s.get('kind') == 'docx')})")
    total, before = merge_index(entries)
    print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
