#!/usr/bin/env python3
"""온라인법인설립시스템(startbiz.go.kr)이 배포하는 회사 형태별 **기본정관** 을 색인합니다.

    python3 tools/build_startbiz.py      # data/startbiz.json 갱신 (파일 내려받아 시그니처 확인)
    python3 tools/build_index.py         # forms.js 에 합치기

정관 원본은 중소벤처기업부·창업진흥원 온라인법인설립시스템이 HWP로 배포하는 파일을
그대로 가리킵니다(앱이 고치지 않음). 링크 생존 확인은 tools/verify_links.py 가 합니다.
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.startbiz.go.kr/html/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# (slug, 파일, 이름, 설명)
FORMS = [
    ("jusik", "jusik_basic.hwp", "주식회사 기본정관",
     "발기설립으로 주식회사를 세울 때 쓰는 표준 정관입니다. 상호·목적·주식·주주총회·이사·계산 조항이 모두 들어 있습니다."),
    ("jusik-sang", "jusik01_basic.hwp", "주식회사 기본정관 (예비사회적기업)",
     "예비사회적기업 인증을 목표로 하는 주식회사의 기본정관입니다. 사회적 목적 조항이 더해져 있습니다."),
    ("uhan", "uhan_basic.hwp", "유한회사 기본정관", "유한회사를 세울 때 쓰는 표준 정관입니다."),
    ("uhanch", "uhanch_basic.hwp", "유한책임회사 기본정관", "유한책임회사를 세울 때 쓰는 표준 정관입니다."),
    ("habmyeong", "habmueng_basic.hwp", "합명회사 기본정관", "합명회사를 세울 때 쓰는 표준 정관입니다."),
    ("habja", "habja_basic.hwp", "합자회사 기본정관", "합자회사를 세울 때 쓰는 표준 정관입니다."),
]
CAT = "법인·등기"


def probe(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        head = r.read(8)
        size = r.headers.get("Content-Length") or ""
    ok = head.startswith(b"\xd0\xcf\x11\xe0") or head.startswith(b"PK\x03\x04")
    return ok, int(size) if str(size).isdigit() else 0


def main():
    out, bad = [], []
    for slug, fname, name, note in FORMS:
        url = BASE + fname
        try:
            ok, size = probe(url)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{fname}: {e}")
            continue
        if not ok:
            bad.append(f"{fname}: HWP 시그니처 아님")
            continue
        out.append({
            "id": "startbiz-" + slug,
            "name": name,
            "cat": CAT,
            "agency": "중소벤처기업부 온라인법인설립시스템",
            "source": "온라인법인설립시스템(startbiz.go.kr) 기본정관 배포",
            "basis": "온라인법인설립시스템 배포 기본정관",
            "kw": ["정관", "기본정관", "법인설립", "설립", "회사설립", "상법"][:8],
            "note": note,
            "page": "https://www.startbiz.go.kr/board/notice/noticeView.do?key=125&noticeSn=44",
            "pageLabel": "기본정관 배포 안내 열기",
            "formats": [{"type": "hwp", "url": url, "size": size, "filename": fname}],
            "type": "startbiz",
        })
    if bad:
        print("!! 확인 실패:", "; ".join(bad))
        return 1
    json.dump(out, open(os.path.join(ROOT, "data/startbiz.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"기본정관 {len(out)}종 → data/startbiz.json")
    for e in out:
        print(f"  {e['name'][:30]:30s} {e['formats'][0]['size']:>8,d}  {e['formats'][0]['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
