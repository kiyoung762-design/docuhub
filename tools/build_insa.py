#!/usr/bin/env python3
"""부서 서식 대량 제작 실행기.

    python3 tools/build_insa.py            # 인사부 94종 생성 + 색인 반영
    python3 tools/build_insa.py --dry      # 목록·중복만 확인

부서별 실행 파일(build_chongmu.py 등)이 이 스크립트를 부릅니다.
기존 build_*.py 는 다시 돌리지 않습니다. 색인은 add-only 이고 같은 id 는 교체합니다.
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = {
    "insa": ("insa_specs", "forms/insa", "회사·인사"),
    "chongmu": ("chongmu_specs", "forms/chongmu", "회사·총무"),
    "gwalli": ("gwalli_specs", "forms/gwalli", "회사·관리"),
    "geonseol": ("geonseol_specs", "forms/geonseol", "회사·건설"),
    "jaje": ("jaje_specs", "forms/jaje", "회사·자재생산"),
    "gumae": ("gumae_specs", "forms/gumae", "회사·구매"),
    "gyeongyeong": ("gyeongyeong_specs", "forms/gyeongyeong", "회사·경영"),
    "pumjil": ("pumjil_specs", "forms/pumjil", "회사·품질관리"),
    "gaebal": ("gaebal_specs", "forms/gaebal", "회사·개발"),
    "muyeok": ("muyeok_specs", "forms/muyeok", "회사·무역"),
    "giup": ("giup_specs", "forms/giup", "회사·기업일반"),
}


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", nargs="?", default="insa", choices=sorted(MODULES))
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--no-index", action="store_true")
    args = ap.parse_args()

    mod_name, folder, cat = MODULES[args.part]
    mod = importlib.import_module(mod_name)
    specs = list(mod.SPECS)
    outdir = os.path.join(ROOT, folder)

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

    entries_path = os.path.join(ROOT, "data/entries.json")
    old = json.load(open(entries_path, encoding="utf-8")) if os.path.isfile(entries_path) else []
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
            print(f"!! 블록 없음: {s['id']}")
            return 1
        if not s.get("kw"):
            print(f"!! 검색어 없음: {s['id']}")
            return 1

    target = [s for s in specs if not args.only or args.only in s["name"] or args.only in s["id"]]
    print(f"{args.part}: 정의 {len(specs)}종 · 생성 {len(target)}종 · 기존 색인 {len(old)}종")

    if args.dry:
        for s in target:
            print(f"  {s['kind']:4s} {s['id']:34s} {s['name']}")
        return 0

    os.makedirs(outdir, exist_ok=True)
    made, problems = [], []
    for s in target:
        path = hrlib.render(s, outdir)
        err = verify(path, s)
        if err:
            problems.append((s["id"], err))
        made.append((s, path))
    if problems:
        print("!! 검증 실패:")
        for i, e in problems:
            print("   ", i, e)
        return 1

    print(f"파일 {len(made)}개 생성 (xlsx {sum(1 for s, _ in made if s['kind'] == 'xlsx')} · "
          f"docx {sum(1 for s, _ in made if s['kind'] == 'docx')})")

    if args.no_index or args.only:
        return 0

    entries = [hrlib.entry(s, outdir) for s in specs]
    total, cats, before = hrlib.write_index(entries, cat)
    print(f"색인 반영: {before}종 → {total}종 (카테고리 {cats}개, '{cat}')")
    return 0


if __name__ == "__main__":
    sys.exit(main())
