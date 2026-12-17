#!/usr/bin/env python3
"""공식 사이트 첫 화면에서 특정 낱말이 들어간 링크를 찾아 줍니다(추측 주소 금지용).

    python3 tools/find_links.py https://www.nhis.or.kr/nhis/index.do 증명서
"""
import re
import ssl
import sys
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def main():
    url = sys.argv[1]
    words = sys.argv[2:]
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                              "Accept-Language": "ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        base = r.geturl()
        body = r.read(2_000_000).decode('utf-8', 'replace')
    found = {}
    for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.{0,120}?)</a>', body, re.S):
        href, text = m.group(1), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(2))).strip()
        absu = urllib.parse.urljoin(base, href)
        hay = (text + ' ' + urllib.parse.unquote(absu)).lower()
        if any(w.lower() in hay for w in words):
            found.setdefault(absu, text[:60])
    print(base, len(body))
    for u, t in list(found.items())[:80]:
        print(t, '|', u)


if __name__ == "__main__":
    main()
