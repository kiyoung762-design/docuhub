#!/usr/bin/env python3
"""서식왕 자체 양식 5가지 레이아웃 (빌드 도구).

기영님 지시(2026-12-18): "자체양식 디자인들이 다 비슷하고 … 4~5종 정도 만들면
좋겠어 / 서식이 달라져야 하고 색만 달라지면 의미가 없어 / 대부분 엑셀로 뺄 거라
엑셀에 정확히 그 이미지가 나와야 하는데"

그래서 색만 바꾸는 대신 **문서 구조(격자·제목 위치·결재란 위치·표 모양·서명 자리·
용지 방향)를 다르게** 그리는 다섯 가지 틀을 둡니다.

    contract   계약·합의·공문형   : 12칸 · 가운데 큰 제목 · 수신/발신/일자 · 조문 본문 · 갑/을 날인
    report     견적·계산·보고형   : 16칸 · 왼쪽 제목 + 오른쪽 KPI 요약 상자 · 우상단 결재란 · 합계 표
    checklist  현장·점검형        : 14칸 · 2열 현장 메타 · □적합/□부적합 표 · 점검자 서명
    ledger     대장·일지 가로형   : A4 가로 · 20칸 좁은 열 · 줄무늬 연속 행 · 누계 푸터
    minimal    생활·신청·동의형   : 10칸 넓은 여백 · 결재란 없음 · 안내 상자 · 신청인 서명

hrlib.render_xlsx 가 spec["layout"] 또는 이름 키워드로 하나를 골라 이 모듈로 그립니다.
모든 칸은 맑은 고딕, A4, 인쇄영역·머리글·작성 안내 시트까지 갖춥니다.
"""
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.properties import PageSetupProperties

FONT = "맑은 고딕"
INK = "1B2333"
NAVY = "1F2A44"
GRAY = "5A6478"
LIGHT = "8A93A6"
LINE = "B6BECF"
LINE_SOFT = "D8DEEA"
GOLD = "C9A227"
GOLD_BG = "FBF6EA"
HEAD_BG = "E8EDF6"
LABEL_BG = "F4F6FA"
VALUE_BG = "FFFDF7"
TOTAL_BG = "FBF3E4"
ZEBRA = "FAFBFD"

INK_RGB = "1B2333"

LAYOUTS = ("contract", "report", "checklist", "ledger", "minimal")
LABEL = {
    "contract": "계약·합의·공문형",
    "report": "견적·계산·보고형",
    "checklist": "현장·점검 체크리스트형",
    "ledger": "대장·일지 가로형",
    "minimal": "생활·신청·동의서형",
}

# 이름 → 레이아웃 (위에서부터 먼저 맞는 것)
RULES = [
    ("checklist", ["점검", "체크", "진단", "시험", "검사", "측정", "확인표", "판정", "C/O", "검측"]),
    ("ledger", ["대장", "일지", "장부", "출납", "명세", "현황", "수불", "재고", "원장", "집계",
                "일보", "월보", "주보", "스케줄표", "현황판", "카르테", "차트",
                "관리표", "카드", "대차", "스케줄", "캘린더", "보드"]),
    ("contract", ["계약", "합의", "협약", "각서", "서약", "확약", "내용증명", "통지", "통보",
                  "공문", "위임", "동의서", "승낙", "MOU", "NDA", "양해", "비밀유지", "합의서",
                  "사직", "경위서", "소명", "진정", "고소"]),
    ("report", ["견적", "산출", "정산", "결산", "보고", "손익", "계산", "청구", "비교", "분석",
                "평가", "품의", "기안", "계획", "원가", "예산", "실적", "제안", "결과"]),
    ("minimal", ["신청", "요청", "신고", "확인서", "증명서", "이력서", "자기소개", "소감",
                 "안내", "알림", "동의", "서신", "편지", "안건", "의견"]),
]


def pick(spec):
    """spec 에 layout 이 있으면 그것, 없으면 이름·부서 키워드로 고릅니다."""
    if spec.get("layout") in LAYOUTS:
        return spec["layout"]
    name = spec.get("name", "")
    for layout, keys in RULES:
        for k in keys:
            if k in name:
                return layout
    return "minimal"


# ---------------------------------------------------------------- 공통 그리기
def _font(size=9.6, bold=False, color=INK, italic=False, name=FONT):
    return Font(name=name, size=size, bold=bold, color=color, italic=italic)


def _side(style, color):
    return Side(style=style, color=color) if style else Side(style=None)


def _c(ws, r, c1, c2, val=None, *, f=None, fill=None, sides="tblr", color=LINE,
       align="center", valign="center", fmt=None, height=None, indent=0, wrap=True):
    """칸 하나(또는 병합 범위)에 값·서식. sides 는 'tblr' 중 원하는 글자만."""
    edge = {
        "t": Side(style="thin", color=color) if "t" in sides else Side(style=None),
        "b": Side(style="thin", color=color) if "b" in sides else Side(style=None),
        "l": Side(style="thin", color=color) if "l" in sides else Side(style=None),
        "r": Side(style="thin", color=color) if "r" in sides else Side(style=None),
    }
    border = Border(top=edge["t"], bottom=edge["b"], left=edge["l"], right=edge["r"])
    for c in range(c1, c2 + 1):
        cell = ws.cell(row=r, column=c + 1)
        if sides:
            cell.border = border
        if fill is not None:
            cell.fill = PatternFill("solid", fgColor=fill)
    top = ws.cell(row=r, column=c1 + 1)
    if val is not None:
        top.value = val
    top.font = f or _font()
    top.alignment = Alignment(horizontal=align, vertical=valign, wrap_text=wrap, indent=indent)
    if fmt:
        top.number_format = fmt
    if c2 > c1:
        ws.merge_cells(start_row=r, start_column=c1 + 1, end_row=r, end_column=c2 + 1)
    if height:
        ws.row_dimensions[r].height = height
    return top


def _rule(ws, r, c1, c2, *, weight="medium", color=NAVY, height=4, side="b"):
    """가로 괘선 한 줄(제목 아래 이중선 등)."""
    for c in range(c1, c2 + 1):
        cell = ws.cell(row=r, column=c + 1)
        kw = {"bottom" if side == "b" else side: Side(style=weight, color=color)}
        cell.border = Border(**kw)
    ws.row_dimensions[r].height = height


def _fit(weights, total):
    s = sum(weights) or 1
    raw = [w * total / s for w in weights]
    ints = [max(2, int(x)) for x in raw]
    order = sorted(range(len(raw)), key=lambda i: raw[i] - int(raw[i]), reverse=True)
    while sum(ints) > total:
        i = max(range(len(ints)), key=lambda k: ints[k])
        if ints[i] <= 1:
            break
        ints[i] -= 1
    k = 0
    while sum(ints) < total:
        ints[order[k % len(order)]] += 1
        k += 1
    return ints


def _lines(text, per_line):
    if not text:
        return 1
    n = 0
    for part in str(text).split("\n"):
        n += max(1, -(-len(part) // per_line))
    return n


class Sheet:
    """레이아웃별 격자·용지·여백을 잡고, 블록을 그리는 작은 도구."""

    def __init__(self, ws, spec, ncols, colw, orient="portrait", margins=(0.45, 0.45, 0.55, 0.5)):
        self.ws, self.spec, self.n = ws, spec, ncols
        ws.sheet_view.showGridLines = False
        ws.page_setup.paperSize = 9              # A4 (verify_forms 규칙)
        ws.page_setup.orientation = orient
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_margins = PageMargins(left=margins[0], right=margins[1], top=margins[2],
                                      bottom=margins[3], header=0.25, footer=0.25)
        ws.print_options.horizontalCentered = True
        for i in range(ncols):
            ws.column_dimensions[get_column_letter(i + 1)].width = colw
        ws.oddHeader.center.text = "서식왕 · " + (spec.get("dept") or "직접 제작") + " 서식"
        ws.oddHeader.center.size = 7.5
        ws.oddHeader.center.color = "A98F2E"
        ws.oddFooter.left.text = "서식왕 · 직접 제작한 서식(참고용) · 법정 서식 아님"
        ws.oddFooter.left.size = 7.5
        ws.oddFooter.left.color = LIGHT
        ws.oddFooter.right.text = "&P / &N"
        ws.oddFooter.right.size = 7.5
        ws.oddFooter.right.color = LIGHT

    # -- 표: 레이아웃마다 머리글·줄무늬·합계선이 다릅니다
    def table(self, r, cols, rows, total, rowh, dv, note, theme, extra_rows=0):
        n = self.n
        widths = _fit([c[1] for c in cols], n)
        x, spans = 0, []
        for w in widths:
            spans.append((x, x + w - 1))
            x += w

        def coll(label):
            for (c1, _c2), col in zip(spans, cols):
                if col[0] == label:
                    return get_column_letter(c1 + 1)
            raise KeyError(label)

        body_rows = rows + extra_rows
        # 머리글
        head = theme.get("head", {})
        for (c1, c2), col in zip(spans, cols):
            _c(self.ws, r, c1, c2, col[0], f=_font(head.get("size", 9), True, head.get("color", "FFFFFF")),
               fill=head.get("fill", NAVY), sides=head.get("sides", "tblr"), height=head.get("h", 26))
        r += 1
        first = r
        for k in range(body_rows):
            for (c1, c2), col in zip(spans, cols):
                opt = col[2] if len(col) > 2 else {}
                value = None
                if opt.get("f"):
                    value = re.sub(r"\{c:([^}]+)\}", lambda m: coll(m.group(1)), opt["f"])
                    value = value.replace("{r}", str(r))
                ex = opt.get("ex")
                if value is None and ex and k < len(ex) and ex[k] not in (None, ""):
                    value = ex[k]
                fill = opt.get("fill")
                if fill is None:
                    if theme.get("zebra") and k % 2 == 1:
                        fill = theme.get("zebra_fill", ZEBRA)
                    else:
                        fill = (theme.get("input_fill", VALUE_BG) if opt.get("input", True)
                                else theme.get("readonly_fill", ZEBRA))
                _c(self.ws, r, c1, c2, value,
                   f=_font(opt.get("size", theme.get("body", 9.4)), opt.get("b", False),
                           opt.get("color", INK)),
                   fill=fill, sides=theme.get("cell", "b"), color=theme.get("line", LINE),
                   align=opt.get("a", theme.get("align", "center")), fmt=opt.get("fmt"),
                   height=rowh)
            r += 1
        last = r - 1
        # 합계 줄
        if total:
            label = total if isinstance(total, str) else "합계"
            tstyle = theme.get("total", {})
            for i, ((c1, c2), col) in enumerate(zip(spans, cols)):
                opt = col[2] if len(col) > 2 else {}
                value = None
                if i == 0:
                    value = label
                elif opt.get("totalf"):
                    value = opt["totalf"].replace("{f}", str(first)).replace("{l}", str(last))
                elif (opt.get("sum") or opt.get("fmt") in ("#,##0", "0.0", '0"일"', "0.0%", "0")) \
                        and not opt.get("nosum"):
                    L = get_column_letter(c1 + 1)
                    value = f'=IF(COUNT({L}{first}:{L}{last})=0,"",SUM({L}{first}:{L}{last}))'
                _c(self.ws, r, c1, c2, value,
                   f=_font(tstyle.get("size", 9.6), True, tstyle.get("color", NAVY)),
                   fill=tstyle.get("fill", TOTAL_BG), sides=tstyle.get("sides", "tb"), color=NAVY,
                   align="right" if isinstance(value, str) and value.startswith("=") else "center",
                   fmt=opt.get("fmt"), height=tstyle.get("h", 24))
            # 합계 위 이중선
            for c in range(n):
                cell = self.ws.cell(row=r, column=c + 1)
                b = cell.border
                cell.border = Border(top=Side(style="medium", color=NAVY), bottom=b.bottom,
                                     left=b.left, right=b.right)
            r += 1
        # 드롭다운
        for item in dv or []:
            pairs = item.items() if isinstance(item, dict) else [item]
            for col_i, opts in pairs:
                if opts.get("list"):
                    c = spans[col_i][0]
                    val = DataValidation(type="list", formula1='"' + opts["list"] + '"',
                                         allow_blank=True, showDropDown=False)
                    self.ws.add_data_validation(val)
                    val.add(f"{get_column_letter(c + 1)}{first}:{get_column_letter(c + 1)}{last}")
        if note:
            _c(self.ws, r, 0, n - 1, note, f=_font(8, False, GRAY, italic=True),
               sides="", align="left", height=11 * _lines(note, 62) + 5, indent=1)
            r += 1
        return r, first, last, spans

    def band(self, r, title, hint, theme):
        b = theme
        _c(self.ws, r, 0, self.n - 1, title,
           f=_font(b.get("band_size", 10.5), True, b.get("band_color", "FFFFFF")),
           fill=b.get("band_fill", NAVY), sides=b.get("band_sides", ""), height=22,
           align="left", indent=1)
        r += 1
        if hint:
            _c(self.ws, r, 0, self.n - 1, hint, f=_font(8.3, False, GRAY, italic=True),
               sides="", align="left", height=12 * _lines(hint, 70) + 4, indent=1)
            r += 1
        return r

    def kv(self, r, items, theme):
        """라벨·값 한 줄씩 — 레이아웃마다 라벨 칸 폭과 선 모양이 다릅니다."""
        n = self.n
        lw = theme.get("label_w", 3)
        for item in items:
            label, w = item[0], item[1]
            opt = item[2] if len(item) > 2 and isinstance(item[2], dict) else {}
            label_w = max(lw, min(lw + 1, len(label) // 4 + lw))
            if theme.get("kv_full"):
                w = n - label_w
            if label_w + w > n:
                w = n - label_w
            _c(self.ws, r, 0, label_w - 1, label,
               f=_font(theme.get("label_size", 8.8), True, theme.get("label_color", "44506A")),
               fill=theme.get("label_fill", LABEL_BG), sides=theme.get("kv_sides", "tblr"),
               align=theme.get("label_align", "center"), height=theme.get("kv_h", 24))
            _c(self.ws, r, label_w, min(n - 1, label_w + w - 1), opt.get("v"),
               f=_font(theme.get("value_size", 9.6)),
               fill=theme.get("value_fill", VALUE_BG), sides=theme.get("kv_sides", "tblr"),
               align="right" if opt.get("fmt") else "left", fmt=opt.get("fmt"),
               height=theme.get("kv_h", 24), indent=0 if opt.get("fmt") else 1)
            r += 1
        return r

    def check(self, r, items, per_row, title, theme):
        if title:
            _c(self.ws, r, 0, self.n - 1, title, f=_font(9.2, True, "FFFFFF"), fill=NAVY,
               sides="", height=19, align="left", indent=1)
            r += 1
        width = self.n // max(1, per_row)
        for i, item in enumerate(items):
            k = i % per_row
            if k == 0 and i:
                r += 1
            c1 = k * width
            _c(self.ws, r, c1, min(self.n - 1, c1 + width - 1), "□  " + item,
               f=_font(9.2), sides="", height=19, align="left")
            r += 1 if k == per_row - 1 else 0
        if items and len(items) % per_row:
            r += 1
        return r

    def text(self, r, label, lines, hint, width, theme):
        _c(self.ws, r, 0, max(1, width - 1), label,
           f=_font(8.8, True, theme.get("label_color", "44506A")),
           fill=theme.get("label_fill", LABEL_BG), sides="tblr", height=max(22, 6 + lines * 17))
        _c(self.ws, r, max(2, width), self.n - 1, hint or None,
           f=_font(8.6, False, LIGHT, italic=True), fill=VALUE_BG, sides="tblr",
           align="left", valign="top", height=max(22, 6 + lines * 17), indent=1)
        return r + 1

    def note(self, r, text, theme):
        _c(self.ws, r, 0, self.n - 1, text, f=_font(8.6, False, theme.get("note_color", "6B5A2E")),
           fill=theme.get("note_fill", GOLD_BG), sides="tblr", align="left",
           height=12 * _lines(text, 52) + 5, indent=1)
        return r + 1

    def sign(self, r, who, date, style):
        if style == "gap":
            r += 1
            if date:
                _c(self.ws, r, 0, self.n - 1, "20      년      월      일", f=_font(9.5),
                   sides="", height=20)
                r += 1
            width = self.n // len(who)
            for i, role in enumerate(who):
                c1 = i * width
                _c(self.ws, r, c1, c1 + width - 1, role, f=_font(8.6, True, "44506A"),
                   fill=LABEL_BG, sides="tblr", height=22)
            r += 1
            for i in range(len(who)):
                c1 = i * width
                _c(self.ws, r, c1, c1 + width - 1, "(서명)", f=_font(8.5, False, LIGHT),
                   sides="tblr", height=34)
            return r + 1
        return r


# ---------------------------------------------------------------- 1. 계약·공문형
def _contract(ws, spec, guide):
    S = Sheet(ws, spec, 12, 7.6, orient="portrait", margins=(0.55, 0.55, 0.6, 0.5))
    n = S.n
    theme = {
        "head": {"fill": LABEL_BG, "color": NAVY, "sides": "tb", "h": 24},
        "cell": "tblr", "line": LINE_SOFT, "input_fill": "FFFFFF", "readonly_fill": "F7F9FC",
        "body": 9.6, "align": "center",
        "total": {"fill": TOTAL_BG, "sides": "tb", "h": 24, "size": 9.8},
        "band_fill": None, "band_color": NAVY, "band_sides": "",
        "label_fill": None, "label_align": "left", "kv_sides": "b", "kv_h": 24,
        "label_size": 9, "label_color": "3F4A5F", "kv_full": True, "label_w": 2,
        "value_fill": None,
    }
    r = 1
    # 문서번호(작게, 오른쪽)와 보존연한
    _c(ws, r, 0, n - 1, "문서번호  □□□-20  -        ·        보존연한 3년(권장)",
       f=_font(7.8, False, LIGHT), sides="", align="right", height=14)
    r += 2
    # 가운데 큰 제목
    _c(ws, r, 0, n - 1, spec["name"], f=_font(26, True, NAVY), sides="", height=46)
    r += 1
    _c(ws, r, 0, n - 1, spec.get("sub") or "법정 서식이 아닌 회사·생활용 참고 양식입니다",
       f=_font(8.4, False, LIGHT, italic=True), sides="", height=14)
    r += 1
    _rule(ws, r, 0, n - 1, weight="medium", color=NAVY, height=3)
    r += 1
    _rule(ws, r, 0, n - 1, weight="thin", color=GOLD, height=6)
    r += 1
    # 수신·발신·일자
    meta = [("수  신", "  귀하"), ("발  신", "  (주)○○○  대표이사  (인)"), ("일  자", "20    .    .    .")]
    for label, value in meta:
        _c(ws, r, 0, 1, label, f=_font(8.6, True, "3F4A5F"), sides="", align="left", height=20)
        _c(ws, r, 2, n - 1, value, f=_font(9.6), sides="b", color=LINE, align="left", height=20)
        r += 1
    _c(ws, r, 0, n - 1, "제  목 :  " + spec["name"], f=_font(10.4, True, NAVY), sides="b",
       color=NAVY, align="left", height=24, indent=1)
    r += 2
    if spec.get("purpose"):
        _c(ws, r, 0, n - 1, spec["purpose"], f=_font(9.2, False, "3F4A5F"), sides="",
           align="left", height=13 * _lines(spec["purpose"], 60) + 4, indent=1)
        r += 2

    article = 0
    tables = []
    for block in spec.get("blocks", []):
        kind = block[0]
        if kind == "band":
            article += 1
            _c(ws, r, 0, n - 1, f"제{article}조 ({block[1]})", f=_font(10.4, True, NAVY),
               sides="", height=22, align="left")
            r += 1
            if block[2]:
                _c(ws, r, 0, n - 1, "  " + block[2], f=_font(8.4, False, GRAY, italic=True),
                   sides="", height=12 * _lines(block[2], 68) + 4, align="left")
                r += 1
        elif kind == "kv":
            r = S.kv(r, block[1], theme)
            r += 1
        elif kind == "table":
            r, first, last, _sp = S.table(r, block[1], block[2], block[3], block[4],
                                          block[5], block[6], theme)
            tables.append((first, last))
            r += 1
        elif kind == "check":
            for item in block[1]:
                _c(ws, r, 1, n - 1, "□  " + item, f=_font(9.4), sides="", height=19, align="left")
                r += 1
        elif kind == "text":
            _c(ws, r, 0, 2, block[1], f=_font(9, True, "3F4A5F"), sides="", height=20, align="left")
            _c(ws, r, 3, n - 1, block[3] or None, f=_font(9, False, LIGHT, italic=True), sides="",
               align="left", height=max(20, 6 + block[2] * 16))
            r += 1
            for _ in range(block[2] - 1):
                _c(ws, r, 0, n - 1, None, sides="b", color=LINE_SOFT, height=16)
                r += 1
        elif kind == "note":
            r = S.note(r, block[1], theme)
        elif kind == "sign":
            r = _contract_sign(ws, S, r, block[1], block[2])
        elif kind == "gap":
            r += block[1]
    if spec.get("law"):
        r += 1
        for line in spec["law"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(7.8, False, "6B7488"), sides="",
               align="left", height=10 * _lines(line, 80) + 3, indent=1)
            r += 1
    if spec.get("notes"):
        for line in spec["notes"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(8.1, False, GRAY), sides="", align="left",
               height=12 + 10 * (len(line) // 90), indent=1)
            r += 1
    r += 1
    _c(ws, r, 0, n - 1, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)",
       f=_font(7.5, False, LIGHT), sides="", height=14)
    ws.print_area = f"A1:{get_column_letter(n)}{r}"
    ws.print_title_rows = "1:5"
    return ws, r


def _contract_sign(ws, S, r, who, date):
    """갑/을 날인 상자 — 계약서의 끝 모양."""
    r += 1
    if date:
        _c(ws, r, 0, S.n - 1, "20      년      월      일", f=_font(10), sides="", height=22)
        r += 1
    who = list(who)
    if len(who) >= 2:
        cw = S.n // 2
        for i, role in enumerate(who[:2]):
            c1 = i * cw
            c2 = c1 + cw - 1
            _c(ws, r, c1, c2, ("갑" if i == 0 else "을") + "  " + role,
               f=_font(9, True, NAVY), fill=LABEL_BG, sides="tblr", height=22)
            r2 = r + 1
            _c(ws, r2, c1, c2, "주소 :", f=_font(8.6, False, GRAY), sides="tblr", align="left",
               height=22, indent=1)
            _c(ws, r2 + 1, c1, c2, "성명 :                        (인)", f=_font(9.2), sides="tblr",
               align="left", height=30, indent=1)
        return r + 3
    _c(ws, r, 0, S.n - 1, " ".join(who) + "                    (인)", f=_font(10), sides="",
       height=34, align="center")
    return r + 1


# ---------------------------------------------------------------- 2. 견적·보고형
def _render_report(ws, spec, guide):
    S = Sheet(ws, spec, 16, 5.95, orient="portrait", margins=(0.45, 0.45, 0.5, 0.45))
    n = S.n
    theme = {
        "head": {"fill": NAVY, "color": "FFFFFF", "sides": "tblr", "h": 28, "size": 9.2},
        "cell": "tblr", "line": "E1E6F0", "body": 9.6, "align": "center", "zebra": True,
        "total": {"fill": TOTAL_BG, "sides": "tb", "h": 26, "size": 10.4},
        "band_size": 10.6,
    }
    r = 1
    _c(ws, r, 0, 9, "서식왕 · " + (spec.get("dept") or "실무 서식"), f=_font(7.8, False, LIGHT),
       sides="", align="left", height=14)
    _c(ws, r, 10, n - 1, "DOCUMENT  /  REPORT", f=_font(7.8, True, GOLD), sides="",
       align="right", height=14)
    r += 1
    head_top = r
    _c(ws, r, 0, 9, spec["name"], f=_font(20, True, NAVY), sides="", height=34, align="left")
    r += 1
    _c(ws, r, 0, 9, spec.get("sub") or "금액·수량을 그대로 계산해 쓰는 보고형 양식",
       f=_font(8.2, False, LIGHT, italic=True), sides="", height=14, align="left")
    r += 1
    _c(ws, r, 0, 9, spec.get("meta", "문서번호  □□□-20  -      ·      작성일  20  .  .  ."),
       f=_font(8, False, LIGHT), sides="", height=14, align="left")
    r += 1
    _rule(ws, r, 0, 9, weight="medium", color=NAVY, height=3)
    r += 1
    _rule(ws, r, 0, 9, weight="thin", color=GOLD, height=8)
    r += 1

    # 오른쪽 단(10~15열): 위에 결재란, 아래에 요약 금액 상자
    roles = spec.get("approvalRoles") or ("담당", "팀장", "부서장", "대표")
    right, kpi = 10, {}
    if spec.get("approval", True) is not False:
        spans = _fit([1] + [1.25] * len(roles), n - right)
        x = right
        for i, w in enumerate(spans):
            lab = "결재" if i == 0 else roles[i - 1]
            c1, c2 = x, x + w - 1
            _c(ws, head_top, c1, c2, lab, f=_font(7.8, True, "44506A" if i == 0 else NAVY),
               fill=LABEL_BG if i == 0 else HEAD_BG, sides="tblr", height=16)
            _c(ws, head_top + 1, c1, c2, None, fill=VALUE_BG, sides="tblr", height=26)
            x = c2 + 1
    kpi_r = head_top + 2
    _c(ws, kpi_r, right, n - 1, "요  약", f=_font(8.2, True, "FFFFFF"), fill=NAVY,
       sides="tblr", height=17)
    rows = [("공급가액", kpi_r + 1, False), ("부가세(10%)", kpi_r + 2, False),
            ("합계금액", kpi_r + 3, True)]
    for label, rr, strong in rows:
        _c(ws, rr, right, right + 2, label, f=_font(8.2, True, "44506A"),
           fill=LABEL_BG if not strong else TOTAL_BG, sides="tblr", height=19, align="left",
           indent=1)
        _c(ws, rr, right + 3, n - 1, None, f=_font(10.8 if strong else 9.6, True,
                                                   NAVY if strong else INK),
           fill=TOTAL_BG if strong else VALUE_BG, sides="tblr", height=19, align="right",
           fmt="#,##0")
        kpi[label] = (rr, right + 3)
    r = max(r, kpi_r + 4)
    if spec.get("purpose"):
        _c(ws, r, 0, n - 1, spec["purpose"], f=_font(9, False, "3F4A5F"), sides="",
           align="left", height=13 * _lines(spec["purpose"], 88) + 4, indent=1)
        r += 1
    r += 1

    tables = []
    money = None
    for block in spec.get("blocks", []):
        kind = block[0]
        if kind == "band":
            _c(ws, r, 0, n - 1, block[1], f=_font(10.4, True, NAVY), sides="",
               height=24, align="left", indent=1)
            if block[2]:
                r += 1
                _c(ws, r, 0, n - 1, block[2], f=_font(8.3, False, GRAY, italic=True), sides="",
                   height=12 * _lines(block[2], 88) + 4, align="left", indent=1)
            r += 1
        elif kind == "kv":
            r = S.kv(r, block[1], {**theme, "kv_sides": "tblr", "label_w": 2,
                                   "label_align": "left", "label_fill": LABEL_BG,
                                   "kv_h": 22, "kv_full": True})
            r += 0
        elif kind == "table":
            r, first, last, _sp = S.table(r, block[1], block[2], block[3], block[4],
                                          block[5], block[6], theme)
            tables.append((first, last, block[1], _sp, bool(block[3])))
            r += 1
        elif kind == "check":
            r = S.check(r, block[1], block[2], block[3] if len(block) > 3 else None, theme)
        elif kind == "text":
            _c(ws, r, 0, 2, block[1], f=_font(8.8, True, "44506A"), fill=LABEL_BG,
               sides="tblr", height=max(22, 6 + block[2] * 16))
            _c(ws, r, 3, n - 1, block[3] or None, f=_font(8.6, False, LIGHT, italic=True),
               fill=VALUE_BG, sides="tblr", align="left", valign="top",
               height=max(22, 6 + block[2] * 16), indent=1)
            r += 1
        elif kind == "note":
            r = S.note(r, block[1], {**theme, "note_fill": GOLD_BG})
        elif kind == "sign":
            _c(ws, r, 0, n - 1, "20      년      월      일", f=_font(9.6), sides="", height=22)
            _c(ws, r + 1, n - 5, n - 1, " ".join(block[1]) + "        (인)", f=_font(10),
               sides="", height=34, align="right")
            r += 2
        elif kind == "gap":
            r += block[1]

    # KPI 값 채우기 — 표의 실제 열 위치(spans)로 수식을 넣습니다
    if kpi:
        target = None
        prefer = ("합계", "총액", "금액", "세액", "공급가액", "청구액")
        for first, last, cols, spans, has_total in tables:
            cands = []
            for i, col in enumerate(cols):
                opt = col[2] if len(col) > 2 else {}
                if opt.get("nosum"):
                    continue
                if opt.get("sum") or opt.get("totalf") or opt.get("fmt") in ("#,##0", "0"):
                    cands.append(i)
            if cands:
                pick_i = cands[-1]
                for i in cands:
                    if any(k in cols[i][0] for k in prefer):
                        pick_i = i
                        break
                target = (first, last, spans[pick_i][0], has_total)
                break
        if target:
            first, last, c0, has_total = target
            L = get_column_letter(c0 + 1)
            base = f"{L}{last + 1}" if has_total else f"SUM({L}{first}:{L}{last})"
            gp_r, gp_c = kpi["공급가액"]
            gp = get_column_letter(gp_c + 1) + str(gp_r)
            vat_r, vat_c = kpi["부가세(10%)"]
            vat = get_column_letter(vat_c + 1) + str(vat_r)
            tot_r, tot_c = kpi["합계금액"]
            tot = get_column_letter(tot_c + 1) + str(tot_r)
            ws.cell(row=gp_r, column=gp_c + 1).value = f'=IF({base}="",0,{base})'
            ws.cell(row=vat_r, column=vat_c + 1).value = f'=ROUND({gp}*0.1,0)'
            ws.cell(row=tot_r, column=tot_c + 1).value = f'={gp}+{vat}'
        else:
            for label in ("공급가액", "부가세(10%)", "합계금액"):
                rr, cc = kpi[label]
                ws.cell(row=rr, column=cc + 1).value = "-"

    if spec.get("law"):
        r += 1
        for line in spec["law"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(7.8, False, "6B7488"), sides="",
               align="left", height=10 * _lines(line, 96) + 3, indent=1)
            r += 1
    if spec.get("notes"):
        for line in spec["notes"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(8.1, False, GRAY), sides="", align="left",
               height=12 + 10 * (len(line) // 96), indent=1)
            r += 1
    r += 1
    _c(ws, r, 0, n - 1, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)",
       f=_font(7.5, False, LIGHT), sides="", height=14)
    ws.print_area = f"A1:{get_column_letter(n)}{r}"
    ws.print_title_rows = "1:3"
    return ws, r


def spec_table_cols(spec):
    for block in spec.get("blocks", []):
        if block[0] == "table":
            return block[1]
    return []


def _has_total(spec):
    for block in spec.get("blocks", []):
        if block[0] == "table" and block[3]:
            return True
    return False


# ---------------------------------------------------------------- 3. 점검 체크리스트형
def _render_checklist(ws, spec, guide):
    """현장 점검표 — 2열 현장 정보 + 구역별 □적합/□부적합 표 + 점검자 서명."""
    S = Sheet(ws, spec, 14, 6.6, orient="portrait", margins=(0.45, 0.45, 0.55, 0.45))
    n = S.n
    theme = {
        "head": {"fill": "44506A", "color": "FFFFFF", "sides": "tblr", "h": 26, "size": 8.8},
        "cell": "tblr", "line": LINE, "body": 9.2, "align": "center",
        "total": {"fill": TOTAL_BG, "sides": "tblr", "h": 22, "size": 9.4},
    }
    r = 1
    _c(ws, r, 0, 1, "현장점검", f=_font(8, True, "FFFFFF"), fill="44506A", sides="", height=16)
    _c(ws, r, 2, n - 4, "No.  □□□-20  -", f=_font(7.8, False, LIGHT), sides="", height=16,
       align="right")
    _c(ws, r, n - 3, n - 2, "점검일", f=_font(7.8, True, GRAY), sides="b", height=16)
    _c(ws, r, n - 1, n - 1, "", sides="b", height=16)
    r += 1
    _c(ws, r, 0, n - 1, spec["name"], f=_font(17, True, NAVY), sides="", height=32, align="left")
    r += 1
    _c(ws, r, 0, n - 1, spec.get("sub") or "현장에서 그대로 찍어 쓰는 점검표 · 적합/부적합 판정",
       f=_font(8.2, False, LIGHT, italic=True), sides="", height=14, align="left")
    r += 1
    _rule(ws, r, 0, n - 1, weight="medium", color=NAVY, height=4)
    r += 1

    # 현장 정보(첫 kv 블록)는 2열 블록으로 머리에
    blocks = list(spec.get("blocks", []))
    if blocks and blocks[0][0] == "kv":
        items = blocks.pop(0)[1]
        i = 0
        while i < len(items):
            for half in (0, 1):
                if i >= len(items):
                    break
                label, _w = items[i][0], items[i][1]
                opt = items[i][2] if len(items[i]) > 2 and isinstance(items[i][2], dict) else {}
                base = 0 if half == 0 else n // 2
                lw = max(2, min(3, len(label) // 3 + 2))
                _c(ws, r, base, base + lw - 1, label, f=_font(8.2, True, "44506A"),
                   fill=LABEL_BG, sides="tblr", height=22)
                _c(ws, r, base + lw, base + (n // 2) - 1, opt.get("v"), f=_font(9.2),
                   fill=VALUE_BG, sides="tblr", align="left", height=22, indent=1)
                i += 1
            r += 1
        r += 1

    # 구역(band)별로 묶어 순서대로
    groups = []

    def new_group(title=None, hint=None):
        g = {"title": title, "hint": hint, "items": [], "extra": []}
        groups.append(g)
        return g

    current = None
    for block in blocks:
        kind = block[0]
        if kind == "band":
            current = new_group(block[1], block[2] if len(block) > 2 else None)
        elif kind == "check":
            if current is None:
                current = new_group("점검 항목")
            current["items"].extend(block[1])
        elif kind in ("table", "kv", "text", "note"):
            if current is None:
                current = new_group()
            current["extra"].append(block)
        elif kind == "sign":
            pass
    if not groups:
        new_group("점검 항목")

    def check_table(rows):
        nonlocal r
        _c(ws, r, 0, 0, "번호", f=_font(8.6, True, "FFFFFF"), fill="44506A", sides="tblr",
           height=24)
        _c(ws, r, 1, 6, "점 검 항 목", f=_font(9, True, "FFFFFF"), fill="44506A", sides="tblr",
           height=24, align="left", indent=1)
        _c(ws, r, 7, 8, "적 합", f=_font(8.6, True, "FFFFFF"), fill="44506A", sides="tblr",
           height=24)
        _c(ws, r, 9, 10, "부적합", f=_font(8.6, True, "FFFFFF"), fill="44506A", sides="tblr",
           height=24)
        _c(ws, r, 11, n - 1, "비 고", f=_font(8.6, True, "FFFFFF"), fill="44506A", sides="tblr",
           height=24)
        r += 1
        for k, item in enumerate(rows, 1):
            shade = ZEBRA if k % 2 == 0 else VALUE_BG
            _c(ws, r, 0, 0, k, f=_font(8.8, False, GRAY), fill=shade, sides="tblr", height=24)
            _c(ws, r, 1, 6, item, f=_font(9.4), fill=shade, sides="tblr", align="left",
               height=24, indent=1)
            _c(ws, r, 7, 8, "□", f=_font(11), fill=VALUE_BG, sides="tblr", height=24)
            _c(ws, r, 9, 10, "□", f=_font(11), fill=VALUE_BG, sides="tblr", height=24)
            _c(ws, r, 11, n - 1, None, fill=VALUE_BG, sides="tblr", height=24)
            r += 1

    total_items = sum(len(g["items"]) for g in groups)
    for g in groups:
        if g["title"]:
            _c(ws, r, 0, n - 1, "  " + g["title"], f=_font(9.6, True, NAVY), fill=HEAD_BG,
               sides="tblr", height=21, align="left")
            r += 1
        if g["hint"]:
            _c(ws, r, 0, n - 1, "  " + g["hint"], f=_font(8, False, GRAY, italic=True),
               fill="F7F9FC", sides="tblr", height=15, align="left")
            r += 1
        if g["items"]:
            check_table(g["items"])
        for block in g["extra"]:
            kind = block[0]
            if kind == "table":
                r, _f, _l, _sp = S.table(r, block[1], block[2], block[3], block[4],
                                          block[5], block[6], theme)
            elif kind == "kv":
                for item in block[1]:
                    label = item[0]
                    opt = item[2] if len(item) > 2 and isinstance(item[2], dict) else {}
                    lw = max(2, min(4, len(label) // 3 + 2))
                    _c(ws, r, 0, lw - 1, label, f=_font(8.4, True, "44506A"), fill=LABEL_BG,
                       sides="tblr", height=22)
                    _c(ws, r, lw, n - 1, opt.get("v"), f=_font(9.2), fill=VALUE_BG,
                       sides="tblr", align="left", height=22, indent=1)
                    r += 1
            elif kind == "text":
                _c(ws, r, 0, 2, block[1], f=_font(8.6, True, "44506A"), fill=LABEL_BG,
                   sides="tblr", height=max(24, 6 + block[2] * 18))
                _c(ws, r, 3, n - 1, block[3] or None, f=_font(8.6, False, LIGHT, italic=True),
                   fill=VALUE_BG, sides="tblr", align="left", valign="top",
                   height=max(24, 6 + block[2] * 18), indent=1)
                r += 1
            elif kind == "note":
                r = S.note(r, block[1], {**theme, "note_fill": GOLD_BG})
        r += 1
    if total_items:
        _c(ws, r, 0, 1, "판정 요약", f=_font(8.8, True, NAVY), fill=TOTAL_BG, sides="tblr",
           height=22)
        _c(ws, r, 2, 5, "적합      건", f=_font(9), fill=VALUE_BG, sides="tblr", height=22)
        _c(ws, r, 6, 9, "부적합      건", f=_font(9), fill=VALUE_BG, sides="tblr", height=22)
        _c(ws, r, 10, n - 1, "조치 필요      건", f=_font(9), fill=VALUE_BG, sides="tblr",
           height=22)
        r += 1

    # 점검자·확인자 서명
    r += 1
    _c(ws, r, n - 7, n - 5, "점 검 자", f=_font(8.4, True, "44506A"), fill=LABEL_BG,
       sides="tblr", height=20)
    _c(ws, r, n - 4, n - 1, "확 인 자", f=_font(8.4, True, "44506A"), fill=LABEL_BG,
       sides="tblr", height=20)
    r += 1
    _c(ws, r, n - 7, n - 5, "(서명)", f=_font(8.2, False, LIGHT), sides="tblr", height=40)
    _c(ws, r, n - 4, n - 1, "(서명)", f=_font(8.2, False, LIGHT), sides="tblr", height=40)
    r += 1
    _c(ws, r, 0, n - 1, "20      년      월      일", f=_font(9.4), sides="", height=20,
       align="left")
    for line in spec.get("law", []):
        _c(ws, r, 0, n - 1, "· " + line, f=_font(7.8, False, "6B7488"), sides="", align="left",
           height=10 * _lines(line, 84) + 3, indent=1)
        r += 1
    for line in spec.get("notes", []):
        _c(ws, r, 0, n - 1, "· " + line, f=_font(8.1, False, GRAY), sides="", align="left",
           height=12 + 10 * (len(line) // 84), indent=1)
        r += 1
    _c(ws, r, 0, n - 1, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)",
       f=_font(7.5, False, LIGHT), sides="", height=14)
    ws.print_area = f"A1:{get_column_letter(n)}{r}"
    ws.print_title_rows = "1:6"
    return ws, r


# ---------------------------------------------------------------- 4. 대장·일지 가로형
def _render_ledger(ws, spec, guide):
    S = Sheet(ws, spec, 20, 5.3, orient="landscape", margins=(0.35, 0.35, 0.45, 0.4))
    n = S.n
    theme = {
        "head": {"fill": "DCE3EF", "color": NAVY, "sides": "tblr", "h": 24, "size": 8.6},
        "cell": "tblr", "line": LINE, "body": 9, "align": "center", "zebra": True,
        "total": {"fill": TOTAL_BG, "sides": "tblr", "h": 24, "size": 9.8},
    }
    r = 1
    _c(ws, r, 0, 1, spec.get("dept") or "서식왕", f=_font(7.8, True, GOLD), sides="", height=14,
       align="left")
    _c(ws, r, 2, n - 1, "기간  20    .    .    .   ~   20    .    .    .        작성자 ________",
       f=_font(7.8, False, LIGHT), sides="", align="right", height=14)
    r += 1
    _c(ws, r, 0, n - 1, spec["name"], f=_font(15, True, NAVY), sides="", height=26, align="left")
    r += 1
    _c(ws, r, 0, n - 1, spec.get("sub") or "하루·월 단위로 줄줄이 적는 가로 대장", f=_font(8, False, LIGHT, italic=True),
       sides="", height=13, align="left")
    r += 1
    _rule(ws, r, 0, n - 1, weight="medium", color=NAVY, height=3)
    r += 1
    _rule(ws, r, 0, n - 1, weight="thin", color=GOLD, height=3)
    r += 1

    # 메타는 한 줄로 눕혀서
    for block in spec.get("blocks", []):
        if block[0] == "kv":
            items = block[1]
            per = 3
            chunks = [items[i:i + per] for i in range(0, len(items), per)]
            for chunk in chunks:
                x = 0
                step = n // per
                for item in chunk:
                    label, w = item[0], item[1]
                    opt = item[2] if len(item) > 2 and isinstance(item[2], dict) else {}
                    _c(ws, r, x, x + 1, label, f=_font(8.2, True, "44506A"), fill=LABEL_BG,
                       sides="tblr", height=20)
                    _c(ws, r, x + 2, x + step - 1, opt.get("v"), f=_font(9),
                       fill=VALUE_BG, sides="tblr", align="left", height=20, indent=1)
                    x += step
                r += 1
    r += 1

    for block in spec.get("blocks", []):
        if block[0] == "table":
            rows = block[2]
            extra = 24 if block[3] else 16          # 대장은 빈 줄을 넉넉히
            r, first, last, _sp = S.table(r, block[1], rows, block[3], 19, block[5], block[6],
                                     theme, extra_rows=extra)
            r += 1
        elif block[0] == "band":
            _c(ws, r, 0, n - 1, block[1], f=_font(9.6, True, NAVY), fill=HEAD_BG, sides="tblr",
               height=20, align="left", indent=1)
            r += 1
            if block[2]:
                _c(ws, r, 0, n - 1, block[2], f=_font(8, False, GRAY, italic=True), sides="",
                   height=12 * _lines(block[2], 120) + 4, align="left", indent=1)
                r += 1
        elif block[0] == "check":
            width = n // 4
            for i, item in enumerate(block[1]):
                k = i % 4
                if k == 0 and i:
                    r += 1
                _c(ws, r, k * width, (k + 1) * width - 1, "□  " + item, f=_font(9), sides="",
                   height=17, align="left")
            r += 1
        elif block[0] == "text":
            _c(ws, r, 0, 1, block[1], f=_font(8.6, True, "44506A"), fill=LABEL_BG, sides="tblr",
               height=max(20, 6 + block[2] * 15))
            _c(ws, r, 2, n - 1, block[3] or None, f=_font(8.4, False, LIGHT, italic=True),
               fill=VALUE_BG, sides="tblr", align="left", valign="top",
               height=max(20, 6 + block[2] * 15), indent=1)
            r += 1
        elif block[0] == "note":
            r = S.note(r, block[1], {**theme, "note_fill": GOLD_BG})
        elif block[0] == "sign":
            _c(ws, r, n - 9, n - 1, "작성자 ______________     확인자 ______________",
               f=_font(9), sides="", height=26, align="right")
            r += 1
    for line in spec.get("law", []):
        _c(ws, r, 0, n - 1, "· " + line, f=_font(7.8, False, "6B7488"), sides="", align="left",
           height=10 * _lines(line, 130) + 3, indent=1)
        r += 1
    for line in spec.get("notes", []):
        _c(ws, r, 0, n - 1, "· " + line, f=_font(8.1, False, GRAY), sides="", align="left",
           height=12 + 10 * (len(line) // 130), indent=1)
        r += 1
    _c(ws, r, 0, n - 1, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)",
       f=_font(7.5, False, LIGHT), sides="", height=14)
    ws.print_area = f"A1:{get_column_letter(n)}{r}"
    ws.print_title_rows = "1:8"
    return ws, r


# ---------------------------------------------------------------- 5. 생활·신청 미니멀형
def _render_minimal(ws, spec, guide):
    S = Sheet(ws, spec, 12, 7.4, orient="portrait", margins=(0.85, 0.85, 0.75, 0.6))
    n = S.n
    theme = {
        "head": {"fill": None, "color": NAVY, "sides": "b", "h": 24, "size": 9},
        "cell": "b", "line": LINE_SOFT, "body": 9.8, "align": "center",
        "input_fill": "FFFFFF", "readonly_fill": "FFFFFF",
        "total": {"fill": None, "sides": "tb", "h": 22, "size": 9.8},
        "label_fill": None, "label_align": "right", "kv_sides": "b", "kv_h": 26,
        "label_size": 9, "label_color": GRAY, "kv_full": True, "label_w": 3,
    }
    r = 2
    _c(ws, r, 0, n - 1, spec["name"], f=_font(23, True, NAVY), sides="", height=40)
    r += 1
    _c(ws, r, 0, n - 1, spec.get("sub") or "", f=_font(8.6, False, LIGHT, italic=True),
       sides="", height=15)
    r += 1
    _rule(ws, r, 0, n - 1, weight="thin", color=GOLD, height=3)
    r += 2
    # 안내 상자 — 결재란 대신 이 상자가 머리에 옵니다
    if spec.get("purpose"):
        _c(ws, r, 0, n - 1, spec["purpose"], f=_font(9, False, "6B5A2E"),
           fill=GOLD_BG, sides="tblr", color="E6D8B0", align="left",
           height=max(30, 15 * _lines(spec["purpose"], 58) + 12), indent=1)
        r += 2
    for block in spec.get("blocks", []):
        kind = block[0]
        if kind == "band":
            _c(ws, r, 0, n - 1, block[1], f=_font(10.4, True, NAVY), sides="", height=24,
               align="left")
            r += 1
            if block[2]:
                _c(ws, r, 0, n - 1, block[2], f=_font(8.2, False, LIGHT, italic=True), sides="",
                   height=12 * _lines(block[2], 64) + 4, align="left")
                r += 1
        elif kind == "kv":
            r = S.kv(r, block[1], theme)
            r += 1
        elif kind == "table":
            r, _f, _l, _sp = S.table(r, block[1], block[2], block[3], block[4],
                                      block[5], block[6], theme)
            r += 1
        elif kind == "check":
            width = n // max(1, block[2])
            for i, item in enumerate(block[1]):
                k = i % max(1, block[2])
                if k == 0 and i:
                    r += 1
                _c(ws, r, k * width, (k + 1) * width - 1, "□  " + item, f=_font(9.4), sides="",
                   height=20, align="left")
            r += 1
        elif kind == "text":
            _c(ws, r, 0, n - 1, block[1], f=_font(9.2, True, "3F4A5F"), sides="", height=22,
               align="left")
            r += 1
            _c(ws, r, 0, n - 1, block[3] or None, f=_font(8.8, False, LIGHT, italic=True),
               sides="", align="left", valign="top", height=max(24, block[2] * 18), indent=1)
            for _ in range(max(1, block[2]) - 1):
                _c(ws, r, 0, n - 1, None, sides="b", color=LINE_SOFT, height=18)
                r += 1
            r += 1
        elif kind == "note":
            _c(ws, r, 0, n - 1, block[1], f=_font(8.8, False, "6B5A2E"), fill=GOLD_BG,
               sides="tblr", color="E6D8B0", align="left",
               height=12 * _lines(block[1], 54) + 6, indent=1)
            r += 1
        elif kind == "sign":
            r += 1
            _c(ws, r, 0, n - 1, "20      년      월      일", f=_font(10), sides="", height=24,
               align="right")
            r += 1
            _c(ws, r, n - 6, n - 1, " ".join(block[1]) + "        (서명)   (인)", f=_font(10),
               sides="b", color=NAVY, height=36, align="right")
            r += 1
        elif kind == "gap":
            r += block[1]
    if spec.get("law"):
        r += 1
        for line in spec["law"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(7.8, False, "6B7488"), sides="",
               align="left", height=10 * _lines(line, 66) + 3)
            r += 1
    if spec.get("notes"):
        for line in spec["notes"]:
            _c(ws, r, 0, n - 1, "· " + line, f=_font(8.1, False, GRAY), sides="", align="left",
               height=12 + 10 * (len(line) // 66))
            r += 1
    r += 1
    _c(ws, r, 0, n - 1, f"서식왕 {spec.get('dept', '')} 서식 · 직접 제작 · 법정 서식 아님(참고용)",
       f=_font(7.5, False, LIGHT), sides="", height=14)
    ws.print_area = f"A1:{get_column_letter(n)}{r}"
    ws.print_title_rows = "2:3"
    return ws, r


RENDERERS = {
    "contract": _contract,
    "report": _render_report,
    "checklist": _render_checklist,
    "ledger": _render_ledger,
    "minimal": _render_minimal,
}


def render_xlsx(spec, path, layout=None, guide=None):
    layout = layout or pick(spec)
    wb = Workbook()
    ws = wb.active
    ws.title = spec.get("sheet", spec["name"][:26])
    RENDERERS[layout](ws, spec, guide)
    wb.properties.title = spec["name"]
    wb.properties.creator = "서식왕 (직접 제작한 서식)"
    wb.properties.description = f"레이아웃: {LABEL[layout]} · 법정 서식이 아닌 참고용 양식입니다."
    if guide is not None:
        guide(wb, spec)
    wb.save(path)
    return path
