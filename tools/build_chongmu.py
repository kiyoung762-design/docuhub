#!/usr/bin/env python3
"""총무부 서식 생성 실행 파일 — tools/build_insa.py 를 총무부 정의로 부릅니다."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_insa  # noqa: E402

if __name__ == "__main__":
    sys.argv = [sys.argv[0], "chongmu"] + sys.argv[1:]
    sys.exit(build_insa.main())
