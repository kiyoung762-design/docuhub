#!/usr/bin/env python3
"""건설부 추가 3종(착공계·준공계·현장대리인 신고서) 생성 + 색인 반영.

    python3 tools/build_constr_forms.py --dry
    python3 tools/build_constr_forms.py

- files: forms/geonseol/cs-start-notice.docx · cs-completion-notice.docx · cs-site-manager.docx
- 색인은 add-only (같은 id 는 교체). data/civil.json 은 건드리지 않습니다
  (civil.json 은 build_civil2·premium_upgrade 가 관리하는 '민간·회사' 목록입니다).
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
MODULE = "constr_forms_specs"
FOLDER = "forms/geonseol"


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
        if len(d.tables) < 2:
            return "표가 너무 적음"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    specs = list(importlib.import_module(MODULE).SPECS)
    outdir = os.path.join(ROOT, FOLDER)

    ids = [s["id"] for s in specs]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        print("!! id 중복:", dup)
        return 1
    names = [norm(s["name"]) for s in specs]
    dupn = {n for n in names if names.count(n) > 1}
    if dupn:
        print("!! 이름 중복:", dupn)
        return 1

    old = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    old_names = {}
    for e in old:
        old_names.setdefault(norm(e["name"]), e["id"])
    clash = [(s["name"], old_names[norm(s["name"])]) for s in specs
             if norm(s["name"]) in old_names and old_names[norm(s["name"])] != s["id"]]
    if clash:
        print("!! 기존 색인과 이름이 겹칩니다:")
        for n, i in clash:
            print(f"   {n}  ↔  {i}")
        return 1

    for s in specs:
        if not s.get("blocks") or not s.get("kw"):
            print("!! 블록/검색어 없음:", s["id"])
            return 1

    print(f"정의 {len(specs)}종 · 기존 색인 {len(old)}종")
    if args.dry:
        for s in specs:
            print(f"  {s['kind']:4s} {s['id']:24s} {s['name']}")
        return 0

    os.makedirs(outdir, exist_ok=True)
    entries, problems = [], []
    for s in specs:
        path = hrlib.render(s, outdir)
        err = verify(path, s)
        if err:
            problems.append((s["id"], err))
        entries.append(hrlib.entry(s, outdir))
        print(f"  {os.path.relpath(path, ROOT):44s} {os.path.getsize(path):>7d}B")
    if problems:
        print("!! 검증 실패:")
        for i, e in problems:
            print("   ", i, e)
        return 1

    total, before = merge_index(entries)
    print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
