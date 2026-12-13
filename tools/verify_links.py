#!/usr/bin/env python3
"""data/entries.json 의 모든 링크를 실제로 열어 확인하고, 결과를 색인에 반영합니다.

    python3 tools/verify_links.py --chunk 1/4   # 나눠서 확인 (결과는 data/verify-chunks/)
    python3 tools/verify_links.py --apply       # 결과 반영 + 실패 링크 제거 + forms.js 갱신
    python3 tools/verify_links.py               # 전체를 한 번에 확인(느림)

확인 기준(품질 규칙): HTTP 200 + 실제 파일 시그니처(HWP·HWPX·PDF). 통과하지 못한 형식은
카드에서 빼고, 모든 형식이 죽은 항목은 색인에서 뺍니다. 링크 간격은 --sleep 으로 조절합니다.
"""
import argparse
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS = os.path.join(ROOT, "data/verify-chunks")


def check_entry(e, sleep):
    fmts, bad, report = [], [], []
    for fmt in e.get("formats", []):
        res = probe(fmt["url"], fmt["type"])
        report.append({"id": e["id"], "name": e["name"], "kind": fmt["type"], "url": fmt["url"], **res})
        if res["ok"]:
            fmt = dict(fmt)
            if res.get("size"):
                fmt["size"] = res["size"]
            if res.get("filename"):
                fmt["filename"] = res["filename"]
            fmts.append(fmt)
        else:
            bad.append(fmt["type"])
        time.sleep(sleep)
    page = e.get("page")
    page_ok = True
    if page:
        res = probe(page, "page")
        report.append({"id": e["id"], "name": e["name"], "kind": "page", "url": page, **res})
        page_ok = res["ok"]
        time.sleep(sleep)
    return {"id": e["id"], "formats": fmts, "badFormats": bad, "pageOk": page_ok, "report": report}


def run_chunk(args):
    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    if args.chunk == "only":
        subset = [e for e in entries if e["id"] in set((args.only or "").split(","))]
        total = 1
        idx = "only"
    else:
        idx, total = (int(x) for x in args.chunk.split("/"))
        subset = entries[idx - 1::total]
    out = []
    fails = 0
    for i, e in enumerate(subset, 1):
        r = check_entry(e, args.sleep)
        out.append(r)
        if r["badFormats"] or not r["pageOk"]:
            fails += 1
            print(f"FAIL {e['name'][:32]:32s} {','.join(r['badFormats']) or ''} "
                  f"{'' if r['pageOk'] else 'page'}")
        else:
            print(f"OK   {e['name'][:32]:32s} {','.join(f['type'] for f in r['formats'])}")
    os.makedirs(CHUNKS, exist_ok=True)
    path = os.path.join(CHUNKS, f"{idx}-{total}.json" if args.chunk != "only" else "only.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n[{idx}/{total}] {len(out)}개 확인 · 실패 {fails}개 → {os.path.relpath(path, ROOT)}")
    return 0


def apply_results(args):
    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    results = {}
    for path in glob.glob(os.path.join(CHUNKS, "*.json")):
        for r in json.load(open(path, encoding="utf-8")):
            results[r["id"]] = r
    if not results:
        print("확인 결과가 없습니다. --chunk 로 먼저 확인하세요.")
        return 1

    kept, report, failed, dropped = [], [], [], []
    for e in entries:
        r = results.get(e["id"])
        if not r:
            print(f"?? {e['name']} 확인 결과 없음 — 그대로 둡니다")
            kept.append(e)
            continue
        report.extend(r["report"])
        e = dict(e)
        kept_local = [f for f in e.get("formats", []) if f["type"] in ("xlsx", "docx")]
        merged, seen = [], set()
        for f in r["formats"] + kept_local:
            key = (f["type"], f["url"])
            if key in seen:
                continue
            seen.add(key)
            merged.append(f)
        e["formats"] = merged
        if not r["pageOk"]:
            e.pop("page", None)
        if r["badFormats"]:
            failed.append({"id": e["id"], "name": e["name"], "formats": r["badFormats"]})
        if e.get("formats") and not r["formats"]:
            dropped.append({"id": e["id"], "name": e["name"]})
            continue
        kept.append(e)

    from build_index import write_forms
    write_forms(kept)
    ok = sum(1 for x in report if x["ok"])
    json.dump({"checkedAt": time.strftime("%Y-%m-%d %H:%M KST"), "checked": len(report),
               "ok": ok, "failed": len(report) - ok, "droppedEntries": dropped,
               "failedFormats": failed, "items": report},
              open(os.path.join(ROOT, "data/verify-report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"확인 {len(report)}개 · 성공 {ok} · 실패 {len(report) - ok} · 항목 {len(kept)}/{len(entries)}")
    print("forms.js · data/entries.json 반영 완료")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", help="i/n 형태. 이 조각만 확인 (only = --only 목록)")
    ap.add_argument("--only", help="쉼표로 구분한 id 목록")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.3)
    args = ap.parse_args()
    if args.apply:
        return apply_results(args)
    if args.chunk:
        return run_chunk(args)
    ap.error("--chunk i/n 또는 --apply 를 지정하세요")


if __name__ == "__main__":
    sys.exit(main())
