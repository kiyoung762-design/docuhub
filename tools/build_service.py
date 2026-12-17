#!/usr/bin/env python3
"""서비스부(회사·서비스) 서식과 실생활·실무 필수 서식(민간·회사)을 만들고 색인에 반영합니다.

    python3 tools/build_service.py --dry         # 이름·id 중복만 확인
    python3 tools/build_service.py               # 전부 생성 + 색인 반영
    python3 tools/build_service.py --only svc-   # 이름·id 에 이 글자가 든 것만

- files: forms/service/*.xlsx·docx  (회사·서비스) / forms/essential/*  (민간·회사)
- 색인은 add-only (같은 id 는 교체). data/civil.json 은 건드리지 않습니다.
  (civil.json 은 build_civil2·premium_upgrade 가 관리하는 '민간·회사 171종' 목록입니다)
"""
import argparse
import importlib
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import openpyxl  # noqa: E402
from docx import Document  # noqa: E402

import hrlib  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = [
    ("service_specs", "forms/service", "회사·서비스"),
    ("essential_specs", "forms/essential", "민간·회사"),
]
NEW_CAT = "회사·서비스"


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


def merge_index(entries):
    """forms.js · data/entries.json 에 add-only 로 합치고 카테고리를 추가합니다."""
    forms_path = os.path.join(ROOT, "forms.js")
    src = open(forms_path, encoding="utf-8").read()
    old = json.loads(re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S).group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-14"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^]]*\]);", src).group(1))
    for cat in ("회사·서비스", "제안서·지명원"):
        if cat not in cats:
            at = cats.index("민간·회사") if "민간·회사" in cats else len(cats)
            cats.insert(at, cat)

    ids = {e["id"] for e in entries}
    merged = [e for e in old if e.get("id") not in ids] + entries
    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {verified} KST\n"
            f'window.DOCUHUB_VERIFIED = "{verified}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(cats, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in merged)
    open(forms_path, "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(merged, open(os.path.join(ROOT, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    idx = os.path.join(ROOT, "index.html")
    html = open(idx, encoding="utf-8").read()
    stamp = time.strftime("%Y%m%d%H%M")
    new = re.sub(r"forms\.js\?v=[0-9A-Za-z]+", "forms.js?v=" + stamp, html)
    if new != html:
        open(idx, "w", encoding="utf-8").write(new)
    return len(merged), len(old)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    args = ap.parse_args()

    groups = []
    for mod_name, folder, cat in GROUPS:
        mod = importlib.import_module(mod_name)
        groups.append((mod_name, list(mod.SPECS), os.path.join(ROOT, folder), folder))

    all_specs = [s for _, specs, _, _ in groups for s in specs]
    ids = [s["id"] for s in all_specs]
    dup_ids = {i for i in ids if ids.count(i) > 1}
    if dup_ids:
        print("!! id 중복:", dup_ids)
        return 1
    names = [norm(s["name"]) for s in all_specs]
    dup_names = {n for n in names if names.count(n) > 1}
    if dup_names:
        print("!! 이름 중복:", dup_names)
        return 1

    old = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    old_names = {}
    for e in old:
        old_names.setdefault(norm(e["name"]), e["id"])
    clash = [(s["name"], old_names[norm(s["name"])]) for s in all_specs
             if norm(s["name"]) in old_names and old_names[norm(s["name"])] != s["id"]]
    if clash:
        print("!! 기존 색인과 이름이 겹칩니다 (이름을 바꿔 주세요):")
        for name, eid in clash:
            print(f"   {name}  ↔  {eid}")
        return 1

    for s in all_specs:
        if not s.get("blocks"):
            print(f"!! 블록 없음: {s['id']}")
            return 1
        if not s.get("kw"):
            print(f"!! 검색어 없음: {s['id']}")
            return 1

    print(f"정의 {len(all_specs)}종 · 기존 색인 {len(old)}종")
    if args.dry:
        for name, specs, outdir, folder in groups:
            print(f"  {folder}: {len(specs)}종")
            for s in specs:
                print(f"    {s['kind']:4s} {s['id']:30s} {s['name']}")
        return 0

    made, problems, entries = [], [], []
    for mod_name, specs, outdir, folder in groups:
        target = [s for s in specs
                  if not args.only or args.only in s["name"] or args.only in s["id"]]
        os.makedirs(outdir, exist_ok=True)
        for s in target:
            path = hrlib.render(s, outdir)
            err = verify(path, s)
            if err:
                problems.append((s["id"], err))
            made.append((s, path))
            e = hrlib.entry(s, outdir)
            if s.get("subcat"):
                e["subcat"] = s["subcat"]
            entries.append(e)
        print(f"{folder}: {len(target)}종 생성")
    if problems:
        print("!! 검증 실패:")
        for i, e in problems:
            print("   ", i, e)
        return 1
    print(f"파일 {len(made)}개 (xlsx {sum(1 for s, _ in made if s['kind'] == 'xlsx')} · "
          f"docx {sum(1 for s, _ in made if s['kind'] == 'docx')})")

    total, before = merge_index(entries)
    print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
