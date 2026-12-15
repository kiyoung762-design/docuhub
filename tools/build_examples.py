#!/usr/bin/env python3
"""관공서 서식 '작성 예시' PDF 만들기.

    python3 tools/build_examples.py                 # 전체 (색인에 있는 대상)
    python3 tools/build_examples.py --only biz-reg  # 한 서식만
    python3 tools/build_examples.py --report        # 칸 채움 현황만 (PDF 는 그대로)

- 원본: forms/xlsx/<id>.xlsx (법제처 별지서식 HWP 를 옮긴 서식 그대로의 격자)
- 결과: forms/examples/<id>.pdf  (모든 페이지에 '작성 예시' 워터마크·안내줄)
- 값: tools/examples_spec.py (가상 인물·회사)
"""
import argparse
import json
import os
import re
import sys

import openpyxl
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import examples_spec as SPEC  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms", "examples")
FONT_DIR = "/usr/share/fonts/pickle-hwp"
FONT = "NotoSansKR"
NAVY = colors.HexColor("#1d4ed8")
INK = colors.HexColor("#111827")
GRID = colors.HexColor("#8b97a8")

STAMP = "작성 예시"
NOTE = "※ 이 문서는 서식왕이 만든 작성 예시입니다. 실제 제출용이 아닙니다. 예시 값(홍길동·(주)서식상회·010-0000-0000 등)은 모두 가상입니다."


def register_fonts():
    reg = os.path.join(FONT_DIR, "NotoSansCJKkr-Regular.ttf")
    bold = os.path.join(FONT_DIR, "NotoSansCJKkr-Bold.ttf")
    pdfmetrics.registerFont(TTFont(FONT, reg))
    pdfmetrics.registerFont(TTFont(FONT + "-Bold", bold if os.path.exists(bold) else reg))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT + "-Bold")


# ---------------------------------------------------------------- 색인
def load_forms():
    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    i = src.index("window.DOCUHUB_FORMS = ")
    j = src.index("\n];", i)
    return json.loads(src[i + len("window.DOCUHUB_FORMS = "):j + 2])


def guide_form_ids():
    src = open(os.path.join(ROOT, "guides.js"), encoding="utf-8").read()
    out = []
    for block in re.findall(r"forms: \[([^\]]*)\]", src):
        out += re.findall(r"'([^']+)'", block)
    return set(out)


GOV_KEYS = ("법제처", "대법원", "고용노동부", "공정거래위원회", "startbiz")


def is_gov(f):
    src = (f.get("source") or "") + (f.get("page") or "")
    return any(k in src for k in GOV_KEYS)


# ---------------------------------------------------------------- 라벨 다듬기
def norm(s):
    s = str(s)
    s = s.replace("\n", " ")
    s = re.sub(r"\s+", "", s)
    return s


def label_forms(text):
    """라벨 후보 — (괄호 살린 것, 괄호 지운 것)"""
    full = norm(text)
    main = re.sub(r"\([^)]*\)", "", full)
    main = re.sub(r"\[[^\]]*\]", "", main)
    return full, main


def rule_value(fid, text):
    full, main = label_forms(text)
    if not main and not full:
        return None
    for pat, val in SPEC.PER_FORM.get(fid, []):
        if re.search(pat, full) or re.search(pat, main):
            return val
    for pat, val in SPEC.RULES:
        if re.search(pat, full) or re.search(pat, main):
            return val
    return None


DATE_LINE = re.compile(r"^[\s.·년월일]*년[\s.·]*월[\s.·]*일[\s.·]*$")
DOTS_ONLY = re.compile(r"^[\s.·\-]*$")
HINT = re.compile(r"^\([^)]{1,20}\)$")


def is_date_placeholder(t):
    t = str(t).strip()
    if not t:
        return False
    if DATE_LINE.match(t):
        return True
    if DOTS_ONLY.match(t) and ("." in t or "-" in t or "·" in t):
        return True
    return False


def date_text(t):
    if DATE_LINE.match(str(t).strip()):
        return "2026년  12월  15일"
    return SPEC.TODAY


# ---------------------------------------------------------------- 격자
class Grid:
    def __init__(self, ws):
        self.ws = ws
        self.span = {}      # anchor (r,c) -> (rows, cols)
        self.covered = {}   # (r,c) -> anchor
        for rng in ws.merged_cells.ranges:
            r1, c1, r2, c2 = rng.min_row, rng.min_col, rng.max_row, rng.max_col
            self.span[(r1, c1)] = (r2 - r1 + 1, c2 - c1 + 1)
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    if (r, c) != (r1, c1):
                        self.covered[(r, c)] = (r1, c1)
        self.max_row = ws.max_row
        self.max_col = ws.max_column

    def anchor(self, r, c):
        return self.covered.get((r, c), (r, c))

    def text(self, r, c):
        a = self.anchor(r, c)
        v = self.ws.cell(row=a[0], column=a[1]).value
        return None if v is None else str(v)

    def label_left(self, r, c):
        for cc in range(c - 1, max(0, c - 14), -1):
            a = self.anchor(r, cc)
            if a[1] >= c:
                continue
            t = self.text(*a)
            if t and t.strip():
                return a, t
        return None, None

    def label_up(self, r, c):
        for rr in range(r - 1, max(0, r - 12), -1):
            a = self.anchor(rr, c)
            if a[0] >= r:
                continue
            t = self.text(*a)
            if t and t.strip() and not is_date_placeholder(t):
                return a, t
        return None, None


def fill_form(ws, fid):
    """빈 칸 → 예시 값. (채운 셀 dict, 채우지 못한 라벨 list)"""
    g = Grid(ws)
    fixes = SPEC.TEXT_FIX.get(fid, [])
    for coord, old, new in fixes:
        cell = ws[coord]
        if cell.value and old in str(cell.value):
            cell.value = str(cell.value).replace(old, new)

    filled = {}
    used = set()
    missed = []
    for (r, c), (mr, mc) in list(g.span.items()) + [((r, c), (1, 1))
                                                   for r in range(1, g.max_row + 1)
                                                   for c in range(1, g.max_col + 1)
                                                   if (r, c) not in g.span and (r, c) not in g.covered]:
        if r > g.max_row or c > g.max_col:
            continue
        raw = g.text(r, c)
        t = "" if raw is None else str(raw).strip()

        # 1) 날짜 줄 ("년  월  일", ".. . .") — 스스로 라벨
        if t and is_date_placeholder(t):
            filled[(r, c)] = (date_text(t), t, "date")
            continue
        if t and HINT.match(t):
            v = rule_value(fid, t[1:-1])
            if v:
                filled[(r, c)] = (t + "\n" + v, t, "hint")
            continue
        if t:
            # 우편번호(     ) 처럼 괄호 안이 빈 라벨
            m = re.match(r"^(.*?\(\s*\))\s*$", t)
            if m:
                v = rule_value(fid, t)
                if v:
                    filled[(r, c)] = (re.sub(r"\(\s*\)", "(" + v + ")", t), t, "hint")
            continue

        # 2) 빈 칸 — 왼쪽 → 위쪽에서 라벨 찾기
        lab, ltext = g.label_left(r, c)
        if not ltext:
            lab, ltext = g.label_up(r, c)
        if not ltext:
            continue
        if len(norm(ltext)) > 40:
            continue
        v = rule_value(fid, ltext)
        if not v:
            if len(norm(ltext)) <= 12:
                missed.append(ltext.replace("\n", " "))
            continue
        if lab in used:
            continue
        used.add(lab)
        filled[(r, c)] = (v, "", "value")
    return filled, missed


# ---------------------------------------------------------------- 그리기
def col_widths(ws, usable_pt):
    ws_w = []
    for c in range(1, ws.max_column + 1):
        w = ws.column_dimensions[get_column_letter(c)].width
        ws_w.append(max(8.0, (w or 8.43) * 5.4))
    total = sum(ws_w)
    scale = usable_pt / total if total > 0 else 1
    return [w * scale for w in ws_w]


def render(ws, filled, fid, name, out_path):
    g = Grid(ws)
    orient = str(ws.page_setup.orientation or "").lower()
    pagesize = landscape(A4) if orient.startswith("land") else A4
    margin = 14 * mm
    usable = pagesize[0] - 2 * margin
    max_h = pagesize[1] - 2 * margin - 16 * mm

    widths = col_widths(ws, usable)
    if sum(widths) > usable:            # 아주 넓은 서식은 조금 더 줄인다
        k = usable / sum(widths)
        widths = [w * k for w in widths]

    data, style = [], []
    for r in range(1, ws.max_row + 1):
        row = []
        for c in range(1, ws.max_column + 1):
            if (r, c) in g.covered:
                row.append("")
                continue
            mr, mc = g.span.get((r, c), (1, 1))
            v = filled.get((r, c))
            if v:
                text, is_fill = v[0], True
            else:
                text, is_fill = (g.text(r, c) or ""), False
            cell = ws.cell(row=r, column=c)
            size = float(cell.font.sz or 9.5)
            size = max(6.2, min(12.0, size * 0.92))
            al = cell.alignment.horizontal or ""
            ta = {"center": TA_CENTER, "right": TA_RIGHT, "left": TA_LEFT,
                  "justify": TA_LEFT}.get(al, TA_CENTER)
            if len(text) > 24:
                ta = TA_LEFT
            st = ParagraphStyle(
                "c%d_%d" % (r, c), fontName=FONT, fontSize=size,
                leading=size * 1.22, alignment=ta,
                textColor=NAVY if is_fill else INK, wordWrap="CJK")
            row.append(Paragraph(escape(text).replace("\n", "<br/>"), st) if text else "")
            if mr > 1 or mc > 1:
                style.append(("SPAN", (c - 1, r - 1), (c + mc - 2, r + mr - 2)))
        data.append(row)

    # 행 높이 — 원본 높이와 글자 필요량 중 큰 쪽
    heights = []
    for r in range(1, ws.max_row + 1):
        h = ws.row_dimensions[r].height or 16.8
        need = 9.0
        for c in range(1, ws.max_column + 1):
            if (r, c) in g.covered:
                continue
            mr, mc = g.span.get((r, c), (1, 1))
            v = filled.get((r, c))
            text = v[0] if v else (g.text(r, c) or "")
            if not text:
                continue
            cell = ws.cell(row=r, column=c)
            size = max(6.2, min(12.0, float(cell.font.sz or 9.5) * 0.92))
            wpt = sum(widths[c - 1:c - 1 + mc]) - 3
            per = max(1, int(wpt / (size * 0.92)))
            lines = 0
            for line in str(text).split("\n"):
                lines += max(1, -(-len(line) // per))
            need = max(need, lines * size * 1.22 + 2.5)
        heights.append(max(h * 0.95, need, 8))

    ts = [("GRID", (0, 0), (-1, -1), 0.55, GRID),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("LEFTPADDING", (0, 0), (-1, -1), 1.6),
          ("RIGHTPADDING", (0, 0), (-1, -1), 1.6),
          ("TOPPADDING", (0, 0), (-1, -1), 1.2),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2)]
    table = Table(data, colWidths=widths, rowHeights=heights,
                  repeatRows=0, splitByRow=1)
    table.setStyle(TableStyle(ts + style))

    doc = SimpleDocTemplate(out_path, pagesize=pagesize,
                            leftMargin=margin, rightMargin=margin,
                            topMargin=margin, bottomMargin=margin + 12 * mm,
                            title=name + " 작성 예시", author="서식왕",
                            subject="작성 예시(가상 정보)")

    def decorate(canv, d):
        canv.saveState()
        canv.setFont(FONT, 34)
        canv.setFillColor(NAVY)
        canv.setFillAlpha(0.10)
        canv.translate(pagesize[0] / 2 + 60, pagesize[1] / 2 - 40)
        canv.rotate(28)
        canv.drawCentredString(0, 0, STAMP)
        canv.setFont(FONT, 16)
        canv.setFillAlpha(0.08)
        canv.drawCentredString(0, 90, STAMP)
        canv.drawCentredString(0, -90, STAMP)
        canv.restoreState()
        canv.saveState()
        canv.setStrokeColor(GRID)
        canv.setLineWidth(0.5)
        canv.line(margin, margin + 9 * mm, pagesize[0] - margin, margin + 9 * mm)
        canv.setFont(FONT, 6.6)
        canv.setFillColor(colors.HexColor("#6b7280"))
        canv.drawString(margin, margin + 5.2 * mm, NOTE[:150])
        canv.drawRightString(pagesize[0] - margin, margin + 5.2 * mm,
                             "%s · %d쪽" % (STAMP, canv.getPageNumber()))
        canv.restoreState()

    doc.build([table], onFirstPage=decorate, onLaterPages=decorate)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--report", action="store_true", help="PDF 는 만들지 않고 채움 현황만")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    register_fonts()
    os.makedirs(OUT, exist_ok=True)
    forms = load_forms()
    by = {f["id"]: f for f in forms}
    gids = guide_form_ids()
    targets = [f for f in forms
               if f["id"] in gids and is_gov(f) and os.path.exists(os.path.join(ROOT, "forms/xlsx", f["id"] + ".xlsx"))]
    targets.sort(key=lambda f: f["name"])
    if args.only:
        targets = [f for f in targets if f["id"] in args.only]
    if args.limit:
        targets = targets[:args.limit]

    manifest = {}
    rows = []
    for f in targets:
        fid = f["id"]
        src = os.path.join(ROOT, "forms/xlsx", fid + ".xlsx")
        wb = openpyxl.load_workbook(src)
        ws = wb["서식"] if "서식" in wb.sheetnames else wb.worksheets[0]
        filled, missed = fill_form(ws, fid)
        out = os.path.join(OUT, fid + ".pdf")
        if not args.report:
            render(ws, filled, fid, f["name"], out)
        n_pages = 0
        if os.path.exists(out):
            try:
                from pypdf import PdfReader
                n_pages = len(PdfReader(out).pages)
            except Exception:  # noqa: BLE001
                n_pages = 0
        manifest[fid] = {"name": f["name"], "path": "forms/examples/%s.pdf" % fid,
                         "pages": n_pages, "filled": len(filled)}
        rows.append((fid, f["name"], len(filled), n_pages, sorted(set(missed))))
        print("%-34s %-40s 채움 %3d · %d쪽 · 못채움 %d" % (fid, f["name"][:38], len(filled), n_pages, len(set(missed))))

    if not args.report:
        with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1, sort_keys=True)
        js = "// 관공서 서식 '작성 예시' PDF 색인 (tools/build_examples.py 가 만듭니다)\n"
        js += "window.DOCUHUB_EXAMPLES = " + json.dumps(
            {k: v["path"] for k, v in manifest.items()}, ensure_ascii=False, indent=0) + ";\n"
        open(os.path.join(ROOT, "examples.js"), "w", encoding="utf-8").write(js)
    if args.report:
        for fid, name, k, p, missed in rows:
            if missed:
                print(fid, "못 채운 라벨:", ", ".join(missed[:40]))
    print("대상 %d종" % len(targets))


if __name__ == "__main__":
    main()
