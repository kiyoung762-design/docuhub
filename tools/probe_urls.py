#!/usr/bin/env python3
"""인터넷 즉시발급 바로가기 URL이 실제로 살아 있는지 확인합니다.

    python3 tools/probe_urls.py data/instant_urls_seed.json
    python3 tools/probe_urls.py data/instant_urls_seed.json --out data/instant_probe.json

각 URL을 브라우저 UA로 GET(리다이렉트 따라감)하고 상태코드·최종 주소·페이지 제목을 남깁니다.
결과가 200이고 제목이 있는 것만 앱에 넣습니다.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe(url, timeout=25):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            body = r.read(400_000)
            ctype = r.headers.get("Content-Type", "")
            final = r.geturl()
            code = r.status
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "final": url, "err": "HTTPError"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "status": 0, "final": url, "err": type(e).__name__}

    text = body.decode("utf-8", "replace") if "charset" not in ctype else body.decode(
        "utf-8" if "utf-8" in ctype.lower() else "euc-kr", "replace")
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    title = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    ok = code == 200 and len(body) > 800
    return {"ok": ok, "status": code, "final": final, "title": title[:120],
            "bytes": len(body), "ctype": ctype.split(";")[0]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seed")
    ap.add_argument("--out", default="data/instant_probe.json")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    seed = json.load(open(os.path.join(ROOT, args.seed), encoding="utf-8"))
    results = {}
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(probe, it["url"]): it for it in seed}
        for fut in cf.as_completed(futs):
            it = futs[fut]
            r = fut.result()
            results[it["id"]] = r
            mark = "OK " if r["ok"] else "FAIL"
            print(f"{mark} {r['status']:>3} {it['id']:26s} {it['url'][:70]}")
            if r.get("final") and r["final"] != it["url"]:
                print(f"          → {r['final'][:90]}")
            if r.get("title"):
                print(f"          t: {r['title'][:80]}")
    json.dump(results, open(os.path.join(ROOT, args.out), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    ok = sum(1 for r in results.values() if r["ok"])
    print(f"\n{ok}/{len(results)} 살아 있음 → {args.out}")


if __name__ == "__main__":
    sys.exit(main())
