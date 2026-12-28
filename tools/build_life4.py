#!/usr/bin/env python3
"""생활 밀착 민간·회사 서식 4차 60종(분실·도난·사고·피해 대응, 여가·캠핑·스포츠·동호회, 종교·봉사·비영리 단체, 가족·상속·생활 법률 실무, 디지털·구독·개인정보 관리, 소비자·중고거래·배송 피해 대응)을 만들고 색인에 반영합니다.

    python3 tools/build_life4.py --dry
    python3 tools/build_life4.py
    python3 tools/build_life4.py --only life4-

- files: forms/life4/*.xlsx·docx   (카테고리 `민간·회사` · type `civil`)
- 색인은 add-only (같은 id 는 교체). data/civil.json 은 건드리지 않습니다.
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
OUT = os.path.join(ROOT, "forms/life4")
MODULES = ["life4_specs_a", "life4_specs_b", "life4_specs_c", "life4_specs_d", "life4_specs_e", "life4_specs_f"]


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
    else:
        d = Document(path)
        if len(d.paragraphs) < 4:
            return "문단이 너무 적음"
    return None


def load_specs():
    specs = []
    for m in MODULES:
        specs.extend(list(importlib.import_module(m).SPECS))
    return specs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    args = ap.parse_args()

    specs = load_specs()
    ids = [s["id"] for s in specs]
    dup_ids = {i for i in ids if ids.count(i) > 1}
    if dup_ids:
        print("!! id 중복:", dup_ids)
        return 1
    names = [norm(s["name"]) for s in specs]
    dup_names = {n for n in names if names.count(n) > 1}
    if dup_names:
        print("!! 이름 중복:", dup_names)
        return 1

    old = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    old_names = {}
    for e in old:
        old_names.setdefault(norm(e["name"]), e["id"])
    clash = [(s["name"], old_names[norm(s["name"])]) for s in specs
             if norm(s["name"]) in old_names and old_names[norm(s["name"])] != s["id"]]
    if clash:
        print("!! 기존 색인과 이름이 겹칩니다 (이름을 바꿔 주세요):")
        for name, eid in clash:
            print(f"   {name}  ↔  {eid}")
        return 1
    for s in specs:
        if not s.get("blocks"):
            print("!! 블록 없음:", s["id"])
            return 1
        if not s.get("kw"):
            print("!! 검색어 없음:", s["id"])
            return 1

    print(f"정의 {len(specs)}종 · 기존 색인 {len(old)}종")
    if args.dry:
        from collections import Counter
        print(" ", Counter(s["subcat"] for s in specs))
        print(" ", Counter(s["kind"] for s in specs))
        for s in specs:
            print(f"    {s['kind']:4s} {s['id']:40s} {s.get('layout') or 'auto':9s} {s['name']}")
        return 0

    target = [s for s in specs if not args.only or args.only in s["id"] or args.only in s["name"]]
    os.makedirs(OUT, exist_ok=True)
    entries, problems = [], []
    for s in target:
        path = hrlib.render(s, OUT)
        err = verify(path, s)
        if err:
            problems.append((s["id"], err))
        e = hrlib.entry(s, OUT)
        e["subcat"] = s.get("subcat", "")
        entries.append(e)
    if problems:
        print("!! 검증 실패:")
        for i, e in problems:
            print("   ", i, e)
        return 1
    print(f"파일 {len(target)}개 (xlsx {sum(1 for s in target if s['kind'] == 'xlsx')} · "
          f"docx {sum(1 for s in target if s['kind'] == 'docx')})")
    total, before = merge_index(entries)
    print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
