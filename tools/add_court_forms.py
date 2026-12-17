#!/usr/bin/env python3
"""대법원 전자민원센터 양식모음을 넓게 훑어 법원·등기 서식을 색인에 더합니다.

    python3 tools/add_court_forms.py            # 미리보기(검증 전 후보)
    python3 tools/add_court_forms.py --verify   # 링크 확인까지
    python3 tools/add_court_forms.py --apply    # 통과분만 색인에 합치기
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harvest_court_forms as H  # noqa: E402
from build_index import entry_from_court, form_name  # noqa: E402
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL = os.path.join(ROOT, "data/court2.json")
VER = os.path.join(ROOT, "data/court2_verify.json")

KEYWORDS = [
    # 민사·지급명령·집행
    "소장", "반소장", "답변서", "준비서면", "지급명령", "지급명령 이의", "이의신청", "소액사건",
    "강제집행", "집행문", "확정증명", "경매", "가압류", "가처분", "압류", "추심", "재산명시",
    "채무불이행자", "조정", "화해", "이행명령", "공탁", "공사대금", "대여금", "손해배상",
    "부당이득", "임금", "퇴직금", "약정금", "청구이의", "제소명령", "독촉", "보정",
    # 가사·상속
    "이혼", "양육비", "친권", "면접교섭", "재산분할", "상속", "한정승인", "상속포기",
    "유언", "기여분", "성년후견", "후견", "가족관계", "이름 변경", "성본창설", "친생자",
    "혼인", "파양", "입양",
    # 등기
    "등기", "임차권등기", "가등기", "근저당", "전세권", "소유권", "경정등기", "말소등기",
    "신탁등기", "채권양도", "법인등기", "상업등기",
    # 회생·파산
    "개인회생", "파산", "회생", "면책", "변제계획",
    # 형사·행정
    "고소장", "고발장", "진정서", "탄원서", "반성문", "의견서", "항소장", "상고장",
    "재심", "약식명령", "즉결심판", "과태료", "행정소송", "취소소송",
    # 신청·열람
    "열람", "증명", "교부", "제증명", "송달", "전자소송", "기일변경", "관할",
]

KEEP = ("서", "신청서", "청구서", "장", "문", "서면", "확인서", "증명서", "신고서", "요청서",
        "통지서", "정", "서약서", "동의서", "위임장", "신고", "신청", "확인", "결정문")
BAD = ("양식", "목록", "안내", "매뉴얼", "규정", "요령", "예시", "작성법", "설명")


def clean_name(title):
    t = re.sub(r"\[[^\]]*\]", " ", title)
    t = re.sub(r"\([^)]*법원[^)]*\)", " ", t)
    t = re.sub(r"^[a-zA-Z0-9\-\.\s]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return form_name(t) if t else ""


def harvest():
    seen, rows = set(), []
    for kw in KEYWORDS:
        try:
            body = H.fetch(kw)
        except Exception as e:  # noqa: BLE001
            print(f"!! {kw}: {e}")
            continue
        time.sleep(0.35)
        n = 0
        for r in H.rows(body):
            key = r["hwp"] or r["pdf"]
            if not key or key in seen:
                continue
            seen.add(key)
            r["keyword"] = kw
            r["hwpUrl"] = H.url_of(r["hwp"]) if r["hwp"] else ""
            r["pdfUrl"] = H.url_of(r["pdf"]) if r["pdf"] else ""
            rows.append(r)
            n += 1
        print(f"{kw:12s} +{n:2d} · 누적 {len(rows)}", flush=True)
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
    ap.add_argument("--cap", type=int, default=160)
    args = ap.parse_args()

    ent = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    rows = json.load(open(POOL, encoding="utf-8")) if os.path.isfile(POOL) else harvest()
    cand = build(rows, ent)[:args.cap]
    print(f"후보 {len(rows)}건 중 새 서식 {len(cand)}종")
    for e in cand[:12]:
        print("   ", e["name"][:36], "|", [f["type"] for f in e["formats"]])

    if not args.verify and not args.apply:
        return 0

    ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}
    for i, e in enumerate(cand, 1):
        if e["id"] in ver:
            continue
        fmts, bad = [], []
        for f in e["formats"]:
            r = probe(f["url"], f["type"])
            if r["ok"]:
                ff = dict(f)
                if r.get("size"):
                    ff["size"] = r["size"]
                fmts.append(ff)
            else:
                bad.append(f["type"])
            time.sleep(0.1)
        ver[e["id"]] = {"formats": fmts, "bad": bad}
        if i % 20 == 0:
            json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"   확인 {i}/{len(cand)}", flush=True)
    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = []
    for e in cand:
        v = ver.get(e["id"])
        if not v or not v["formats"]:
            continue
        e = dict(e, formats=v["formats"])
        ok.append(e)
    print(f"링크 통과 {len(ok)}종 / 탈락 {len(cand) - len(ok)}종")

    if args.apply and ok:
        total, before = merge_index(ok)
        print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
