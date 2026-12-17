#!/usr/bin/env python3
"""법제처 별표·서식 검색을 여러 쪽(pg)까지 훑어 후보를 더 모읍니다.

    python3 tools/harvest_paged.py --mode law --pages 6 --out data/candidates4.json
    python3 tools/harvest_paged.py --mode ordin --pages 4 --out data/candidates5.json

harvest_law_forms.py / harvest_ordin_forms.py 는 1쪽(150건)만 읽습니다.
이 도구는 같은 검색을 pg 1..N 으로 이어 읽고, 기존 후보 파일(candidates.json,
candidates3.json)과 겹치는 bylSeq 는 버립니다. 결과는 검증 전 후보입니다.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harvest_law_forms as HL  # noqa: E402
import harvest_ordin_forms as HO  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LAW_QUERIES = [
    "신청서", "확인서", "증명서", "신고서", "계약서", "동의서", "위임장", "청구서",
    "요청서", "점검", "검사", "정산", "명세", "허가", "등록", "승인", "신청", "신고",
]
ORDIN_QUERIES = [
    "신청서", "확인서", "증명서", "신고서", "동의서", "허가", "등록", "점검",
]


def load_seqs(*paths):
    seen = set()
    for p in paths:
        full = os.path.join(ROOT, p)
        if not os.path.isfile(full):
            continue
        for r in json.load(open(full, encoding="utf-8")):
            seen.add(str(r.get("bylSeq")))
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("law", "ordin"), default="law")
    ap.add_argument("--query", action="append")
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    out_path = args.out or ("data/candidates4.json" if args.mode == "law" else "data/candidates5.json")
    old = load_seqs("data/candidates.json", "data/candidates3.json", out_path)
    saved = []
    if os.path.isfile(os.path.join(ROOT, out_path)):
        saved = json.load(open(os.path.join(ROOT, out_path), encoding="utf-8"))
    found = {str(r["bylSeq"]) for r in saved}

    mod = HL if args.mode == "law" else HO
    queries = args.query or (LAW_QUERIES if args.mode == "law" else ORDIN_QUERIES)

    for q in queries:
        new_q = 0
        for pg in range(1, args.pages + 1):
            try:
                body, _url = mod.fetch(q, pg=pg, sleep=args.sleep)
            except Exception as e:  # noqa: BLE001
                print(f"!! {q} p{pg}: {e}")
                break
            rows = mod.parse(body)
            if args.mode == "law":
                total, rows = rows
            if not rows:
                break
            added = 0
            for r in rows:
                key = str(r["bylSeq"])
                if key in old or key in found:
                    continue
                r["queries"] = [q]
                r["searchUrl"] = f"{mod.BASE}?section=bylNm&query={q}"
                found.add(key)
                saved.append(r)
                added += 1
            new_q += added
            print(f"{q:8s} p{pg} 파싱 {len(rows):3d} · 신규 {added:3d} · 누적 {len(saved)}", flush=True)
            json.dump(saved, open(os.path.join(ROOT, out_path), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            if len(rows) < 150:
                break
        print(f"== {q}: 신규 {new_q}", flush=True)

    print(f"\n후보 {len(saved)}건 저장: {out_path}")


if __name__ == "__main__":
    main()
