#!/usr/bin/env python3
"""법제처 국가법령정보센터의 '행정규칙 별표·서식' 검색을 훑어 후보 목록을 모읍니다.

    python3 tools/harvest_adm_byl.py --query 퇴직연금 --out data/candidates_adm.json

법령(시행령·시행규칙) 별지서식은 harvest_law_forms.py 가 모으고, 이 스크립트는
고시·예규·훈령에 붙은 별표·서식을 모읍니다. 결과는 검증 전 후보이며 실제 파일
확인(HTTP 200 + HWP/PDF 시그니처)은 tools/verify_links.py 가 합니다.
"""
import argparse
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
BASE = "https://www.law.go.kr/LSW/admRulBylSc.do"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fetch(query, pg=1, outmax=150, sleep=0.8):
    params = {
        "menuId": "9", "subMenuId": "57", "tabMenuId": "267", "tabMenuIdx": "1",
        # 2026-12 화면 개편 후 검색 필드명(예전 bylNm 은 늘 0건)
        "section": "admBylNm",
        "outmax": str(outmax), "pg": str(pg), "query": query,
    }
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "replace")
    time.sleep(sleep)
    return body, url


def clean(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).replace("\u00a0", " ").strip()


def parse(body):
    # 총건수 표시는 화면에서 스크립트로 채워져 HTML 에는 0 으로만 남습니다.
    # 행 수(파싱 건수)를 그대로 보고합니다.
    total = -1
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 4:
            continue
        law = clean(tds[1])          # 행정규칙명 [발령번호, 종류, 발령일]
        title = clean(tds[2])
        if not title:
            continue
        m2 = re.search(r"showDetailAdmByl\('(\d+)'\s*,\s*'(\d+)'", tds[2])
        hwp = re.search(r"class=\"btnHwp\"[^>]*flDownload\.do\?flSeq=(\d+)", tds[3])
        pdf = re.search(r"class=\"btnPdf\"[^>]*flDownload\.do\?flSeq=(\d+)", tds[3])
        rule_name, _, rule_meta = law.partition("[")
        rows.append({
            "bylSeq": m2.group(1) if m2 else "",
            "admRulSeq": m2.group(2) if m2 else "",
            "title": title,
            "rule": rule_name.strip(),
            "ruleMeta": ("[" + rule_meta).strip() if rule_meta else "",
            "hwpFl": hwp.group(1) if hwp else "",
            "pdfFl": pdf.group(1) if pdf else "",
        })
    return total, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", action="append")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--out", default="data/candidates_adm.json")
    args = ap.parse_args()
    if not args.query:
        ap.error("--query 를 하나 이상 주세요")

    seen, out = {}, []
    for q in args.query:
        try:
            body, url = fetch(q, sleep=args.sleep)
        except Exception as e:  # noqa: BLE001
            print(f"!! {q}: {e}")
            continue
        _, rows = parse(body)
        new = 0
        for r in rows:
            key = (r["bylSeq"], r["title"])
            if key in seen:
                seen[key]["queries"].append(q)
                continue
            r["queries"] = [q]
            seen[key] = r
            out.append(r)
            new += 1
        print(f"{q:12s} 파싱 {len(rows):3d} · 신규 {new:3d} · 누적 {len(out)}")

    path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n후보 {len(out)}건 저장: {args.out}")


if __name__ == "__main__":
    main()
