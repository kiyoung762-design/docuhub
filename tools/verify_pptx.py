#!/usr/bin/env python3
"""PPTX 양식 검사 — 구조·글꼴·넘침(텍스트가 상자 밖으로 나가는지)·표 높이를 봅니다.

    python3 tools/verify_pptx.py                # 요약
   蟒 python3 tools/verify_pptx.py --dump 사업   # 한 파일의 슬라이드별 텍스트
"""
import argparse
import glob
import math
import os
import sys

from pptx import Presentation
from pptx.util import Emu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "forms/pptx")
FONT = "맑은 고딕"
BAD = ("\ufffd",)
SW, SH = 13.333, 7.5


def inch(v):
    return None if v is None else v / 914400.0


def est_lines(text, width_in, size_pt):
    """한글 기준 줄 수 추정 — 글자 폭 ≈ 0.95×글자크기."""
    if not text:
        return 0
    per_line = max(1, int(width_in / (size_pt * 0.95 / 72.0)))
    n = 0
    for seg in str(text).split("\n"):
        n += max(1, math.ceil(len(seg) / per_line))
    return n


def check(path, dump=False):
    prs = Presentation(path)
    problems, notes = [], []
    if abs(inch(prs.slide_width) - SW) > 0.02 or abs(inch(prs.slide_height) - SH) > 0.02:
        problems.append(f"슬라이드 크기 {inch(prs.slide_width):.2f}×{inch(prs.slide_height):.2f}")
    for si, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            x, y = inch(sh.left) or 0, inch(sh.top) or 0
            w, h = inch(sh.width) or 0, inch(sh.height) or 0
            if x < -0.01 or y < -0.01 or x + w > SW + 0.01 or y + h > SH + 0.01:
                problems.append(f"p{si} 도형이 슬라이드 밖 ({x:.2f},{y:.2f},{w:.2f}×{h:.2f})")
            if sh.has_text_frame:
                tf = sh.text_frame
                text = tf.text
                if not text.strip():
                    continue
                for ch in BAD:
                    if ch in text:
                        problems.append(f"p{si} 글자깨짐 {text[:20]!r}")
                sizes = [r.font.size.pt for p in tf.paragraphs for r in p.runs
                         if r.font.size is not None]
                names = {r.font.name for p in tf.paragraphs for r in p.runs if r.font.name}
                if names and names != {FONT}:
                    problems.append(f"p{si} 글꼴 {names} · {text[:16]!r}")
                if not sizes:
                    continue
                size = max(sizes)
                lines = est_lines(text, max(w, 0.4), size)
                need = lines * size * 1.28 / 72.0
                if need > h * 1.35 + 0.06:
                    notes.append(f"p{si} 넘칠 수 있음 h={h:.2f} 필요≈{need:.2f} · {text[:26]!r}")
                if dump:
                    print(f"   [p{si}] ({x:.2f},{y:.2f}) {size:g}pt {text[:70]!r}")
            elif sh.has_table:
                tbl = sh.table
                th = sum(inch(r.height) for r in tbl.rows)
                if y + th > SH - 0.4:
                    problems.append(f"p{si} 표가 아래로 넘침 끝={y + th:.2f}")
                for r in tbl.rows:
                    cells = [c.text for c in r.cells]
                    for c in cells:
                        for ch in BAD:
                            if ch in c:
                                problems.append(f"p{si} 표 글자깨짐 {c[:16]!r}")
                if dump:
                    print(f"   [p{si}] TABLE {len(tbl.rows)}×{len(tbl.columns)} @{y:.2f} h={th:.2f}")
    return problems, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump")
    args = ap.parse_args()
    files = sorted(glob.glob(os.path.join(SRC, "*.pptx")))
    if args.dump:
        files = [f for f in files if args.dump in os.path.basename(f)]
    bad_files = 0
    for f in files:
        problems, notes = check(f, dump=bool(args.dump))
        name = os.path.basename(f)
        if problems:
            bad_files += 1
            print(f"✗ {name}")
            for p in problems:
                print("   ·", p)
        elif notes:
            print(f"△ {name} — 넘침 후보 {len(notes)}")
            for n in notes:
                print("   ·", n)
        else:
            print(f"✓ {name}")
    print(f"\n검사 {len(files)}개 · 문제 {bad_files}개")
    return 1 if bad_files else 0


if __name__ == "__main__":
    sys.exit(main())
