#!/usr/bin/env python3
"""관공서 서식 '작성 예시' PDF 만들기.

    python3 tools/build_examples.py                 # 대상 전체
    python3 tools/build_examples.py --only biz-reg  # 한 서식만
    python3 tools/build_examples.py --report        # 칸 채움 현황만 (PDF 는 그대로)

- 원본: forms/xlsx/<id>.xlsx (법제처 별지서식을 옮긴 '서식 그대로의 격자')
- 결과: forms/examples/<id>.pdf — 모든 쪽에 '작성 예시' 워터마크와 안내줄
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
NAVY_HEX = "#1d4ed8"
NAVY = colors.HexColor(NAVY_HEX)
INK = colors.HexColor("#111827")
LINE = colors.HexColor("#5b6676")

STAMP = "작성 예시"
NOTE = "※ 서식왕이 만든 작성 예시입니다. 실제 제출용이 아닙니다. 예시 값은 모두 가상(홍길동·(주)서식상회·010-0000-0000)"

PROSE_HEAD = re.compile(r"(작성방법|작성\s*요령|기재요령|유의사항|작성\s*시\s*유의)")
HEADING = re.compile(r"^\d+\.|^[■□◦○]|^※|^\[별지|^<")
INLINE_OK = re.compile(r"상호|성명|대표자|주민등록번호|등록번호|개업일|설립일|명칭|사업장명|소재지|주소|생년월일|전화|팩스|전자우편|업태|종목|자본금|종업원|인원|대지위치|공사명|금액")

TITLE_TAIL = re.compile(r"(신청서|신고서|확인서|계약서|통보서|조서|영수증|정관|취업규칙|명세서)$")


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


# ---------------------------------------------------------------- 라벨 → 값
def norm(s):
    return re.sub(r"\s+", "", str(s).replace("\n", " "))


PRIORITY = [
    (r"전자우편|이메일|전자메일|메일주소", SPEC.CORP["mail"]),
    (r"우편번호", SPEC.PERSON["zip"]),
    (r"휴대전화|휴대폰|이동전화", SPEC.PERSON["tel_cell"]),
    (r"팩스", SPEC.PERSON["fax"]),
    (r"주민등록번호|주민번호", SPEC.PERSON["rrn"]),
    (r"법인등록번호|부동산등기용등록번호", SPEC.CORP["corpno"]),
    (r"사업자등록번호|사업자번호", SPEC.CORP["bizno"]),
]


def rule_value(fid, text):
    full = norm(text)
    main = re.sub(r"\[[^\]]*\]", "", re.sub(r"\([^)]*\)", "", full))
    if not full:
        return None
    for pat, val in PRIORITY:
        if re.search(pat, full) or re.search(pat, main):
            return val
    for pat, val in SPEC.PER_FORM.get(fid, []):
        if re.search(pat, full) or re.search(pat, main):
            return val
    for pat, val in SPEC.RULES:
        if re.search(pat, full) or re.search(pat, main):
            return val
    return None


DATE_LINE = re.compile(r"^[\s.·년월일]*년[\s.·]*월[\s.·]*일[\s.·]*$")
DOTS_ONLY = re.compile(r"^[\s.·\-]+$")
HINT = re.compile(r"^\([^)]{1,20}\)$")


def is_date_placeholder(t):
    t = str(t).strip()
    if not t:
        return False
    return bool(DATE_LINE.match(t) or (DOTS_ONLY.match(t) and ("." in t or "-" in t or "·" in t)))


def date_text(t):
    return "2026년   12월   15일" if DATE_LINE.match(str(t).strip()) else SPEC.TODAY


# ---------------------------------------------------------------- 격자
class Grid:
    def __init__(self, ws):
        self.ws = ws
        self.span = {}
        self.covered = {}
        for rng in ws.merged_cells.ranges:
            r1, c1, r2, c2 = rng.min_row, rng.min_col, rng.max_row, rng.max_col
            self.span[(r1, c1)] = (r2 - r1 + 1, c2 - c1 + 1)
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    if (r, c) != (r1, c1):
                        self.covered[(r, c)] = (r1, c1)
        self.max_row = ws.max_row
        self.max_col = ws.max_column
        self.anchors = [(r, c) for r in range(1, self.max_row + 1)
                        for c in range(1, self.max_col + 1)
                        if (r, c) not in self.covered]

    def anchor(self, r, c):
        return self.covered.get((r, c), (r, c))

    def text(self, r, c):
        a = self.anchor(r, c)
        v = self.ws.cell(row=a[0], column=a[1]).value
        return None if v is None else str(v)


def prose_start(g):
    """안내문(작성방법·유의사항)이 시작되는 줄 — 그 뒤는 빈 칸이어도 채우지 않는다."""
    for r in range(3, g.max_row + 1):
        for c in range(1, g.max_col + 1):
            t = g.text(r, c)
            if not t:
                continue
            n = norm(t)
            if len(n) < 40 and PROSE_HEAD.search(n):
                return r
            if n in ("(뒤쪽)", "뒷쪽", "(뒷쪽)"):
                return r
    return g.max_row + 1


def fill_form(ws, fid):
    """빈 칸(또는 칸이 라벨에 먹힌 곳)에 예시 값."""
    g = Grid(ws)
    for coord, old, new in SPEC.TEXT_FIX.get(fid, []):
        cell = ws[coord]
        if cell.value and old in str(cell.value):
            cell.value = str(cell.value).replace(old, new)

    out = {}
    missed = []
    done_labels = set()
    cut = prose_start(g)

    # ---- 1) 라벨 칸: 오른쪽 → 아래쪽 빈 칸, 없으면 라벨 칸 안에 값을 덧붙인다
    for (r, c) in g.anchors:
        if r >= cut:
            continue
        raw = g.text(r, c)
        if raw is None or not raw.strip():
            continue
        t = str(raw).strip()
        if is_date_placeholder(t) or HINT.match(t):
            continue
        mr, mc = g.span.get((r, c), (1, 1))
        if mc > 20 or len(norm(t)) > 22:
            continue
        if TITLE_TAIL.search(norm(t)) and len(norm(t)) > 8:
            continue
        if HEADING.match(norm(t)):
            continue
        v = rule_value(fid, t)
        if not v:
            if len(norm(t)) <= 10:
                missed.append(t.replace("\n", " "))
            continue
        if (r, c) in done_labels:
            continue
        done_labels.add((r, c))

        target = None
        a = g.anchor(r, c + mc) if c + mc <= g.max_col else None
        if a and a[0] == r and a not in out:
            ta = g.text(*a)
            if ta is None or not ta.strip():
                target = a
        if target is None and r + mr <= g.max_row:
            a2 = g.anchor(r + mr, c)
            if a2[1] == c and a2 not in out:
                ta = g.text(*a2)
                if ta is None or not ta.strip():
                    target = a2
        if target:
            out[target] = (v, "value")
        elif INLINE_OK.search(norm(t)) and mr <= 3:
            sep = "\n" if ("\n" in t or mr > 1) else "  "
            out[(r, c)] = (t + sep + "\x00" + v, "inline")

    # ---- 2) 힌트·날짜·괄호빈칸 칸
    for (r, c) in g.anchors:
        if r >= cut:
            continue
        if (r, c) in out:
            continue
        raw = g.text(r, c)
        t = "" if raw is None else str(raw).strip()
        if t and is_date_placeholder(t):
            out[(r, c)] = (date_text(t), "value")
            continue
        if t and HINT.match(t):
            v = rule_value(fid, t[1:-1])
            if v:
                out[(r, c)] = (t + "\n" + v, "hint")
            continue
        if t and re.match(r"^.*?\(\s*\)\s*$", t):
            v = rule_value(fid, t)
            if v:
                out[(r, c)] = (re.sub(r"\(\s*\)", "(" + v + ")", t), "hint")

    # ---- 3) 왼쪽·위 라벨이 바로 붙어 있는 빈 칸
    for (r, c) in g.anchors:
        if r >= cut:
            continue
        if (r, c) in out:
            continue
        raw = g.text(r, c)
        if raw is not None and str(raw).strip():
            continue
        lab = None
        for cc in range(c - 1, max(0, c - 10), -1):
            a = g.anchor(r, cc)
            amr, amc = g.span.get(a, (1, 1))
            if a[1] + amc - 1 != c - 1:
                continue
            lt = g.text(*a)
            if lt and lt.strip():
                lab = (a, lt)
                break
        if lab is None:
            for rr in range(r - 1, max(0, r - 6), -1):
                a = g.anchor(rr, c)
                amr, amc = g.span.get(a, (1, 1))
                if a[0] + amr - 1 != r - 1:
                    continue
                lt = g.text(*a)
                if lt and lt.strip() and not is_date_placeholder(lt):
                    lab = (a, lt)
                    break
        if not lab:
            continue
        a, lt = lab
        if len(norm(lt)) > 14 or a in done_labels:
            continue
        v = rule_value(fid, lt)
        if not v:
            if len(norm(lt)) <= 10:
                missed.append(lt.replace("\n", " "))
            continue
        done_labels.add(a)
        out[(r, c)] = (v, "value")
    return out, missed, cut


# ---------------------------------------------------------------- 그리기
def border_style(b):
    s = getattr(b, "style", None)
    if not s:
        return None
    col = getattr(b, "color", None)
    hexv = getattr(col, "rgb", None) if col is not None else None
    color = colors.HexColor("#" + str(hexv)[-6:]) if isinstance(hexv, str) and len(str(hexv)) >= 6 else LINE
    w = {"hair": 0.3, "thin": 0.45, "medium": 0.9, "thick": 1.3}.get(s, 0.45)
    return (w, color, s in ("dashed", "dotted", "dashDot"))


def render(ws, out_map, name, out_path, nrows=None):
    g = Grid(ws)
    max_row = min(g.max_row, nrows) if nrows else g.max_row
    orient = str(ws.page_setup.orientation or "").lower()
    pagesize = landscape(A4) if orient.startswith("land") else A4
    margin = 13 * mm
    usable = pagesize[0] - 2 * margin

    ws_w = [max(7.0, (ws.column_dimensions[get_column_letter(c)].width or 8.43) * 5.4)
            for c in range(1, ws.max_column + 1)]
    scale = usable / sum(ws_w)
    widths = [w * scale for w in ws_w]

    data, cmds = [], []
    for r in range(1, max_row + 1):
        row = []
        for c in range(1, ws.max_column + 1):
            if (r, c) in g.covered:
                row.append("")
                continue
            mr, mc = g.span.get((r, c), (1, 1))
            cell = ws.cell(row=r, column=c)
            got = out_map.get((r, c))
            text, mode = got if got else ((g.text(r, c) or ""), "label")
            size = max(6.0, min(11.5, float(cell.font.sz or 9.5) * 0.9))
            al = cell.alignment.horizontal or ""
            ta = {"center": TA_CENTER, "right": TA_RIGHT, "left": TA_LEFT,
                  "justify": TA_LEFT}.get(al, TA_CENTER)
            if mode == "label" and len(text) > 24:
                ta = TA_LEFT
            if mode == "inline":
                head, _, val = text.partition("\x00")
                body = escape(head).replace("\n", "<br/>") + '<br/><font color="%s">%s</font>' % (
                    NAVY_HEX, escape(val))
            elif mode in ("value", "hint"):
                body = '<font color="%s">%s</font>' % (NAVY_HEX, escape(text).replace("\n", "<br/>"))
            else:
                body = escape(text).replace("\n", "<br/>")
            st = ParagraphStyle("c%d_%d" % (r, c), fontName=FONT, fontSize=size,
                                leading=size * 1.18, alignment=ta,
                                textColor=INK, wordWrap="CJK")
            row.append(Paragraph(body, st) if body else "")

            x0, x1 = c - 1, c + mc - 2
            y0, y1 = r - 1, r + mr - 2
            for side, cmd, span in (("top", "LINEABOVE", ((x0, y0), (x1, y0))),
                                    ("bottom", "LINEBELOW", ((x0, y1), (x1, y1))),
                                    ("left", "LINEBEFORE", ((x0, y0), (x0, y1))),
                                    ("right", "LINEAFTER", ((x1, y0), (x1, y1)))):
                bs = border_style(getattr(cell.border, side))
                if bs:
                    w, col, dash = bs
                    cmds.append((cmd, span, w, col, 1 if dash else 0))
            if mr > 1 or mc > 1:
                cmds.append(("SPAN", (x0, y0), (x1, y1)))
            try:
                if cell.fill is not None and cell.fill.patternType == "solid":
                    rgb = cell.fill.fgColor.rgb
                    if isinstance(rgb, str) and len(rgb) >= 6 and str(rgb)[-6:].upper() != "FFFFFF":
                        cmds.append(("BACKGROUND", (x0, y0), (x1, y1), colors.HexColor("#" + str(rgb)[-6:])))
            except Exception:  # noqa: BLE001
                pass
        data.append(row)

    heights = []
    for r in range(1, max_row + 1):
        h = (ws.row_dimensions[r].height or 16.8) * 0.92
        need, has = 6.0, False
        for c in range(1, ws.max_column + 1):
            if (r, c) in g.covered:
                continue
            mr, mc = g.span.get((r, c), (1, 1))
            got = out_map.get((r, c))
            text = got[0] if got else (g.text(r, c) or "")
            if not text:
                continue
            has = True
            cell = ws.cell(row=r, column=c)
            size = max(6.0, min(11.5, float(cell.font.sz or 9.5) * 0.9))
            wpt = sum(widths[c - 1:c - 1 + mc]) - 3
            per = max(1, int(wpt / (size * 0.95)))
            lines = 0
            for line in str(text).replace("\x00", " ").split("\n"):
                lines += max(1, -(-max(1, len(line)) // per))
            need = max(need, lines * size * 1.18 + 2.2)
        heights.append(max(h, need) if has else 3.0)

    spans = [x for x in cmds if x[0] == "SPAN"]
    others = [x for x in cmds if x[0] != "SPAN"]
    tstyle = ([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
               ("LEFTPADDING", (0, 0), (-1, -1), 1.4),
               ("RIGHTPADDING", (0, 0), (-1, -1), 1.4),
               ("TOPPADDING", (0, 0), (-1, -1), 1.0),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 1.0)]
              + spans
              + [(c, sp[0], sp[1], w, col, {"dash": (2, 2)} if dash else None)
                 for c, sp, w, col, dash in others])

    table = Table(data, colWidths=widths, rowHeights=heights, repeatRows=0, splitByRow=1)
    table.setStyle(TableStyle(tstyle))

    doc = SimpleDocTemplate(out_path, pagesize=pagesize, leftMargin=margin, rightMargin=margin,
                            topMargin=margin, bottomMargin=margin + 11 * mm,
                            title=name + " 작성 예시", author="서식왕",
                            subject="작성 예시(가상 정보로 채운 예시)")

    def decorate(canv, d):
        canv.saveState()
        canv.setFont(FONT, 40)
        canv.setFillColor(NAVY)
        canv.setFillAlpha(0.09)
        canv.translate(pagesize[0] / 2 + 40, pagesize[1] / 2 - 30)
        canv.rotate(26)
        canv.drawCentredString(0, 0, STAMP)
        canv.setFont(FONT, 15)
        canv.setFillAlpha(0.07)
        canv.drawCentredString(0, 110, STAMP)
        canv.drawCentredString(0, -110, STAMP)
        canv.restoreState()
        canv.saveState()
        canv.setStrokeColor(colors.HexColor("#c3cad4"))
        canv.setLineWidth(0.5)
        canv.line(margin, margin + 8 * mm, pagesize[0] - margin, margin + 8 * mm)
        canv.setFont(FONT, 6.4)
        canv.setFillColor(colors.HexColor("#6b7280"))
        canv.drawString(margin, margin + 4.6 * mm, NOTE)
        canv.drawRightString(pagesize[0] - margin, margin + 4.6 * mm,
                             "%s · %d쪽" % (STAMP, canv.getPageNumber()))
        canv.restoreState()

    doc.build([table], onFirstPage=decorate, onLaterPages=decorate)


# ---------------------------------------------------------------- main
def targets_of(only=None, limit=None):
    forms = load_forms()
    gids = guide_form_ids()
    out = [f for f in forms if f["id"] in gids and is_gov(f)
           and os.path.exists(os.path.join(ROOT, "forms/xlsx", f["id"] + ".xlsx"))]
    out.sort(key=lambda f: (f["cat"], f["name"]))
    if only:
        out = [f for f in out if f["id"] in only]
    if limit:
        out = out[:limit]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--report", action="store_true", help="PDF 는 만들지 않고 채움 현황만")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    register_fonts()
    os.makedirs(OUT, exist_ok=True)
    targets = targets_of(args.only, args.limit)

    manifest, report = {}, []
    for f in targets:
        fid = f["id"]
        wb = openpyxl.load_workbook(os.path.join(ROOT, "forms/xlsx", fid + ".xlsx"))
        ws = wb["서식"] if "서식" in wb.sheetnames else wb.worksheets[0]
        out_map, missed, cut = fill_form(ws, fid)
        nrows = cut - 1 if 20 <= cut - 1 < ws.max_row else None
        filled = len(out_map)
        out = os.path.join(OUT, fid + ".pdf")
        pages = 0
        if not args.report:
            render(ws, out_map, f["name"], out, nrows)
            try:
                from pypdf import PdfReader
                pages = len(PdfReader(out).pages)
            except Exception:  # noqa: BLE001
                pages = 0
        manifest[fid] = {"name": f["name"], "path": "forms/examples/%s.pdf" % fid,
                         "pages": pages, "filled": filled}
        report.append((fid, f["name"], filled, pages, sorted(set(missed))))
        print("%-34s %-36s 채움 %3d · %d쪽 · 못채움 %2d" % (
            fid, f["name"][:34], filled, pages, len(set(missed))))

    if not args.report:
        with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1, sort_keys=True)
        js = ("// 관공서 서식 '작성 예시' PDF 색인 — tools/build_examples.py 가 만듭니다.\n"
              "window.DOCUHUB_EXAMPLES = " + json.dumps(
                  {k: v["path"] for k, v in manifest.items()}, ensure_ascii=False, indent=0) + ";\n")
        open(os.path.join(ROOT, "examples.js"), "w", encoding="utf-8").write(js)
    if args.report:
        for fid, name, k, p, missed in report:
            if missed:
                print(fid, "|", ", ".join(missed[:30]))
    print("대상 %d종" % len(targets))


if __name__ == "__main__":
    main()
