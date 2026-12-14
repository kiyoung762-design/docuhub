#!/usr/bin/env python3
"""서식왕 '민간·회사 서식'을 실무 눈높이로 다시 그리는 공통 틀 (빌드 도구).

build_civil.py / build_civil2.py 의 서식 정의(spec dict)를 그대로 받아

  1) 문서번호 · 보존연한 · 결재란(담당 → 팀장 → 부서장 → 대표)
  2) 작성요령 · 유의사항 상자
  3) 페이지 번호가 붙은 바닥글
  4) 빈 줄 없이 이어지는 인쇄 영역

을 더해 xlsx/docx 로 다시 그립니다. **파일 이름과 서식 id 는 바꾸지 않습니다.**
(이미 내려받은 사용자의 링크가 깨지지 않도록 내용만 교체하는 원칙)

    python3 tools/premium_dsl.py --list      # 지원 키 확인용
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_civil import (  # noqa: E402
    L, fx, _title, _info, _table, _summary, INNER, FILL_BAND, FILL_HEAD, FILL_TOTAL, GRAY,
)
from build_forms import (  # noqa: E402
    align, font, put, page_setup, new_doc, para, doc_title, heading, write_lines,
    kv_table, field_table, group_table, section_note, sign_block, title_line,
    _border, _cell_text, configure_table, FONT,
)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Border, Side, PatternFill  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

# --------------------------------------------------------------- 문서 관리 정보
# 부서(하위 분류)별 문서번호 접두어와 권장 보존연한.
# 보존연한은 법정 강제가 아니라 실무 관행값이라 '권장'으로 적습니다.
SUB_PREFIX = {
    "인사·총무": "HR", "인사·근태": "HR", "급여·회계·세무": "FIN", "회계·경리": "ACC",
    "영업·업무": "SLS", "영업·거래": "SLS", "총무·시설": "GA", "총무·자산": "GA",
    "생산·현장·품질": "PRO", "회의·교육": "EDU", "교육·안전": "EDU",
    "매장·자영업": "STO", "개인·생활": "PER", "생활": "PER", "법인 설립": "CORP",
}
SUB_RETENTION = {
    "회계·경리": "5년", "급여·회계·세무": "5년", "영업·거래": "5년", "총무·자산": "5년",
    "매장·자영업": "5년", "법인 설립": "영구", "인사·총무": "3년", "인사·근태": "3년",
}
DEFAULT_RETENTION = "3년"

# 결재선: 개인용 서식·대외 안내문·수여 문서에는 결재란을 넣지 않습니다.
NO_APPROVAL_SUBS = {"개인·생활", "생활"}
NO_APPROVAL_SLUGS = {
    "commendation", "appreciation-letter", "apology-letter", "invitation-card",
    "new-year-card", "business-hours-notice", "holiday-notice", "menu-price-list",
    "resume-basic", "self-introduction", "career-description", "book-report",
    "privacy-consent", "household-budget", "meeting-minutes",
    # 법인 설립 문서: 당사자·참석자 서명이 본문에 있어 결재란을 두지 않습니다.
    "articles-of-incorporation", "promoters-meeting-minutes", "board-minutes",
    "shareholders-meeting-notice", "shareholders-meeting-minutes", "share-acceptance",
    "director-acceptance", "corporate-seal-report", "shareholder-register",
}
APPROVAL_LABELS = {
    "매장·자영업": ["담당", "점장", "확인"],
}


def sub_meta(s):
    sub = s.get("subcat", "")
    return SUB_PREFIX.get(sub, "DOC"), SUB_RETENTION.get(sub, DEFAULT_RETENTION)


def approval_labels(s):
    if s.get("approval") is False or s.get("slug") in NO_APPROVAL_SLUGS:
        return []
    if s.get("approval_labels"):
        return s["approval_labels"]
    sub = s.get("subcat", "")
    if sub in NO_APPROVAL_SUBS:
        return []
    return APPROVAL_LABELS.get(sub, ["담당", "팀장", "부서장", "대표"])


# --------------------------------------------------------------- 결재란 (xlsx)
THIN2 = Side(style="thin", color="8C96AA")
BOX = Border(left=THIN2, right=THIN2, top=THIN2, bottom=THIN2)
HEAD_FILL = PatternFill("solid", fgColor="E9EEF7")


def _split_right(widths, frac=0.42, min_cols=4, max_cols=7):
    """오른쪽 열부터 결재란 폭(약 42%)을 채우고, 그 안을 4칸으로 나눕니다.

    왼쪽에 문서번호를 적을 열이 2개 이상 남지 않으면 None.
    """
    n = len(widths)
    total = sum(widths)
    k, acc = 0, 0.0
    for i in range(n - 1, -1, -1):
        acc += widths[i]
        k += 1
        if acc >= total * frac and k >= min_cols:
            break
        if k >= max_cols:
            break
    if n - k < 2 or k < 3:
        return None
    start = n - k
    cols = list(range(start, n))
    # 폭을 균등하게 4덩이로 나눕니다.
    parts = 4
    groups, cur, cur_w = [], [], 0.0
    target = total * frac / parts
    for c in cols:
        cur.append(c)
        cur_w += widths[c]
        if cur_w >= target * 0.82 and len(groups) < parts - 1:
            groups.append(cur)
            cur, cur_w = [], 0.0
    if cur:
        groups.append(cur)
    while len(groups) < parts:            # 열이 모자라면 마지막 덩이를 쪼갭니다
        last = groups.pop()
        if len(last) < 2:
            break
        groups.append([last[0]])
        groups.append(last[1:])
    if len(groups) != parts:
        return None
    return start, groups


def _balance_groups(widths, parts=4):
    """열을 폭 기준으로 parts 덩이로 고르게 나눕니다 (결재란 밴드)."""
    n = len(widths)
    if n < parts:
        parts = n
    total = sum(widths) or 1
    targets = [total * k / parts for k in range(1, parts)]
    groups, cum = [[] for _ in range(parts)], 0.0
    for i, w in enumerate(widths):
        mid = cum + w / 2.0
        g = min(sum(1 for t in targets if t < mid), parts - 1)
        groups[g].append(i)
        cum += w
    # 빈 덩이가 생기면 가장 넓은 덩이에서 한 열씩 옮겨 옵니다.
    for g in range(parts):
        while not groups[g]:
            donor = max(range(parts), key=lambda k: sum(widths[i] for i in groups[k]))
            if len(groups[donor]) < 2:
                return [[i] for i in range(n)]
            moved = groups[donor].pop()
            groups[g].append(moved)
    for g in groups:
        g.sort()
    return groups


def _docband(ws, s, n, labels):
    """1행: 왼쪽에 문서번호·보존연한 한 줄 (짧게)."""
    if not s.get("docband", True):
        return 1
    code, keep = sub_meta(s)
    put(ws, f"A1:{L(n - 1)}1", f"문서번호   {code}-20  -        보존연한 {keep} (권장)",
        f=font(8.2, False, GRAY), a=align("left"),
        border=Border(bottom=Side(style="thin", color="D8DEEA")), merge_to=f"{L(n - 1)}1")
    ws.row_dimensions[1].height = 16
    return 2


def _approval_band(ws, r, n, labels, widths):
    """제목 아래 가로 결재란 (담당 · 팀장 · 부서장 · 대표)."""
    if not labels:
        return r
    groups = _balance_groups(widths, len(labels))
    for i, g in enumerate(groups):
        a, b = L(g[0]), L(g[-1])
        put(ws, f"{a}{r}:{b}{r}", labels[i] if i < len(labels) else "",
            f=font(8, True, "4A5568"), a=align(), border=BOX, fill=HEAD_FILL,
            merge_to=f"{b}{r}")
        put(ws, f"{a}{r + 1}:{b}{r + 1}", None, border=BOX, merge_to=f"{b}{r + 1}")
    ws.row_dimensions[r].height = 16
    ws.row_dimensions[r + 1].height = 30
    return r + 2


# --------------------------------------------------------------- 작성요령 상자
def _fill(f, rr, first, last):
    """{r} 현재 행, {rp} 바로 위 행, {f}·{l} 표의 첫·마지막 행."""
    return fx(f, first, last).replace("{rp}", str(rr - 1)).replace("{r}", str(rr))


def _table_x(ws, r, s, n):
    """build_civil._table 과 같은 표지만, 첫 데이터 행에만 다른 수식을 쓸 수 있습니다.

    cols 항목에 f_first 를 두면 첫 행에 그 수식을, 나머지 행에는 f 를 씁니다.
    f_first: None 이면 첫 행을 비워 사용자가 직접 적게 합니다(이월 잔액 등).
    """
    cols = s["cols"]
    for i, c in enumerate(cols):
        put(ws, f"{L(i)}{r}", c["h"], f=font(9.3, True), a=align(), border=INNER, fill=FILL_HEAD)
    ws.row_dimensions[r].height = 26
    first = r + 1
    rows = s.get("rows", 15)
    last = first + rows - 1
    for k in range(rows):
        rr = first + k
        for i, c in enumerate(cols):
            cell = ws[f"{L(i)}{rr}"]
            if k == 0 and "f_first" in c:
                f = c["f_first"]
                cell.value = None if f is None else _fill(f, rr, first, last)
            elif c.get("f"):
                cell.value = _fill(c["f"], rr, first, last)
            else:
                cell.value = None
            cell.font = font(c.get("size", 9.6), c.get("bold", False))
            cell.alignment = align(c.get("a", "center"), c.get("v", "center"), wrap=True)
            cell.border = INNER
            if c.get("fmt"):
                cell.number_format = c["fmt"]
            if s.get("bands", True) and k % 2 == 1:
                cell.fill = FILL_BAND
        ws.row_dimensions[rr].height = s.get("rowh", 21)

    fixed = s.get("fixed") or []
    split = s.get("fixed_split")
    limit = rows * 2 if split else rows
    for k, item in enumerate(fixed[:limit]):
        rr = first + k
        if isinstance(item, (list, tuple)):
            label, val = item[0], item[1] if len(item) > 1 else None
        else:
            label, val = item, None
        col, row = 0, rr
        if split and k >= split:
            col, row = 2, first + (k - split)
        ws.cell(row=row, column=col + 1).value = label
        if val is not None and n > 1:
            ws.cell(row=row, column=col + 2).value = (
                fx(val, first, last) if isinstance(val, str) and val.startswith("=") else val)

    for dv_spec in s.get("dv", []):
        from openpyxl.worksheet.datavalidation import DataValidation
        dv = DataValidation(type="list", formula1='"' + dv_spec["list"] + '"', allow_blank=True,
                            showDropDown=False, errorTitle=dv_spec.get("title", "선택"),
                            error=dv_spec.get("error", "목록에서 고르세요."))
        ws.add_data_validation(dv)
        dv.add(f"{L(dv_spec['col'])}{first}:{L(dv_spec['col'])}{last}")
    return first, last


def _guide_box(ws, r, s, n):
    guide = s.get("guide") or []
    notes = s.get("notes") or []
    if guide:
        put(ws, f"A{r}:{L(n - 1)}{r}", "작 성 요 령", f=font(8.6, True, "3F4A5F"),
            a=align("left"), fill=FILL_BAND, border=INNER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 17
        r += 1
        lines = [f"{i + 1}. {g}" for i, g in enumerate(guide)]
        put(ws, f"A{r}:{L(n - 1)}{r}", "\n".join(lines), f=font(8.3, False, "4A5568"),
            a=align("left", "top"), border=INNER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 12.5 * len(lines) + 7
        r += 1
    if notes:
        put(ws, f"A{r}:{L(n - 1)}{r}", "유 의 사 항", f=font(8.6, True, "3F4A5F"),
            a=align("left"), fill=FILL_BAND, border=INNER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 17
        r += 1
        txt = "\n".join(x if x.startswith(("·", "-", "· ")) else "· " + x for x in notes)
        put(ws, f"A{r}:{L(n - 1)}{r}", txt, f=font(8.3, False, "6B7488"),
            a=align("left", "top"), border=INNER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 12.5 * len(notes) + 7
        r += 1
    return r


def _signs(ws, r, s, n):
    signs = s.get("sign") or []
    if approval_labels(s):
        # 결재란에 담당·팀장·부서장·대표 칸이 있으므로 '승인자/확인자' 서명 줄은 겹칩니다.
        signs = [x for x in signs if not any(k in x for k in ("승인자", "확인자", "결재"))]
    if not signs:
        return r
    for line in signs:
        put(ws, f"A{r}:{L(n - 1)}{r}", line, f=font(10), a=align(),
            merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 26
        r += 1
    return r


# --------------------------------------------------------------- xlsx 그리기
def xl(s, path):
    wb = Workbook()
    ws = wb.active
    ws.title = s.get("sheet", "서식")
    n = len(s["cols"])
    for i, c in enumerate(s["cols"]):
        ws.column_dimensions[L(i)].width = c["w"]
    page_setup(ws, s.get("orient", "portrait"))
    ws.oddFooter.left.text = s["name"]
    ws.oddFooter.left.size = 7.5
    ws.oddFooter.left.color = GRAY
    ws.oddFooter.center.text = "- &P / &N -"
    ws.oddFooter.center.size = 7.5
    ws.oddFooter.center.color = GRAY
    ws.oddFooter.right.text = "서식왕 민간·회사 양식 · 법정 서식 아님"
    ws.oddFooter.right.size = 7.5
    ws.oddFooter.right.color = GRAY

    labels = approval_labels(s)
    widths = [(ws.column_dimensions[L(i)].width or 8.43) for i in range(n)]
    r = _docband(ws, s, n, labels)
    r = _title(ws, r, s, n)
    if labels:
        r = _approval_band(ws, r, n, labels, widths)
    if s.get("info"):
        r = _info(ws, r, s["info"], n) + 1
    first, last = _table_x(ws, r, s, n)
    r = last + 1
    r = _summary(ws, r, s, first, last, n)
    r = _guide_box(ws, r, s, n)
    r = _signs(ws, r, s, n)
    ws.print_area = f"A1:{L(n - 1)}{max(r, last)}"
    ws.print_title_rows = f"1:{max(1, first - 1)}"
    wb.properties.title = s["name"]
    wb.properties.creator = "서식왕 (직접 제작한 민간·회사 양식)"
    wb.properties.description = "법정 서식이 아닌 참고용 양식입니다. 회사 규정에 맞게 고쳐 쓰세요."
    wb.save(path)
    return path


# --------------------------------------------------------------- 결재란 (docx)
def _docx_approval(doc, s):
    labels = approval_labels(s)
    code, keep = sub_meta(s)
    para(doc, f"문서번호   {code}-20  -          ·          보존연한 {keep} (권장)",
         size=7.8, color="98A0B2", align_="left", before=0, after=3)
    if not labels:
        return
    # 왼쪽은 테두리 없는 빈 칸, 오른쪽 절반에 결재 상자를 그립니다(오른쪽 정렬).
    n = len(labels)
    table = doc.add_table(rows=2, cols=n * 2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [2.4] * n + [2.0] * n
    for i in range(n):
        top = table.rows[0].cells[n + i]
        _cell_text(top, labels[i], size=7.8, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(top, edge, sz=4, color="9AA3B5")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "E9EEF7")
        top._tc.get_or_add_tcPr().append(shd)
        bot = table.rows[1].cells[n + i]
        _cell_text(bot, "", size=9)
        for edge in ("top", "bottom", "left", "right"):
            _border(bot, edge, sz=4, color="9AA3B5")
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            th = OxmlElement("w:trHeight")
            th.set(qn("w:val"), str(int(Cm(0.85 if row is table.rows[0] else 1.2).twips)))
            th.set(qn("w:hRule"), "atLeast")
            trPr.append(th)
    configure_table(table, widths)


def _docx_guide(doc, s):
    guide = s.get("guide") or []
    notes = s.get("notes") or []
    if guide:
        p = para(doc, "작 성 요 령", size=8.8, bold=True, color="3F4A5F", before=10, after=2)
        for i, g in enumerate(guide):
            para(doc, f"{i + 1}. {g}", size=8.2, color="4A5568", after=1)
    if notes:
        para(doc, "유 의 사 항", size=8.8, bold=True, color="3F4A5F", before=8, after=2)
        section_note(doc, notes)


def dx(s, path):
    d = new_doc()
    _docx_approval(d, s)
    doc_title(d, s["title"], s.get("subtitle"))
    if s.get("meta"):
        _four_rows(d, s["meta"])
    if s.get("fields"):
        _four_rows(d, s["fields"])
    if s.get("table"):
        _data_table(d, s["table"])
    for sec in s.get("sections") or []:
        heading(d, sec["h"])
        if sec.get("hint"):
            para(d, sec["hint"], size=9, color="4A5568", after=2)
        write_lines(d, sec.get("lines", 3), indent=sec.get("indent", 0.0))
    for text in s.get("paras") or []:
        para(d, text, size=10.5, before=4, after=3)
    if s.get("sign"):
        sign_block(d, who=s["sign"])
    _docx_guide(d, s)
    d.save(path)
    return path


def _four_rows(doc, rows, widths=(3.2, 5.2, 3.2, 5.2), size=10):
    """라벨·값 4칸 표 (build_civil.py 의 _four 와 같은 모양)."""
    table = doc.add_table(rows=0, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for row in rows:
        cells = table.add_row().cells
        for i, (c, w) in enumerate(zip(cells, widths)):
            c.width = Cm(w)
            txt = row[i] if i < len(row) else ""
            label = i % 2 == 0
            _cell_text(c, txt, size=9.5 if label else size, bold=label,
                       align_="center" if label else "left")
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")
            if label:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "F3F5FA")
                c._tc.get_or_add_tcPr().append(shd)
        for c in cells:
            c.paragraphs[0].paragraph_format.space_before = Pt(2)
            c.paragraphs[0].paragraph_format.space_after = Pt(2)
    configure_table(table, list(widths))
    para(doc, "", size=4, after=4)
    return table


def _data_table(doc, spec):
    heads, widths = spec["head"], spec["widths"]
    table = doc.add_table(rows=1, cols=len(heads))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, h in enumerate(heads):
        c = table.rows[0].cells[i]
        c.width = Cm(widths[i])
        _cell_text(c, h, size=9, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(c, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        c._tc.get_or_add_tcPr().append(shd)
    for _ in range(spec.get("rows", 5)):
        cells = table.add_row().cells
        for i, c in enumerate(cells):
            c.width = Cm(widths[i])
            _cell_text(c, "", size=9.5)
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")
    configure_table(table, list(widths))
    para(doc, "", size=4, after=4)
    return table


BUILDERS = {"xlsx": xl, "docx": dx}


def main():
    print(__doc__)
    print("지원 키: title subtitle docname docno docband approval approval_labels subcat kind")
    print("         sheet orient cols info rows rowh bands fixed fixed_split dv summary")
    print("         guide notes sign meta fields table sections paras")
    return 0


if __name__ == "__main__":
    sys.exit(main())
