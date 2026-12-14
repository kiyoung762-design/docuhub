#!/usr/bin/env python3
"""경영부 서식 생성 실행 파일."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_insa  # noqa: E402

if __name__ == "__main__":
    sys.argv = [sys.argv[0], "gyeongyeong"] + sys.argv[1:]
    sys.exit(build_insa.main())
