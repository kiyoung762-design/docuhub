#!/usr/bin/env python3
"""법제처 국가법령정보센터의 '자치법규 별표·서식'(지자체 조례 별지서식)을 훑어 후보를 모읍니다.

    python3 tools/harvest_ordin_forms.py                    # 기본 검색어 묶음
    python3 tools/harvest_ordin_forms.py --query 옥외광고물  # 하나만
    python3 tools/harvest_ordin_forms.py --out data/candidates3.json

법령 별지서식(tools/harvest_law_forms.py)과 화면 구조가 달라 파서를 따로 둡니다.
결과는 아직 검증 전 후보이며, 실제 파일 확인은 tools/verify_links.py 가 합니다.
정부 사이트에 부담을 주지 않도록 요청 사이에 간격을 둡니다(--sleep).
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
BASE = "https://www.law.go.kr/LSW/ordinBylSc.do"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

QUERIES = [
    # 주거·복지·생활 민원 (지자체 창구에서 실제로 받는 신청서)
    "주택", "임대주택", "입주", "공동주택", "보조금", "지원금", "생활안정", "저소득",
    "기초생활", "긴급복지", "아동", "청소년", "노인", "장애인", "출산", "보육",
    # 위생·환경·광고·교통
    "식품", "위생", "휴게음식점", "옥외광고물", "간판", "폐기물", "재활용", "분뇨",
    "개인하수", "대기", "소음", "주차", "견인", "여객", "화물", "자전거", "버스",
    # 농림·축산·수산·산림
    "농업", "농지", "축산", "가축", "수산", "어업", "임업", "산림", "귀농",
    # 건축·토지·도시
    "건축", "토지", "개발행위", "도시계획", "옥외", "공유재산", "대부", "사용허가",
    # 보건·의료·체육·문화·교육
    "보건", "의료", "약국", "체육", "경기장", "도서관", "평생교육", "학원", "장학",
    # 세외수입·과태료·민원
    "과태료", "세외수입", "민원", "증명", "신고", "허가", "등록", "폐업",
]

FORM_DETAIL = "https://www.law.go.kr/LSW/ordinBylInfoPLinkR.do?ordinSeq={ordinSeq}&bylSeq={bylSeq}"
FORM_URL = "https://www.law.go.kr/LSW/flDownload.do?gubun=ELIS&flSeq={fl}"


def fetch(query, pg=1, outmax=150, sleep=0.8):
    params = {
        "menuId": "9", "subMenuId": "59", "tabMenuId": "273", "tabMenuIdx": "1",
        "section": "bylNm", "outmax": str(outmax), "pg": str(pg), "query": query,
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
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        if "showDetailOrdinByl" not in tr:
            continue
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 4:
            continue
        ordin = clean(tds[1])
        name, _, meta = ordin.partition("[시행")
        meta = ("[시행" + meta).strip()
        m = re.search(r"showDetailOrdinByl\('(\d+)'\s*,\s*'(\d+)'", tds[2])
        if not m:
            continue
        title = clean(tds[2])
        fl = re.search(r"flSeq=(\d+)", tds[3])
        rows.append({
            "ordinSeq": m.group(1),
            "bylSeq": m.group(2),
            "title": title,
            "ordin": name.strip(),
            "ordinMeta": meta,
            "hwpFl": fl.group(1) if fl else "",
            "pdfFl": "",
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", action="append")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--out", default="data/candidates3.json")
    args = ap.parse_args()
    queries = args.query or QUERIES

    seen, out = {}, []
    for q in queries:
        try:
            body, url = fetch(q, sleep=args.sleep)
        except Exception as e:  # noqa: BLE001
            print(f"!! {q}: {e}")
            continue
        rows = parse(body)
        new = 0
        for r in rows:
            if r["bylSeq"] in seen:
                if q not in seen[r["bylSeq"]]["queries"]:
                    seen[r["bylSeq"]]["queries"].append(q)
                continue
            r["queries"] = [q]
            r["searchUrl"] = f"{BASE}?menuId=9&subMenuId=59&tabMenuId=273&query={urllib.parse.quote(q)}"
            seen[r["bylSeq"]] = r
            out.append(r)
            new += 1
        print(f"{q:10s} 파싱 {len(rows):3d} · 신규 {new:3d} · 누적 {len(out)}")

    path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n후보 {len(out)}건 저장: {args.out}")


if __name__ == "__main__":
    sys.exit(main())
