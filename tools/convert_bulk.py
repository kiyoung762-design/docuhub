#!/usr/bin/env python3
"""선별 목록의 HWP를 여러 스레드로 엑셀 변환합니다 (add_bulk_official --convert 의 병렬판).

    python3 tools/convert_bulk.py --sel data/selection_bulk4.json --workers 4

add_bulk_official.py 의 convert_one 을 그대로 쓰고, 결과는 같은 data/bulk_convert.json 에
id 별로 합칩니다(--apply 를 쓰지 않으므로 기존 forms/xlsx 는 지워지지 않습니다).
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import add_bulk_official as AB  # noqa: E402
import hwp_to_xlsx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = threading.Lock()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sel", default="data/selection_bulk4.json")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    AB.SEL = os.path.join(ROOT, args.sel)
    entries = AB.build_entries()
    done = AB.load_json(AB.CONVERT, {})
    todo = [e for e in entries if e["id"] not in done
            and any(f["type"] == "hwp" for f in e.get("formats", []))]
    print(f"변환 대상 {len(todo)}종 · 전체 {len(entries)}종 · 이미 {len(done)}종", flush=True)
    if args.limit:
        todo = todo[:args.limit]

    t0 = time.time()
    tiers = {"clean": 0, "rough": 0, "reject": 0}
    n = 0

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
            n += 1
            if n % 25 == 0:
                print(f"  ... {n}/{len(todo)} ({time.time()-t0:.0f}s) clean {tiers['clean']} "
                      f"rough {tiers['rough']} reject {tiers['reject']}", flush=True)
                with LOCK:
                    AB.save_json(AB.CONVERT, done)
    AB.save_json(AB.CONVERT, done)
    print(f"변환 {len(todo)}종 · clean {tiers['clean']} · 참고용 {tiers['rough']} · "
          f"제외 {tiers['reject']} · {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
