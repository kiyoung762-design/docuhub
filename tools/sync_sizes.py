#!/usr/bin/env python3
"""서식 파일을 다시 만들었을 때 색인(forms.js · data/entries.json)의 size 를 맞춥니다.

    python3 tools/sync_sizes.py            # 바뀐 크기만 반영
    python3 tools/sync_sizes.py --check    # 확인만

forms.js 와 data/entries.json 을 통째로 다시 쓰지 않고, 해당 url 바로 뒤의
"size" 값만 바꿉니다(다른 작업과의 충돌을 줄이기 위해).
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIVIL = os.path.join(ROOT, "data/civil.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")
FORMS = os.path.join(ROOT, "forms.js")


def sizes():
    out = {}
    for e in json.load(open(CIVIL, encoding="utf-8")):
        for f in e["formats"]:
            path = os.path.join(ROOT, f["url"])
            out[f["url"]] = os.path.getsize(path)
    for name in os.listdir(os.path.join(ROOT, "forms")):
        p = os.path.join(ROOT, "forms", name)
        if os.path.isfile(p):
            out["forms/" + name] = os.path.getsize(p)
    return out


def sync(path, table, dry):
    src = open(path, encoding="utf-8").read()
    changed = 0
    for url, size in table.items():
        pat = re.compile(r'("url":\s*"%s",\s*"size":\s*)(\d+)' % re.escape(url))
        m = pat.search(src)
        if m and m.group(2) != str(size):
            if not dry:
                src = pat.sub(lambda mm: mm.group(1) + str(size), src, count=1)
            changed += 1
    if changed and not dry:
        open(path, "w", encoding="utf-8").write(src)
    print(f"{os.path.basename(path)}: {changed}건 갱신" + (" (확인만)" if dry else ""))
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    table = sizes()
    sync(FORMS, table, args.check)
    sync(ENTRIES, table, args.check)
    return 0


if __name__ == "__main__":
    sys.exit(main())
