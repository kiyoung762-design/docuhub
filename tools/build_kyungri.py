#!/usr/bin/env python3
"""경리부 서식(회사 회계·세무·자금)을 직접 만들어 forms/kyungri/ 에 넣습니다.

    python3 tools/build_kyungri.py              # 전부 생성 + data/kyungri.json
    python3 tools/build_kyungri.py --only 현금출납일계표
    python3 tools/build_kyungri.py --list

색인(forms.js·entries.json)에는 이 스크립트가 직접 쓰지 않습니다.
tools/add_kyungri.py 가 add-only 로 넣습니다(다른 작업이 색인을 다시 만들어도 다시 돌리면 됨).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kyungri_core import OUT, build_book, build_doc, entry  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def all_specs():
    specs = []
    for mod in ("kyungri_specs1", "kyungri_specs2", "kyungri_specs3", "kyungri_specs4"):
        try:
            m = __import__(mod)
        except ImportError:
            continue
        specs.extend(m.specs())
    return specs


def check_names(specs):
    """기존 색인과 이름이 겹치면 만들지 않습니다(중복 서식 방지)."""
    path = os.path.join(ROOT, "data/entries.json")
    existing = set()
    if os.path.exists(path):
        existing = {e["name"] for e in json.load(open(path, encoding="utf-8"))
                    if not str(e.get("id", "")).startswith("kyungri-")}
    seen = {}
    clash = []
    for s in specs:
        if s["name"] in existing:
            clash.append(("기존 색인", s["name"]))
        if s["name"] in seen:
            clash.append(("이 목록 안", s["name"]))
        seen[s["name"]] = 1
        if s["slug"] in seen:
            pass
    return clash


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    specs = all_specs()
    if args.list:
        for s in specs:
            print("%-14s %-34s %s" % (s["subcat"], s["name"], s["kind"]))
        print("총 %d종" % len(specs))
        return

    clash = check_names(specs)
    if clash:
        for where, name in clash:
            print("이름 중복(%s): %s" % (where, name), file=sys.stderr)
        sys.exit(2)

    os.makedirs(OUT, exist_ok=True)
    entries = []
    made = 0
    for s in specs:
        if args.only and s["name"] not in args.only:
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

    out = os.path.join(ROOT, "data/kyungri.json")
    if not args.only:
        json.dump(entries, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("생성 %d종 · 색인 후보 %s" % (made, out))
    else:
        print("생성 %d종 (--only: 색인 파일은 그대로)" % made)


if __name__ == "__main__":
    main()
