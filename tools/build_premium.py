#!/usr/bin/env python3
"""서식왕 프리미엄 '연말 필수 팩' 6종을 한 번에 만듭니다.

    python3 tools/build_premium.py

forms/premium/ 에 xlsx 5종과 docx 1종을 씁니다. 만든 뒤에는
tools/verify_premium.py 로 값을 검증하세요.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from premium import bizplan, leave, overtime, payroll, planner, review  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/premium")


def main():
    os.makedirs(OUT, exist_ok=True)
    for mod in (payroll, overtime, leave, review, planner, bizplan):
        path = mod.build(OUT)
        print(f"{os.path.getsize(path):>8,}  {os.path.relpath(path, ROOT)}")
    print("완료 — python3 tools/verify_premium.py 로 검증하세요.")


if __name__ == "__main__":
    main()
