#!/usr/bin/env python3
"""대한법률구조공단 '법률서식' 목록(2,148건·215쪽)을 훑어 data/klac.json 에 모읍니다.

    python3 tools/harvest_klac_forms.py --workers 4
    python3 tools/harvest_klac_forms.py --pages 1-60     # 쪽 범위만

목록은 POST(pageIndex) 로 넘기고 10건씩 나옵니다. 파일은 support.klac.or.kr FileDown_docs.do 에서
로그인 없이 받아집니다(실제 확인은 check_links.probe).
"""
import argparse
import html as H
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data/klac.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
URL = "https://www.klac.or.kr/legalinfo/legalFrm.do"
TOTAL_PAGES = 215


def post(page):
    data = urllib.parse.urlencode({"pageIndex": page, "folderId": "000", "listNm": "",
                                   "searchCnd": "0", "searchWrd": ""}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": UA,
                                                          "Content-Type": "application/x-www-form-urlencoded"})
    for attempt in range(3):
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(1.5)


def parse(b, page):
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", b, re.S):
        href = re.search(r'href="(https://support\.klac\.or\.kr/cmm/fms/FileDown_docs\.do\?[^"]+)"', tr)
        if not href:
            continue
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 2:
            continue
        cat = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", tds[0])).strip()
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", tds[1])).strip()
        url = H.unescape(href.group(1))
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        fn = urllib.parse.unquote(q.get("filename", [""])[0])
        key = url.split("repositoryPath=")[-1].split("&")[0]
        out.append({"page": page, "key": key, "cat": cat, "title": title, "url": url, "filename": fn})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pages", default="1-215")
    ap.add_argument("--sleep", type=float, default=0.05)
    args = ap.parse_args()
    a, b = (args.pages.split("-") + [args.pages])[:2]
    lo, hi = int(a), int(b)

    rows = json.load(open(OUT, encoding="utf-8")) if os.path.isfile(OUT) else []
    done = {r["page"] for r in rows}
    todo = [p for p in range(lo, hi + 1) if p not in done]
    print(f"이미 {len(done)}쪽 · 남은 {len(todo)}쪽", flush=True)
    seen = {r["key"] for r in rows}

    def work(p):
        time.sleep(args.sleep)
        return p, parse(post(p), p)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for i, (p, got) in enumerate(ex.map(work, todo), 1):
            for r in got:
                if r["key"] in seen:
                    continue
                seen.add(r["key"])
                rows.append(r)
            if i % 20 == 0 or i == len(todo):
                json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"  {i}/{len(todo)}쪽 · 누적 {len(rows)}건", flush=True)
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("총", len(rows))


if __name__ == "__main__":
    sys.exit(main())
