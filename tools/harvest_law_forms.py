#!/usr/bin/env python3
"""법제처 국가법령정보센터의 별표·서식 검색을 훑어 후보 목록을 모읍니다.

    python3 tools/harvest_law_forms.py                # 기본 검색어 묶음
    python3 tools/harvest_law_forms.py --query 퇴직   # 검색어 하나만
    python3 tools/harvest_law_forms.py --out data/candidates.json

결과는 아직 검증 전 후보입니다. 실제 파일 확인(HTTP 200 + HWP/PDF 시그니처)은
tools/verify_links.py 가 합니다. 정부 사이트에 부담을 주지 않도록 요청 사이에
간격을 둡니다(--sleep).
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
BASE = "https://www.law.go.kr/LSW/lsBylSc.do"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

QUERIES = [
    # 부동산·임대차
    "임대차", "주택임대차", "상가건물", "확정일자", "전세", "임대주택", "부동산",
    "전입", "주민등록", "등기", "건축물대장", "토지", "부동산중개", "임대사업자",
    # 인사·노무
    "근로계약", "근로기준", "퇴직", "임금", "연차", "해고", "징계", "취업규칙",
    "근로자", "노동조합", "단체협약", "직업안정", "채용", "근로감독",
    # 4대보험
    "고용보험", "국민연금", "건강보험", "산재보험", "산업재해", "근로복지",
    "육아휴직", "출산전후",
    # 세무·사업자
    "부가가치세", "소득세", "법인세", "원천징수", "세금계산서", "사업자등록",
    "양도소득세", "상속세", "증여세", "종합소득세", "간이과세", "현금영수증",
    "납세", "국세", "지방세", "주민세", "재산세", "세무조정", "영수증",
    # 건설·설비·안전
    "건축", "착공", "사용승인", "감리", "산업안전", "위험성평가", "안전보건",
    "소방", "전기", "승강기", "도시가스", "설비", "공사", "하자",
    # 계약·하도급·조달
    "하도급", "도급", "계약서", "용역", "물품", "입찰", "보증", "조달",
    # 민원·증명
    "여권", "인감", "가족관계", "증명", "신고", "허가", "등록", "폐업", "휴업",
    # 법원·채권
    "지급명령", "소장", "가압류", "강제집행", "화해", "조정", "공탁", "경매",
    "독촉", "채권", "지급",
]


def fetch(query, pg=1, outmax=150, sleep=0.8):
    params = {
        "menuId": "9", "subMenuId": "55", "tabMenuId": "261", "tabMenuIdx": "1",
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
    m = re.search(r'class="total">\s*총<span>\s*([\d,]+)\s*</span>', body)
    total = int(m.group(1).replace(",", "")) if m else 0
    rows = []
    for tr in re.findall(r'<tr class="dt">(.*?)</tr>', body, re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        if len(tds) < 4:
            continue
        law = clean(tds[1])
        law_name, _, law_meta = law.partition("[시행")
        law_meta = ("[시행" + law_meta).strip()
        m2 = re.search(r"showDetailLsByl\('(\d+)'\s*,\s*'?(\d+)'?", tds[2])
        title = clean(tds[2])
        hwp = re.search(r"flSeq=(\d+)'\"><span class=\"blind\">한글", tds[3])
        pdf = re.search(r"flSeq=(\d+)'\"><span class=\"blind\">PDF", tds[3])
        if not m2:
            continue
        rows.append({
            "bylSeq": m2.group(1),
            "lsiSeq": m2.group(2),
            "title": title,
            "law": law_name.strip(),
            "lawMeta": law_meta,
            "hwpFl": hwp.group(1) if hwp else "",
            "pdfFl": pdf.group(1) if pdf else "",
        })
    return total, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", action="append")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--out", default="data/candidates.json")
    args = ap.parse_args()
    queries = args.query or QUERIES

    seen, out = {}, []
    for q in queries:
        try:
            body, url = fetch(q, sleep=args.sleep)
        except Exception as e:  # noqa: BLE001
            print(f"!! {q}: {e}")
            continue
        total, rows = parse(body)
        new = 0
        for r in rows:
            if r["bylSeq"] in seen:
                seen[r["bylSeq"]]["queries"].append(q)
                continue
            r["queries"] = [q]
            r["searchUrl"] = f"{BASE}?menuId=9&subMenuId=55&tabMenuId=261&query={urllib.parse.quote(q)}"
            seen[r["bylSeq"]] = r
            out.append(r)
            new += 1
        print(f"{q:10s} 총 {total:5,d}건 · 파싱 {len(rows):3d} · 신규 {new:3d} · 누적 {len(out)}")

    path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n후보 {len(out)}건 저장: {args.out}")


if __name__ == "__main__":
    sys.exit(main())
