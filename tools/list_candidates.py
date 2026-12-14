#!/usr/bin/env python3
"""후보 목록(data/candidates*.json)에서 검색어로 골라 보여 줍니다 (선별 작업용).

    python3 tools/list_candidates.py 소방               # 제목·법령에 '소방'
    python3 tools/list_candidates.py 소방 --law 소방    # 법령명에만
    python3 tools/list_candidates.py --ordin 소방       # 자치법규 후보에서
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(paths):
    out = {}
    for p in paths:
        for r in json.load(open(os.path.join(ROOT, p), encoding="utf-8")):
            out[r["bylSeq"]] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="+")
    ap.add_argument("--ordin", action="store_true")
    ap.add_argument("--law")
    ap.add_argument("--limit", type=int, default=400)
    ap.add_argument("--used", action="store_true", help="이미 색인에 있는 것도 보기")
    ap.add_argument("--form", action="store_true", help="사람이 실제로 내는 서식류만 (별표·시험·정원 제외)")
    args = ap.parse_args()

    files = ["data/candidates3.json"] if args.ordin else ["data/candidates.json", "data/candidates2.json"]
    rows = load(files)
    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    used = {e["id"].split("-", 1)[1] for e in entries if e.get("type") == "law" and "-" in e["id"]}
    n = 0
    for r in rows.values():
        if not args.used and r["bylSeq"] in used:
            continue
        hay = r["title"] + " " + (r.get("law") or r.get("ordin") or "")
        if not all(w.lower() in hay.lower() for w in args.words):
            continue
        if args.law and args.law not in (r.get("law") or ""):
            continue
        if args.form:
            t = r["title"]
            if not re.search(r"신청서|신고서|신청|허가|인가|등록|확인서|증명서|대장|계약서|동의서|통지서|보고서|정정|변경신고|해지|취소|반납|교부|열람|납부|정산|신고|경정|청구", t):
                continue
            if re.search(r"별표|시험|징계|정원|응시원서|평가기준|처리기준|수수료|과목|배점|기준표|구분표|명부|수첩|증$|\[증\]", t):
                continue
        src = r.get("law") or r.get("ordin")
        print(f"{r['bylSeq']}  {src[:38]:38s} | {r['title'][:90]}")
        n += 1
        if n >= args.limit:
            break
    print(f"\n{n}건")


if __name__ == "__main__":
    sys.exit(main())
