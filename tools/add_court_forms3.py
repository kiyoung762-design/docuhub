#!/usr/bin/env python3
"""대법원 전자민원센터 양식모음을 새 키워드로 한 번 더 훑어 법원 서식을 더합니다.

    python3 tools/add_court_forms3.py            # 수확 + 후보
    python3 tools/add_court_forms3.py --verify
    python3 tools/add_court_forms3.py --apply

기존 add_court_forms.py(court2.json)와 키워드가 겹치지 않게 새 키워드만 씁니다.
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harvest_court_forms as H  # noqa: E402
from add_court_forms import clean_name, KEEP, BAD  # noqa: E402
from build_index import entry_from_court  # noqa: E402
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL = os.path.join(ROOT, "data/court3.json")
VER = os.path.join(ROOT, "data/court3_verify.json")

KEYWORDS = [
    "교통사고", "산재", "보험금", "분양", "재건축", "상가", "권리금", "유류분",
    "특별한정승인", "소비대차", "계약금", "중도금", "증여", "교환", "도급", "하도급",
    "유치권", "어음", "수표", "간이회생", "보석", "접견", "증인신청", "문서제출",
    "감정", "화해권고", "항고", "즉시항고", "항소이유서", "명도", "인도", "철거",
    "임료", "차임", "관리비", "층간소음", "명예훼손", "모욕", "사기", "횡령",
    "폭행", "협박", "성폭력", "아동학대", "음주운전", "과태료", "정보공개", "국가배상",
    "토지수용", "보상", "개인정보", "간접강제", "가족관계등록", "개명", "성본", "양육권",
    "친권상실", "특정후견", "임의후견", "재산목록", "취임", "사임", "조합", "주주",
]


def harvest(pages=2):
    seen, rows = set(), []
    for kw in KEYWORDS:
        for pg in range(1, pages + 1):
            try:
                body = H.fetch(kw, pg)
            except Exception as e:  # noqa: BLE001
                print(f"!! {kw} p{pg}: {e}")
                break
            time.sleep(0.3)
            got = H.rows(body)
            if not got:
                break
            n = 0
            for r in got:
                key = r["hwp"] or r["pdf"]
                if not key or key in seen:
                    continue
                seen.add(key)
                r["keyword"] = kw
                r["hwpUrl"] = H.url_of(r["hwp"]) if r["hwp"] else ""
                r["pdfUrl"] = H.url_of(r["pdf"]) if r["pdf"] else ""
                rows.append(r)
                n += 1
            print(f"{kw:10s} p{pg} +{n:2d} · 누적 {len(rows)}", flush=True)
    json.dump(rows, open(POOL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rows


def build(rows, ent):
    have = {e["id"] for e in ent}
    have_names = {re.sub(r"\s", "", e["name"]) for e in ent}
    out, seen_names = [], set()
    for r in rows:
        name = clean_name(r["title"])
        if len(name) < 4 or len(name) > 40:
            continue
        if not name.endswith(KEEP):
            continue
        if any(b in name for b in BAD):
            continue
        flat = re.sub(r"\s", "", name)
        if flat in have_names or flat in seen_names:
            continue
        seen_names.add(flat)
        e = entry_from_court(r, "법원·채권", name, None)
        if e["id"] in have:
            continue
        have.add(e["id"])
        out.append(e)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--reharvest", action="store_true")
    ap.add_argument("--pages", type=int, default=2)
    args = ap.parse_args()

    ent = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    if os.path.isfile(POOL) and not args.reharvest:
        rows = json.load(open(POOL, encoding="utf-8"))
    else:
        rows = harvest(args.pages)
    cand = build(rows, ent)
    print(f"후보 {len(rows)}건 중 새 서식 {len(cand)}종")
    for e in cand[:15]:
        print("   ", e["name"][:40], "|", [f["type"] for f in e["formats"]])

    if not (args.verify or args.apply):
        return 0
    ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}
    for i, e in enumerate(cand, 1):
        if e["id"] in ver:
            continue
        fmts = []
        for f in e["formats"]:
            r = probe(f["url"], f["type"])
            if r["ok"]:
                ff = dict(f)
                if r.get("size"):
                    ff["size"] = r["size"]
                fmts.append(ff)
            time.sleep(0.05)
        ver[e["id"]] = {"formats": fmts}
        if i % 20 == 0:
            json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"   확인 {i}/{len(cand)}", flush=True)
    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False)
    ok = [dict(e, formats=ver[e["id"]]["formats"]) for e in cand if ver.get(e["id"], {}).get("formats")]
    print(f"링크 통과 {len(ok)}종 / 탈락 {len(cand) - len(ok)}종")
    if args.apply and ok:
        total, before = merge_index(ok)
        print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
