#!/usr/bin/env python3
"""라이브(또는 로컬) 서식왕에서 「🌐 인터넷 즉시발급」 창을 열어 확인합니다.

    python3 tools/check_instant.py https://kiyoung762-design.github.io/docuhub/ --shot shots.png

- 버튼 클릭 → 창 열림 → 전체 87종 → 분류 칩 9개 → 카테고리 필터 → 카드 링크 href 확인
- 콘솔 오류(즉시발급 관련) 수집
"""
import argparse
import json
import os
import sys

LD = "/workspace/.sysroot/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(LD):
    os.environ["LD_LIBRARY_PATH"] = LD + ":" + os.environ.get("LD_LIBRARY_PATH", "")
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))

from playwright.sync_api import sync_playwright  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--shot", default="")
    ap.add_argument("--expect", type=int, default=87)
    args = ap.parse_args()

    errors, page_errors = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 420, "height": 900})
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: page_errors.append(str(e)))
        pg.goto(args.url, wait_until="networkidle", timeout=60000)
        pg.wait_for_timeout(1500)

        btn = pg.locator("[data-instant-open]").first
        print("button text:", btn.inner_text().replace("\n", " "))
        btn.click()
        pg.wait_for_selector("#instant-modal:not(.hidden)", timeout=10000)
        pg.wait_for_timeout(600)

        total = pg.locator("#instant-count").inner_text().strip()
        chips = pg.locator("[data-instant-cat]")
        n_chips = chips.count()
        names = [chips.nth(i).inner_text().strip() for i in range(n_chips)]
        print("modal count:", total, "| chips:", n_chips)
        print("chips:", names)

        cards = pg.locator("[data-instant]")
        print("cards rendered:", cards.count())
        first = cards.first
        href = first.get_attribute("href")
        print("first card:", first.inner_text().replace("\n", " | ")[:90])
        print("first href:", href)

        # 분류 필터 하나 눌러 보기
        if n_chips > 2:
            chips.nth(2).click()
            pg.wait_for_timeout(400)
            print("after chip filter cards:", pg.locator("[data-instant]").count())

        # 검색 연동(창 닫고 검색)은 라이브 데이터에 달려 있어 생략

        data = pg.evaluate("() => window.SWINSTANT && window.SWINSTANT.data.length")
        print("SWINSTANT.data:", data)

        if args.shot:
            os.makedirs(os.path.dirname(args.shot) or ".", exist_ok=True)
            pg.screenshot(path=args.shot, full_page=False)
            print("shot:", args.shot)

        b.close()

    rel = [e for e in errors if "instant" in e.lower() or "syntax" in e.lower()]
    print("console errors:", len(errors), "| instant-related:", rel[:5])
    print("page errors:", page_errors[:3])
    ok = (str(args.expect) == total) and data == args.expect and not page_errors and not rel
    print("RESULT:", "OK" if ok else "CHECK")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
