#!/usr/bin/env python3
"""관공서 서식 '작성 예시' PDF 만들기.

    python3 tools/build_examples.py                 # 가이드 연결 관공서 서식 전체
    python3 tools/build_examples.py --only biz-reg  # 한 서식만
    python3 tools/build_examples.py --report        # 칸 채움 현황만 (PDF 는 그대로)

가이드 밖 후속 배치는 --scope nonguide --merge 로 만듭니다(이미 만든 예시 색인을 지우지 않음).
    python3 tools/build_examples.py --scope nonguide --merge --limit 40
    python3 tools/qa_examples.py --scope nonguide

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
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle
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

PROSE_HEAD = re.compile(r"^(작성방법|작성요령|기재요령|유의사항|작성시유의)")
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


ENGLISH = re.compile(r"[A-Za-z]{2,}[A-Za-z\s.,()\-·/]*")


def norm_ko(s):
    """한글 라벨의 길이를 잴 때 쓰는 정규화 — '성명(법인명)\nResident Name …'의 영어 병기 제거."""
    return norm(ENGLISH.sub("", norm(s)))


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
DOTS_ONLY = re.compile(r"^[\s.·]+$")
SEP_ONLY = re.compile(r"^[\s.·/\\~\-‐–—]+$")
HINT = re.compile(r"^\([^)]{1,20}\)$")
PAGE_MARK = re.compile(r"^\([^)]{0,10}쪽[^)]{0,10}\)$")   # '(앞쪽)' '(3쪽 중 1쪽)' — 쪽 표시


def is_page_mark(t):
    return bool(PAGE_MARK.match(str(t).strip()))


def is_date_placeholder(t):
    t = str(t).strip()
    if not t:
        return False
    # '-' 하나짜리 칸은 날짜가 아니라 번호 구분선(주민번호 앞-뒤)인 경우가 많다
    return bool(DATE_LINE.match(t) or DOTS_ONLY.match(t))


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


def apply_edits(ws, g, fid):
    """문장 속 빈칸(년 월 일, 사업체명 등)을 예시 값으로 채운다. 값은 <v>…</v> 로 표시."""
    n_edit = 0
    edits = SPEC.TEXT_EDIT.get(fid, []) + SPEC.GENERIC_EDITS
    for r in range(1, g.max_row + 1):
        for c in range(1, g.max_col + 1):
            if (r, c) in g.covered:
                continue
            cell = ws.cell(row=r, column=c)
            if cell.value is None or not isinstance(cell.value, str):
                continue
            t = cell.value
            # 서식별 문장 치환(TEXT_EDIT)이 있는 서식은 한 칸에 문장이 통째로 들어 있어 길다
            if len(t) > (3000 if fid in SPEC.TEXT_EDIT else 400):
                continue
            out_lines = []
            k = 0
            for line in t.split("\n"):
                if line.strip().startswith("※"):
                    out_lines.append(line)
                    continue
                for pat, repl in edits:
                    line, n = re.subn(pat, repl, line)
                    k += n
                out_lines.append(line)
            new = "\n".join(out_lines)
            if new != t:
                n_edit += max(1, k)      # 채운 자리 수로 센다(한 칸에 여러 군데면 그만큼)
                cell.value = new
    return n_edit


def prose_start(g, fid=None):
    """안내문(작성방법·유의사항)이 시작되는 줄 — 그 뒤는 빈 칸이어도 채우지 않는다."""
    mark = SPEC.CUT_MARK.get(fid or "")
    if mark:
        for r in range(3, g.max_row + 1):
            for c in range(1, g.max_col + 1):
                t = g.text(r, c)
                if t and norm(t).startswith(norm(mark)):
                    return r
    for r in range(3, g.max_row + 1):
        for c in range(1, g.max_col + 1):
            t = g.text(r, c)
            if not t:
                continue
            n = norm(t)
            head = re.sub(r"^[※■□◦○*ㆍ·\-\d.\s\[\]【】<>()]+", "", n)
            # 한 줄짜리 안내문('※ 뒤쪽의 작성방법을 읽고…')은 본문 시작이 아니다
            if len(n) < 40 and len(head) <= 12 and PROSE_HEAD.match(head):
                return r
            if n in ("(뒤쪽)", "뒷쪽", "(뒷쪽)"):
                return r
    return g.max_row + 1


def form_start(g, fid):
    """원본 앞머리에 조례 전문이 붙은 서식은 서식 본문이 시작되는 줄부터 그립니다."""
    mark = SPEC.START_MARK.get(fid)
    if not mark:
        return 1
    for r in range(1, g.max_row + 1):
        for c in range(1, g.max_col + 1):
            t = g.text(r, c)
            if t and norm(t).startswith(norm(mark)):
                return r
    return 1


def width_pt(ws, c, mc):
    total = sum(max(7.0, (ws.column_dimensions[get_column_letter(i)].width or 8.43) * 5.4)
                for i in range(1, ws.max_column + 1))
    scale = 539 / total if total else 1
    return sum(max(7.0, (ws.column_dimensions[get_column_letter(i)].width or 8.43) * 5.4)
               for i in range(c, min(c + mc, ws.max_column + 1))) * scale


def fill_form(ws, fid):
    """빈 칸(또는 칸이 라벨에 먹힌 곳)에 예시 값."""
    g = Grid(ws)
    for coord, old, new in SPEC.TEXT_FIX.get(fid, []):
        cell = ws[coord]
        if cell.value and old in str(cell.value):
            cell.value = str(cell.value).replace(old, new)

    out = {}
    missed = []
    pairs = []
    done_labels = set()
    n_edit = apply_edits(ws, g, fid)
    n_edit += mark_checks(ws, fid)
    g = Grid(ws)
    cut = prose_start(g, fid)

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
        if mc > 20 or len(norm_ko(t)) > 22:
            continue
        if TITLE_TAIL.search(norm_ko(t)) and len(norm_ko(t)) > 8:
            continue
        if HEADING.match(norm_ko(t)):
            continue
        # ①②… 여러 줄에 걸친 묶음 머리글('② 대표자')은 아래 칸의 라벨이 아니다
        if mr > 1 and re.match(r"^[①-⑳]", norm_ko(t)):
            continue
        v = rule_value(fid, t)
        if not v:
            if len(norm_ko(t)) <= 10:
                missed.append(t.replace("\n", " "))
            continue
        if (r, c) in done_labels:
            continue
        done_labels.add((r, c))

        target = None
        cc, hops = c + mc, 0
        while cc <= g.max_col and hops < 3:
            a = g.anchor(r, cc)
            if a[0] != r or a in out:
                break
            ta = g.text(*a)
            if ta is None or not ta.strip() or is_date_placeholder(ta):
                # 날짜 자리(년 월 일)라도 라벨에 맞는 값이 있으면 그 값을 적는다
                target = a
                break
            if SEP_ONLY.match(str(ta)) and len(str(ta).strip()) <= 2:
                amr, amc = g.span.get(a, (1, 1))
                if amc >= 2:            # 넓은 칸 가운데 '-' 하나 — 그 자리에 값을 적는다
                    target = a
                    break
                # '-' '/' 같은 구분선 칸은 건너뛰고 그 오른쪽 빈 칸에 적는다
                cc = a[1] + amc
                hops += 1
                continue
            break
        if target is None and r + mr <= g.max_row:
            a2 = g.anchor(r + mr, c)
            if a2[1] == c and a2 not in out:
                ta = g.text(*a2)
                if ta is None or not ta.strip():
                    target = a2
        # 값이 한 글자 폭짜리 칸에 세로로 쌓이지 않도록, 아주 좁은 칸은 쓰지 않는다
        if target and len(norm(v)) >= 4:
            tmr, tmc = g.span.get(target, (1, 1))
            if width_pt(ws, target[1], tmc) < 24:
                target = None
        if target:
            out[target] = (v, "value")
            pairs.append((t.replace("\n", " "), v))
        elif INLINE_OK.search(norm(t)) and mr <= 3 and width_pt(ws, c, mc) >= 62:
            sep = "\n" if ("\n" in t or mr > 1) else "  "
            out[(r, c)] = (t + sep + "\x00" + v, "inline")
            pairs.append((t.replace("\n", " "), v))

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
            # 바로 위 줄이 이 빈 칸의 열 범위 안에 라벨을 두고 있으면 그 라벨을 쓴다
            # ('주소' 라벨이 한 열 옆에 있고 값 칸은 여러 열에 걸친 경우)
            for cc in range(c, min(c + mc, g.max_col + 1)) if r > 1 else ():
                a = g.anchor(r - 1, cc)
                amr, amc = g.span.get(a, (1, 1))
                if amr > 1 or a[0] + amr - 1 != r - 1:
                    continue        # 여러 줄에 걸친 묶음 머리글은 이 줄의 라벨이 아니다
                lt = g.text(*a)
                if lt and lt.strip() and not is_date_placeholder(lt):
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
        if len(norm_ko(lt)) > 14 or a in done_labels:
            continue
        v = rule_value(fid, lt)
        if not v:
            if len(norm_ko(lt)) <= 10:
                missed.append(lt.replace("\n", " "))
            continue
        done_labels.add(a)
        out[(r, c)] = (v, "value")
        pairs.append((lt.replace("\n", " "), v))
    return out, missed, cut, pairs, n_edit


def mark_checks(ws, fid):
    """체크박스 표시 — 서식별로 정한 '고르는 칸'의 한 항목에 √ (희박한 예시 살찌우기)."""
    rules = SPEC.CHECKS.get(fid)
    if not rules:
        return 0
    n = 0
    for row in ws.iter_rows():
        for cell in row:
            v = cell.value
            if not isinstance(v, str) or len(v) > 400:
                continue
            new = v
            for pat, repl in rules:
                new, k = re.subn(pat, repl, new)
                n += k
            if new != v:
                cell.value = new
    return n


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


def cell_size(cell):
    return max(6.0, min(11.5, float(cell.font.sz or 9.5) * 0.92))


def est_w(text, size):
    """글자 폭 어림 — 한글·한자 1.0em, 라틴·숫자 0.56em."""
    return sum(size * (1.0 if ord(ch) > 0x2000 else 0.56) for ch in str(text))


def alloc_widths(ws, g, out_map, usable, last_row=None):
    """칸에 든 글자를 가로로 읽을 수 있게 열 폭을 정한다.

    xlsx 복제본의 열 폭은 원본을 그대로 옮긴 값이라 아주 좁은 열이 흔하다. 그 비율만 따라가면
    라벨이 한 글자씩 세로로 쌓인다. 그래서 칸마다 '가로로 읽히는 데 필요한 폭'(hard)과
    '있으면 좋은 폭'(soft)을 재어, 모자라면 좁은 열을 살리고 넓은 열을 양보하게 나눈다.
    """
    ncol = ws.max_column
    raw = [max(7.0, (ws.column_dimensions[get_column_letter(c)].width or 8.43) * 5.4)
           for c in range(1, ncol + 1)]
    k = usable / sum(raw)
    base = [w * k for w in raw]

    hard = [0.0] * ncol
    soft = [0.0] * ncol
    last = last_row or ws.max_row
    for (r, c) in g.anchors:
        if r > last:
            continue
        got = out_map.get((r, c))
        text = str(got[0] if got else (g.text(r, c) or "")).replace("\x00", "\n")
        if not text.strip():
            continue
        mr, mc = g.span.get((r, c), (1, 1))
        size = cell_size(ws.cell(row=r, column=c))
        widest = max([est_w(ln, size) for ln in text.split("\n")] or [0.0])
        short = mr <= 2 and len(norm(text)) <= 20
        span = range(c - 1, min(c - 1 + mc, ncol))
        if short:                                   # 라벨·값: 두 줄 안에 들어가면 된다
            req = widest + 5.0
            if mc == 1 and req > 46:                # 한 열짜리 긴 라벨은 한 줄을 고집하지 않는다
                req = min(req, max(24.0, req * 0.62))
            for i in span:
                hard[i] = max(hard[i], req / mc)
        else:                                       # 긴 문장: 접히는 건 괜찮다
            req = min(widest, 170.0) + 5.0
            for i in span:
                soft[i] = max(soft[i], req / mc)

    MIN = 11.0
    want = [max(base[i], hard[i], min(soft[i], 46.0), MIN) for i in range(ncol)]
    total = sum(want)
    if total > usable:
        # 넘치면 필요한 폭을 그대로 비례해 줄이면 좁은 라벨 열만 학대당한다.
        # 제곱근 쪽으로 눌러 담아 폭의 격차를 줄인다(넓은 열이 먼저 양보).
        squeeze = [max(soft[i], hard[i], MIN) ** 0.55 for i in range(ncol)]
        f = usable / sum(squeeze)
        widths = [w * f for w in squeeze]
        # 한 열이 필요 폭의 1.8배를 넘게 차지하지는 않게
        widths = [min(widths[i], max(want[i] * 1.8, MIN)) for i in range(ncol)]
        total = sum(widths)
        if total > usable:
            widths = [w * usable / total for w in widths]
    else:
        widths = list(want)
        extra = usable - total                     # 남으면 원본 비율대로 조금씩 나누어 준다
        pool = sum(base) or 1.0
        for i in range(ncol):
            widths[i] += extra * base[i] / pool

    # 마무리: 한 글자도 못 들어가는 열을 만들지 않는다 — 넓은 열에서 덜어 채운다
    # (열이 너무 많아 바닥 폭을 다 줄 수 없으면 포기하고 비례 축소를 유지한다)
    FLOOR = min(12.0, usable / max(1, ncol) * 0.9)
    thin = [i for i in range(ncol) if widths[i] < FLOOR - 0.05]
    if thin:
        need_total = sum(FLOOR if widths[i] < FLOOR else widths[i] for i in range(ncol))
        if need_total <= usable + 0.5:
            add = sum(FLOOR - widths[i] for i in thin)
            for i in thin:
                widths[i] = FLOOR
            donors = sorted(range(ncol), key=lambda i: -widths[i])
            while add > 0.01:
                pool = sum(max(0.0, widths[i] - FLOOR) for i in donors)
                if pool <= 0.01:
                    break
                for i in donors:
                    take = min(add * (widths[i] - FLOOR) / pool, widths[i] - FLOOR)
                    widths[i] -= take
                    add -= take
    total = sum(widths)
    if total > usable + 0.5:                  # 쪽 밖으로 넘치지 않게 마지막으로 맞춘다
        widths = [w * usable / total for w in widths]
    return widths


def fit_font(text, wpt, size, max_lines=3):
    """칸 폭에 맞게 글자 크기를 줄인다(6pt까지). 세로로 한 글자씩 쌓이는 칸을 막는다."""
    def lines_at(sz):
        n = 0
        for line in str(text).replace("\x00", "\n").split("\n"):
            n += max(1, -(-int(est_w(line, sz) * 100) // int(wpt * 100)))
        return n
    sz = size
    while sz > 5.4 and lines_at(sz) > max_lines:
        sz = round(sz - 0.4, 2)
    return sz



def page_size_of(ws):
    """원본이 가로로 넓으면 가로 A4 — 세로로 밀어 넣으면 라벨이 한 글자씩 쌓인다."""
    orient = str(ws.page_setup.orientation or "").lower()
    wide = ws.max_column >= 30
    if not wide:
        total = sum((ws.column_dimensions[get_column_letter(i)].width or 8.43)
                    for i in range(1, ws.max_column + 1))
        wide = total >= 118
    return landscape(A4) if (orient.startswith("land") or wide) else A4


def render(ws, out_map, name, out_path, nrows=None, max_pages=10, from_row=1):
    g = Grid(ws)
    pagesize = page_size_of(ws)
    margin = 13 * mm
    usable = pagesize[0] - 2 * margin
    usable_h = pagesize[1] - 2 * margin - 11 * mm - 12
    cap = usable_h * 0.85

    widths = alloc_widths(ws, g, out_map, usable, nrows)

    # ---- 줄마다 필요한 높이를 재어 고정한다 (원본 여백은 살리되 글자가 잘리지 않게)
    plan, heights, needs = [], [], []
    for r in range(1, ws.max_row + 1):
        cells, need, has = [], 6.0, False
        for c in range(1, ws.max_column + 1):
            if (r, c) in g.covered:
                cells.append((c, None))
                continue
            mr, mc = g.span.get((r, c), (1, 1))
            got = out_map.get((r, c))
            text, mode = got if got else ((g.text(r, c) or ""), "label")
            if mode == "label" and is_page_mark(text):
                text = ""
            cell = ws.cell(row=r, column=c)
            al = cell.alignment.horizontal or ""
            ta = {"center": TA_CENTER, "right": TA_RIGHT, "left": TA_LEFT,
                  "justify": TA_LEFT}.get(al, TA_CENTER)
            if mode == "label" and len(text) > 24:
                ta = TA_LEFT
            # 줄 수 한도: 보통은 2~3줄이지만, 원본이 높은 칸(확인서·계약서의 문장 칸)은
            # 그 높이만큼 여러 줄을 허용해야 글자가 5pt까지 줄어들지 않는다
            rowh = (ws.row_dimensions[r].height or 16.8) * 0.92
            cap_lines = 2 if len(norm(text)) <= 5 else 3
            if rowh > 40:
                cap_lines = max(cap_lines, min(80, int(rowh / (cell_size(cell) * 1.25))))
            size = fit_font(text, max(8.0, sum(widths[c - 1:c - 1 + mc]) - 3.2), cell_size(cell),
                            cap_lines)
            if text:
                has = True
                wpt = max(8.0, sum(widths[c - 1:c - 1 + mc]) - 3.2)
                lines = 0
                for line in str(text).replace("\x00", "\n").split("\n"):
                    lines += max(1, -(-int(est_w(line, size) * 100) // int(wpt * 100)))
                need = max(need, lines * size * 1.25 + 2.6)
            cells.append((c, (mr, mc, text, mode, size, ta)))
        h = (ws.row_dimensions[r].height or 16.8) * 0.92
        if has and need > 4:
            h = min(h, need * 1.7 + 16)   # 원본에서 지나치게 높게 잡힌 빈 여백은 줄인다
        plan.append(cells)
        minimal = min(usable_h - 4, need) if has else 3.0
        heights.append(min(usable_h - 4, max(h, need)) if has else 3.0)
        needs.append(minimal)

    last = ws.max_row
    if nrows:
        last = min(last, nrows)
    plan, heights, needs = plan[:last], heights[:last], needs[:last]

    # 들어갈 수 있으면 한 쪽에 눌러 담는다 — 원본 여백만 줄이고 글자가 필요한 높이는 지킨다
    if sum(heights) > usable_h >= sum(needs):
        extra = sum(heights) - sum(needs)
        take = (sum(heights) - usable_h) / extra if extra else 0.0
        heights = [n + (h - n) * (1 - take) for h, n in zip(heights, needs)]

    def page_table(top, end, shrink=1.0):
        data, cmds = [], []
        for r in range(top + 1, end + 1):
            row = []
            for c, info in plan[r - 1]:
                if info is None:
                    row.append("")
                    continue
                mr, mc, text, mode, size, ta = info
                cell = ws.cell(row=r, column=c)
                if mode == "inline":
                    head, _, val = text.partition("\x00")
                    body = escape(head).replace("\n", "<br/>") + '<br/><font color="%s">%s</font>' % (
                        NAVY_HEX, escape(val))
                elif mode in ("value", "hint"):
                    body = '<font color="%s">%s</font>' % (NAVY_HEX, escape(text).replace("\n", "<br/>"))
                else:
                    body = escape(text).replace("\n", "<br/>")
                body = (body.replace("&lt;v&gt;", '<font color="%s">' % NAVY_HEX)
                            .replace("&lt;/v&gt;", "</font>"))
                st = ParagraphStyle("c%d_%d" % (r, c), fontName=FONT, fontSize=size * shrink,
                                    leading=size * shrink * 1.2, alignment=ta,
                                    textColor=INK, wordWrap="CJK")
                row.append(Paragraph(body, st) if body else "")
                x0, x1 = c - 1, c + mc - 2
                y0 = r - 1 - top
                y1 = min(r + mr - 2, end - 1) - top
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
                            cmds.append(("BACKGROUND", (x0, y0), (x1, y1),
                                         colors.HexColor("#" + str(rgb)[-6:])))
                except Exception:  # noqa: BLE001
                    pass
            data.append(row)
        spans = [x for x in cmds if x[0] == "SPAN"]
        others = [x for x in cmds if x[0] != "SPAN"]
        tstyle = ([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                   ("LEFTPADDING", (0, 0), (-1, -1), 1.4),
                   ("RIGHTPADDING", (0, 0), (-1, -1), 1.4),
                   ("TOPPADDING", (0, 0), (-1, -1), 1.2),
                   ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2)]
                  + spans
                  + [(c, sp[0], sp[1], w, col, {"dash": (2, 2)} if dash else None)
                     for c, sp, w, col, dash in others])
        t = Table(data, colWidths=widths, rowHeights=[h * shrink for h in heights[top:end]], repeatRows=0)
        t.setStyle(TableStyle(tstyle))
        return t

    # ---- 쪽 나누기
    pages, start = [], max(0, from_row - 1)
    while start < last:
        end, tot = start, 0.0
        while end < last and tot + heights[end] <= usable_h:
            tot += heights[end]
            end += 1
        if end == start:
            end = start + 1
        pages.append((start, end))
        start = end
    if len(pages) > max_pages:
        pages = pages[:max_pages]

    story = []
    for i, (top, end) in enumerate(pages):
        if i:
            story.append(PageBreak())
        t = page_table(top, end)
        _, h = t.wrap(usable, usable_h)
        story.append(t)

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

    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)


def badness(ws, out_map, cut=None):
    """한 글자씩 세로로 쌓이는 칸의 수 — 많으면 정리표로 대신한다.

    기준은 tools/qa_examples.py 와 같다: 한 줄에 한 자 남짓밖에 못 들어가는 칸에
    네 자 이상이 들어 있으면 세로 쌓임으로 센다. (본문이 시작되는 줄 뒤는 보지 않는다)
    """
    g = Grid(ws)
    W = alloc_widths(ws, g, out_map, 539)
    bad = 0
    for (r, c) in g.anchors:
        if cut and r >= cut:
            continue
        got = out_map.get((r, c))
        t = (got[0] if got else (g.text(r, c) or "")).replace("\x00", " ")
        if not t.strip() or is_page_mark(t):
            continue
        mr, mc = g.span.get((r, c), (1, 1))
        w = max(8.0, sum(W[c - 1:c - 1 + mc]) - 3.2)
        sz = max(5.4, min(11.5, float(ws.cell(row=r, column=c).font.sz or 9.5) * 0.92))
        if len(norm(t)) >= 4 and w / sz < 1.4:
            bad += 1
    return bad


def render_summary(pairs, name, out_path, pagesize=A4):
    """격자가 심하게 깨진 서식(넓은 세무신고서)은 항목-예시 값 정리표로 대신 그립니다."""
    from reportlab.platypus import Spacer
    margin = 16 * mm
    doc = SimpleDocTemplate(out_path, pagesize=pagesize, leftMargin=margin, rightMargin=margin,
                            topMargin=margin, bottomMargin=margin + 12 * mm,
                            title=name + " 작성 예시", author="서식왕",
                            subject="작성 예시(가상 정보)")
    title_style = ParagraphStyle("t", fontName=FONT, fontSize=15, leading=20, alignment=TA_CENTER)
    sub_style = ParagraphStyle("s", fontName=FONT, fontSize=8.6, leading=12, alignment=TA_CENTER,
                               textColor=colors.HexColor("#4b5563"))
    lab_style = ParagraphStyle("l", fontName=FONT, fontSize=9, leading=12.5, alignment=TA_LEFT,
                               wordWrap="CJK")
    val_style = ParagraphStyle("v", fontName=FONT, fontSize=9, leading=12.5, alignment=TA_LEFT,
                               textColor=NAVY, wordWrap="CJK")
    story = [Paragraph(escape(name), title_style),
             Spacer(1, 3 * mm),
             Paragraph("서식 원본의 기재 항목에 예시 값을 적은 정리표입니다. 실제 신고서 작성 시 항목 이름을 참고하세요.", sub_style),
             Spacer(1, 5 * mm)]
    rows = [[Paragraph("기재 항목", ParagraphStyle("h", fontName=FONT, fontSize=9, alignment=TA_CENTER)),
             Paragraph("예시 값", ParagraphStyle("h2", fontName=FONT, fontSize=9, alignment=TA_CENTER))]]
    for lab, val in pairs:
        rows.append([Paragraph(escape(lab), lab_style), Paragraph(escape(str(val)), val_style)])
    if len(rows) == 1:
        rows.append([Paragraph("(이 서식은 원본 격자에서 항목을 읽지 못했습니다)", lab_style),
                     Paragraph("", val_style)])
    t = Table(rows, colWidths=[usable_w * 0.42 for usable_w in [pagesize[0] - 2 * margin]] * 2,
              repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.45, LINE),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(t)

    def decorate(canv, d):
        canv.saveState()
        canv.setFont(FONT, 40)
        canv.setFillColor(NAVY)
        canv.setFillAlpha(0.09)
        canv.translate(pagesize[0] / 2 + 40, pagesize[1] / 2 - 30)
        canv.rotate(26)
        canv.drawCentredString(0, 0, STAMP)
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

    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)


# ---------------------------------------------------------------- main
# 가이드 밖 후속 배치의 우선순위 — 생활 민원 → 인사·노무(근로·고용) → 세무, 그 뒤 나머지
def cat_rank(cat):
    order = ["민원·증명", "인사·노무", "4대보험", "근로복지·산재", "세무·사업자",
             "복지·사회서비스", "부동산·임대차", "교통·자동차·물류", "보건·의료", "교육·학교"]
    return order.index(cat) if cat in order else len(order)


def targets_of(only=None, limit=None, scope="guide"):
    """scope: guide(혼자하기 가이드에 연결된 관공서 서식) · nonguide(가이드 밖) · all"""
    forms = load_forms()
    gids = guide_form_ids()
    out = [f for f in forms if is_gov(f) and f["id"] not in SPEC.SKIP
           and os.path.exists(os.path.join(ROOT, "forms/xlsx", f["id"] + ".xlsx"))]
    if scope == "guide":
        out = [f for f in out if f["id"] in gids]
        out.sort(key=lambda f: (f["cat"], f["name"]))
    else:
        if scope == "nonguide":
            out = [f for f in out if f["id"] not in gids]
        out.sort(key=lambda f: (cat_rank(f["cat"]), f["name"]))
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
    ap.add_argument("--scope", default="guide", choices=["guide", "nonguide", "all"],
                    help="guide(기본) · nonguide(가이드 밖 후속 배치) · all")
    ap.add_argument("--merge", action="store_true",
                    help="이미 만든 예시 색인을 지우지 않고 이번 대상만 더한다(후속 배치용)")
    args = ap.parse_args()

    register_fonts()
    os.makedirs(OUT, exist_ok=True)
    targets = targets_of(args.only, args.limit, args.scope)
    if args.merge and os.path.exists(os.path.join(OUT, "manifest.json")):
        with open(os.path.join(OUT, "manifest.json"), encoding="utf-8") as fh:
            before = json.load(fh)
    else:
        before = {}

    manifest, report, weak = dict(before), [], []
    for f in targets:
        fid = f["id"]
        summary = False
        wb = openpyxl.load_workbook(os.path.join(ROOT, "forms/xlsx", fid + ".xlsx"))
        ws = wb["서식"] if "서식" in wb.sheetnames else wb.worksheets[0]
        out_map, missed, cut, pairs, n_edit = fill_form(ws, fid)
        start = form_start(Grid(ws), fid)
        nrows = cut - 1 if 20 <= cut - 1 < ws.max_row else None
        filled = len(out_map) + n_edit
        out = os.path.join(OUT, fid + ".pdf")
        if filled < 3:
            extra = SPEC.SUMMARY_PAIRS.get(fid)
            if extra:                        # 격자 대신 항목별 정리표로 예시를 만든다
                pairs = list(extra)
                filled = len(pairs)
                summary = True
            else:
                weak.append((fid, f["name"]))
                print("%-34s %-36s 건너뜀 (채울 칸 %d)" % (fid, f["name"][:34], filled))
                continue
        pages = 0
        summary = summary or (ws.max_column >= 45 and ws.max_row >= 120) or badness(ws, out_map, cut) >= 5
        if not args.report:
            if summary:
                render_summary(SPEC.SUMMARY_PAIRS.get(fid) or pairs, f["name"], out)
            else:
                render(ws, out_map, f["name"], out, nrows, from_row=start)
            try:
                from pypdf import PdfReader
                pages = len(PdfReader(out).pages)
            except Exception:  # noqa: BLE001
                pages = 0
        manifest[fid] = {"name": f["name"], "path": "forms/examples/%s.pdf" % fid,
                         "pages": pages, "filled": filled, "cat": f["cat"],
                         "method": "summary" if summary else "grid"}
        report.append((fid, f["name"], filled, pages, sorted(set(missed))))
        print("%-34s %-36s 채움 %3d · %d쪽 · %s · 못채움 %2d" % (
            fid, f["name"][:34], filled, pages, "정리표" if summary else "격자",
            len(set(missed))))

    if not args.report:
        with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1, sort_keys=True)
        js = ("// 관공서 서식 '작성 예시' PDF 색인 — tools/build_examples.py 가 만듭니다.\n"
              "window.DOCUHUB_EXAMPLES = " + json.dumps(
                  {k: v["path"] for k, v in manifest.items()}, ensure_ascii=False, indent=0) + ";\n")
        open(os.path.join(ROOT, "examples.js"), "w", encoding="utf-8").write(js)
    if weak:
        print("\n예시를 만들지 못한 서식 %d종: %s" % (len(weak), ", ".join(w[0] for w in weak)))
    if args.report:
        for fid, name, k, p, missed in report:
            if missed:
                print(fid, "|", ", ".join(missed[:30]))
    print("대상 %d종 · 예시 색인 %d종" % (len(targets), len(manifest)))


if __name__ == "__main__":
    main()
