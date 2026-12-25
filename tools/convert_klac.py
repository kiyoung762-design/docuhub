#!/usr/bin/env python3
"""대한법률구조공단(klac) HWP 서식을 엑셀(xlsx)로 바꿉니다 (2026-12-26).

    python3 tools/convert_klac.py --workers 5 --limit 400   # 이어서 하기 (data/klac_convert.json)
    python3 tools/convert_klac.py --apply                   # 변환 통과분을 색인에 붙이기

hwp_to_xlsx.convert_one 을 그대로 쓰며(forms/xlsx/<id>.xlsx), --apply 는 add-only 로
xlsx 형식만 덧붙입니다(기존 형식·다른 서식 유지). hwp_to_xlsx 의 --apply 는 쓰지 않습니다.
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwp_to_xlsx  # noqa: E402
from build_service import merge_index  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONV = os.path.join(ROOT, "data/klac_convert.json")
LOCK = threading.Lock()


def load_json(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else default


def save_json(p, obj):
    tmp = p + ".tmp"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--tier", default=None, help="이 tier 만 다시 시도 (예: reject)")
    args = ap.parse_args()

    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    klac = [e for e in entries if e.get("type") == "klac"]

    if args.apply:
        done = load_json(CONV, {})
        upd, n = [], {"clean": 0, "rough": 0}
        for e in klac:
            r = done.get(e["id"])
            fmts = [f for f in e.get("formats", []) if f.get("type") != "xlsx"]
            e2 = dict(e, formats=fmts)
            if r and r.get("tier") in ("clean", "rough"):
                path = os.path.join(ROOT, r["file"])
                if not os.path.isfile(path):
                    continue
                e2["formats"] = fmts + [{
                    "type": "xlsx", "url": r["file"], "size": os.path.getsize(path),
                    "filename": os.path.basename(r["file"]),
                    "label": "엑셀" if r["tier"] == "clean" else "엑셀(참고용)",
                    "note": r["tier"],
                }]
                e2["xlsxTier"] = r["tier"]
                e2["xlsxOk"] = r["tier"] == "clean"
                n[r["tier"]] += 1
                upd.append(e2)
            elif r:
                e2["xlsxTier"] = None
                e2.pop("xlsxOk", None)
                upd.append(e2)
        print(f"반영할 klac {len(upd)}종 · clean {n['clean']} · 참고용 {n['rough']}")
        if upd:
            total, before = merge_index(upd)
            print(f"색인 반영: {before}종 → {total}종 (klac xlsx {len(upd)}종)")
        return 0

    done = load_json(CONV, {})
    todo = [e for e in klac if e["id"] not in done]
    print(f"klac {len(klac)}종 · 변환 완료 {len(done)}종 · 남은 {len(todo)}종", flush=True)
    if args.limit:
        todo = todo[:args.limit]
    if not todo:
        return 0
    t0 = time.time()
    tiers = {"clean": 0, "rough": 0, "reject": 0}
    cnt = [0]

    def one(e):
        try:
            return e, hwp_to_xlsx.convert_one(e)
        except Exception as ex:  # noqa: BLE001
            return e, {"id": e["id"], "tier": "reject", "error": str(ex)[:120]}

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for e, r in pool.map(one, todo):
            tier = r.get("tier") if r.get("tier") in tiers else "reject"
            tiers[tier] += 1
            done[e["id"]] = {"tier": tier, "file": r.get("file"), "error": r.get("error")}
            cnt[0] += 1
            if cnt[0] % 25 == 0:
                print(f"  ... {cnt[0]}/{len(todo)} ({time.time()-t0:.0f}s) clean {tiers['clean']} "
                      f"rough {tiers['rough']} reject {tiers['reject']}", flush=True)
                with LOCK:
                    save_json(CONV, done)
    save_json(CONV, done)
    print(f"변환 {len(todo)}종 · clean {tiers['clean']} · 참고용 {tiers['rough']} · "
          f"제외 {tiers['reject']} · {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
