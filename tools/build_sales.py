#!/usr/bin/env python3
"""영업부·기획비서 서식을 직접 만들어 forms/sales/ 에 넣고, 색인에 add-only 로 붙입니다.

    python3 tools/build_sales.py build            # 파일 생성 + data/sales.json·planning.json
    python3 tools/build_sales.py index            # forms.js·entries.json 에 add-only 반영
    python3 tools/build_sales.py list             # 목록만
    python3 tools/build_sales.py build --only 신규 거래처 개척 보고서

색인은 이 스크립트의 index 명령만 건드립니다. 기존 build_*.py 는 다시 돌리지 않습니다.
다른 작업이 forms.js 를 다시 만든 뒤에도 `index` 만 다시 돌리면 됩니다.
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sales_core import OUT, build_book, build_doc, entry  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODULES = ("sales_specs1", "sales_specs2", "sales_specs3", "sales_specs4",
           "plan_specs1", "plan_specs2")
CATS = ("회사·영업", "회사·기획비서")


def all_specs():
    specs = []
    for mod in MODULES:
        try:
            m = __import__(mod)
        except ImportError:
            continue
        specs.extend(m.specs())
    return specs


def _entries():
    return json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))


def cmd_list(sp):
    for s in sp:
        print("%-18s %-10s %-34s %s" % (s.get("cat", CATS[0]), s["subcat"], s["name"], s["kind"]))
    print("총 %d종 (xlsx %d · docx %d)" % (
        len(sp), sum(1 for s in sp if s["kind"] == "xlsx"),
        sum(1 for s in sp if s["kind"] == "docx")))


def cmd_build(sp, only):
    existing = {e["name"] for e in _entries()}
    seen = set()
    clash = []
    for s in sp:
        if s["name"] in existing:
            clash.append(("기존 색인", s["name"]))
        if s["name"] in seen:
            clash.append(("이 목록", s["name"]))
        seen.add(s["name"])
        if s["slug"] in seen and s["kind"]:
            pass
    if clash:
        for where, name in clash:
            print("이름 중복(%s): %s" % (where, name), file=sys.stderr)
        return 2

    os.makedirs(OUT, exist_ok=True)
    entries = []
    made = 0
    for s in sp:
        if only and s["name"] not in only:
            continue
        if s["kind"] == "xlsx":
            name = s["slug"] + ".xlsx"
            build_book(s, os.path.join(OUT, name))
            files = [(name, s.get("label", "엑셀"))]
        else:
            name = s["slug"] + ".docx"
            build_doc(s, os.path.join(OUT, name))
            files = [(name, s.get("label", "워드(DOCX)"))]
        entries.append(entry(s, files))
        made += 1
        print("  %-34s %s" % (s["name"], name))

    if not only:
        for cat, fn in ((CATS[0], "sales.json"), (CATS[1], "planning.json")):
            sub = [e for e in entries if e["cat"] == cat]
            json.dump(sub, open(os.path.join(ROOT, "data", fn), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
        print("생성 %d종 · data/sales.json · data/planning.json" % made)
    else:
        print("생성 %d종 (--only: 색인 파일은 그대로)" % made)
    return 0


def cmd_index():
    """색인 add-only — 같은 id 는 지우고 새로 넣어 여러 번 돌려도 같아집니다."""
    json_path = os.path.join(ROOT, "data/sales.json")
    plan_path = os.path.join(ROOT, "data/planning.json")
    items = []
    for p in (json_path, plan_path):
        if not os.path.exists(p):
            print("먼저 build 를 실행하세요: " + p, file=sys.stderr)
            return 2
        items.extend(json.load(open(p, encoding="utf-8")))

    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    entries = json.loads(m.group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-14"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^\]]*\]);", src).group(1))
    for cat in reversed(CATS):
        if cat not in cats:
            cats.insert(1, cat)

    ids = {e["id"] for e in items}
    entries = [e for e in entries if e.get("id") not in ids]
    entries.extend(items)

    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {verified} KST\n"
            f'window.DOCUHUB_VERIFIED = "{verified}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(cats, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in entries)
    open(os.path.join(ROOT, "forms.js"), "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(entries, open(os.path.join(ROOT, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # index.html 의 forms.js 캐시 버전 갱신
    idx = os.path.join(ROOT, "index.html")
    html = open(idx, encoding="utf-8").read()
    stamp = time.strftime("%Y%m%d%H%M")
    new = re.sub(r"forms\.js\?v=[0-9A-Za-z]+", "forms.js?v=" + stamp, html)
    if new != html:
        open(idx, "w", encoding="utf-8").write(new)

    # 서비스 워커 캐시 버전 범프
    sw_path = os.path.join(ROOT, "sw.js")
    sw = open(sw_path, encoding="utf-8").read()
    mm = re.search(r"const CACHE = 'seosikwang-v(\d+)';([^\n]*)", sw)
    if mm:
        n = int(mm.group(1)) + 1
        desc = " // v%d: 영업부·기획비서 서식 %d종 추가" % (n, len(items))
        sw = sw.replace(mm.group(0), "const CACHE = 'seosikwang-v%d';%s" % (n, desc))
        open(sw_path, "w", encoding="utf-8").write(sw)

    print(f"색인 {len(entries)}종 (영업·기획비서 {len(items)}종) · 카테고리 {len(cats)}개")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "index", "list"))
    ap.add_argument("--only", action="append", default=[])
    args = ap.parse_args()

    sp = all_specs()
    if args.cmd == "list":
        cmd_list(sp)
        return 0
    if args.cmd == "build":
        return cmd_build(sp, args.only)
    return cmd_index()


if __name__ == "__main__":
    sys.exit(main())
