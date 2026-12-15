#!/usr/bin/env python3
"""서식왕 「제안서」 시리즈를 만들고 색인에 넣습니다.

    python3 tools/build_proposal.py build        # forms/proposal/ 파일 생성 + data/proposals.json
    python3 tools/build_proposal.py index        # forms.js·data/entries.json 에 add-only 반영
    python3 tools/build_proposal.py list         # 목록만
    python3 tools/build_proposal.py build --only 사업제안서

색인은 여기 index 명령만 건드립니다(같은 id 는 지우고 새로 넣어 여러 번 돌려도 같습니다).
build_sales.py 처럼 다른 build_*.py 를 다시 돌리지 않으며, index.html·sw.js 같은
화면 파일은 이 스크립트가 손대지 않습니다(다른 작업이 진행 중일 수 있음).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from proposal_core import OUT, build_book, build_doc, entry  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODULES = ("proposal_specs1", "proposal_specs2", "proposal_specs3")
DATA = os.path.join(ROOT, "data/proposals.json")


def all_specs():
    specs = []
    for mod in MODULES:
        m = __import__(mod)
        specs.extend(m.specs())
    return specs


def _entries():
    return json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))


def cmd_list(sp):
    for s in sp:
        print("%-9s %-34s %s" % (s["kind"], s["name"], s["slug"]))
    print("총 %d종 (docx %d · xlsx %d)" % (
        len(sp), sum(1 for s in sp if s["kind"] == "docx"),
        sum(1 for s in sp if s["kind"] == "xlsx")))


def cmd_build(sp, only):
    # 이 시리즈를 앞서 넣어 둔 항목(id proposal-*)은 중복 검사에서 빼고 다시 만듭니다
    existing = {e["name"] for e in _entries() if not str(e.get("id", "")).startswith("proposal-")}
    seen = set()
    clash = []
    for s in sp:
        if s["name"] in existing:
            clash.append(("기존 색인", s["name"]))
        if s["name"] in seen:
            clash.append(("이 목록", s["name"]))
        seen.add(s["name"])
    if clash:
        for where, name in clash:
            print("이름 중복(%s): %s" % (where, name), file=sys.stderr)
        return 2

    os.makedirs(OUT, exist_ok=True)
    entries = []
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
        print("  %-9s %-34s %s" % (s["kind"], s["name"], name))

    if not only:
        json.dump(entries, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("생성 %d종 · data/proposals.json" % len(entries))
    else:
        print("생성 %d종 (--only: 색인 파일은 그대로)" % len(entries))
    return 0


def cmd_index():
    if not os.path.exists(DATA):
        print("먼저 build 를 실행하세요: " + DATA, file=sys.stderr)
        return 2
    items = json.load(open(DATA, encoding="utf-8"))

    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    entries = json.loads(re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S).group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-15"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^\]]*\]);", src).group(1))
    for cat in ("민간·회사",):
        if cat not in cats:
            cats.insert(1, cat)

    ids = {e["id"] for e in items}
    names = {e["name"] for e in items}
    keep, dropped = [], 0
    for e in entries:
        if e.get("id") in ids:
            dropped += 1
            continue
        # 같은 이름이 다른 분류에 이미 있으면(중복 서식) 이 시리즈 것을 남깁니다
        if e.get("name") in names and e.get("cat") == "민간·회사" and e.get("subcat") != "제안서":
            dropped += 1
            continue
        keep.append(e)
    entries = keep + items

    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {verified} KST\n"
            f'window.DOCUHUB_VERIFIED = "{verified}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(cats, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in entries)
    open(os.path.join(ROOT, "forms.js"), "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(entries, open(os.path.join(ROOT, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print(f"색인 {len(entries)}종 (제안서 {len(items)}종 · 기존 중복 정리 {dropped}건)")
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
