#!/usr/bin/env python3
"""대한법률구조공단 '법률서식'(자가소송 서식 2,148건)을 색인에 더합니다.

    python3 tools/add_klac_forms.py                 # 후보 미리보기
    python3 tools/add_klac_forms.py --verify --workers 5
    python3 tools/add_klac_forms.py --apply

- 원천: data/klac.json (tools/harvest_klac_forms.py)
- 링크 확인: check_links.probe(url, "hwp") — GET 200 + HWP/HWPX 시그니처 통과분만
- 색인은 add-only (같은 id 는 교체). data/civil.json 은 건드리지 않습니다.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data/klac.json")
VER = os.path.join(ROOT, "data/klac_verify.json")
PAGE = "https://www.klac.or.kr/legalinfo/legalFrm.do"
AGENCY = "대한법률구조공단"
CAT = "법원·채권"
SKIP_END = ("유의사항", "작성방법", "(설명)", "안내")


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~/,'\"“”‘’]", "", s).lower()


def base_title(t):
    return re.sub(r"^\s*\d+(?:-\d+)?\s*[\.\)]?\s*", "", t).strip()


def make_candidates(rows, existing):
    have_names = {norm(e["name"]) for e in existing}
    have_ids = {e["id"] for e in existing}
    out, seen = [], set()
    for r in rows:
        name = base_title(r["title"])
        if len(name) < 3 or name.endswith(SKIP_END):
            continue
        flat = norm(name)
        if flat in have_names or flat in seen:
            continue
        eid = "klac-" + hashlib.md5(r["key"].encode()).hexdigest()[:10]
        if eid in have_ids:
            continue
        seen.add(flat)
        have_ids.add(eid)
        toks = [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:8]
        cat_toks = [t for t in re.split(r"[^0-9A-Za-z가-힣]+", r["cat"]) if len(t) >= 2][:3]
        kw = list(dict.fromkeys(toks + cat_toks + ["법원", "소송", "법률구조공단"]))
        fn = r["filename"] or (name + ".hwp")
        out.append({
            "id": eid, "name": name, "cat": CAT, "subcat": r["cat"],
            "agency": AGENCY, "source": "대한법률구조공단 법률서식",
            "basis": "대한법률구조공단 법률서식 · " + r["cat"],
            "kw": kw, "page": PAGE, "pageLabel": "법률구조공단 법률서식 열기",
            "formats": [{"type": "hwp", "url": r["url"], "filename": fn}],
            "type": "klac",
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()

    rows = json.load(open(SRC, encoding="utf-8"))
    ent = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    cand = make_candidates(rows, ent)
    print(f"원천 {len(rows)}건 · 새 후보 {len(cand)}종")

    if not (args.verify or args.apply):
        for e in cand[:10]:
            print("  ", e["name"][:44], "|", e["subcat"])
        return 0

    ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}
    todo = [e for e in cand if e["id"] not in ver]
    print(f"확인 남은 {len(todo)}종 (이미 {len(ver)}종)", flush=True)

    def work(e):
        time.sleep(0.02)
        r = probe(e["formats"][0]["url"], "hwp")
        return e["id"], {"ok": bool(r["ok"]), "status": r["status"], "size": r.get("size", 0),
                         "sig": r.get("sig", "")}

    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for i, (eid, res) in enumerate(ex.map(work, todo), 1):
                ver[eid] = res
                if i % 100 == 0:
                    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False)
                    bad = sum(1 for v in ver.values() if not v["ok"])
                    print(f"   확인 {i}/{len(todo)} · 통과 {i - bad} · 실패 {bad}", flush=True)
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False)
    ok = [e for e in cand if ver.get(e["id"], {}).get("ok")]
    bad = [e for e in cand if e["id"] in ver and not ver[e["id"]]["ok"]]
    print(f"통과 {len(ok)}종 · 실패 {len(bad)}종")
    for e in bad[:20]:
        print("   실패:", e["name"][:40], ver[e["id"]].get("status"))

    if args.apply and ok:
        for e in ok:
            v = ver[e["id"]]
            if v.get("size"):
                e["formats"][0]["size"] = v["size"]
        total, before = merge_index(ok)
        print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
