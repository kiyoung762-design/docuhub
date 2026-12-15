#!/usr/bin/env python3
"""서식왕 미리보기 HTML 만들기 — forms/ 의 xlsx·docx 를 브라우저에서 바로 보는 HTML 로 굽습니다.

    python3 tools/build_previews.py            # 새로 바뀐 파일만 (색인 forms.js 기준)
    python3 tools/build_previews.py --force    # 전부 다시
    python3 tools/build_previews.py --only 설명  # 이름에 '설명'이 든 서식만

- 결과: previews/<forms 안 경로>.html  (예: forms/civil/leave-request.xlsx → previews/civil/leave-request.xlsx.html)
- 앱(app.js)이 미리보기 창에서 이 HTML 을 fetch 해 iframe 에 넣습니다. 라이브러리 없이 도는 정적 파일입니다.
- xlsx: 병합·열너비·글꼴·채우기를 살려 표로, 시트가 여럿이면 탭으로 나눕니다.
       수식 칸은 계산값이 없으면 비어 보입니다(내려받아 열면 계산됩니다) — 안내 줄을 넣습니다.
- docx: 문단·표를 본문 순서대로 A4 폭에 맞춰 그립니다.
- 링크(HWP·PDF)는 미리보기 대상이 아닙니다. 앱이 PDF 는 iframe, HWP 는 안내 문구로 처리합니다.
"""
import argparse
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "previews")
SKIP_DIRS = ("xlsx-chunks",)

CSS = """
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#efeadd;font-family:"Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",sans-serif;color:#1b2333}
.wrap{padding:10px}
.sheet{background:#fff;margin:0 auto 14px;padding:14px 12px;box-shadow:0 2px 10px -6px #0006;max-width:100%;overflow-x:auto}
.tabs{display:flex;gap:4px;flex-wrap:wrap;padding:0 2px 8px;position:sticky;top:0;background:#efeadd;z-index:5}
.tab{border:1.5px solid #d8c6a4;background:#fff;color:#7a6448;border-radius:999px;padding:5px 11px;font-size:11.5px;font-weight:800;font-family:inherit}
.tab.on{background:#ffb200;border-color:#ffb200;color:#3a2a00}
table{border-collapse:collapse;table-layout:fixed;width:100%}
td{border:1px solid #b6becf;padding:2px 4px;font-size:11px;line-height:1.45;vertical-align:middle;word-break:break-all;overflow-wrap:anywhere}
td.l{text-align:left}td.c{text-align:center}td.r{text-align:right}td.e{border:0}
h2{font-size:13px;margin:0 0 8px;color:#1f2a44}
p.para{margin:0 0 5px;font-size:12px;line-height:1.65;word-break:keep-all}
p.pc{text-align:center}p.pr{text-align:right}
p.h1{font-size:19px;font-weight:800;text-align:center;margin:6px 0 10px;letter-spacing:.05em}
p.h2s{font-size:12px;font-weight:800;margin:12px 0 4px;padding-bottom:3px;border-bottom:1.5px solid #c9a227}
p.meta{font-size:10px;color:#8a93a6;text-align:right;margin:0 0 8px}
.note{margin:10px auto 0;max-width:820px;font-size:10.5px;color:#8a7860;line-height:1.5;text-align:center}
.dtable{margin:0 auto 10px;max-width:100%;overflow-x:auto}
.dtable td{border:1px solid #c8cedc;padding:5px 7px;font-size:11px;vertical-align:top}
.dtable td.hd{background:#e8edf6;font-weight:800;color:#1f2a44;text-align:center}
"""


def esc(s):
    return html.escape(str(s), quote=False).replace("\n", "<br>")


def color_of(c):
    """openpyxl 색 → #rrggbb (없거나 흰색이면 None)."""
    try:
        rgb = c.rgb if c is not None and c.type == "rgb" else None
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(rgb, str) or rgb in ("00000000", "FFFFFFFF"):
        return None
    return "#" + rgb[-6:]


def style_of(cell):
    f = cell.font
    fill = color_of(cell.fill.fgColor) if cell.fill is not None and cell.fill.patternType else None
    al = (cell.alignment.horizontal or "") if cell.alignment is not None else ""
    cls = {"left": "l", "right": "r", "justify": "l", "center": "c"}.get(al, "")
    st = []
    if f is not None:
        if f.bold:
            st.append("font-weight:700")
        size = getattr(f, "size", None)
        if size and abs(float(size) - 11) > 0.4:
            st.append(f"font-size:{max(7.5, float(size) * 1.18):.1f}px")
        fc = color_of(f.color)
        if fc and fc != "#000000":
            st.append(f"color:{fc}")
    if fill:
        st.append(f"background:{fill}")
    return cls, ";".join(st), bool(fill)


def sheet_html(ws, wide):
    """워크시트 하나 → 표 HTML."""
    max_row = ws.max_row or 0
    max_col = ws.max_column or 0
    if not max_row or not max_col:
        return "<p class=para>(빈 시트)</p>"
    max_row = min(max_row, 200)
    max_col = min(max_col, 30)

    merged = {}
    covered = set()
    for rng in ws.merged_cells.ranges:
        r1, c1, r2, c2 = rng.min_row, rng.min_col, rng.max_row, rng.max_col
        if r1 > max_row or c1 > max_col:
            continue
        merged[(r1, c1)] = (min(r2, max_row) - r1 + 1, min(c2, max_col) - c1 + 1)
        for r in range(r1, min(r2, max_row) + 1):
            for c in range(c1, min(c2, max_col) + 1):
                if (r, c) != (r1, c1):
                    covered.add((r, c))

    widths = []
    for c in range(1, max_col + 1):
        w = ws.column_dimensions[chr(64 + c) if c <= 26 else "A" + chr(64 + c - 26)].width
        widths.append(max(22, min(240, int((w or 8.43) * 7.2))))
    cols = "".join(f'<col style="width:{w}px">' for w in widths)

    rows = []
    for r in range(1, max_row + 1):
        tds = []
        for c in range(1, max_col + 1):
            if (r, c) in covered:
                continue
            cell = ws.cell(row=r, column=c)
            val = cell.value
            if isinstance(val, str) and val.startswith("="):
                val = ""
            cls, st, has_fill = style_of(cell)
            span = merged.get((r, c))
            empty = val in (None, "") and not has_fill and not span
            classes = ([cls] if cls else []) + (["e"] if empty else [])
            attrs = f' class="{" ".join(classes)}"' if classes else ""
            if st:
                attrs += f' style="{st}"'
            if span:
                rs, cs = span
                if rs > 1:
                    attrs += f' rowspan="{rs}"'
                if cs > 1:
                    attrs += f' colspan="{cs}"'
            txt = esc(val) if val not in (None, "") else "&nbsp;"
            tds.append(f"<td{attrs}>{txt}</td>")
        if tds:
            rows.append("<tr>" + "".join(tds) + "</tr>")
    if not rows:
        return "<p class=para>(빈 시트)</p>"
    return f'<table><colgroup>{cols}</colgroup>{"".join(rows)}</table>'


def xlsx_html(path, title):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    parts, tabs = [], []
    for i, name in enumerate(wb.sheetnames):
        ws = wb[name]
        body = sheet_html(ws, True)
        parts.append(f'<div class="sheet" id="sh{i}"' + ("" if i == 0 else ' style="display:none"') + f">{body}</div>")
        tabs.append(f'<button type="button" class="tab{" on" if i == 0 else ""}" data-t="{i}">{esc(name)}</button>')
    tabbar = ""
    js = ""
    if len(wb.sheetnames) > 1:
        tabbar = '<div class="tabs">' + "".join(tabs) + "</div>"
        js = ("<script>document.querySelectorAll('.tab').forEach(function(b){b.addEventListener('click',"
              "function(){document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});"
              "b.classList.add('on');document.querySelectorAll('.sheet').forEach(function(s){s.style.display='none'});"
              "document.getElementById('sh'+b.getAttribute('data-t')).style.display='';"
              "window.scrollTo(0,0);});});</script>")
    note = ('<div class="note">화면에 보이는 그대로의 표입니다. 회색·빈 칸은 자동 계산(수식) 칸이라 '
            '미리보기에서는 값이 비어 있을 수 있어요 — 내려받아 열면 계산됩니다.</div>')
    return page(title, tabbar + "".join(parts) + note + js)


def docx_html(path, title):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(path)
    out = ['<div class="sheet">']
    body = doc.element.body
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            p = Paragraph(child, doc)
            text = p.text.strip()
            if not text:
                out.append('<p class="para" style="height:6px"></p>')
                continue
            sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
            size = max(sizes) if sizes else 10.5
            bold = any(r.font.bold for r in p.runs)
            align = str(p.alignment) if p.alignment is not None else ""
            cls = "para"
            st = f"font-size:{max(9, min(26, size * 1.15)):.1f}px"
            if "CENTER" in align:
                cls += " pc"
            elif "RIGHT" in align:
                cls += " pr"
            if bold and size >= 16:
                cls = "para h1"
                st = ""
            elif bold and size >= 10.5 and len(text) < 40:
                cls = "para h2s"
                st = ""
            if len(text) < 60 and (text.startswith("문서번호") or "작성일  20" in text):
                cls = "para meta"
                st = ""
            out.append(f'<p class="{cls}" style="{st}">{esc(text)}</p>')
        elif tag == "tbl":
            t = Table(child, doc)
            rows = []
            for row in t.rows:
                tds = []
                for cell in row.cells:
                    txt = "\n".join(p.text for p in cell.paragraphs).strip()
                    hd = cell.paragraphs and any(r.font.bold for p in cell.paragraphs for r in p.runs)
                    tds.append(f'<td class="{"hd" if hd and len(txt) < 20 else ""}">{esc(txt) or "&nbsp;"}</td>')
                rows.append("<tr>" + "".join(tds) + "</tr>")
            out.append('<div class="dtable"><table>' + "".join(rows) + "</table></div>")
    out.append("</div>")
    return page(title, "".join(out))


def page(title, body):
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body><div class=\"wrap\">"
            f"{body}</div></body></html>")


def local_entries():
    """forms.js 색인에서 로컬 xlsx·docx 파일만 뽑습니다 (url → 이름)."""
    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    forms = json.loads(re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S).group(1))
    seen = {}
    for f in forms:
        for x in f.get("formats", []):
            url = str(x.get("url") or "")
            if url.startswith("http") or not url.endswith((".xlsx", ".docx")):
                continue
            if not os.path.isfile(os.path.join(ROOT, url)):
                continue
            seen[url] = f["name"]
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()

    targets = local_entries()
    items = sorted(targets.items())
    if args.only:
        items = [(u, n) for u, n in items if args.only in n or args.only in u]
    made = skipped = 0
    problems = []
    t0 = time.time()
    for url, name in items:
        src = os.path.join(ROOT, url)
        dst = os.path.join(OUT, url[len("forms/"):] + ".html") if url.startswith("forms/") else None
        if dst is None:
            continue
        if not args.force and os.path.isfile(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            skipped += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            body = xlsx_html(src, name) if url.endswith(".xlsx") else docx_html(src, name)
        except Exception as e:  # noqa: BLE001
            problems.append((url, str(e)))
            continue
        open(dst, "w", encoding="utf-8").write(body)
        made += 1
        if made % 200 == 0:
            print(f"  … {made}개 ({time.time() - t0:.0f}초)")

    total = sum(os.path.getsize(os.path.join(dp, f))
                for dp, _dn, fn in os.walk(OUT) for f in fn)
    print(f"미리보기 {made}개 생성 · {skipped}개 최신 · 문제 {len(problems)}개 · "
          f"전체 {total / 1048576:.1f}MB ({time.time() - t0:.0f}초)")
    for u, e in problems[:10]:
        print("   !", u, e)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
