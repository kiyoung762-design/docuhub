#!/usr/bin/env python3
"""영업부·기획비서 서식을 그리는 공통 도구.

tools/build_civil.py 의 화면 규격(A4·맑은 고딕·머리글 음영·인쇄영역)을 그대로 잇되,
영업·기획·비서 실무에 필요한 것만 더했습니다.

· 여러 시트를 한 파일에 (일보 → 주보, 계획 → 실적, 명세 → 집계)
· 위쪽 '기준일 / 목표액 / 요율' 입력 줄을 수식에서 {ref:이름} 으로 참조
· 빈 줄이 있어도 이어지는 합계·달성률·수금률 계산(IF(COUNT(...)) 로 0 대신 공백)
· 단계·구분 드롭다운과 조건부 서식(달성률 색, 연체 강조)
· '사용안내' 시트로 작성 요령을 같은 파일에 담음

법정 서식이 아니라 서식왕이 직접 설계한 참고용 양식입니다. 다른 서식 사이트의
파일을 쓰지 않았고, 표 구성은 영업·기획·비서 실무 관행을 바탕으로 새로 짰습니다.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_civil as bc  # noqa: E402
from build_civil import L, fx, INNER  # noqa: E402
from build_forms import (  # noqa: E402
    FILL_BAND, FILL_HEAD, FILL_TOTAL, GRAY, font, align, page_setup, put, new_doc,
    doc_title, heading, para, write_lines, sign_block, section_note,
)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Border, Side, PatternFill  # noqa: E402
from docx.shared import Cm  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/sales")

THIN = Side(style="thin", color="B6BECF")
MONEY = "#,##0"
DATE = "yyyy-mm-dd"
PCT = "0.0%"

# ---------------------------------------------------------------- 셀 그리기
def _pre_row(ws, r, n, spec, refs):
    """표 위의 '전일 이월 잔액 / 기준일 / 요율' 입력 줄. 수식에서 {ref:키} 로 부릅니다."""
    col = spec.get("col", n - 1)
    label = spec["label"]
    put(ws, f"A{r}", label, f=font(9.6, True, GRAY), a=align("right"), border=INNER,
        fill=FILL_BAND, merge_to=(f"{L(col - 1)}{r}" if col > 1 else None))
    cell = ws[f"{L(col)}{r}"]
    cell.value = spec.get("v")
    cell.font = font(11, True)
    cell.alignment = align("right")
    cell.border = INNER
    cell.fill = FILL_TOTAL
    cell.number_format = spec.get("fmt", MONEY)
    if spec.get("key"):
        refs[spec["key"]] = f"${L(col)}${r}"
    ws.row_dimensions[r].height = 23
    return r + 1


def _sub(t, refs, rr, col_idx):
    t = re.sub(r"\{r-(\d+)\}", lambda m: str(rr - int(m.group(1))), t)
    t = t.replace("{r}", str(rr))
    t = t.replace("{p}", f"{L(col_idx)}{rr - 1}" if rr > 1 else "0")
    for key, ref in refs.items():
        t = t.replace("{ref:%s}" % key, ref)
    return t


def _table(ws, r, s, n, refs, first):
    cols = s["cols"]
    head_h = s.get("headh", 27)
    for i, c in enumerate(cols):
        put(ws, f"{L(i)}{r}", c["h"], f=font(c.get("hh", 9.2), True), a=align(), border=INNER,
            fill=FILL_HEAD)
    ws.row_dimensions[r].height = head_h
    rows = s.get("rows", 15)
    last = first + rows - 1
    bands = s.get("bands", True)
    for k in range(rows):
        rr = first + k
        for i, c in enumerate(cols):
            cell = ws[f"{L(i)}{rr}"]
            if c.get("f"):
                cell.value = _sub(fx(c["f"], first, last), refs, rr, i)
            cell.font = font(c.get("size", 9.6), c.get("bold", False))
            cell.alignment = align(c.get("a", "center"), c.get("v", "center"), wrap=True)
            cell.border = INNER
            if c.get("fmt"):
                cell.number_format = c["fmt"]
            if bands and k % 2 == 1:
                cell.fill = FILL_BAND
        ws.row_dimensions[rr].height = s.get("rowh", 21)

    # 줄마다 다른 수식(소계·판정 줄 등)은 rowf 로 따로 넣습니다
    for rf in s.get("rowf", []):
        rr = first + rf["o"]
        cell = ws[f"{L(rf['c'])}{rr}"]
        if "v" in rf:
            cell.value = rf["v"]
        else:
            v = _sub(fx(rf["f"], first, last), refs, rr, rf["c"])
            for k in range(8):
                v = v.replace("{s%d}" % k, str(first + k))
            cell.value = v
            cell.number_format = rf.get("fmt", MONEY)
        cell.font = font(rf.get("size", 9.6), rf.get("bold", "v" not in rf))
        cell.alignment = align(rf.get("a", "right"), "center", True)
        cell.border = INNER
        if rf.get("fill"):
            cell.fill = rf["fill"]

    # 미리 적어 두는 줄(권종·체크리스트 항목 등)
    for k, item in enumerate((s.get("fixed") or [])[:rows]):
        rr = first + k
        if isinstance(item, (list, tuple)):
            label, value = item[0], (item[1] if len(item) > 1 else None)
        else:
            label, value = item, None
        ws.cell(row=rr, column=1).value = label
        ws.cell(row=rr, column=1).alignment = align("left", "center", wrap=True)
        if value is not None and n > 1:
            c = ws.cell(row=rr, column=2)
            c.value = (_sub(fx(value, first, last), refs, rr, 1)
                       if isinstance(value, str) and value.startswith("=") else value)
            c.alignment = align("right")

    for spec in s.get("dv", []):
        dv = DataValidation(type="list", formula1='"' + spec["list"] + '"', allow_blank=True,
                            showDropDown=False, showErrorMessage=spec.get("strict", False),
                            errorTitle=spec.get("title", "선택"),
                            error=spec.get("error", "목록에서 고르세요."))
        ws.add_data_validation(dv)
        dv.add(f"{L(spec['col'])}{first}:{L(spec['col'])}{last}")

    for spec in s.get("dvsheet", []):
        dv = DataValidation(type="list", formula1="=" + spec["range"], allow_blank=True,
                            showDropDown=False, showErrorMessage=False)
        ws.add_data_validation(dv)
        dv.add(f"{L(spec['col'])}{first}:{L(spec['col'])}{last}")
    return first, last


def _summary(ws, r, s, first, last, n, refs):
    start = r
    for item in s.get("summary", []):
        cells = item["cells"]
        top = min(c["col"] for c in cells)
        put(ws, f"A{r}", item["label"], f=font(9.8, item.get("bold", True)),
            a=align("right"), border=INNER, fill=item.get("fill", FILL_TOTAL),
            merge_to=(f"{L(top - 1)}{r}" if top > 0 else None))
        for c in cells:
            cell = ws[f"{L(c['col'])}{r}"]
            if c.get("f"):
                t = fx(c["f"], first, last)
                for k in range(8):
                    t = t.replace("{s%d}" % k, str(start + k))
                t = _sub(t, refs, r, c["col"])
                mm = re.match(r"^=SUM\(([A-Z]+\d+:[A-Z]+\d+)\)$", t)
                if mm:
                    t = f'=IF(COUNT({mm.group(1)})=0,"",SUM({mm.group(1)}))'
                cell.value = t
            elif "v" in c:
                cell.value = c["v"]
            cell.font = font(c.get("size", 10.5), item.get("bold", True))
            cell.alignment = align("right")
            cell.border = INNER
            cell.number_format = c.get("fmt", MONEY)
            if item.get("fill"):
                cell.fill = item["fill"]
        for i in range(top, n):
            cc = ws.cell(row=r, column=i + 1)
            if cc.value is None:
                cc.border = INNER
                if item.get("fill"):
                    cc.fill = item["fill"]
        ws.row_dimensions[r].height = item.get("h", 22)
        r += 1
    return r


def _notes(ws, r, s, n):
    notes = s.get("notes") or []
    if notes:
        r += 1
        put(ws, f"A{r}:{L(n - 1)}{r}", "\n".join(notes), f=font(8.4, False, "6B7488"),
            a=align("left", "top"), merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 12.5 * len(notes) + 6
        r += 1
    for line in s.get("sign") or []:
        put(ws, f"A{r}:{L(n - 1)}{r}", line, f=font(9.5), a=align("center"), merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 24
        r += 1
    return r


# ---------------------------------------------------------------- 조건부 서식
def _apply_cf(ws, s, first, last):
    from openpyxl.formatting.rule import ColorScaleRule, CellIsRule, DataBarRule
    for spec in s.get("cf") or []:
        rng = f"{L(spec['col'])}{first}:{L(spec['col'])}{last}"
        kind = spec.get("kind", "scale")
        if kind == "scale":
            cols = spec.get("colors") or ("F7B6B6", "FFEB9C", "A9E8DC")
            ws.conditional_formatting.add(rng, ColorScaleRule(
                start_type="num", start_value=spec.get("min", 0), start_color=cols[0],
                mid_type="num", mid_value=spec.get("mid", 0.5), mid_color=cols[1],
                end_type="num", end_value=spec.get("max", 1), end_color=cols[2]))
        elif kind == "databar":
            ws.conditional_formatting.add(rng, DataBarRule(
                start_type="num", start_value=0, end_type="max", color=spec.get("color", "7CC0FF")))
        else:  # gte / lt / eq 같은 단순 규칙
            op = {"gte": "greaterThanOrEqual", "gt": "greaterThan", "lt": "lessThan",
                  "lte": "lessThanOrEqual", "eq": "equal"}[kind]
            fill = PatternFill("solid", fgColor=spec.get("fill", "FDECEC"))
            ws.conditional_formatting.add(rng, CellIsRule(
                operator=op, formula=[str(spec["value"])], fill=fill,
                font=font(9.6, True, spec.get("fg", "B3401C"))))


# ---------------------------------------------------------------- 안내·코드 시트
def guide_sheet(ws, s):
    """사용안내 시트 — 제목·문단 묶음(guide=[(소제목, [줄, ...]), ...])."""
    page_setup(ws, "portrait")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 110
    put(ws, "A1", s.get("title", "사용안내"), f=font(17, True), a=align("left"))
    ws.row_dimensions[1].height = 34
    r = 2
    put(ws, "A2", s.get("subtitle", "이 양식을 처음 쓰는 분을 위한 안내입니다."),
        f=font(9, False, GRAY, italic=True), a=align("left"))
    r = 4
    for head, lines in s.get("guide") or []:
        put(ws, f"A{r}", head, f=font(11, True, "2F3A52"), a=align("left"))
        ws.row_dimensions[r].height = 24
        r += 1
        for line in lines:
            put(ws, f"A{r}", "· " + line, f=font(9.6), a=align("left", "top", wrap=True))
            ws.row_dimensions[r].height = 17
            r += 1
        r += 1
    ws.print_area = f"A1:A{r}"
    return r


def render_sheet(ws, s, refs=None):
    refs = dict(refs or {})
    cols = s["cols"]
    n = len(cols)
    for i, c in enumerate(cols):
        ws.column_dimensions[L(i)].width = c["w"]
    page_setup(ws, s.get("orient", "portrait"))
    ws.sheet_view.showGridLines = False
    ws.oddFooter.right.text = s.get("footer") or (
        "서식왕 기획·비서 양식 · 법정 서식 아님" if s.get("cat") == "회사·기획비서"
        else "서식왕 영업부 양식 · 법정 서식 아님")
    ws.oddFooter.right.size = 8
    ws.oddFooter.right.color = GRAY
    ws.print_options.horizontalCentered = True
    r = bc._title(ws, 1, s, n)
    if s.get("info"):
        r = bc._info(ws, r, s["info"], n) + 1
    if s.get("hint"):
        put(ws, f"A{r}:{L(n - 1)}{r}", s["hint"], f=font(8.6, False, GRAY, italic=True),
            a=align("left"), merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 15
        r += 1
    for pre in s.get("pre", []):
        r = _pre_row(ws, r, n, pre, refs)
    first = r + 1
    first, last = _table(ws, r, s, n, refs, first)
    r = last + 1
    r = _summary(ws, r, s, first, last, n, refs)
    r = _notes(ws, r, s, n)
    ws.print_area = f"A1:{L(n - 1)}{max(r, last)}"
    ws.print_title_rows = f"1:{max(1, first - 1)}"
    if s.get("freeze"):
        ws.freeze_panes = f"A{first}"
    _apply_cf(ws, s, first, last)
    return {"first": first, "last": last, "end": r}


def build_book(spec, path):
    wb = Workbook()
    wb.remove(wb.active)
    sheets = spec.get("sheets") or [dict(name=spec.get("sheet") or spec["name"])]
    ws_list = []
    for sh in sheets:
        ws = wb.create_sheet(sh.get("name", spec["name"])[:31])
        ws_list.append(ws)
    if spec.get("accounts", False):
        accounts_sheet(wb)
    order = spec.get("render_order") or list(range(len(sheets)))
    layout = {}
    refs = {}
    for idx in order:
        if idx == 0:
            merged = {k: v for k, v in spec.items() if k not in ("sheets", "base")}
        else:
            merged = {}
        merged.update(spec.get("base") or {})
        merged.update(sheets[idx])
        merged.setdefault("footer", spec.get("footer"))
        merged.setdefault("cat", spec.get("cat"))
        merged.setdefault("name", sheets[idx].get("name", spec["name"]))
        merged.setdefault("title", spec["title"])
        ws = ws_list[idx]
        if merged.get("guide"):
            layout[idx] = {"first": 0, "last": 0, "end": guide_sheet(ws, merged)}
        else:
            layout[idx] = render_sheet(ws, merged, refs)
        refs["시트%d" % idx] = f"'{ws.title}'"
    # 다른 시트의 합계 줄을 그대로 불러오는 연결(예: 판관비 상세 → 월별 손익)
    for link in spec.get("link_sheet") or []:
        tws = wb[sheets[link["target"]].get("name")]
        first = layout[link["target"]]["first"]
        for k in range(link["count"]):
            cell = tws.cell(row=first + k, column=link["col"] + 1)
            cell.value = "='%s'!%s%d" % (link["source"], L(link["from_col"] + k), link["row"])
            cell.number_format = MONEY
            cell.font = font(9.6, False)
            cell.alignment = align("right")
            cell.border = INNER
    wb.active = 0
    wb.properties.title = spec["name"]
    wb.properties.creator = "서식왕 (직접 제작한 영업·기획비서 양식)"
    wb.properties.description = "법정 서식이 아닌 참고용 양식입니다."
    wb.save(path)
    return layout


# ---------------------------------------------------------------- DOCX
AVAIL_CM = 16.7


def _fit(widths):
    """표 폭이 본문 폭(A4 16.7cm)을 넘으면 비율을 유지해 줄입니다."""
    tot = sum(widths)
    if tot > AVAIL_CM:
        return [round(w * AVAIL_CM / tot, 2) for w in widths]
    return list(widths)


def _doc_table(doc, spec):
    """head·widths·rows·fixed(첫 열에 미리 적는 항목)를 받는 표."""
    spec = dict(spec)
    spec["widths"] = _fit(spec["widths"])
    return bc._data_table(doc, spec)


def build_doc(spec, path):
    d = new_doc()
    blocks = spec["blocks"]
    for kind, value in blocks:
        if kind == "title":
            title, sub = value if isinstance(value, (list, tuple)) else (value, None)
            doc_title(d, title, sub)
        elif kind == "meta":
            bc._four(d, value)
        elif kind == "para":
            para(d, value, size=10.5, before=4, after=4)
        elif kind == "para_b":
            para(d, value, size=10.5, bold=True, before=6, after=3)
        elif kind == "right":
            para(d, value, size=10.5, align_="right", before=2, after=2)
        elif kind == "center":
            para(d, value, size=10.5, align_="center", before=2, after=4)
        elif kind == "heading":
            heading(d, value)
        elif kind == "lines":
            write_lines(d, value if isinstance(value, int) else 3)
        elif kind == "table":
            _doc_table(d, value)
        elif kind == "sign":
            sign_block(d, who=value)
        elif kind == "note":
            section_note(d, value)
        elif kind == "kv":
            bc._four(d, value)
        elif kind == "check":
            from build_forms import configure_table, _cell_text, _border
            head, items = value
            widths = _fit([1.4, 12.0, 3.6])
            tb = d.add_table(rows=1, cols=3)
            tb.autofit = False
            for i, h in enumerate(head):
                c = tb.rows[0].cells[i]
                c.width = Cm(widths[i])
                _cell_text(c, h, size=9, bold=True, align_="center")
                for edge in ("top", "bottom", "left", "right"):
                    _border(c, edge, sz=4, color="C8CEDC")
            for it in items:
                cells = tb.add_row().cells
                for i, t in enumerate(("□", it, "")):
                    cells[i].width = Cm(widths[i])
                    _cell_text(cells[i], t, size=9.5, align_="center" if i == 0 else "left")
                    for edge in ("top", "bottom", "left", "right"):
                        _border(cells[i], edge, sz=4, color="C8CEDC")
            configure_table(tb, widths)
            para(d, "", size=4, after=4)
        elif kind == "pagebreak":
            d.add_page_break()
        else:
            raise ValueError("모르는 블록: " + kind)
    d.save(path)
    return path


# ---------------------------------------------------------------- 색인 항목
def entry(spec, files):
    """forms.js·entries.json 에 넣을 항목을 만듭니다. files: [(파일명, 라벨)]"""
    formats = []
    for name, label in files:
        ext = name.rsplit(".", 1)[1]
        formats.append({"type": ext, "url": "forms/sales/" + name,
                        "size": os.path.getsize(os.path.join(OUT, name)),
                        "filename": name, "label": label})
    return {
        "id": spec.get("id", ("plan-" if spec.get("cat") == "회사·기획비서" else "sales-")
                       + spec["slug"]),
        "name": spec["name"],
        "cat": spec.get("cat", "회사·영업"),
        "subcat": spec["subcat"],
        "agency": spec.get("agency", "서식왕 자체 양식 · 기획비서실"
                          if spec.get("cat") == "회사·기획비서" else "서식왕 자체 양식 · 영업부"),
        "source": "서식왕 (직접 제작)",
        "basis": spec.get("basis", "법정 서식 아님 · 기획·비서 실무 관용 양식"
                          if spec.get("cat") == "회사·기획비서" else "법정 서식 아님 · 영업 실무 관용 양식"),
        "kw": spec.get("kw", []),
        "note": spec["note"],
        "formats": formats,
        "type": "civil",
    }
