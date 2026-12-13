#!/usr/bin/env python3
"""HWP 서식을 엑셀(XLSX) 편집본으로 바꿔 봅니다 (빌드 타임, 참고본).

    python3 tools/convert_hwp_xlsx.py --chunk 1/6     # 나눠서 변환·검증
    python3 tools/convert_hwp_xlsx.py --apply         # 검증 통과분만 색인에 붙임
    python3 tools/convert_hwp_xlsx.py --only law-18161421

HWP 는 pyhwp(hwp5proc) 로 풀어 표 구조(행·열·병합)와 글자를 읽고 openpyxl 로 XLSX 를
만듭니다. 표 구조·한글이 살아 있는지(표 1개 이상, 채워진 칸 12개 이상, 한글 20자 이상,
원문 글자 대비 75% 이상 보존, 깨진 글자 없음) 확인해 통과한 것만 싣습니다.
통과하지 못한 서식은 앱에서 '엑셀판 요청' 메일 버튼으로 안내합니다.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/xlsx")
CACHE = os.path.join(ROOT, "tmp/hwp-cache")
REPORT = os.path.join(ROOT, "data/xlsx-report.json")
X = "{urn:hancom.hwpml}"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

FONT = "맑은 고딕"
LINE = Side(style="thin", color="9AA5B4")
BORDER = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)

# 통과 기준
MIN_CELLS, MIN_HANGUL, MIN_RECALL = 12, 20, 0.75


def hwp5proc():
    exe = shutil.which("hwp5proc") or os.path.join(os.path.expanduser("~"), ".local/bin/hwp5proc")
    if os.path.exists(exe):
        return [exe]
    return [sys.executable, "-m", "hwp5.hwp5proc"]


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def para_text(par):
    out = []
    for node in par.iter():
        if node.tag == "Text" and node.text:
            out.append(node.text)
    text = "".join(out)
    text = text.replace("\u00a0", " ")
    return text.strip()


def parse_hwpml(path):
    """HWPML XML 에서 표 목록과 문서 전체 글자를 뽑습니다."""
    raw = subprocess.run(hwp5proc() + ["xml", path], capture_output=True, timeout=240)
    if raw.returncode != 0:
        raise RuntimeError("hwp5proc 실패: " + raw.stderr.decode("utf-8", "replace")[:120])
    root = ET.fromstring(raw.stdout)
    plain = " ".join(t for t in (n.text for n in root.iter("Text")) if t)
    tables = []
    for tc in root.iter("TableControl"):
        body = tc.find("TableBody")
        if body is None:
            continue
        cells = {}
        max_row = max_col = 0
        for row in body.findall("TableRow"):
            for cell in row.findall("TableCell"):
                try:
                    r = int(cell.get("row", "0"))
                    c = int(cell.get("col", "0"))
                except ValueError:
                    continue
                cs = int(cell.get("colspan", "1") or 1)
                rs = int(cell.get("rowspan", "1") or 1)
                paras = [para_text(p) for p in cell.findall("Paragraph")]
                text = "\n".join(p for p in paras if p)
                cells[(r, c)] = {"text": text, "cs": cs, "rs": rs}
                max_row = max(max_row, r + rs)
                max_col = max(max_col, c + cs)
        if not cells:
            continue
        tables.append({"cells": cells, "rows": max_row, "cols": max_col,
                       "nonempty": sum(1 for v in cells.values() if v["text"])})
    return tables, plain


def write_xlsx(tables, path):
    wb = Workbook()
    wb.remove(wb.active)
    used = [t for t in tables if t["rows"] >= 2 and t["nonempty"] >= 4]
    for ti, t in enumerate(used, 1):
        ws = wb.create_sheet("서식" if ti == 1 else f"표{ti}")
        for (r, c), cell in sorted(t["cells"].items()):
            x = ws.cell(row=r + 1, column=c + 1, value=cell["text"] or None)
            x.font = Font(name=FONT, size=9.5)
            length = len(cell["text"] or "")
            x.alignment = Alignment(wrap_text=True, vertical="center",
                                    horizontal="center" if length <= 14 else "left")
            x.border = BORDER
            if cell["cs"] > 1 or cell["rs"] > 1:
                try:
                    ws.merge_cells(start_row=r + 1, start_column=c + 1,
                                   end_row=r + cell["rs"], end_column=c + cell["cs"])
                except Exception:  # noqa: BLE001
                    pass
        for c in range(1, t["cols"] + 1):
            longest = max([len(v["text"]) for (r, cc), v in t["cells"].items() if cc == c - 1] or [8])
            ws.column_dimensions[get_column_letter(c)].width = min(40, max(9, longest * 1.05))
        ws.sheet_view.showGridLines = False
        ws.page_setup.paperSize = 9
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_options.horizontalCentered = True
    if not wb.sheetnames:
        return None
    wb.save(path)
    return used


def tokens(text):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", text) if len(t) >= 2]


def check(path, plain):
    wb = load_workbook(path)
    cells, hangul, bad = 0, 0, 0
    texts = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.strip():
                    texts.append(c.value)
                    cells += 1
                    hangul += len(re.findall(r"[가-힣]", c.value))
                    bad += c.value.count("\ufffd")
    joined = " ".join(texts)
    src = tokens(plain)
    recall = (sum(1 for t in src if t in joined) / len(src)) if src else 0
    ok = cells >= MIN_CELLS and hangul >= MIN_HANGUL and recall >= MIN_RECALL and not bad
    return {"cells": cells, "hangul": hangul, "recall": round(recall, 3), "badChars": bad, "ok": ok}


def convert(entry, hwp_url):
    key = entry["id"]
    hwp_path = os.path.join(CACHE, key + ".hwp")
    try:
        download(hwp_url, hwp_path)
        with open(hwp_path, "rb") as f:
            head = f.read(8)
        if head.startswith(b"PK"):
            return {"id": key, "name": entry["name"], "ok": False, "error": "HWPX 형식(변환 미지원)"}
        tables, plain = parse_hwpml(hwp_path)
    except Exception as e:  # noqa: BLE001
        return {"id": key, "name": entry["name"], "ok": False, "error": str(e)[:140]}
    if not tables:
        return {"id": key, "name": entry["name"], "ok": False, "error": "표를 찾지 못함"}
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, key + ".xlsx")
    try:
        used = write_xlsx(tables, out)
        if not used:
            return {"id": key, "name": entry["name"], "ok": False, "error": "쓸 만한 표가 없음"}
        res = check(out, plain)
    except Exception as e:  # noqa: BLE001
        return {"id": key, "name": entry["name"], "ok": False, "error": "xlsx 실패: " + str(e)[:100]}
    res.update({"id": key, "name": entry["name"], "tables": len(used),
                "size": os.path.getsize(out), "file": f"forms/xlsx/{key}.xlsx"})
    if not res["ok"]:
        os.remove(out)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", help="i/n")
    ap.add_argument("--only")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.2)
    args = ap.parse_args()

    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    chunk_dir = os.path.join(ROOT, "data/xlsx-chunks")
    os.makedirs(chunk_dir, exist_ok=True)

    if args.apply:
        results = {}
        for name in os.listdir(chunk_dir):
            if name.endswith(".json"):
                for r in json.load(open(os.path.join(chunk_dir, name), encoding="utf-8")):
                    prev = results.get(r["id"])
                    if prev is None or (r.get("ok") and not prev.get("ok")):
                        results[r["id"]] = r
        added = 0
        for e in entries:
            r = results.get(e["id"])
            if not r:
                continue
            fmts = [f for f in e.get("formats", []) if f["type"] != "xlsx"]
            if r.get("ok"):
                fmts.append({"type": "xlsx", "url": r["file"], "size": r["size"],
                             "filename": os.path.basename(r["file"]), "label": "XLSX(참고)"})
                added += 1
            e["formats"] = fmts
            e["xlsxOk"] = bool(r.get("ok"))
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        from build_index import write_forms
        write_forms(entries)
        okr = sum(1 for r in results.values() if r.get("ok"))
        json.dump({"converted": len(results), "ok": okr,
                   "items": sorted(results.values(), key=lambda x: x["id"])},
                  open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"변환 시도 {len(results)} · 통과 {okr} · 색인 반영 {added}")
        return 0

    todo = [e for e in entries if any(f["type"] == "hwp" for f in e.get("formats", []))]
    if args.only:
        todo = [e for e in todo if e["id"] in set(args.only.split(","))]
    if args.chunk:
        i, n = (int(x) for x in args.chunk.split("/"))
        todo = todo[i - 1::n]
    out, okn = [], 0
    for e in todo:
        hwp = next(f["url"] for f in e["formats"] if f["type"] == "hwp")
        r = convert(e, hwp)
        out.append(r)
        if r.get("ok"):
            okn += 1
            print(f"OK   {e['name'][:30]:30s} 표{r['tables']} 칸{r['cells']:4d} 한글{r['hangul']:5d} 보존{r['recall']:.2f}")
        else:
            print(f"SKIP {e['name'][:30]:30s} {r.get('error', '검증 미달')}")
        time.sleep(args.sleep)
    name = args.chunk.replace("/", "-") if args.chunk else "all"
    json.dump(out, open(os.path.join(chunk_dir, f"{name}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n{len(out)}건 시도 · 통과 {okn}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
