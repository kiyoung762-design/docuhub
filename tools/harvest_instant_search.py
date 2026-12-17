#!/usr/bin/env python3
"""정부24 민원 검색(서버 렌더링 HTML)에서 민원사무 후보를 긁어 옵니다.

    python3 tools/harvest_instant_search.py "건축물대장" "토지대장" ...
    python3 tools/harvest_instant_search.py --file data/instant_keywords.txt --out data/instant_search.json

검색 결과는 <a href="/mw/AA020InfoCappView.do?...CappBizCD=...">이름</a> + <dd>설명</dd>
+ 담당기관 span 목록으로 나옵니다. 여기서 뽑은 주소만 실제 후보로 쓰고,
최종 채택 전에는 tools/probe_urls.py 로 HTTP 200·제목까지 확인합니다.
"""
import argparse
import html
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.gov.kr/portal/minwon/search?srhQuery="

LINK = re.compile(
    r'<a href="(/mw/AA020InfoCappView\.do\?[^"]*CappBizCD=(\d+)[^"]*)">(.{0,300}?)</a>', re.S)
DD = re.compile(r'<dd>(.*?)</dd>', re.S)
SORT = re.compile(r'<div class="sorting-area">(.*?)</div>', re.S)
SPAN = re.compile(r'<span[^>]*>(.*?)</span>', re.S)


def clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', html.unescape(s))).strip()


def fetch(keyword, timeout=30):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    url = BASE + urllib.parse.quote(keyword)
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read().decode('utf-8', 'replace')


def parse(body):
    out = []
    seen = set()
    for m in LINK.finditer(body):
        path, code, name = m.groups()
        if code in seen:
            continue
        tail = body[m.end():m.end() + 1500]
        dd = DD.search(tail)
        so = SORT.search(tail)
        desc = clean(dd.group(1)) if dd else ''
        meta = so.group(1) if so else ''
        spans = [clean(s) for s in SPAN.findall(meta)]
        seen.add(code)
        out.append({
            "code": code,
            "name": clean(name),
            "desc": clean(desc)[:200],
            "dept": spans[0] if spans else "",
            "meta": spans[1:],
            "url": "https://www.gov.kr" + html.unescape(path),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keywords", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--out", default="data/instant_search.json")
    args = ap.parse_args()
    kws = list(args.keywords)
    if args.file:
        with open(os.path.join(ROOT, args.file) if not os.path.isabs(args.file) else args.file,
                  encoding="utf-8") as f:
            kws += [ln.strip() for ln in f if ln.strip() and not ln.startswith('#')]
    res = {}
    if os.path.exists(os.path.join(ROOT, args.out)):
        with open(os.path.join(ROOT, args.out), encoding="utf-8") as f:
            res = json.load(f)
    for kw in kws:
        try:
            body = fetch(kw)
            rows = parse(body)
        except Exception as e:  # noqa: BLE001
            rows = [{"error": type(e).__name__ + ": " + str(e)}]
        res[kw] = rows
        print(f"{kw}: {len(rows)}건", file=sys.stderr)
        for r in rows[:6]:
            if "error" in r:
                print("   !", r["error"], file=sys.stderr)
            else:
                print(f"   - [{r['code']}] {r['name']} / {r['dept']} / {' '.join(r['meta'])}",
                      file=sys.stderr)
        time.sleep(0.6)
    with open(os.path.join(ROOT if not os.path.isabs(args.out) else "", args.out), "w",
              encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("saved", args.out, file=sys.stderr)


if __name__ == "__main__":
    main()
