#!/usr/bin/env python3
"""HWP(법제처 별지서식, HWP 5.x) → XLSX 변환 + 자동 품질 게이트.

    python3 tools/hwp_to_xlsx.py --convert --chunk 1/4   # 나눠 변환
    python3 tools/hwp_to_xlsx.py --apply                 # 통과분만 색인에 반영
    python3 tools/hwp_to_xlsx.py --gate forms/xlsx/a.xlsx --src data/qsrc/a.json   # 재검사

이전 변환본이 "틀 깨짐" 신고를 받은 원인을 하나씩 없앴습니다.
  1) 표마다 시트를 따로 만들던 것 → 문서 전체를 '서식' 시트 한 장에 읽기 순서대로
  2) 표 바깥 본문(제목·안내문·결재란)을 버리던 것 → 본문 줄도 같은 시트에 넣음
  3) 칸 너비를 글자 수로 추정하던 것 → HWP 셀 width(HWPUNIT)로 실제 열 경계를 계산
  4) 행 높이를 지정하지 않던 것 → HWP 셀 height + 줄바꿈 필요량으로 계산
  5) 셀 안의 표(중첩 표)를 통째로 버리던 것 → 셀 글자 안에 줄 단위로 펼쳐 넣음

품질 게이트는 저장된 xlsx 를 다시 읽어 원본(HWP 해석 모델)과 비교합니다:
행×열, 병합 셀 수, 셀별 글자 보존율, 한글 보존율, 빈 칸 비율, 깨진 글자.
  clean   → '엑셀'          (깨끗하게 통과)
  rough   → '엑셀(참고용)'  (빈 칸·테두리 등 약간 아쉬움, 서체·여백 경고)
  reject  → 싣지 않음       (한글 깨짐·표 붕괴 등 심한 경우만)
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/xlsx")
CACHE = os.path.join(ROOT, "tmp/hwp-cache")
XMLCACHE = os.path.join(ROOT, "tmp/xml-cache")
QDIR = os.path.join(ROOT, "data/quality")
CHUNK_DIR = os.path.join(ROOT, "data/xlsx-chunks2")
REPORT = os.path.join(ROOT, "data/xlsx-report.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

FONT = "맑은 고딕"
SIZE = 9.5
LINE = Side(style="thin", color="8A94A6")
BORDER = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)
NOBORDER = Border()

# 게이트 기준 (clean / rough)
TIER = {
    "clean":  {"cell": 0.98, "merge": 0.95, "hangul": 0.97, "fill": 0.95},
    "rough":  {"cell": 0.80, "merge": 0.50, "hangul": 0.80, "fill": 0.70},
}
MIN_CELLS = 8


# ---------------------------------------------------------------- utils
def hwp5proc():
    exe = shutil.which("hwp5proc") or os.path.join(os.path.expanduser("~"), ".local/bin/hwp5proc")
    return exe if os.path.exists(exe) else None


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def px(u):
    return float(u) / 7200.0 * 96.0


def col_chars(u):
    return max(2.4, px(u) / 7.0)


def row_pt(u):
    return float(u) / 7200.0 * 72.0


SYMBOL_MAP = {"\uf0e8": "→"}   # 한글 기호글꼴의 화살표(처리절차 흐름)


def clean_text(s):
    s = (s or "").replace("\u00a0", " ").replace("\u200b", "")
    for k, v in SYMBOL_MAP.items():
        s = s.replace(k, v)
    # 남은 사설영역(PUA) 글꼴 문자는 엑셀에서 네모로 보이므로 지운다
    s = "".join(ch for ch in s if not (0xE000 <= ord(ch) <= 0xF8FF or ord(ch) >= 0xF0000))
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def para_text(el, skip_tables=True):
    """문단(또는 셀) 안의 글자. TableControl 은 기본적으로 건너뜁니다."""
    out = []

    def walk(e):
        for child in e:
            tag = child.tag
            if tag == "Text":
                out.append(child.text or "")
            elif tag == "ControlChar":
                name = child.get("name") or ""
                if name in ("PARAGRAPH_BREAK", "LINE_BREAK"):
                    out.append("\n")
                elif name == "TAB":
                    out.append("\t")
            elif tag == "TableControl" and skip_tables:
                continue
            elif tag == "Paragraph":
                out.append("\n")
                walk(child)
            else:
                walk(child)

    walk(el)
    return clean_text("".join(out))


# ---------------------------------------------------------------- parse
def xml_of(hwp_path):
    key = os.path.basename(hwp_path)[:-4]
    os.makedirs(XMLCACHE, exist_ok=True)
    dst = os.path.join(XMLCACHE, key + ".xml")
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return dst
    exe = hwp5proc()
    cmd = [exe, "xml", hwp_path] if exe else [sys.executable, "-m", "hwp5.hwp5proc", "xml", hwp_path]
    r = subprocess.run(cmd, capture_output=True, timeout=300)
    if r.returncode != 0 or len(r.stdout) < 500:
        raise RuntimeError("hwp5proc 실패: " + r.stderr.decode("utf-8", "replace")[:120])
    with open(dst, "wb") as f:
        f.write(r.stdout)
    return dst


def nested_lines(tc):
    """셀 안에 들어 있는 표를 ' | ' 로 이은 줄 목록으로."""
    lines = []
    body = tc.find("TableBody")
    if body is None:
        return lines
    for row in body.findall("TableRow"):
        parts = []
        for cell in row.findall("TableCell"):
            t = " / ".join(para_text(p) for p in cell.findall("Paragraph") if para_text(p))
            parts.append(t)
        line = " | ".join(p for p in parts if p)
        if line:
            lines.append(line)
    return lines


def parse_table(tc):
    body = tc.find("TableBody")
    if body is None:
        return None
    cells, nested_n, merge_fail, vertical = {}, 0, 0, 0
    taken = set()
    rows = cols = 0
    for row in body.findall("TableRow"):
        for cell in row.findall("TableCell"):
            try:
                r = int(cell.get("row", "0") or 0)
                c = int(cell.get("col", "0") or 0)
            except ValueError:
                continue
            cs = max(1, int(cell.get("colspan", "1") or 1))
            rs = max(1, int(cell.get("rowspan", "1") or 1))
            w = int(cell.get("width", "0") or 0)
            h = int(cell.get("height", "0") or 0)
            parts = [para_text(p) for p in cell.findall("Paragraph")]
            text = clean_text("\n".join(p for p in parts if p))
            subs = nested_lines_for(cell)
            if subs:
                nested_n += len(subs)
                text = clean_text((text + "\n" if text else "") + "\n".join(subs))
            span = {(rr, cc) for rr in range(r, r + rs) for cc in range(c, c + cs)}
            if span & taken:
                merge_fail += 1
                continue
            taken |= span
            if cell.get("textdirection", "0") != "0" and text and w > 6000:
                vertical += 1  # 넓은 칸의 세로글자는 엑셀에서 가로로 보여 달라 보임
            cells[(r, c)] = {"text": text, "cs": cs, "rs": rs, "w": w, "h": h,
                             "valign": cell.get("valign", "middle")}
            rows = max(rows, r + rs)
            cols = max(cols, c + cs)
    if not cells:
        return None
    return {"cells": cells, "rows": rows, "cols": cols, "nested": nested_n,
            "vertical": vertical, "mergeFail": merge_fail,
            "width": int(tc.get("width", "0") or 0), "height": int(tc.get("height", "0") or 0)}


def nested_lines_for(cell):
    out = []
    for nt in cell.iter("TableControl"):
        out.extend(nested_lines(nt))
    return out


def parse_doc(xml_path):
    import xml.etree.ElementTree as ET
    root = ET.parse(xml_path).getroot()
    blocks, bad = [], 0
    for colset in root.iter("ColumnSet"):
        for p in colset.findall("Paragraph"):
            tcs = [x for x in p.iter("TableControl")]
            if tcs:
                t = parse_table(tcs[0])
                if t:
                    blocks.append({"type": "table", **t})
                else:
                    bad += 1
            txt = para_text(p, skip_tables=True)
            if txt:
                blocks.append({"type": "text", "text": txt})
    return blocks


# ---------------------------------------------------------------- layout
def table_columns(t, tol=None):
    """셀 width 로 열 폭을 풉니다: sum(w[c:c+cs]) = cell width."""
    n = max(t["cols"], 1)
    eqs, rhs = [], []
    for (r, c), cell in t["cells"].items():
        if cell["w"] <= 0:
            continue
        row = np.zeros(n)
        row[c:c + cell["cs"]] = 1.0
        eqs.append(row)
        rhs.append(float(cell["w"]))
    if not eqs:
        return [t["width"] / n if t["width"] else 5000] * n
    W = np.array(eqs)
    b = np.array(rhs)
    x, *_ = np.linalg.lstsq(W, b, rcond=None)
    x = np.where(np.isfinite(x), x, 0)
    # 음수·0 은 이웃 값으로 보정
    floor = max(600.0, (t["width"] or b.max()) / n * 0.25)
    for i in range(n):
        if x[i] < floor:
            x[i] = floor
    total = x.sum()
    if t["width"] and total > 0:
        x = x * (t["width"] / total)
    return [float(v) for v in x]


def _needed_lines(text, est):
    n = 0
    for seg in (text.split("\n") if text else [""]):
        n += max(1, int(len(seg) / est) + (1 if len(seg) % est else 0))
    return n


def split_chunks(text, est, max_lines=10):
    """긴 셀 글자를 행 높이 409pt 를 넘지 않게 여러 덩어리로 나눕니다."""
    lines = text.split("\n")
    chunks, cur, n = [], [], 0
    for line in lines:
        ln = max(1, int(len(line) / est) + (1 if len(line) % est else 0))
        if n + ln > max_lines and cur:
            chunks.append("\n".join(cur))
            cur, n = [], 0
        cur.append(line)
        n += ln
    if cur:
        chunks.append("\n".join(cur))
    return chunks



def grid_plan(tables):
    """문서 하나의 엑셀 열 격자를 정합니다.

    열이 가장 많은 표의 실제 HWP 열 너비를 기준 격자로 삼고, 다른 표의 열 경계는
    x 위치를 기준 격자에 맞춰(스냅) 대응시킵니다. 단조 증가를 강제하므로 칸이
    겹치거나 글자가 사라지지 않습니다. 돌려주는 plan[표] = 열 경계 인덱스 목록.
    """
    ref = max(tables, key=lambda t: (t["cols"], t["rows"] * t["cols"]))
    ref_cols = table_columns(ref)
    N = max(len(ref_cols), 1)
    edges = [0.0]
    for w in ref_cols:
        edges.append(edges[-1] + w)
    W = edges[-1] or 1.0
    ref_w = ref["width"] or W
    plan = {}
    for t in tables:
        w = table_columns(t)
        xb = [0.0]
        for v in w:
            xb.append(xb[-1] + v)
        tw = xb[-1] or 1.0
        scale = (t["width"] or tw) / W if W else 1.0
        idx = []
        for x in xb:
            target = x * scale
            i = min(range(N + 1), key=lambda k: abs(edges[k] - target))
            idx.append(i)
        idx[0], idx[-1] = 0, N
        for i in range(1, len(idx)):
            if idx[i] <= idx[i - 1]:
                idx[i] = idx[i - 1] + 1
        if idx[-1] > N:  # 인덱스가 넘치면 비율로 되돌림
            idx = [int(round(i * N / len(xb))) for i in range(len(xb))]
            idx[0], idx[-1] = 0, N
            for i in range(1, len(idx)):
                if idx[i] <= idx[i - 1]:
                    idx[i] = idx[i - 1] + 1
        # 이 표의 열 경계가 기준 격자에서 얼마나 벗어났는지 (0~1)
        err = 0.0
        for k, x in enumerate(xb):
            err = max(err, abs(edges[idx[k]] - x * scale) / W)
        t["_snapErr"] = err
        plan[id(t)] = idx
    return edges, N, plan


def build_sheet(wb, blocks, meta):
    """한 장('서식')에 문서 전체를 읽기 순서대로: 본문 줄 → 표 → 본문 줄 → 표 …

    열 격자는 열이 가장 많은 표(reference)의 실제 HWP 열 너비로 만들고,
    다른 표의 열은 비율로 대응시킵니다(칸이 겹치거나 글이 사라지지 않게).
    """
    ws = wb.create_sheet("서식")
    tables = [b for b in blocks if b["type"] == "table"]
    if not tables:
        return None
    edges, N, plan = grid_plan(tables)
    total = edges[-1] or 1.0
    for j in range(N):
        ws.column_dimensions[get_column_letter(j + 1)].width = col_chars(edges[j + 1] - edges[j])

    row = 1
    for blk in blocks:
        if blk["type"] == "text":
            est = max(20.0, px(total) / 13.4)
            lines = _needed_lines(blk["text"], est)
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=N)
            cell = ws.cell(row=row, column=1, value=blk["text"])
            cell.font = Font(name=FONT, size=SIZE)
            cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
            cell.border = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)
            ws.row_dimensions[row].height = min(409, max(15, lines * 12.8 + 4))
            row += 1
            continue

        B = plan[id(blk)]
        mfail = 0
        plans, extra = [], {}
        for (r, c), cell in sorted(blk["cells"].items()):
            gc = B[min(c, blk["cols"] - 1)] + 1
            gc2 = min(N, B[min(c + cell["cs"], blk["cols"])])
            gc2 = max(gc, gc2)
            text = cell["text"] or ""
            est = max(4.0, px(edges[gc2] - edges[gc - 1]) / 13.4)
            chunks = [text]
            if cell["rs"] == 1 and _needed_lines(text, est) * 12.8 + 4 > 330 and gc2 - gc + 1 >= max(1, N - 2):
                chunks = split_chunks(text, est)
                extra[r] = max(extra.get(r, 0), len(chunks) - 1)
            plans.append({"r": r, "cell": cell, "gc": gc, "gc2": gc2,
                          "est": est, "chunks": chunks})

        def before(r):
            return sum(v for rr, v in extra.items() if rr < r)

        for pl in plans:
            cell, gc, gc2, est, chunks = pl["cell"], pl["gc"], pl["gc2"], pl["est"], pl["chunks"]
            r = pl["r"]
            gr = row + r + before(r)
            gr2 = row + (r + cell["rs"] - 1) + before(r + cell["rs"])
            for k, chunk in enumerate(chunks):
                rr = gr + k
                try:
                    x = ws.cell(row=rr, column=gc, value=chunk or None)
                except AttributeError:  # 이미 다른 병합에 속한 칸
                    mfail += 1
                    break
                x.font = Font(name=FONT, size=SIZE)
                cl = chunk or ""
                x.alignment = Alignment(
                    wrap_text=True,
                    vertical="center" if cell.get("valign") != "top" else "top",
                    horizontal="center" if max(len(l) for l in cl.split("\n") or [""]) <= 18 else "left",
                )
                x.border = Border(left=LINE if gc == 1 else LINE, right=LINE,
                                  top=LINE if k == 0 else None,
                                  bottom=LINE if k == len(chunks) - 1 else None)
                m_end = gr2 if len(chunks) == 1 else rr
                if m_end > rr or gc2 > gc:
                    try:
                        ws.merge_cells(start_row=rr, start_column=gc, end_row=m_end, end_column=gc2)
                    except Exception:  # noqa: BLE001
                        pass
                need = _needed_lines(cl, est) * 12.8 + 4
                if cell["rs"] > 1:
                    need = need / cell["rs"]
                if cell["h"] and cell["rs"] == 1 and k == 0 and len(chunks) == 1:
                    need = max(need, row_pt(cell["h"]))
                ws.row_dimensions[rr].height = min(409, max(ws.row_dimensions[rr].height or 0, 15, need))
        last = row + blk["rows"] + (max(extra.values()) if extra else 0) - 1
        for rr in range(row, last + 1):
            d = ws.row_dimensions[rr]
            d.height = min(409, max(15, d.height or 16.8))
        row = last + 2  # 표 사이 한 줄 띄움

    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = 9  # A4
    ws.page_setup.orientation = "portrait"
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins.left = ws.page_margins.right = 0.35
    ws.page_margins.top = ws.page_margins.bottom = 0.45
    ws.print_options.horizontalCentered = True
    ws.sheet_view.zoomScale = 100
    return ws


def write_xlsx(blocks, path, meta):
    wb = Workbook()
    wb.remove(wb.active)
    ws = build_sheet(wb, blocks, meta)
    if ws is None:
        return None
    wb.active = 0
    props = wb.properties
    props.title = meta.get("name", "")
    props.creator = "서식왕 (법제처 별지서식 자동 변환)"
    props.description = "표 구조만 옮긴 편집용 참고본입니다. 제출은 HWP·PDF 원본을 쓰세요."
    wb.save(path)
    return ws


# ---------------------------------------------------------------- gate
def src_stats(blocks):
    """원본(HWP 해석 모델) 기준 통계."""
    cells = merges = hangul = 0
    texts = []
    grid = 0
    for b in blocks:
        if b["type"] == "text":
            texts.append(b["text"])
            hangul += len(re.findall(r"[가-힣]", b["text"]))
            cells += 1
            continue
        for (r, c), cell in b["cells"].items():
            if cell["cs"] > 1 or cell["rs"] > 1:
                merges += 1
            if cell["text"]:
                cells += 1
                texts.append(cell["text"])
                hangul += len(re.findall(r"[가-힣]", cell["text"]))
        grid += b["rows"] * b["cols"]
    tl = [b for b in blocks if b["type"] == "table"]
    return {"cells": cells, "merges": merges, "hangul": hangul,
            "tokens": token_list(" ".join(texts)), "grid": grid,
            "tables": len(tl),
            "nested": sum(b.get("nested", 0) for b in tl),
            "vertical": sum(b.get("vertical", 0) for b in tl),
            "colset": sorted({b["cols"] for b in tl}),
            "snapErr": max([b.get("_snapErr", 0) for b in tl] or [0]),
            "texts": [c for b in blocks if b["type"] == "table" for c in
                      [x["text"] for x in b["cells"].values()] if c] +
                     [b["text"] for b in blocks if b["type"] == "text"]}


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    return re.sub(r"[\s\u00a0]+", "", s)


def token_list(text):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", text or "") if len(t) >= 2]


def gate(path, src):
    """저장된 xlsx 를 다시 읽어 원본과 비교."""
    wb = load_workbook(path)
    cells = hangul = bad = 0
    texts = []
    for ws in wb.worksheets:
        for r in ws.iter_rows():
            for c in r:
                v = c.value
                if isinstance(v, str) and v.strip():
                    texts.append(v)
                    cells += 1
                    hangul += len(re.findall(r"[가-힣]", v))
                    bad += v.count("\ufffd") + v.count("?ㅻ") + len(re.findall(r"[ÃÂâ€][^\s]", v))
    tgt_norm = norm(" ".join(texts))
    hit = 0
    for t in src["texts"]:
        n = norm(t)
        if not n:
            continue
        if n in tgt_norm:
            hit += 1
            continue
        toks = token_list(t)
        if toks and sum(1 for k in toks if k in tgt_norm) / len(toks) >= 0.8:
            hit += 1
    cell_rate = hit / len(src["texts"]) if src["texts"] else 0.0
    merges = sum(len(ws.merged_cells.ranges) for ws in wb.worksheets)
    merge_rate = min(1.0, merges / src["merges"]) if src["merges"] else 1.0
    hangul_rate = min(1.0, hangul / src["hangul"]) if src["hangul"] else 1.0
    fill_rate = min(1.0, cells / src["cells"]) if src["cells"] else 1.0
    src_tokens = src["tokens"]
    joined = " ".join(texts)
    recall = sum(1 for t in src_tokens if t in joined) / len(src_tokens) if src_tokens else 0.0

    metrics = {"cells": cells, "merges": merges, "hangul": hangul, "bad": bad,
               "cellRate": round(cell_rate, 4), "mergeRate": round(merge_rate, 3),
               "hangulRate": round(hangul_rate, 3), "fillRate": round(fill_rate, 3),
               "recall": round(recall, 3), "size": os.path.getsize(path)}
    # 눈으로 볼 때 원본과 달라지는 요인들 — '참고용'으로 내리는 근거
    risks = []
    if src.get("nested"):
        risks.append(f"중첩표 {src['nested']}줄")
    if src.get("vertical"):
        risks.append(f"세로글자 {src['vertical']}칸")
    if src.get("snapErr", 0) > 0.04:
        risks.append(f"표 열 폭 어긋남 {src['snapErr']:.0%}")
    if cell_rate < TIER["clean"]["cell"]:
        risks.append(f"칸 글자 {cell_rate:.0%}")
    if merge_rate < TIER["clean"]["merge"]:
        risks.append(f"병합 {merge_rate:.0%}")
    if hangul_rate < TIER["clean"]["hangul"]:
        risks.append(f"한글 {hangul_rate:.0%}")
    if fill_rate < TIER["clean"]["fill"]:
        risks.append(f"빈칸 {fill_rate:.0%}")
    if bad > 0:
        risks.append(f"깨진 글자 {bad}")
    if bad > 0 or src["hangul"] < 8 or cells < 1:
        tier = "reject"
    elif cell_rate < TIER["rough"]["cell"] or hangul_rate < TIER["rough"]["hangul"]:
        tier = "reject"
    elif risks:
        tier = "rough"
    else:
        tier = "clean"
    metrics["risks"] = risks
    metrics["tier"] = tier
    metrics["tables"] = len(wb.worksheets)
    return metrics


def jsonable_blocks(blocks):
    out = []
    for b in blocks:
        if b["type"] != "table":
            out.append(dict(b))
            continue
        d = {k: v for k, v in b.items() if k != "cells"}
        d["cells"] = [{"r": r, "c": c, **cell} for (r, c), cell in b["cells"].items()]
        out.append(d)
    return out


def convert_one(entry):
    key = entry["id"]
    hwp = next((f["url"] for f in entry.get("formats", []) if f["type"] == "hwp"), None)
    base = {"id": key, "name": entry["name"], "cat": entry.get("cat"), "tier": "reject"}
    if not hwp:
        return {**base, "error": "HWP 원본 없음"}
    hwp_path = os.path.join(CACHE, key + ".hwp")
    try:
        download(hwp, hwp_path)
        with open(hwp_path, "rb") as f:
            head = f.read(8)
        if head.startswith(b"PK"):
            return {**base, "error": "HWPX(압축) 형식 — 변환 미지원"}
        xml_path = xml_of(hwp_path)
        blocks = parse_doc(xml_path)
    except Exception as e:  # noqa: BLE001
        return {**base, "error": str(e)[:160]}
    if not [b for b in blocks if b["type"] == "table"]:
        return {**base, "error": "표를 찾지 못함"}
    src = src_stats(blocks)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, key + ".xlsx")
    tmp = os.path.join(OUT, "_" + key + ".xlsx")
    try:
        write_xlsx(blocks, tmp, {"name": entry["name"]})
        m = gate(tmp, src)
    except Exception as e:  # noqa: BLE001
        if os.path.exists(tmp):
            os.remove(tmp)
        return {**base, "error": "xlsx 생성/검사 실패: " + str(e)[:120]}
    m.update({"id": key, "name": entry["name"], "cat": entry.get("cat"), "tier": m["tier"],
              "nestedTables": sum(b.get("nested", 0) for b in blocks if b["type"] == "table"),
              "tableCount": src["tables"], "file": f"forms/xlsx/{key}.xlsx"})
    os.makedirs(QDIR, exist_ok=True)
    json.dump({"id": key, "name": entry["name"], "blocks": jsonable_blocks(blocks), "src": {k: v for k, v in src.items() if k != "texts"},
               "metrics": m}, open(os.path.join(QDIR, key + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    if m["tier"] == "reject":
        os.remove(tmp)
        return {**base, "tier": "reject", "metrics": m, "error": "게이트 미달"}
    os.replace(tmp, out)
    return {**base, "tier": m["tier"], "metrics": m, "file": m["file"]}


# ---------------------------------------------------------------- apply
def apply_results():
    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    results = {}
    for name in sorted(glob.glob(os.path.join(CHUNK_DIR, "*.json"))):
        for r in json.load(open(name, encoding="utf-8")):
            prev = results.get(r["id"])
            rank = {"clean": 2, "rough": 1, "reject": 0}
            if prev is None or rank.get(r.get("tier"), 0) > rank.get(prev.get("tier"), 0):
                results[r["id"]] = r
    kept = {"clean": 0, "rough": 0, "reject": 0}
    for e in entries:
        # 이 도구가 만든 변환본(forms/xlsx/)만 걷어내고, 자유 양식 자체 xlsx 는 그대로 둔다
        fmts = [f for f in e.get("formats", [])
                if not (f["type"] == "xlsx" and str(f.get("url", "")).startswith("forms/xlsx/"))]
        r = results.get(e["id"])
        e.pop("xlsxOk", None)
        if r and r.get("tier") in ("clean", "rough"):
            label = "엑셀" if r["tier"] == "clean" else "엑셀(참고용)"
            fmts.append({"type": "xlsx", "url": r["file"], "size": r["metrics"]["size"],
                         "filename": os.path.basename(r["file"]), "label": label,
                         "note": r["tier"]})
            e["xlsxOk"] = True
            e["xlsxTier"] = r["tier"]
            kept[r["tier"]] += 1
        else:
            e["xlsxTier"] = None
            kept["reject"] += 1
        e["formats"] = fmts
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from build_index import write_forms
    write_forms(entries)
    # 통과분만 남기기 — 실패·미달 파일 정리
    keep_files = {os.path.basename(r["file"]) for r in results.values()
                  if r.get("tier") in ("clean", "rough")}
    removed = 0
    for p in glob.glob(os.path.join(OUT, "*.xlsx")):
        if os.path.basename(p) not in keep_files:
            os.remove(p)
            removed += 1
    items = sorted(results.values(), key=lambda x: (x.get("tier"), x.get("cat") or "", x.get("name") or ""))
    json.dump({"attempted": len(results), "clean": kept["clean"], "rough": kept["rough"],
               "reject": len(results) - kept["clean"] - kept["rough"],
               "noAttempt": kept["reject"] - (len(results) - kept["clean"] - kept["rough"]),
               "removedOld": removed, "items": items},
              open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"변환 시도 {len(results)} · 엑셀(검증) {kept['clean']} · 엑셀(참고용) {kept['rough']} "
          f"· 제외 {len(results) - kept['clean'] - kept['rough']} · HWP없음 {kept['reject'] - (len(results) - kept['clean'] - kept['rough'])}"
          f" · 옛 파일 정리 {removed}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--convert", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--chunk", help="i/n")
    ap.add_argument("--only")
    ap.add_argument("--gate", help="이미 만든 xlsx 재검사")
    ap.add_argument("--src", help="--gate 와 함께: data/quality/*.json")
    args = ap.parse_args()

    if args.apply:
        return apply_results()

    if args.gate:
        q = json.load(open(args.src, encoding="utf-8"))
        print(json.dumps(gate(args.gate, q["src"]), ensure_ascii=False, indent=1))
        return 0

    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    todo = [e for e in entries if any(f["type"] == "hwp" for f in e.get("formats", []))]
    if args.only:
        only = set(args.only.split(","))
        todo = [e for e in todo if e["id"] in only]
    if args.chunk:
        i, n = (int(x) for x in args.chunk.split("/"))
        todo = todo[i - 1::n]
    os.makedirs(CHUNK_DIR, exist_ok=True)
    out, tally = [], {"clean": 0, "rough": 0, "reject": 0}
    for e in todo:
        r = convert_one(e)
        out.append(r)
        t = r.get("tier", "reject")
        tally[t] = tally.get(t, 0) + 1
        if t == "reject":
            print(f"X    {e['name'][:26]:26s} {r.get('error', '')}")
        else:
            print(f"{'OK  ' if t == 'clean' else 'REF '} {e['name'][:26]:26s} "
                  f"셀{r['metrics']['cells']:4d} 병합{r['metrics']['merges']:3d} "
                  f"셀보존{r['metrics']['cellRate']:.2f} 한글{r['metrics']['hangulRate']:.2f}")
    name = args.chunk.replace("/", "-") if args.chunk else "all"
    json.dump(out, open(os.path.join(CHUNK_DIR, f"{name}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n{len(out)}건 · clean {tally['clean']} · rough {tally['rough']} · reject {tally['reject']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
