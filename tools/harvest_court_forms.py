#!/usr/bin/env python3
"""대법원 전자민원센터 '양식모음'에서 법원 서식을 찾아 후보를 모읍니다.

    python3 tools/harvest_court_forms.py
    python3 tools/harvest_court_forms.py --keyword 지급명령 --keyword 소장
    python3 tools/harvest_court_forms.py --out data/court.json

목록 페이지는 euc-kr 이고, 파일은 file.scourt.go.kr 에서 로그인 없이 받아집니다.
실제 파일 확인(HTTP 200 + HWP/PDF 시그니처)은 tools/check_links.py 가 합니다.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
LIST = "https://www.scourt.go.kr/nm/minwon/doc/ProDocList.work"
FILE = "https://file.scourt.go.kr/AttachDownload?path=004&file={0}&downFile={0}&seqnum="
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KEYWORDS = [
    "지급명령", "소장", "이의신청", "임차권등기", "가압류", "압류", "추심",
    "재산명시", "조정", "화해", "강제집행", "공사대금", "보증금", "임대차",
    "차용", "대여금", "내용증명", "지급", "확정", "집행문",
]


def fetch(keyword, page=1):
    q = urllib.parse.urlencode({"pageIndex": page, "searchWord": keyword}, encoding="euc-kr")
    req = urllib.request.Request(LIST + "?" + q, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("euc-kr", "replace")


def rows(body):
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        text = re.sub(r"<[^>]+>", " ", tr)
        text = re.sub(r"&nbsp;", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        files = re.findall(r"downdoc\('([^']*)'", tr)
        if not text or not files:
            continue
        m = re.match(r"^(\d+)\s+(\[[^\]]*\])?\s*(.*)$", text)
        title = (m.group(2) or "") + (m.group(3) or "") if m else text
        hwp = next((f for f in files if f.lower().endswith(".hwp")), "")
        pdf = next((f for f in files if f.lower().endswith(".pdf")), "")
        out.append({"title": title.strip(), "hwp": hwp, "pdf": pdf, "files": files})
    return out


def url_of(name):
    return FILE.format(urllib.parse.quote(name, safe=""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keyword", action="append")
    ap.add_argument("--out", default="data/court.json")
    ap.add_argument("--sleep", type=float, default=0.6)
    args = ap.parse_args()
    kws = args.keyword or KEYWORDS

    seen, out = set(), []
    for kw in kws:
        try:
            body = fetch(kw)
        except Exception as e:  # noqa: BLE001
            print(f"!! {kw}: {e}")
            continue
        time.sleep(args.sleep)
        new = 0
        for r in rows(body):
            key = (r["hwp"] or r["pdf"])
            if key in seen:
                continue
            seen.add(key)
            r["keyword"] = kw
            r["hwpUrl"] = url_of(r["hwp"]) if r["hwp"] else ""
            r["pdfUrl"] = url_of(r["pdf"]) if r["pdf"] else ""
            out.append(r)
            new += 1
        print(f"{kw:8s} 신규 {new:3d} · 누적 {len(out)}")

    path = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n후보 {len(out)}건 저장: {args.out}")


if __name__ == "__main__":
    sys.exit(main())
