#!/usr/bin/env python3
"""3차 확장용 추가 검색어로 법령 별지서식을 더 모읍니다 (candidates2b.json).

    python3 tools/harvest_ext3.py            # 아래 QUERIES 전부
    python3 tools/harvest_ext3.py --merge     # candidates.json 에 합치기
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest_law_forms import fetch, parse  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

QUERIES = [
    # 금융·은행 (금융위원회 규정·감독규정 별지)
    "은행", "예금", "대출", "보험금", "보험료", "신용카드", "개인회생", "채무조정",
    "전세자금", "주택도시기금", "한국주택금융공사", "서민금융", "예금자보호",
    "증권", "신탁", "담보", "근저당", "금융투자", "상호저축은행", "신용협동조합",
    # 공단·공기업·기금 신청
    "한국전력", "전기사용", "수자원", "한국도로공사", "한국철도", "주택도시기금",
    "근로복지공단", "근로복지", "장학재단", "무역보험", "중소벤처", "소상공인",
    "에너지공단", "환경공단", "석유공사", "가스공사",
    # 소방·건축·위생·식약
    "소방시설", "자체점검", "위험물", "다중이용업", "건축물관리", "공동주택",
    "식품위생", "영업신고", "위생교육", "건강기능식품", "의료기기", "화장품",
    "수입식품", "축산물", "주류", "담배",
    # 관세·무역 추가
    "수출입", "원산지", "관세환급", "보세", "통관", "자유무역협정",
    # 생활 민원 확장
    "가족관계", "출입국", "외국인", "국적", "병역", "청소년", "한부모", "입양",
    "장기요양", "요양급여", "산재", "직업훈련", "구직", "실업급여",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.5)
    ap.add_argument("--out", default="data/candidates2b.json")
    args = ap.parse_args()

    if args.merge:
        base_path = os.path.join(ROOT, "data/candidates.json")
        base = {r["bylSeq"]: r for r in json.load(open(base_path, encoding="utf-8"))}
        add = json.load(open(os.path.join(ROOT, args.out), encoding="utf-8"))
        new = 0
        for r in add:
            if r["bylSeq"] in base:
                b = base[r["bylSeq"]]
                b["queries"] = sorted(set(b.get("queries", []) + r.get("queries", [])))
                continue
            base[r["bylSeq"]] = r
            new += 1
        rows = list(base.values())
        json.dump(rows, open(base_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"candidates.json {len(rows)}건 (신규 {new})")
        return 0

    seen, out = {}, []
    for q in QUERIES:
        try:
            body, _ = fetch(q, sleep=args.sleep)
        except Exception as e:  # noqa: BLE001
            print(f"!! {q}: {e}")
            continue
        _, rows = parse(body)
        n = 0
        for r in rows:
            if r["bylSeq"] in seen:
                if q not in seen[r["bylSeq"]]["queries"]:
                    seen[r["bylSeq"]]["queries"].append(q)
                continue
            r["queries"] = [q]
            seen[r["bylSeq"]] = r
            out.append(r)
            n += 1
        print(f"{q:10s} 파싱 {len(rows):3d} · 신규 {n:3d} · 누적 {len(out)}")
    json.dump(out, open(os.path.join(ROOT, args.out), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n후보 {len(out)}건 저장: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
