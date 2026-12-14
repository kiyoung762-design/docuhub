#!/usr/bin/env python3
"""기존 '민간·회사' 서식 171종을 실무 수준으로 다시 만듭니다 (배포 도구).

    python3 tools/premium_upgrade.py --list        # 보강 내역 확인
    python3 tools/premium_upgrade.py               # forms/civil/ 전체 다시 쓰기
    python3 tools/premium_upgrade.py --only cash-book payroll-statement

- 파일 이름·서식 id 는 그대로 두고 내용만 교체합니다(받아 둔 링크 보호).
- 기존 서식 정의(build_civil.py · build_civil2.py · build_corp_docs.py)를 그대로 읽어
  문서번호·보존연한·결재란·작성요령을 더하고, premium_notes.STRUCT 에 적힌 서식은
  칸·수식까지 다시 짭니다.
- data/civil.json 의 size 를 새 파일 기준으로 갱신합니다(id/name/kw 는 유지).
"""
import argparse
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_civil import specs as specs1  # noqa: E402
from build_civil2 import specs2  # noqa: E402
from build_corp_docs import specs as specs3  # noqa: E402
import premium_dsl as P  # noqa: E402
from premium_notes import GUIDE, STRUCT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/civil")
CIVIL = os.path.join(ROOT, "data/civil.json")


def load_specs():
    seen = {}
    for group in (specs1(), specs2(), specs3()):
        for s in group:
            seen.setdefault(s["slug"], s)
    return list(seen.values())


def prepare(s):
    spec = dict(s)
    spec.update(STRUCT.get(s["slug"], {}))
    guide = GUIDE.get(s["slug"])
    if guide:
        spec["guide"] = guide
    return spec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    specs = load_specs()
    todo = [s for s in specs if not args.only or s["slug"] in args.only]
    if args.list:
        for s in todo:
            mark = "STRUCT" if s["slug"] in STRUCT else ("guide" if s["slug"] in GUIDE else "-")
            print(f"{s['slug']:32s} {s['name']:22s} {s['kind']:5s} {mark}")
        print(f"{len(todo)}종 · 칸 재설계 {len(STRUCT)}종 · 작성요령 {len(GUIDE)}종")
        return 0

    old = {e["id"][len("civil-"):]: e for e in json.load(open(CIVIL, encoding="utf-8"))}
    missing = []
    for s in todo:
        spec = prepare(s)
        ext = "xlsx" if spec["kind"] == "xlsx" else "docx"
        fname = f"{s['slug']}.{ext}"
        path = os.path.join(OUT, fname)
        if s.get("builder") and spec["kind"] == "docx":
            # 정관·의사록처럼 자체 그리기 함수로 만든 문서는 본문을 그대로 두고
            # 문서번호만 맨 위에 덧붙입니다(본문 서식이 이미 법령 구조를 따름).
            s["builder"](spec, path)
            import premium_post
            premium_post.add_header(path, spec)
        else:
            P.BUILDERS[spec["kind"]](spec, path)
        if s["slug"] not in GUIDE:
            missing.append(s["slug"])
        print(f"{os.path.getsize(path):8,d}  forms/civil/{fname}")

    if not args.only:
        entries = []
        for s in specs:
            e = dict(old.get(s["slug"], {}))
            ext = "xlsx" if s["kind"] == "xlsx" else "docx"
            fname = f"{s['slug']}.{ext}"
            path = os.path.join(OUT, fname)
            e.setdefault("id", "civil-" + s["slug"])
            e.setdefault("name", s["name"])
            e.setdefault("cat", "민간·회사")
            e.setdefault("subcat", s.get("subcat"))
            e.setdefault("agency", "서식왕 자체 양식")
            e.setdefault("source", "서식왕 (직접 제작)")
            e.setdefault("basis", "법정 서식 아님 · 회사·직장 관용 양식")
            e.setdefault("type", "civil")
            e["note"] = (STRUCT.get(s["slug"], {}).get("note") if isinstance(STRUCT.get(s["slug"]), dict) else None) or e.get("note") or s.get("note")
            fm = (e.get("formats") or [{}])[0]
            fm.update(dict(type=s["kind"], url=f"forms/civil/{fname}",
                           size=os.path.getsize(path), filename=fname,
                           label="엑셀" if s["kind"] == "xlsx" else "워드"))
            e["formats"] = [fm]
            entries.append(e)
        # 이 스크립트가 모르는 항목(다른 작업이 만든 서식)은 지우지 않고 그대로 둡니다.
        known = {e["id"] for e in entries}
        for eid, e in old.items():
            if "civil-" + eid not in known:
                entries.append(e)
        json.dump(entries, open(CIVIL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{len(entries)}종 → data/civil.json")
    if missing:
        print("작성요령 없음:", ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
