#!/usr/bin/env python3
"""국민건강보험공단 서식자료실을 훑어 서식을 색인에 더합니다.

    python3 tools/add_nhis_forms.py --pages 6            # 목록 수확 + 후보
    python3 tools/add_nhis_forms.py --pages 6 --verify    # 첨부파일 링크 확인
    python3 tools/add_nhis_forms.py --apply               # 통과분만 색인에 합치기
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL = os.path.join(ROOT, "data/nhis2.json")
VER = os.path.join(ROOT, "data/nhis2_verify.json")
VIEWS = os.path.join(ROOT, "data/nhis_views.json")
BASE = "https://www.nhis.or.kr/nhis/minwon/wbhaba03900m01.do"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
LIMIT = 100


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def list_page(offset):
    body = get(f"{BASE}?article.offset={offset}&articleLimit={LIMIT}")
    rows = re.findall(r'\?mode=view&amp;articleNo=(\d+)[^"]*" class="a-link" title="([^"]+) 자세히 보기"', body)
    return [(a, re.sub(r"\s+", " ", t).strip()) for a, t in rows]


def view(article):
    body = get(f"{BASE}?mode=view&articleNo={article}")
    out = []
    for m in re.finditer(
            r'class="file-down-btn ([a-z0-9]+)" href="\?mode=download&amp;articleNo=(\d+)&amp;attachNo=(\d+)">(.*?)</a>',
            body, re.S):
        kind, ano, attach, inner = m.groups()
        text = re.sub(r"<[^>]+>", " ", inner)
        text = re.sub(r"\s+", " ", text).strip()
        fn = text if re.search(r"\.(hwp|hwpx|pdf|docx?|xlsx?)$", text, re.I) else ""
        out.append({"type": kind.lower(), "articleNo": ano, "attachNo": attach, "filename": fn})
    return out


CAT_RULES = [
    ("병원·진료", ("건강검진", "진료", "요양", "검진", "병원", "의료")),
    ("복지·사회서비스", ("복지", "장애", "노인", "아동", "보육", "기초생활", "지원")),
    ("4대보험", ("보험료", "자격", "피부양자", "가입", "징수", "고지", "정산", "환급", "급여")),
]


def cat_of(name):
    for cat, keys in CAT_RULES:
        if any(k in name for k in keys):
            return cat
    return "4대보험"


def entry_of(article, title, files, have_ids):
    fmts, seen = [], set()
    for f in files:
        if f["type"] not in ("hwp", "hwpx", "pdf", "docx", "xlsx"):
            continue
        if f["type"] in seen:
            continue
        seen.add(f["type"])
        kind = f["type"]
        typ = "pdf" if kind == "pdf" else "xlsx" if kind == "xlsx" else "docx" if kind.startswith("doc") else "hwp"
        fmts.append({
            "type": typ,
            "url": f"{BASE}?mode=download&articleNo={f['articleNo']}&attachNo={f['attachNo']}",
            "filename": f["filename"] or f"{title}.{f['type']}",
        })
    if not fmts:
        return None
    key = fmts[0]["url"].split("attachNo=")[-1]
    eid = f"nhis-{article}-{key}"
    if eid in have_ids:
        return None
    name = re.sub(r"^\[[^\]]*\]\s*", "", title).strip()
    toks = [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:8]
    return {
        "id": eid, "name": name, "cat": cat_of(name), "agency": "국민건강보험공단",
        "source": "국민건강보험공단 서식자료실", "basis": "국민건강보험공단 서식자료실",
        "kw": toks + ["건강보험", "4대보험"],
        "page": f"{BASE}?mode=view&articleNo={article}",
        "pageLabel": "공단 서식 안내 열기", "formats": fmts, "type": "nhis",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--cap", type=int, default=300)
    args = ap.parse_args()

    ent = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    have = {e["id"] for e in ent}
    have_names = {re.sub(r"\s", "", e["name"]) for e in ent}

    pool = json.load(open(POOL, encoding="utf-8")) if os.path.isfile(POOL) else []
    listed = {(p["articleNo"]) for p in pool}
    for i in range(args.pages):
        try:
            rows = list_page(i * LIMIT)
        except Exception as e:  # noqa: BLE001
            print("!! 목록", i, e)
            break
        new = 0
        for a, t in rows:
            if a in listed:
                continue
            listed.add(a)
            pool.append({"articleNo": a, "title": t})
            new += 1
        print(f"목록 {i + 1}쪽 +{new} · 누적 {len(pool)}", flush=True)
        if not rows:
            break
        time.sleep(0.3)
    json.dump(pool, open(POOL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    views = json.load(open(VIEWS, encoding="utf-8")) if os.path.isfile(VIEWS) else {}
    cand, seen_names = [], set()
    tried = 0
    for p in pool:
        name = re.sub(r"^\[[^\]]*\]\s*", "", p["title"]).strip()
        flat = re.sub(r"\s", "", name)
        if len(name) < 4 or flat in have_names or flat in seen_names:
            continue
        if p["articleNo"] in views:
            files = views[p["articleNo"]]
        else:
            try:
                files = view(p["articleNo"])
                views[p["articleNo"]] = files
            except Exception as e:  # noqa: BLE001
                print("  !!", p["articleNo"], e)
                views[p["articleNo"]] = []
                files = []
            tried += 1
            if tried % 25 == 0:
                json.dump(views, open(VIEWS, "w", encoding="utf-8"), ensure_ascii=False)
                print(f"   첨부 확인 {tried}건 · 후보 {len(cand)}", flush=True)
            time.sleep(0.2)
        e = entry_of(p["articleNo"], name, files, have)
        if not e:
            continue
        seen_names.add(flat)
        have.add(e["id"])
        cand.append(e)
        if len(cand) >= args.cap:
            break
    json.dump(views, open(VIEWS, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"새 서식 후보 {len(cand)}종")
    for e in cand[:8]:
        print("   ", e["name"][:40], "|", [f["type"] for f in e["formats"]])

    if not (args.verify or args.apply):
        return 0

    ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}
    for i, e in enumerate(cand, 1):
        if e["id"] in ver:
            continue
        fmts = []
        for f in e["formats"]:
            r = probe(f["url"], "pdf" if f["type"] == "pdf" else "hwp")
            if r["ok"]:
                ff = dict(f)
                if r.get("size"):
                    ff["size"] = r["size"]
                fmts.append(ff)
            time.sleep(0.12)
        ver[e["id"]] = {"formats": fmts}
        if i % 25 == 0:
            json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"   확인 {i}/{len(cand)}", flush=True)
    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ok = [dict(e, formats=ver[e["id"]]["formats"]) for e in cand
          if ver.get(e["id"], {}).get("formats")]
    print(f"링크 통과 {len(ok)}종 / 탈락 {len(cand) - len(ok)}종")
    if args.apply and ok:
        total, before = merge_index(ok)
        print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
