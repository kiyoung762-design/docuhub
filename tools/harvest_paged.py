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
# 2026-12-18: 8,500종 확장용 — 뒤에 붙는 서류 이름을 더 넓게 훑습니다
LAW_QUERIES_EXT = [
    "통지서", "보고서", "의뢰서", "조사서", "확인", "증명", "교부", "발급", "열람",
    "인가", "해지", "내역서", "계산서", "명세서", "계획서", "서약서", "각서", "추천서",
    "승낙서", "진단서", "소견서", "감정서", "의견서", "산정서", "사유서", "이의서",
    "신고서", "등록신청", "변경신청", "재발급", "정정", "취소", "승계", "양도", "폐업",
    "휴업", "개설", "설치", "운영", "지정", "수탁", "위탁", "공탁", "압류", "경매",
]
ORDIN_QUERIES = [
    "신청서", "확인서", "증명서", "신고서", "동의서", "허가", "등록", "점검",
]
ORDIN_QUERIES_EXT = [
    "신청", "허가", "교부", "열람", "점검", "검사", "계약", "위임", "청구", "납부",
    "감면", "과태료", "영업", "위생", "주차", "건축", "소방", "폐기물", "옥외광고",
    "축산", "어업", "산지", "공유재산", "환경",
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


def all_pool_files(except_path):
    """data/candidates*.json 전부 — 이미 모은 후보는 다시 담지 않습니다."""
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data/candidates*.json"))):
        if os.path.abspath(p) == os.path.abspath(os.path.join(ROOT, except_path)):
            continue
        out.append(os.path.relpath(p, ROOT))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("law", "ordin"), default="law")
    ap.add_argument("--query", action="append")
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--start", type=int, default=1, help="이 쪽부터 읽기 (이미 읽은 쪽 건너뛰기)")
    ap.add_argument("--any", action="store_true", help="검색어 없이 전체 별표·서식 목록(빈 query)을 쪽별로 훑기")
    ap.add_argument("--ext", action="store_true", help="넓힌 검색어 묶음(LAW_QUERIES_EXT 등)도 함께")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--workers", type=int, default=1, help="동시 요청 수 (정부 사이트 부담을 보아 4 이하 권장)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    out_path = args.out or ("data/candidates4.json" if args.mode == "law" else "data/candidates5.json")
    old = load_seqs(*all_pool_files(out_path))
    saved = []
    if os.path.isfile(os.path.join(ROOT, out_path)):
        saved = json.load(open(os.path.join(ROOT, out_path), encoding="utf-8"))
    found = {str(r["bylSeq"]) for r in saved}

    mod = HL if args.mode == "law" else HO
    if args.any:
        queries = [""]
    elif args.query:
        queries = args.query
    elif args.mode == "law":
        queries = LAW_QUERIES + (LAW_QUERIES_EXT if args.ext else [])
    else:
        queries = ORDIN_QUERIES + (ORDIN_QUERIES_EXT if args.ext else [])

    def absorb(q, rows):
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
        return added

    def save():
        json.dump(saved, open(os.path.join(ROOT, out_path), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    if args.workers <= 1:
        for q in queries:
            new_q = 0
            for pg in range(args.start, args.pages + 1):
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
                added = absorb(q, rows)
                new_q += added
                print(f"{q:8s} p{pg} 파싱 {len(rows):3d} · 신규 {added:3d} · 누적 {len(saved)}", flush=True)
                save()
                if len(rows) < 150:
                    break
            print(f"== {q}: 신규 {new_q}", flush=True)
    else:
        # 쪽 단위로 동시에 받아 오고, 합치기는 받은 순서대로
        import concurrent.futures as cf
        jobs = [(q, pg) for q in queries for pg in range(args.start, args.pages + 1)]

        def one(job):
            q, pg = job
            try:
                body, _url = mod.fetch(q, pg=pg, sleep=args.sleep)
                rows = mod.parse(body)
                if args.mode == "law":
                    _total, rows = rows
                return job, rows, None
            except Exception as e:  # noqa: BLE001
                return job, [], str(e)

        with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
            done = 0
            for job, rows, err in pool.map(one, jobs):
                done += 1
                if err:
                    print(f"!! {job[0]} p{job[1]}: {err}", flush=True)
                    continue
                added = absorb(job[0], rows)
                if done % 10 == 0 or added:
                    print(f"{job[0]:8s} p{job[1]:2d} 파싱 {len(rows):3d} · 신규 {added:3d} · 누적 {len(saved)}", flush=True)
                if done % 40 == 0:
                    save()
        save()

    print(f"\n후보 {len(saved)}건 저장: {out_path}")


if __name__ == "__main__":
    main()
