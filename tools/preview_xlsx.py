#!/usr/bin/env python3
"""xlsx 를 PNG 로 그려 눈으로 확인합니다 (빌드 도구, 배포물 아님).

    python3 tools/preview_xlsx.py forms/xlsx/bid-apply.xlsx out.png [--width 1100]

엑셀 화면과 100% 같지는 않지만, 병합·열 너비·행 높이·줄바꿈이 의도대로
들어갔는지 보기 위한 근사 렌더입니다.
"""
import argparse
import sys

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
PX_PER_CHAR = 7.0          # 엑셀 열 너비 1단위 ≈ 7px
PX_PER_PT = 96 / 72.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("png")
    ap.add_argument("--width", type=int, default=1150)
    ap.add_argument("--sheet", type=int, default=0)
    args = ap.parse_args()

    wb = load_workbook(args.xlsx)
    ws = wb.worksheets[args.sheet]
    max_row = ws.max_row
    max_col = ws.max_column

    # 열 너비(px)
    widths = []
    for c in range(1, max_col + 1):
        dim = ws.column_dimensions.get(get_column_letter(c))
        chars = dim.width if dim and dim.width else 8.43
        widths.append(int(chars * PX_PER_CHAR))
    total_w = sum(widths) + 2
    scale = min(1.0, (args.width - 20) / total_w)
    widths = [int(w * scale) for w in widths]

    heights = []
    for r in range(1, max_row + 1):
        dim = ws.row_dimensions.get(r)
        heights.append(int((dim.height if dim and dim.height else 16.8) * PX_PER_PT * scale))

    img = Image.new("RGB", (sum(widths) + 20, sum(heights) + 20), "white")
    d = ImageDraw.Draw(img)
    fs = max(8, int(9.5 * PX_PER_PT * scale))
    font = ImageFont.truetype(FONT_PATH, fs)

    xs = [10]
    for w in widths:
        xs.append(xs[-1] + w)
    ys = [10]
    for h in heights:
        ys.append(ys[-1] + h)

    merges = {}
    for mr in ws.merged_cells.ranges:
        merges[(mr.min_row, mr.min_col)] = (mr.max_row, mr.max_col)

    drawn = set()
    for (r, c), (r2, c2) in merges.items():
        fc = _fill(ws.cell(r, c))
        if fc:
            d.rectangle([xs[c - 1], ys[r - 1], xs[c2], ys[r2]], fill=fc)
        d.rectangle([xs[c - 1], ys[r - 1], xs[c2], ys[r2]], outline=(90, 100, 120))
        for rr in range(r, r2 + 1):
            for cc in range(c, c2 + 1):
                drawn.add((rr, cc))
        _text(d, ws.cell(r, c).value, xs[c - 1], ys[r - 1], xs[c2], ys[r2], font, fs,
              ink=_ink(ws.cell(r, c)))
    for r in range(1, max_row + 1):
        for c in range(1, max_col + 1):
            cell = ws.cell(r, c)
            if (r, c) in drawn:
                continue
            fc = _fill(cell)
            if fc:
                d.rectangle([xs[c - 1], ys[r - 1], xs[c], ys[r]], fill=fc)
            if cell.border and cell.border.left and cell.border.left.style:
                d.rectangle([xs[c - 1], ys[r - 1], xs[c], ys[r]], outline=(90, 100, 120))
            if cell.value:
                _text(d, cell.value, xs[c - 1], ys[r - 1], xs[c], ys[r], font, fs, ink=_ink(cell))
    img.save(args.png)
    print(args.png, img.size, "rows", max_row, "cols", max_col, "merges", len(merges))


def _fill(cell):
    try:
        f = cell.fill
        if f is not None and f.fill_type == "solid" and isinstance(f.fgColor.rgb, str):
            h = f.fgColor.rgb[-6:]
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:  # noqa: BLE001
        pass
    return None


def _ink(cell):
    try:
        col = cell.font.color
        if col is not None and isinstance(col.rgb, str) and len(col.rgb) >= 6:
            h = col.rgb[-6:]
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:  # noqa: BLE001
        pass
    return (20, 20, 20)


def _text(d, value, x0, y0, x1, y1, font, fs, ink=(20, 20, 20)):
    if value is None:
        return
    s = str(value)
    w = max(6, x1 - x0 - 6)
    lines = []
    for para in s.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            if d.textlength(cur + ch, font=font) > w:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
    lh = fs * 1.32
    total = lh * len(lines)
    ty = y0 + max(1, (y1 - y0 - total) / 2)
    for line in lines:
        d.text((x0 + 3, ty), line, fill=ink, font=font)
        ty += lh


if __name__ == "__main__":
    sys.exit(main())
