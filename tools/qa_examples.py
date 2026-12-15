#!/usr/bin/env python3
"""작성 예시 PDF 전수 점검 — 세로로 쌓인 글자·칸을 넘는 글자를 서식별로 센다.

    python3 tools/qa_examples.py            # 요약
    python3 tools/qa_examples.py --detail   # 칸 단위로 어느 글자가 문제인지
"""
import argparse
import json
import os
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_examples as B  # noqa: E402
from reportlab.lib.pagesizes import A4, landscape  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402


def check(fid, detail=False):
    wb = openpyxl.load_workbook(os.path.join(B.ROOT, "forms/xlsx", fid + ".xlsx"))
    ws = wb["서식"] if "서식" in wb.sheetnames else wb.worksheets[0]
    out_map, missed, cut, pairs, n_edit = B.fill_form(ws, fid)
    g = B.Grid(ws)
    pagesize = B.page_size_of(ws)
    usable = pagesize[0] - 2 * 13 * mm
    nrows = cut - 1 if 20 <= cut - 1 < ws.max_row else None
    widths = B.alloc_widths(ws, g, out_map, usable, nrows)
    if abs(sum(widths) - usable) > 1.0:
        print("  !! 표 폭이 쪽 폭과 다름: %s %.1f vs %.1f" % (fid, sum(widths), usable))
    last = min(ws.max_row, nrows or ws.max_row)
    vertical, tight = [], []
    for (r, c) in g.anchors:
        if r > last:
            continue
        got = out_map.get((r, c))
        text = str(got[0] if got else (g.text(r, c) or "")).replace("\x00", "\n").strip()
        if not text or B.is_page_mark(text):
            continue
        mr, mc = g.span.get((r, c), (1, 1))
        wpt = max(8.0, sum(widths[c - 1:c - 1 + mc]) - 3.2)
        size = B.fit_font(text, wpt, B.cell_size(ws.cell(row=r, column=c)),
                          2 if len(B.norm(text)) <= 5 else 3)
        longest = max(B.est_w(ln, size) for ln in text.split("\n"))
        cap = wpt / size
        lines = max(1, -(-int(longest * 100) // int(wpt * 100)))
        if len(B.norm(text)) >= 4 and cap < 2.0 and lines >= 2:
            vertical.append((ws.cell(row=r, column=c).coordinate, round(cap, 1),
                             size, text.replace("\n", " ")[:28]))
        if size <= 6.4 and len(B.norm(text)) >= 4:
            tight.append((ws.cell(row=r, column=c).coordinate, round(cap, 1),
                          size, text.replace("\n", " ")[:28]))
    return vertical, tight, len(out_map) + n_edit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--scope", default="all", choices=["guide", "nonguide", "all"])
    args = ap.parse_args()
    B.register_fonts()
    man = json.load(open(os.path.join(B.OUT, "manifest.json")))
    rows = []
    for f in B.targets_of(scope=args.scope):
        fid = f["id"]
        path = os.path.join(B.OUT, fid + ".pdf")
        if not os.path.exists(path):
            continue
        if man.get(fid, {}).get("method") == "summary":
            rows.append({"id": fid, "name": f["name"], "vertical": [], "tight": [],
                         "filled": man[fid]["filled"], "method": "summary"})
            continue
        vertical, tight, filled = check(fid, args.detail)
        rows.append({"id": fid, "name": f["name"], "vertical": vertical,
                     "tight": tight, "filled": filled, "method": "grid"})
    rows.sort(key=lambda r: (-len(r["vertical"]), -len(r["tight"])))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print("%-34s %-34s 세로 %3d · 작은글자 %3d · 채움 %3d" % (
            r["id"], r["name"][:34], len(r["vertical"]), len(r["tight"]), r["filled"]))
        if args.detail and r["vertical"]:
            for v in r["vertical"][:8]:
                print("      ", v)
    print("총 %d종 · 세로글자 있는 서식 %d종" % (
        len(rows), sum(1 for r in rows if r["vertical"])))


if __name__ == "__main__":
    main()
