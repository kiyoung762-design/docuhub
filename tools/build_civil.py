#!/usr/bin/env python3
# ※ 2026-12: 이 파일의 서식 내용은 tools/premium_upgrade.py 가 기준입니다(결재란·문서번호·작성요령·칸 보강).
#    이 스크립트를 다시 돌리면 옛 양식으로 되돌아갑니다.
"""'민간·회사 서식' — 회사·직장에서 관용적으로 쓰는 양식을 직접 만들어 forms/civil/ 에 넣습니다.

    python3 tools/build_civil.py            # 56종 생성 + data/civil.json
    python3 tools/build_civil.py --only 휴가신청서
    python3 tools/build_civil.py --list

법정 양식이 아니라 서식왕이 직접 만든 참고용 양식입니다. 모두 A4·맑은 고딕,
수식·인쇄영역을 갖추고, 만든 뒤 tools/verify_forms.py 로 구조를 다시 확인합니다.
디자인·문구는 이 저장소에서 새로 만들었습니다(다른 서식 사이트의 파일을 쓰지 않습니다).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_forms import (  # noqa: E402
    BORDER, FILL_BAND, FILL_HEAD, FILL_TOTAL, GRAY, OUTLINE, font, align, page_setup, put,
    new_doc, doc_title, para, heading, title_line, write_lines, kv_table, field_table,
    group_table, section_note, sign_block,
)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Border, Side  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402
from build_forms import _border, _cell_text, configure_table  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/civil")

THIN = Side(style="thin", color="B6BECF")
INNER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def L(i):
    """0부터 세는 열 번호 → 엑셀 열 문자."""
    return chr(65 + i) if i < 26 else "A" + chr(65 + i - 26)


def money(fmt="#,##0"):
    return fmt


def fx(t, first, last):
    """수식 틀의 {f}·{l} 자리표시자를 실제 행 번호로 바꿉니다. {f+1} 처럼 오프셋도 됩니다."""
    t = re.sub(r"\{f(?:\+?(\d+))?\}", lambda m: str(first + int(m.group(1) or 0)), t)
    t = re.sub(r"\{l(?:\+?(\d+))?\}", lambda m: str(last + int(m.group(1) or 0)), t)
    return t


# ---------------------------------------------------------------- xlsx 공통
def _rule(ws, r, n, gap=6):
    put(ws, f"A{r}:{L(n - 1)}{r}", None, border=Border(bottom=Side(style="medium", color="3F4A5F")))
    ws.row_dimensions[r].height = gap


def _title(ws, r, s, n):
    put(ws, f"A{r}:{L(n - 1)}{r}", s["title"], f=font(21, True), a=align(), merge_to=f"{L(n - 1)}{r}")
    ws.row_dimensions[r].height = 42
    sub = s.get("subtitle")
    put(ws, f"A{r + 1}:{L(n - 1)}{r + 1}", sub or "", f=font(8.5, False, GRAY, italic=True),
        a=align(), merge_to=f"{L(n - 1)}{r + 1}")
    ws.row_dimensions[r + 1].height = 16
    _rule(ws, r + 2, n, 10)
    return r + 3


def _info(ws, r, pairs, n):
    """라벨·값 쌍을 한 줄에 두 쌍씩, 남는 칸은 값칸에 붙여 배치합니다."""
    if not pairs:
        return r
    per_row = 1 if n < 4 else 2
    base, rem = divmod(n, per_row)
    widths = [base + (1 if i < rem else 0) for i in range(per_row)]
    x = 0
    for i, item in enumerate(pairs):
        label = item[0] if isinstance(item, (list, tuple)) else item
        k = i % per_row
        if k == 0:
            x = 0
        span = widths[k] - 1
        put(ws, f"{L(x)}{r}", label, f=font(9, True, GRAY), a=align("left"), border=INNER,
            fill=FILL_BAND)
        v = x + 1
        if span <= 0:
            span = 1
        put(ws, f"{L(v)}{r}", None, f=font(10), a=align("left"), border=INNER,
            merge_to=f"{L(min(n - 1, v + span - 1))}{r}")
        x = v + span
        ws.row_dimensions[r].height = 24
        if k == per_row - 1 or i == len(pairs) - 1:
            r += 1
    return r


def _table(ws, r, s, n):
    cols = s["cols"]
    for i, c in enumerate(cols):
        put(ws, f"{L(i)}{r}", c["h"], f=font(9.3, True), a=align(), border=INNER, fill=FILL_HEAD)
    ws.row_dimensions[r].height = 26
    first = r + 1
    last = first + s.get("rows", 15) - 1
    bands = s.get("bands", True)
    for k in range(s.get("rows", 15)):
        rr = first + k
        for i, c in enumerate(cols):
            cell = ws[f"{L(i)}{rr}"]
            if c.get("f"):
                cell.value = fx(c["f"], first, last).replace("{r}", str(rr))
            else:
                cell.value = None
            cell.font = font(c.get("size", 9.6), c.get("bold", False))
            cell.alignment = align(c.get("a", "center"), c.get("v", "center"), wrap=True)
            cell.border = INNER
            if c.get("fmt"):
                cell.number_format = c["fmt"]
            if bands and k % 2 == 1:
                cell.fill = FILL_BAND
        ws.row_dimensions[rr].height = s.get("rowh", 21)
    last = first + s.get("rows", 15) - 1

    fixed = s.get("fixed") or []
    split = s.get("fixed_split")
    for k, item in enumerate(fixed[: s.get("rows", 15)]):
        rr = first + k
        if isinstance(item, (list, tuple)):
            label, val = item[0], item[1] if len(item) > 1 else None
        else:
            label, val = item, None
        col = 0
        row = rr
        if split and k >= split:
            col = 2
            row = first + (k - split)
        ws.cell(row=row, column=col + 1).value = label
        if val is not None and n > 1:
            ws.cell(row=row, column=col + 2).value = (
                fx(val, first, last) if isinstance(val, str) and val.startswith("=") else val)

    for dv_spec in s.get("dv", []):
        dv = DataValidation(type="list", formula1='"' + dv_spec["list"] + '"', allow_blank=True,
                            showDropDown=False, errorTitle=dv_spec.get("title", "선택"),
                            error=dv_spec.get("error", "목록에서 고르세요."))
        ws.add_data_validation(dv)
        dv.add(f"{L(dv_spec['col'])}{first}:{L(dv_spec['col'])}{last}")
    return first, last


def _summary(ws, r, s, first, last, n):
    sum_start = r
    for item in s.get("summary", []):
        cells = item["cells"]
        top = min(c["col"] for c in cells)
        label_end = max(0, top - 1)
        put(ws, f"A{r}", item["label"], f=font(9.8, item.get("bold", True)),
            a=align("right"), border=INNER, fill=item.get("fill", FILL_BAND), merge_to=f"{L(label_end)}{r}")
        for c in cells:
            cell = ws[f"{L(c['col'])}{r}"]
            refs_sum = "{s" in c["f"]
            f2 = fx(c["f"], first, last)
            for k in range(6):
                f2 = f2.replace("{s%d}" % k, str(sum_start + k))
            if refs_sum:
                f2 = "=IFERROR(" + f2[1:] + ',"")' 
            mm = re.match(r"^=SUM\(([A-Z]+\d+:[A-Z]+\d+)\)$", f2)
            if mm:
                f2 = f'=IF(COUNT({mm.group(1)})=0,"",SUM({mm.group(1)}))'
            cell.value = f2
            cell.font = font(c.get("size", 10.5), item.get("bold", True))
            cell.alignment = align("right")
            cell.border = INNER
            cell.number_format = c.get("fmt", "#,##0")
            if item.get("fill"):
                cell.fill = item["fill"]
        for i in range(top, n):
            if ws.cell(row=r, column=i + 1).value is None:
                ws.cell(row=r, column=i + 1).border = INNER
                if item.get("fill"):
                    ws.cell(row=r, column=i + 1).fill = item["fill"]
        ws.row_dimensions[r].height = item.get("h", 21)
        r += 1
    return r


def _footer(ws, r, s, n):
    notes = s.get("notes", [])
    if notes:
        r += 1
        put(ws, f"A{r}", "\n".join(notes), f=font(8.5, False, "6B7488"),
            a=align("left", "top"), border=INNER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 14 * max(1, len(notes)) + 8
        r += 1
    signs = s.get("sign", [])
    if signs:
        r += 1
        for line in signs:
            put(ws, f"A{r}:{L(n - 1)}{r}", line, f=font(10), a=align("center"),
                merge_to=f"{L(n - 1)}{r}")
            ws.row_dimensions[r].height = 24
            r += 1
    return r


def build_sheet(s, path):
    wb = Workbook()
    ws = wb.active
    ws.title = s.get("sheet", "서식")
    n = len(s["cols"])
    for i, c in enumerate(s["cols"]):
        ws.column_dimensions[L(i)].width = c["w"]
    page_setup(ws, s.get("orient", "portrait"))
    ws.oddFooter.right.text = "서식왕 민간·회사 양식 · 법정 서식 아님"
    ws.oddFooter.right.size = 8
    ws.oddFooter.right.color = GRAY
    r = _title(ws, 1, s, n)
    if s.get("info"):
        r = _info(ws, r, s["info"], n) + 1
    first, last = _table(ws, r, s, n)
    r = last + 1
    r = _summary(ws, r, s, first, last, n)
    r = _footer(ws, r, s, n)
    ws.print_area = f"A1:{L(n - 1)}{max(r, last)}"
    ws.print_title_rows = f"1:{max(1, first - 1)}"
    wb.properties.title = s["name"]
    wb.properties.creator = "서식왕 (직접 제작한 민간·회사 양식)"
    wb.properties.description = "법정 서식이 아닌 참고용 양식입니다."
    wb.save(path)
    return path


# ---------------------------------------------------------------- docx
def _four(doc, rows, widths=(3.2, 5.2, 3.2, 5.2), size=10):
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
    heads = spec["head"]
    widths = spec["widths"]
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


def build_doc(s, path):
    d = new_doc()
    doc_title(d, s["title"], s.get("subtitle"))
    if s.get("meta"):
        _four(d, s["meta"])
    if s.get("fields"):
        _four(d, s["fields"])
    if s.get("table"):
        _data_table(d, s["table"])
    for sec in s.get("sections", []):
        heading(d, sec["h"])
        if sec.get("hint"):
            para(d, sec["hint"], size=9, color="4A5568", after=2)
        write_lines(d, sec.get("lines", 3), indent=sec.get("indent", 0.0))
    for text in s.get("paras", []):
        para(d, text, size=10.5, before=4, after=3)
    if s.get("sign"):
        sign_block(d, who=s["sign"])
    if s.get("notes"):
        section_note(d, s["notes"])
    d.save(path)
    return path


# ---------------------------------------------------------------- 서식 정의
def specs():
    S = []
    add = S.append

    # ============================================ 인사·총무
    add(dict(
        slug="leave-request", name="휴가신청서", subcat="인사·총무", kind="xlsx",
        sheet="휴가신청서",
        title="휴 가 신 청 서", subtitle="LEAVE REQUEST",
        note="연차·반차·병가를 신청할 때 씁니다. 일수를 자동 계산하고 연차 잔여일을 함께 적을 수 있습니다.",
        cols=[
            dict(h="구분", w=12, a="center"), dict(h="시작일", w=14, a="center", fmt="yyyy-mm-dd"),
            dict(h="종료일", w=14, a="center", fmt="yyyy-mm-dd"),
            dict(h="일수", w=8, a="center", fmt="0.0",
                 f='=IF(OR(B{r}="",C{r}=""),"",C{r}-B{r}+1)'),
            dict(h="사유", w=34, a="left"),
        ],
        info=[("소속", 4), ("직위", 3), ("성명", 3), ("사번", 2),
              ("연차 발생", 2), ("사용", 2), ("잔여", 2), ("신청일", 3)],
        rows=4, summary=[dict(label="신청 일수 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.0")])],
        dv=[dict(col=0, list="연차,반차,병가,경조,공가", title="휴가 구분")],
        notes=["· 반차는 시작일과 종료일을 같은 날로 적고 구분을 '반차'로 고르세요.",
               "· 연차 잔여일은 회사 규정·근로기준법에 따라 직접 확인해 적으세요."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="annual-leave-status", name="연차 사용현황표", subcat="인사·총무", kind="xlsx",
        sheet="연차현황", orient="landscape",
        title="연차 사용현황표", subtitle="ANNUAL LEAVE STATUS",
        note="직원별 연차 발생·사용·잔여 일수를 한 장에 정리합니다. 잔여는 수식으로 자동 계산됩니다.",
        cols=[
            dict(h="번호", w=6), dict(h="부서", w=14, a="left"), dict(h="성명", w=12),
            dict(h="입사일", w=13, fmt="yyyy-mm-dd"), dict(h="발생", w=8, fmt="0.0"),
            dict(h="사용", w=8, fmt="0.0"), dict(h="잔여", w=8, fmt="0.0", f='=IF(D{r}="","",E{r}-F{r})'),
            dict(h="사용 예정", w=10, fmt="0.0"), dict(h="비고", w=24, a="left"),
        ],
        rows=20,
        summary=[dict(label="합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0"),
                                         dict(col=5, f="=SUM(F{f}:F{l})", fmt="0.0"),
                                         dict(col=6, f="=SUM(G{f}:G{l})", fmt="0.0")])],
        notes=["· 입사 1년 미만은 1개월 개근 시 1일씩 발생합니다(근로기준법 제60조).",
               "· 회계연도 기준·입사일 기준 중 회사 규정을 먼저 확인하세요."],
    ))
    add(dict(
        slug="leave-of-absence", name="휴직신청서", subcat="인사·총무", kind="docx",
        title="휴 직 신 청 서", subtitle="LEAVE OF ABSENCE",
        note="육아·질병·개인 사정으로 휴직할 때 냅니다. 휴직 기간과 복직 예정일을 함께 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("휴직 구분", "육아휴직 · 병가 · 개인휴직", "신청일", "20    .    .    .")],
        fields=[("휴직 시작일", "", "복직 예정일", ""), ("휴직 기간", "____개월 (____일)", "급여 지급", "유급 · 무급")],
        sections=[dict(h="휴직 사유", hint="육아휴직은 자녀 이름·생년월일을 함께 적으면 회사 처리가 빠릅니다.", lines=3)],
        paras=["위와 같이 휴직을 신청합니다."],
        sign="신청인",
        notes=["· 육아휴직은 근로기준법 제19조에 따라 사업주에게 서면으로 신청합니다.",
               "· 육아휴직 급여는 고용센터에 따로 신청해야 합니다(출산전후휴가 급여 신청서 서식 참고)."],
    ))
    add(dict(
        slug="early-leave-request", name="조퇴·외출 신청서", subcat="인사·총무", kind="xlsx",
        sheet="조퇴외출",
        title="조퇴 · 외출 신청서", subtitle="EARLY LEAVE / OUTING",
        note="근무 중 병원·관공서 방문 등으로 조퇴·외출할 때 냅니다. 시간과 사유를 적고 승인을 받습니다.",
        cols=[dict(h="일자", w=14, fmt="yyyy-mm-dd"), dict(h="구분", w=10, a="center"),
              dict(h="시작", w=9, a="center"), dict(h="종료", w=9, a="center"),
              dict(h="시간", w=8, a="center", fmt="0.0", f='=IF(OR(C{r}="",D{r}=""),"",(D{r}-C{r})*24)'),
              dict(h="사유", w=32, a="left"), dict(h="승인", w=8, a="center")],
        info=[("소속", 4), ("직위", 3), ("성명", 3), ("신청일", 3)],
        rows=3, dv=[dict(col=1, list="조퇴,외출,지각"), dict(col=6, list="승인,미승인")],
        summary=[dict(label="합계 시간", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0")])],
        notes=["· 시간은 09:00·13:30 처럼 적으면 자동으로 시간 수가 계산됩니다."],
        sign=["신청인                    (서명)          부서장                    (서명)"],
    ))
    add(dict(
        slug="business-trip-request", name="출장신청서", subcat="인사·총무", kind="xlsx",
        sheet="출장신청",
        title="출 장 신 청 서", subtitle="BUSINESS TRIP REQUEST",
        note="국내·해외 출장을 신청할 때 씁니다. 교통비·숙박비·일비를 적어 출장비 합계를 자동 계산합니다.",
        cols=[
            dict(h="일자", w=13, fmt="yyyy-mm-dd"), dict(h="출발지", w=16, a="left"),
            dict(h="도착지", w=16, a="left"), dict(h="용무", w=26, a="left"),
            dict(h="교통비", w=11, fmt="#,##0"), dict(h="숙박비", w=11, fmt="#,##0"),
            dict(h="일비", w=10, fmt="#,##0"), dict(h="합계", w=12, fmt="#,##0",
                 f='=IF(COUNT(E{r}:G{r})=0,"",SUM(E{r}:G{r}))'),
        ],
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("출장 기간", 4), ("동행자", 3)],
        rows=6,
        summary=[dict(label="출장비 합계", cells=[dict(col=7, f="=SUM(H{f}:H{l})")]),
                 dict(label="지급 예정액", cells=[dict(col=7, f="=H{s0}")], bold=True, fill=FILL_TOTAL)],
        notes=["· 교통비·숙박비는 실제 사용액 기준으로 정산하는 회사가 많습니다. 영수증을 함께 보관하세요.",
               "· 해외 출장은 여권·비자·환율을 별도로 적어 두면 정산이 쉽습니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="business-trip-report", name="출장보고서", subcat="인사·총무", kind="docx",
        title="출 장 보 고 서", subtitle="BUSINESS TRIP REPORT",
        note="출장을 다녀온 뒤 결과·비용을 보고할 때 씁니다. 방문처와 후속 조치를 함께 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "출장 기간", "")],
        fields=[("출장지", "", "동행자", ""), ("출장 목적", "", "방문처", "")],
        sections=[dict(h="출장 결과", hint="확인한 내용·협의 결과·결정된 사항을 순서대로 적습니다.", lines=4),
                  dict(h="비용 정산", hint="교통비·숙박비·식비를 실제 사용액으로 적고 영수증을 붙입니다.", lines=3),
                  dict(h="후속 조치", hint="담당자와 기한을 함께 적습니다.", lines=2)],
        sign="보고자",
        notes=["· 출장신청서의 계획과 다른 부분이 있으면 이유를 함께 적으세요."],
    ))
    add(dict(
        slug="overtime-request", name="초과근무 신청서", subcat="인사·총무", kind="xlsx",
        sheet="초과근무",
        title="초 과 근 무 신 청 서", subtitle="OVERTIME REQUEST",
        note="연장·휴일 근무를 미리 신청할 때 씁니다. 시간과 시급을 넣으면 수당이 자동 계산됩니다.",
        cols=[dict(h="일자", w=13, fmt="yyyy-mm-dd"), dict(h="구분", w=10),
              dict(h="시작", w=9), dict(h="종료", w=9),
              dict(h="시간", w=8, fmt="0.0", f='=IF(OR(C{r}="",D{r}=""),"",(D{r}-C{r})*24)'),
              dict(h="시급", w=11, fmt="#,##0"), dict(h="수당", w=12, fmt="#,##0",
                 f='=IF(OR(E{r}="",F{r}=""),"",ROUND(E{r}*F{r}*1.5,0))'),
              dict(h="업무 내용", w=24, a="left")],
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("신청일", 3)],
        rows=5, dv=[dict(col=1, list="연장,휴일,야간")],
        summary=[dict(label="시간 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0")]),
                 dict(label="수당 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")])],
        notes=["· 연장근로 수당은 통상시급의 1.5배, 야간(22시~06시)은 2배로 계산하는 것이 원칙입니다.",
               "· 회사 취업규칙에 가산율이 정해져 있으면 그 기준을 따르세요."],
    ))
    add(dict(
        slug="remote-work-request", name="재택근무 신청서", subcat="인사·총무", kind="xlsx",
        sheet="재택근무",
        title="재 택 근 무 신 청 서", subtitle="REMOTE WORK REQUEST",
        note="재택·원격근무를 신청할 때 씁니다. 근무 장소와 연락 가능한 번호를 적습니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("사번", 2), ("신청일", 3),
              ("기간", 3), ("근무 장소", 4), ("연락처", 3)],
        cols=[dict(h="일자", w=13, fmt="yyyy-mm-dd"), dict(h="근무 형태", w=12),
              dict(h="업무 계획", w=34, a="left"), dict(h="진행 결과", w=26, a="left"),
              dict(h="특이사항", w=20, a="left")],
        rows=5, dv=[dict(col=1, list="재택,원격,출장")],
        notes=["· 재택근무 중에도 근로시간 기록·보고 의무는 그대로입니다.",
               "· 보안 자료는 회사 규정에 따라 반출·보관하세요."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="family-event-allowance", name="경조사비 지급신청서", subcat="인사·총무", kind="xlsx",
        sheet="경조사비",
        title="경 조 사 비 지 급 신 청 서", subtitle="FAMILY EVENT ALLOWANCE",
        note="결혼·상·출산 등 경조사 때 회사 지원금을 신청합니다. 구분을 고르면 기준 금액이 자동으로 들어갑니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("사번", 2), ("신청일", 3)],
        cols=[dict(h="경조 구분", w=14), dict(h="발생일", w=13, fmt="yyyy-mm-dd"),
              dict(h="대상", w=14, a="left"), dict(h="지급 기준액", w=13, fmt="#,##0",
                 f='=IF(A{r}="","",IF(A{r}="본인 결혼",1000000,IF(A{r}="자녀 결혼",500000,IF(A{r}="배우자 출산",500000,IF(A{r}="부모 사망",500000,IF(A{r}="배우자 부모 사망",300000,IF(A{r}="자녀 사망",500000,IF(A{r}="형제자매 사망",200000,IF(A{r}="부모 회갑",300000,0)))))))))'),
              dict(h="신청 금액", w=13, fmt="#,##0"), dict(h="비고", w=26, a="left")],
        rows=3, rowh=24,
        lookups=[("본인 결혼", 1000000), ("자녀 결혼", 500000), ("배우자 출산", 500000),
                 ("부모 사망", 500000), ("배우자 부모 사망", 300000), ("자녀 사망", 500000),
                 ("형제자매 사망", 200000), ("부모 회갑", 300000)],
        dv=[dict(col=0, list="본인 결혼,자녀 결혼,배우자 출산,부모 사망,배우자 부모 사망,자녀 사망,형제자매 사망,부모 회갑")],
        summary=[dict(label="신청 금액 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")])],
        notes=["· 지급 기준액은 회사 규정에 맞게 고쳐 쓰세요(위 금액은 예시입니다).",
               "· 청첩장·부고장 등 증빙을 함께 내는 회사가 많습니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="certificate-request", name="사내 증명서 발급신청서", subcat="인사·총무", kind="xlsx",
        sheet="증명서신청",
        title="사 내 증 명 서 발 급 신 청 서", subtitle="CERTIFICATE REQUEST",
        note="재직·경력·소득 증명서를 회사에 요청할 때 씁니다. 용도와 제출처를 적으면 발급이 빠릅니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("사번", 2), ("신청일", 3)],
        cols=[dict(h="증명서 종류", w=18), dict(h="부수", w=7, fmt="0"),
              dict(h="용도", w=26, a="left"), dict(h="제출처", w=22, a="left"),
              dict(h="발급 희망일", w=14, fmt="yyyy-mm-dd"), dict(h="수령 방법", w=12)],
        rows=3, rowh=24,
        dv=[dict(col=0, list="재직증명서,경력증명서,소득금액증명원,근로소득원천징수영수증,퇴직증명서"),
            dict(col=5, list="직접 수령,우편,이메일")],
        notes=["· 은행·관공서는 발급일로부터 3개월 이내 서류를 요구하는 경우가 많습니다.",
               "· 영문 증명서가 필요하면 여권상 영문 이름을 함께 적어 주세요."],
        sign=["신청인                    (서명)          담당자                    (서명)"],
    ))
    add(dict(
        slug="id-card-request", name="사원증 발급신청서", subcat="인사·총무", kind="xlsx",
        sheet="사원증",
        title="사 원 증 발 급 신 청 서", subtitle="EMPLOYEE ID CARD REQUEST",
        note="신규 발급·재발급·훼손 교체를 신청할 때 씁니다. 사진과 서명은 회사 규정에 따라 첨부합니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("사번", 2), ("입사일", 3),
              ("생년월일", 3), ("연락처", 3), ("신청 구분", 3)],
        cols=[dict(h="신청 구분", w=14), dict(h="사유", w=34, a="left"),
              dict(h="사진 첨부", w=12), dict(h="수령일", w=13, fmt="yyyy-mm-dd"),
              dict(h="담당자", w=12)],
        rows=2, rowh=26, dv=[dict(col=0, list="신규,재발급,훼손,분실")],
        notes=["· 분실 재발급은 사유서를 함께 내는 회사가 많습니다(사유서 양식 참고).",
               "· 사원증은 출입·식대 등에 쓰이므로 수령 후 바로 등록하세요."],
        sign=["신청인                    (서명)          총무 담당                    (서명)"],
    ))
    add(dict(
        slug="handover-note", name="업무인수인계서", subcat="인사·총무", kind="docx",
        title="업 무 인 수 인 계 서", subtitle="WORK HANDOVER",
        note="퇴사·휴직·부서 이동 때 맡은 일을 넘길 때 씁니다. 진행 중인 일과 담당자·기한을 표로 정리합니다.",
        meta=[("인계자", "소속 / 성명", "인수자", "소속 / 성명"), ("인계일", "20    .    .    .", "부서장 확인", "(서명)")],
        table=dict(head=["구분", "업무 내용", "진행 상태", "담당자", "마감일", "비고"],
                   widths=[2.4, 7.2, 2.4, 2.2, 2.4, 2.6], rows=8),
        sections=[dict(h="인계 사항", hint="계정·비밀번호, 문서 위치, 거래처 연락처, 진행 중인 계약을 적습니다.", lines=4),
                  dict(h="인수자 확인", hint="인수자가 직접 확인한 내용과 추가로 필요한 사항을 적습니다.", lines=2)],
        sign="인계자",
        notes=["· 계정 비밀번호는 문서에 적지 말고 회사가 정한 비밀 관리 도구로 넘기세요.",
               "· 인수인계서 사본은 인사 담당자에게도 보내 두면 분쟁을 줄일 수 있습니다."],
    ))
    add(dict(
        slug="incident-statement", name="시말서", subcat="인사·총무", kind="docx",
        title="시 말 서", subtitle="STATEMENT OF CIRCUMSTANCES",
        note="업무상 실수·규정 위반의 경위와 재발 방지책을 적는 문서입니다. 사실만 간결하게 씁니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "작성일", "20    .    .    .")],
        fields=[("발생 일시", "", "발생 장소", ""), ("관련 업무", "", "피해·영향", "")],
        sections=[dict(h="경위", hint="언제·무엇을·어떤 순서로 했는지 시간 순서로 적습니다.", lines=5),
                  dict(h="원인", hint="본인의 판단 착오인지, 절차·설비 문제인지 구분해 적습니다.", lines=3),
                  dict(h="재발 방지 대책", hint="구체적인 행동으로 적습니다(예: 이중 확인, 체크리스트 사용).", lines=3)],
        paras=["위와 같이 경위와 대책을 보고합니다."],
        sign="작성자",
        notes=["· 감정적 표현보다 사실과 대책 중심으로 쓰는 것이 좋습니다.",
               "· 징계 절차에서는 회사 취업규칙의 서면 통지·의견 진술 절차를 확인하세요."],
    ))
    add(dict(
        slug="reason-letter", name="사유서", subcat="인사·총무", kind="docx",
        title="사 유 서", subtitle="LETTER OF REASONS",
        note="지각·결근·규정 위반 등 사유를 소명할 때 쓰는 간단한 문서입니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "작성일", "20    .    .    .")],
        fields=[("해당 일자", "", "해당 사항", "")],
        sections=[dict(h="사유", hint="사실관계를 간결하게 적습니다.", lines=4),
                  dict(h="향후 계획", hint="같은 일이 반복되지 않도록 할 일을 적습니다.", lines=2)],
        sign="작성자",
        notes=["· 제출처가 정한 양식이 있으면 그것을 먼저 쓰세요."],
    ))
    add(dict(
        slug="performance-review", name="인사고과표", subcat="인사·총무", kind="xlsx",
        sheet="인사고과", orient="landscape",
        title="인 사 고 과 표", subtitle="PERFORMANCE REVIEW",
        note="업무 성과·역량을 항목별로 평가합니다. 점수와 가중치로 총점·등급이 자동 계산됩니다.",
        info=[("피평가자", 3), ("부서", 3), ("직위", 2), ("평가자", 3), ("평가 기간", 4)],
        cols=[dict(h="평가 항목", w=22, a="left"), dict(h="배점", w=7, fmt="0"),
              dict(h="평가 점수", w=10, fmt="0.0"), dict(h="환산", w=9, fmt="0.0",
                 f='=IF(OR(B{r}="",C{r}=""),"",ROUND(C{r}/B{r}*100*0.01*B{r},1))'),
              dict(h="가중치", w=9, fmt="0.0"),
              dict(h="가중 점수", w=11, fmt="0.0", f='=IF(OR(C{r}="",E{r}=""),"",ROUND(C{r}*E{r},1))'),
              dict(h="근거·의견", w=38, a="left")],
        rows=8, rowh=24,
        summary=[dict(label="가중 점수 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})", fmt="0.0")]),
                 dict(label="종합 등급", cells=[dict(col=5, f='=IF(G{f}="","",IF(G{f}>=90,"S",IF(G{f}>=80,"A",IF(G{f}>=70,"B","C"))))', fmt="@")])],
        notes=["· 항목과 가중치는 회사 인사 규정에 맞게 고쳐 쓰세요(아래 예시는 참고입니다).",
               "· 평가 결과는 본인에게 서면으로 알리고 의견을 들을 수 있게 하는 것이 좋습니다."],
        sign=["평가자                    (서명)          피평가자 확인                    (서명)"],
    ))
    add(dict(
        slug="interview-evaluation", name="면접평가표", subcat="인사·총무", kind="xlsx",
        sheet="면접평가",
        title="면 접 평 가 표", subtitle="INTERVIEW EVALUATION",
        note="채용 면접에서 지원자의 역량을 항목별로 평가합니다. 점수 합계와 종합 의견을 정리합니다.",
        info=[("지원자", 3), ("지원 직무", 3), ("면접일", 3), ("면접관", 3)],
        cols=[dict(h="평가 항목", w=20, a="left"), dict(h="배점", w=8, fmt="0"),
              dict(h="점수", w=8, fmt="0.0"),
              dict(h="환산 점수", w=11, fmt="0.0", f='=IF(OR(B{r}="",C{r}=""),"",ROUND(C{r}/B{r}*B{r},1))'),
              dict(h="평가 의견", w=40, a="left")],
        rows=7, rowh=24,
        summary=[dict(label="총점", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.0")]),
                 dict(label="판정", cells=[dict(col=3, f='=IF(D{f}="","",IF(D{f}>=80,"채용 추천",IF(D{f}>=60,"보류","부적합")))', fmt="@")])],
        notes=["· 직무 관련 질문과 답변을 구체적으로 남기면 나중에 비교하기 쉽습니다.",
               "· 채용 관련 개인정보는 목적 달성 후 파기하세요."],
        sign=["면접관                    (서명)"],
    ))
    add(dict(
        slug="exit-interview", name="퇴직면담 기록지", subcat="인사·총무", kind="docx",
        title="퇴 직 면 담 기 록 지", subtitle="EXIT INTERVIEW",
        note="퇴사자 면담 내용을 기록합니다. 퇴사 사유와 인수인계·불만 사항을 정리해 조직 개선에 씁니다.",
        meta=[("성명", "", "소속·직위", ""), ("입사일", "", "퇴사일", "")],
        fields=[("퇴사 사유", "", "재직 기간", ""), ("후임 인수인계", "완료 · 일부 · 미완료", "면담자", "")],
        sections=[dict(h="퇴사 사유", hint="본인이 말한 이유를 그대로 적습니다.", lines=2),
                  dict(h="회사에 바라는 점", hint="업무·조직·처우에 대한 의견을 적습니다.", lines=3),
                  dict(h="인수인계 확인", hint="넘긴 업무와 남은 일을 적습니다.", lines=2)],
        sign="면담자",
        notes=["· 면담 내용은 인사 목적으로만 쓰고, 본인 동의 없이 외부에 공개하지 않습니다."],
    ))

    # ============================================ 회계·경리
    add(dict(
        slug="expense-voucher", name="지출결의서", subcat="회계·경리", kind="xlsx",
        sheet="지출결의",
        title="지 출 결 의 서", subtitle="EXPENSE VOUCHER",
        note="돈을 쓸 때 품의·결의를 남기는 서식입니다. 계정과목별 금액과 합계가 자동 계산됩니다.",
        info=[("작성일", 3), ("부서", 3), ("작성자", 3), ("지출일", 3), ("결의 구분", 3)],
        cols=[dict(h="계정과목", w=16, a="left"), dict(h="적요", w=32, a="left"),
              dict(h="거래처", w=20, a="left"), dict(h="금액", w=13, fmt="#,##0"),
              dict(h="증빙", w=10), dict(h="비고", w=16, a="left")],
        rows=8, rowh=22,
        dv=[dict(col=4, list="세금계산서,카드전표,현금영수증,간이영수증,없음")],
        summary=[dict(label="합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fill=FILL_TOTAL)])],
        notes=["· 계정과목은 회사 계정체계에 맞게 고쳐 쓰세요(예: 복리후생비, 여비교통비, 소모품비).",
               "· 3만 원 이상 지출은 적격증빙이 있어야 비용으로 인정됩니다."],
        sign=["작성자                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="purchase-approval", name="품의서", subcat="회계·경리", kind="xlsx",
        sheet="품의서",
        title="품 의 서", subtitle="PURCHASE APPROVAL",
        note="물품·용역을 사기 전에 승인을 받을 때 씁니다. 견적 비교와 예산 확인란을 함께 둡니다.",
        info=[("기안일", 3), ("부서", 3), ("기안자", 3), ("건명", 5), ("집행 예정일", 3)],
        cols=[dict(h="품명", w=24, a="left"), dict(h="규격", w=16, a="left"),
              dict(h="수량", w=7, fmt="0.##"), dict(h="단가", w=11, fmt="#,##0"),
              dict(h="금액", w=12, fmt="#,##0", f='=IF(OR(C{r}="",D{r}=""),"",C{r}*D{r})'),
              dict(h="거래처", w=18, a="left")],
        rows=7, rowh=22,
        summary=[dict(label="소계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                 dict(label="부가세(10%)", cells=[dict(col=4, f="=ROUND(F{s0}*0.1,0)")]),
                 dict(label="총액", cells=[dict(col=4, f="=F{s0}+F{s1}")], fill=FILL_TOTAL)],
        notes=["· 총액은 부가세 포함 금액으로, 위 '부가세' 줄과 합계 줄을 확인하세요.",
               "· 2곳 이상 견적을 받았다면 비교 내용을 비고에 적습니다."],
        sign=["기안자                    (서명)          결재자                    (서명)"],
    ))
    add(dict(
        slug="purchase-order", name="발주서", subcat="회계·경리", kind="xlsx",
        sheet="발주서",
        title="발 주 서", subtitle="PURCHASE ORDER",
        note="거래처에 물품을 주문할 때 보내는 서식입니다. 품목·수량·납기·결제조건을 적습니다.",
        info=[("발주번호", 3), ("발주일", 3), ("납기일", 3), ("담당자", 3),
              ("공급처", 5), ("연락처", 4)],
        cols=[dict(h="번호", w=6), dict(h="품명", w=24, a="left"), dict(h="규격", w=14, a="left"),
              dict(h="수량", w=8, fmt="0.##"), dict(h="단가", w=11, fmt="#,##0"),
              dict(h="금액", w=13, fmt="#,##0", f='=IF(OR(D{r}="",E{r}=""),"",D{r}*E{r})'),
              dict(h="납기", w=12, fmt="mm-dd"), dict(h="비고", w=14, a="left")],
        rows=8, rowh=22,
        summary=[dict(label="공급가액", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                 dict(label="부가세(10%)", cells=[dict(col=5, f="=ROUND(G{s0}*0.1,0)")]),
                 dict(label="합계", cells=[dict(col=5, f="=G{s0}+G{s1}")], fill=FILL_TOTAL)],
        notes=["· 발주 후 수량·납기 변경은 서면(메일 포함)으로 남겨 두세요.",
               "· 물건이 오면 입고검수서와 대조해 확인합니다."],
        sign=["발주처                    (인)          공급처                    (인)"],
    ))
    add(dict(
        slug="purchase-request", name="구매요청서", subcat="회계·경리", kind="xlsx",
        sheet="구매요청",
        title="구 매 요 청 서", subtitle="PURCHASE REQUEST",
        note="현장·부서에서 필요한 물품을 구매팀에 요청할 때 씁니다. 희망일과 우선순위를 적습니다.",
        info=[("요청일", 3), ("부서", 3), ("요청자", 3), ("희망 납기", 3), ("예산 구분", 4)],
        cols=[dict(h="품명", w=24, a="left"), dict(h="규격·모델", w=18, a="left"),
              dict(h="수량", w=8, fmt="0.##"), dict(h="예상 단가", w=12, fmt="#,##0"),
              dict(h="예상 금액", w=13, fmt="#,##0", f='=IF(OR(C{r}="",D{r}=""),"",C{r}*D{r})'),
              dict(h="우선순위", w=10), dict(h="용도", w=20, a="left")],
        rows=8, rowh=22, dv=[dict(col=5, list="긴급,보통,낮음")],
        summary=[dict(label="예상 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")])],
        notes=["· 예상 단가는 부가세 별도 기준으로 적고, 실제 구매가와 다르면 비고에 적습니다."],
        sign=["요청자                    (서명)          구매 담당                    (서명)"],
    ))
    add(dict(
        slug="goods-receipt", name="입고검수서", subcat="회계·경리", kind="xlsx",
        sheet="입고검수",
        title="입 고 검 수 서", subtitle="GOODS RECEIPT INSPECTION",
        note="물품이 도착했을 때 수량·상태를 확인해 기록합니다. 발주서와 대조해 정산 근거로 씁니다.",
        info=[("입고일", 3), ("발주번호", 3), ("거래처", 4), ("검수자", 3), ("납품서 번호", 4)],
        cols=[dict(h="품명", w=24, a="left"), dict(h="규격", w=16, a="left"),
              dict(h="발주 수량", w=10, fmt="0.##"), dict(h="입고 수량", w=10, fmt="0.##"),
              dict(h="차이", w=8, fmt="0.##", f='=IF(OR(C{r}="",D{r}=""),"",D{r}-C{r})'),
              dict(h="상태", w=10), dict(h="비고", w=24, a="left")],
        rows=8, rowh=22, dv=[dict(col=5, list="정상,수량부족,파손,불량,반품")],
        summary=[dict(label="합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})", fmt="0.##"),
                                         dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.##")])],
        notes=["· 수량·파손이 다르면 사진을 찍어 두고 거래처에 바로 알리세요.",
               "· 검수 완료 후 세금계산서 발행·지급 일정을 확인합니다."],
        sign=["검수자                    (서명)          입고 담당                    (서명)"],
    ))
    add(dict(
        slug="stock-ledger", name="재고관리대장", subcat="회계·경리", kind="xlsx",
        sheet="재고대장",
        title="재 고 관 리 대 장", subtitle="INVENTORY LEDGER",
        note="품목별 입고·출고·재고를 기록합니다. 재고 수량과 금액이 수식으로 자동 계산됩니다.",
        info=[("관리 부서", 4), ("기준월", 3), ("작성자", 3), ("페이지", 2)],
        cols=[dict(h="품목코드", w=12), dict(h="품명", w=24, a="left"), dict(h="규격", w=14, a="left"),
              dict(h="단위", w=7), dict(h="전월 재고", w=10, fmt="#,##0.##"),
              dict(h="입고", w=9, fmt="#,##0.##"), dict(h="출고", w=9, fmt="#,##0.##"),
              dict(h="재고", w=10, fmt="#,##0.##", f='=IF(COUNT(E{r}:G{r})=0,"",E{r}+F{r}-G{r})'),
              dict(h="단가", w=10, fmt="#,##0"),
              dict(h="재고금액", w=12, fmt="#,##0", f='=IF(OR(H{r}="",I{r}=""),"",H{r}*I{r})')],
        rows=18, rowh=21,
        summary=[dict(label="합계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")])],
        notes=["· 재고 실사 결과와 다르면 조정 사유를 비고에 적습니다.",
               "· 품목이 많으면 시트를 나눠 관리하고, 이 양식은 한 페이지 요약으로 쓰세요."],
    ))
    add(dict(
        slug="fixed-asset-ledger", name="자산관리대장", subcat="회계·경리", kind="xlsx",
        sheet="자산대장", orient="landscape",
        title="자 산 관 리 대 장", subtitle="FIXED ASSET LEDGER",
        note="비품·장비·차량 등 회사 자산을 관리합니다. 취득가액과 내용연수로 감가상각비를 계산합니다.",
        info=[("관리 부서", 3), ("기준일", 3), ("작성자", 3), ("자산 분류", 4)],
        cols=[dict(h="자산번호", w=12), dict(h="자산명", w=22, a="left"), dict(h="규격·모델", w=16, a="left"),
              dict(h="취득일", w=12, fmt="yyyy-mm-dd"), dict(h="취득가액", w=13, fmt="#,##0"),
              dict(h="내용연수", w=9, fmt="0"),
              dict(h="연 감가상각", w=13, fmt="#,##0", f='=IF(OR(E{r}="",F{r}=""),"",ROUND(E{r}/F{r},0))'),
              dict(h="사용 부서", w=12, a="left"), dict(h="상태", w=10), dict(h="비고", w=16, a="left")],
        rows=15, rowh=21, dv=[dict(col=8, list="사용중,수리중,폐기,보관")],
        summary=[dict(label="취득가액 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                 dict(label="연 감가상각 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")])],
        notes=["· 정액법 기준 간이 계산입니다. 세무 신고용 감가상각은 세무사와 확인하세요.",
               "· 자산 라벨(번호)을 붙여 두면 실사가 쉽습니다."],
    ))
    add(dict(
        slug="payroll-statement", name="급여명세서", subcat="회계·경리", kind="xlsx",
        sheet="급여명세서",
        title="급 여 명 세 서", subtitle="PAY STATEMENT",
        note="직원 한 명의 월 급여 내역을 알려 주는 명세서입니다. 지급·공제 합계와 실지급액이 자동 계산됩니다.",
        info=[("성명", 3), ("사번", 2), ("부서", 3), ("직위", 2), ("귀속월", 3), ("지급일", 3)],
        cols=[dict(h="지급 항목", w=22, a="left"), dict(h="금액", w=14, fmt="#,##0"),
              dict(h="공제 항목", w=22, a="left"), dict(h="금액", w=14, fmt="#,##0")],
        rows=7, rowh=22,
        fixed=[("기본급", None), ("연장근로수당", None), ("식대", None), ("직책수당", None),
               ("국민연금", None), ("건강보험", None), ("고용보험", None), ("소득세·지방소득세", None)],
        fixed_split=4,
        summary=[dict(label="지급 합계", cells=[dict(col=1, f="=SUM(B{f}:B{l})")]),
                 dict(label="공제 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                 dict(label="실지급액", cells=[dict(col=3, f="=B{s0}-D{s1}")], fill=FILL_TOTAL)],
        notes=["· 4대보험·세액은 회사가 실제로 낸 금액을 적습니다(이 양식은 계산하지 않습니다).",
               "· 근로기준법 제48조에 따라 임금 명세서를 서면(전자문서 포함)으로 교부해야 합니다."],
        sign=["지급자                    (인)          수령인                    (서명)"],
    ))
    add(dict(
        slug="payroll-ledger", name="급여대장", subcat="회계·경리", kind="xlsx",
        sheet="급여대장", orient="landscape",
        title="급 여 대 장", subtitle="PAYROLL LEDGER",
        note="직원 전체의 월 급여를 한 표에 정리합니다. 지급·공제·실지급 합계가 자동 계산됩니다.",
        info=[("귀속월", 3), ("지급일", 3), ("작성자", 3), ("부서", 4)],
        cols=[dict(h="번호", w=6), dict(h="성명", w=12), dict(h="부서", w=14, a="left"),
              dict(h="기본급", w=12, fmt="#,##0"), dict(h="수당", w=12, fmt="#,##0"),
              dict(h="지급 합계", w=13, fmt="#,##0", f='=IF(COUNT(D{r}:E{r})=0,"",D{r}+E{r})'),
              dict(h="4대보험", w=12, fmt="#,##0"), dict(h="소득세", w=11, fmt="#,##0"),
              dict(h="공제 합계", w=13, fmt="#,##0", f='=IF(COUNT(G{r}:H{r})=0,"",G{r}+H{r})'),
              dict(h="실지급액", w=14, fmt="#,##0", f='=IF(F{r}="","",F{r}-I{r})')],
        rows=18, rowh=21,
        summary=[dict(label="합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})"), dict(col=4, f="=SUM(E{f}:E{l})"),
                                         dict(col=5, f="=SUM(F{f}:F{l})"), dict(col=6, f="=SUM(G{f}:G{l})"),
                                         dict(col=7, f="=SUM(H{f}:H{l})"), dict(col=8, f="=SUM(I{f}:I{l})"),
                                         dict(col=9, f="=SUM(J{f}:J{l})")])],
        notes=["· 급여대장은 근로기준법상 3년간 보관해야 하는 장부입니다.",
               "· 개인별 명세는 급여명세서 양식으로 따로 교부하세요."],
    ))
    add(dict(
        slug="severance-calc", name="퇴직금 계산표", subcat="회계·경리", kind="xlsx",
        sheet="퇴직금",
        title="퇴 직 금 계 산 표", subtitle="SEVERANCE PAY CALCULATION",
        note="퇴직금을 간이 계산합니다. 3개월 급여와 재직일수를 넣으면 평균임금·퇴직금이 계산됩니다.",
        info=[("성명", 3), ("입사일", 3), ("퇴사일", 3), ("재직일수", 3,
              ), ("급여 지급 기준", 3)],
        cols=[dict(h="구분", w=24, a="left"), dict(h="금액·값", w=18, fmt="#,##0.##"),
              dict(h="산식", w=46, a="left")],
        rows=6, rowh=24,
        fixed=[("최근 3개월 급여 총액", None, "기본급+수당 합계"),
               ("3개월 일수", 92, "퇴사일 기준 역산"),
               ("1일 평균임금", "=ROUND(B{f}/B{f+1},0)", "3개월 급여 ÷ 3개월 일수"),
               ("재직일수", None, "입사일~퇴사일"),
               ("퇴직금", "=ROUND(B{f+2}*30*(B{f+3}/365),0)", "1일 평균임금 × 30 × (재직일수 ÷ 365)")],
        summary=[dict(label="예상 퇴직금", cells=[dict(col=1, f="=B{f+4}")], fill=FILL_TOTAL)],
        notes=["· 계속근로 1년 이상, 주 15시간 이상 근로자에게 퇴직금이 발생합니다.",
               "· 평균임금에는 정기 상여금·연차수당이 포함될 수 있어 실제 금액과 다를 수 있습니다. 지급 전 노무사 확인을 권합니다."],
        sign=["작성자                    (서명)          확인자                    (서명)"],
    ))
    add(dict(
        slug="corporate-card-usage", name="법인카드 사용내역서", subcat="회계·경리", kind="xlsx",
        sheet="카드사용",
        title="법 인 카 드 사 용 내 역 서", subtitle="CORPORATE CARD STATEMENT",
        note="법인카드 사용 건을 정리해 정산할 때 씁니다. 사용처·목적·계정과목을 적고 합계를 냅니다.",
        info=[("사용자", 3), ("부서", 3), ("카드번호 끝 4자리", 3), ("정산 기간", 5)],
        cols=[dict(h="사용일", w=13, fmt="yyyy-mm-dd"), dict(h="사용처", w=22, a="left"),
              dict(h="사용 금액", w=12, fmt="#,##0"), dict(h="승인번호", w=12),
              dict(h="사용 목적", w=26, a="left"), dict(h="계정과목", w=14, a="left"),
              dict(h="증빙", w=9)],
        rows=10, rowh=21, dv=[dict(col=6, list="전표,영수증,없음")],
        summary=[dict(label="합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})", fill=FILL_TOTAL)])],
        notes=["· 접대비·차량유지비 등은 사용 목적과 참석자를 함께 적어야 비용으로 인정됩니다.",
               "· 개인 사용분은 급여에서 정산하거나 별도로 반납합니다."],
        sign=["사용자                    (서명)          정산 담당                    (서명)"],
    ))
    add(dict(
        slug="budget-execution", name="예산집행현황", subcat="회계·경리", kind="xlsx",
        sheet="예산집행", orient="landscape",
        title="예 산 집 행 현 황", subtitle="BUDGET EXECUTION",
        note="부서·항목별 예산과 집행액을 비교합니다. 집행률과 잔액이 수식으로 계산됩니다.",
        info=[("부서", 3), ("회계연도", 3), ("기준일", 3), ("작성자", 3)],
        cols=[dict(h="예산 항목", w=22, a="left"), dict(h="연 예산", w=14, fmt="#,##0"),
              dict(h="집행액", w=14, fmt="#,##0"),
              dict(h="잔액", w=13, fmt="#,##0", f='=IF(COUNT(B{r}:C{r})=0,"",B{r}-C{r})'),
              dict(h="집행률", w=10, fmt="0.0%", f='=IF(OR(B{r}="",C{r}=""),"",C{r}/B{r})'),
              dict(h="비고", w=30, a="left")],
        rows=12, rowh=21,
        summary=[dict(label="합계", cells=[dict(col=1, f="=SUM(B{f}:B{l})"), dict(col=2, f="=SUM(C{f}:C{l})"),
                                         dict(col=3, f="=SUM(D{f}:D{l})")]),
                 dict(label="전체 집행률", cells=[dict(col=4, f='=IF(B{s0}=0,"",C{s0}/B{s0})', fmt="0.0%")])],
        notes=["· 예산 항목이 바뀌면 회계 담당자와 확인해 고치세요."],
    ))
    add(dict(
        slug="sales-ledger", name="매출장부", subcat="회계·경리", kind="xlsx",
        sheet="매출장부", orient="landscape",
        title="매 출 장 부", subtitle="SALES LEDGER",
        note="일별·거래처별 매출을 기록합니다. 공급가액과 부가세, 합계가 자동 계산됩니다.",
        info=[("상호", 3), ("사업자등록번호", 4), ("기간", 4), ("작성자", 3)],
        cols=[dict(h="일자", w=12, fmt="yyyy-mm-dd"), dict(h="거래처", w=22, a="left"),
              dict(h="품목·내용", w=24, a="left"), dict(h="공급가액", w=13, fmt="#,##0"),
              dict(h="부가세", w=12, fmt="#,##0", f='=IF(D{r}="","",ROUND(D{r}*0.1,0))'),
              dict(h="합계", w=13, fmt="#,##0", f='=IF(D{r}="","",D{r}+E{r})'),
              dict(h="결제", w=10), dict(h="비고", w=14, a="left")],
        rows=18, rowh=21, dv=[dict(col=6, list="현금,카드,외상,이체")],
        summary=[dict(label="합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})"), dict(col=4, f="=SUM(E{f}:E{l})"),
                                         dict(col=5, f="=SUM(F{f}:F{l})")])],
        notes=["· 면세·영세율 매출은 부가세를 0으로 고쳐 쓰세요.",
               "· 부가세 신고 때 매출처별 세금계산서합계표와 대조합니다."],
    ))
    add(dict(
        slug="cash-book", name="현금출납부", subcat="회계·경리", kind="xlsx",
        sheet="현금출납",
        title="현 금 출 납 부", subtitle="CASH BOOK",
        note="현금이 들어오고 나간 내역을 날짜 순서로 기록합니다. 잔액이 자동으로 이어집니다.",
        info=[("상호·부서", 4), ("기간", 4), ("작성자", 3), ("시작 잔액", 4)],
        cols=[dict(h="일자", w=12, fmt="yyyy-mm-dd"), dict(h="적요", w=34, a="left"),
              dict(h="수입", w=12, fmt="#,##0"), dict(h="지출", w=12, fmt="#,##0"),
              dict(h="잔액", w=13, fmt="#,##0", f='=IF(COUNT(C{r}:D{r})=0,"",C{r}-D{r})'),
              dict(h="증빙", w=10), dict(h="비고", w=16, a="left")],
        rows=20, rowh=21,
        summary=[dict(label="수입 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                 dict(label="지출 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")])],
        notes=["· 잔액은 시작 잔액과 누계로 맞춰야 합니다. 월말에 통장 잔액과 대조하세요.",
               "· 현금 지출은 3만 원 이상이면 적격증빙을 받아 두세요."],
    ))
    add(dict(
        slug="tax-invoice-ledger", name="세금계산서 발행대장", subcat="회계·경리", kind="xlsx",
        sheet="계산서대장", orient="landscape",
        title="세 금 계 산 서 발 행 대 장", subtitle="TAX INVOICE LEDGER",
        note="발행한 세금계산서를 기록합니다. 공급가액·세액 합계와 발행 건수를 확인할 수 있습니다.",
        info=[("상호", 3), ("사업자등록번호", 4), ("기간", 4), ("작성자", 3)],
        cols=[dict(h="발행일", w=12, fmt="yyyy-mm-dd"), dict(h="거래처", w=22, a="left"),
              dict(h="사업자번호", w=14), dict(h="공급가액", w=13, fmt="#,##0"),
              dict(h="세액", w=12, fmt="#,##0", f='=IF(D{r}="","",ROUND(D{r}*0.1,0))'),
              dict(h="합계", w=13, fmt="#,##0", f='=IF(D{r}="","",D{r}+E{r})'),
              dict(h="발행 구분", w=11), dict(h="비고", w=14, a="left")],
        rows=16, rowh=21, dv=[dict(col=6, list="정발행,수정발행,역발행")],
        summary=[dict(label="합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})"), dict(col=4, f="=SUM(E{f}:E{l})"),
                                         dict(col=5, f="=SUM(F{f}:F{l})")])],
        notes=["· 수정세금계산서는 사유(계약 해지·환입 등)를 비고에 적습니다.",
               "· 홈택스 발행 내역과 월말에 대조하세요."],
    ))
    add(dict(
        slug="petty-cash", name="일일자금현황", subcat="회계·경리", kind="xlsx",
        sheet="일일자금",
        title="일 일 자 금 현 황", subtitle="DAILY CASH POSITION",
        note="하루의 입금·출금·잔액을 계좌별로 정리합니다. 다음 날 이월 잔액을 바로 볼 수 있습니다.",
        info=[("일자", 3), ("작성자", 3), ("계좌 수", 2), ("전일 잔액", 4)],
        cols=[dict(h="계좌·현금", w=20, a="left"), dict(h="전일 잔액", w=13, fmt="#,##0"),
              dict(h="입금", w=13, fmt="#,##0"), dict(h="출금", w=13, fmt="#,##0"),
              dict(h="금일 잔액", w=14, fmt="#,##0", f='=IF(COUNT(B{r}:D{r})=0,"",B{r}+C{r}-D{r})'),
              dict(h="비고", w=26, a="left")],
        rows=6, rowh=22,
        summary=[dict(label="합계", cells=[dict(col=1, f="=SUM(B{f}:B{l})"), dict(col=2, f="=SUM(C{f}:C{l})"),
                                         dict(col=3, f="=SUM(D{f}:D{l})"), dict(col=4, f="=SUM(E{f}:E{l})")])],
        notes=["· 통장 잔액과 차이가 나면 미결제 수표·카드 승인 내역을 확인하세요."],
        sign=["작성자                    (서명)          확인자                    (서명)"],
    ))
    add(dict(
        slug="household-budget", name="가계부", subcat="생활", kind="xlsx",
        sheet="가계부",
        title="가 계 부", subtitle="HOUSEHOLD BUDGET",
        note="한 달 수입·지출을 항목별로 기록합니다. 남은 금액과 지출 비중이 자동 계산됩니다.",
        info=[("년월", 3), ("수입 합계", 3), ("고정지출", 3), ("변동지출", 3)],
        cols=[dict(h="날짜", w=12, fmt="mm-dd"), dict(h="분류", w=12),
              dict(h="내용", w=30, a="left"), dict(h="수입", w=12, fmt="#,##0"),
              dict(h="지출", w=12, fmt="#,##0"), dict(h="결제수단", w=12),
              dict(h="비고", w=16, a="left")],
        rows=24, rowh=20, dv=[dict(col=1, list="식비,교통,주거,통신,의료,교육,여가,경조,저축,기타"),
                              dict(col=5, list="현금,카드,이체,자동결제")],
        summary=[dict(label="수입 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                 dict(label="지출 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                 dict(label="남은 금액", cells=[dict(col=4, f="=D{s0}-E{s1}")], fill=FILL_TOTAL)],
        notes=["· 분류를 고정·변동으로 나눠 보면 줄일 곳이 보입니다.",
               "· 카드값은 결제일이 아니라 사용일 기준으로 적으면 달별 비교가 정확합니다."],
    ))

    # ============================================ 영업·업무
    add(dict(
        slug="daily-work-log", name="업무일지", subcat="영업·업무", kind="xlsx",
        sheet="업무일지",
        title="업 무 일 지", subtitle="DAILY WORK LOG",
        note="하루 업무와 다음 할 일을 정리합니다. 진행률을 적어 두면 주간보고로 바로 이어집니다.",
        info=[("부서", 3), ("성명", 3), ("일자", 3), ("날씨·특이사항", 5)],
        cols=[dict(h="시간", w=9), dict(h="업무 내용", w=38, a="left"),
              dict(h="진행률", w=9, fmt="0%"), dict(h="결과·메모", w=30, a="left"),
              dict(h="다음 할 일", w=24, a="left")],
        rows=9, rowh=23,
        summary=[dict(label="완료 업무 수", cells=[dict(col=2, f='=COUNTIF(C{f}:C{l},">=1")', fmt="0")])],
        notes=["· 진행률은 0~100% 사이로 적으면 백분율로 보입니다.",
               "· 다음 할 일은 내일 첫 업무가 되도록 구체적으로 적습니다."],
        sign=["작성자                    (서명)          팀장                    (서명)"],
    ))
    add(dict(
        slug="weekly-report", name="주간업무보고서", subcat="영업·업무", kind="xlsx",
        sheet="주간보고",
        title="주 간 업 무 보 고 서", subtitle="WEEKLY REPORT",
        note="한 주의 실적·진행 상황·다음 주 계획을 정리합니다. 팀 공유용으로 쓰기 좋습니다.",
        info=[("부서", 3), ("성명", 3), ("보고 기간", 5), ("작성일", 3)],
        cols=[dict(h="구분", w=12), dict(h="업무", w=34, a="left"),
              dict(h="진행 상태", w=12), dict(h="실적·결과", w=30, a="left"),
              dict(h="다음 계획", w=26, a="left")],
        rows=10, rowh=23, dv=[dict(col=2, list="완료,진행중,보류,예정")],
        summary=[dict(label="완료", cells=[dict(col=2, f='=COUNTIF(C{f}:C{l},"완료")', fmt="0")]),
                 dict(label="진행중", cells=[dict(col=2, f='=COUNTIF(C{f}:C{l},"진행중")', fmt="0")])],
        notes=["· 숫자로 말할 수 있는 실적(건수·금액·비율)을 먼저 적습니다.",
               "· 막힌 일은 이유와 필요한 지원을 함께 적습니다."],
        sign=["작성자                    (서명)          팀장                    (서명)"],
    ))
    add(dict(
        slug="meeting-minutes", name="회의록", subcat="영업·업무", kind="docx",
        title="회 의 록", subtitle="MEETING MINUTES",
        note="회의에서 정한 내용을 남깁니다. 안건·결정 사항·담당자·기한을 구분해 적습니다.",
        meta=[("회의명", "", "일시", "20    .    .    .      :"), ("장소", "", "작성자", "")],
        fields=[("참석자", "", "불참자", ""), ("회의 목적", "", "배포 범위", "")],
        table=dict(head=["안건", "논의 내용", "결정 사항", "담당", "기한"],
                   widths=[3.6, 6.4, 5.0, 2.0, 2.2], rows=6),
        sections=[dict(h="추가 논의", hint="결정하지 못한 안건과 다음 회의에서 다룰 내용을 적습니다.", lines=3)],
        sign="작성자",
        notes=["· 결정 사항은 '무엇을, 누가, 언제까지' 형태로 적어야 실행됩니다.",
               "· 회의록은 참석자에게 회의 후 1~2일 안에 공유하세요."],
    ))
    add(dict(
        slug="meeting-room-request", name="회의실 사용신청서", subcat="영업·업무", kind="xlsx",
        sheet="회의실",
        title="회 의 실 사 용 신 청 서", subtitle="MEETING ROOM REQUEST",
        note="회의실을 예약할 때 씁니다. 사용 시간과 인원, 필요한 장비를 적습니다.",
        info=[("신청자", 3), ("부서", 3), ("사용일", 3), ("회의실", 3),
              ("시작", 2), ("종료", 2), ("인원", 2), ("사용 목적", 4)],
        cols=[dict(h="사용일", w=13, fmt="yyyy-mm-dd"), dict(h="회의실", w=14),
              dict(h="시작", w=9), dict(h="종료", w=9), dict(h="인원", w=7, fmt="0"),
              dict(h="사용 목적", w=30, a="left"), dict(h="장비", w=20, a="left"),
              dict(h="승인", w=8)],
        rows=3, rowh=22, dv=[dict(col=7, list="승인,대기,반려")],
        notes=["· 프로젝터·화상회의 장비가 필요하면 장비란에 적어 주세요.",
               "· 사용 후 정리·전원 차단은 사용자가 확인합니다."],
    ))
    add(dict(
        slug="customer-consult-log", name="고객상담일지", subcat="영업·업무", kind="xlsx",
        sheet="상담일지",
        title="고 객 상 담 일 지", subtitle="CUSTOMER CONSULTATION LOG",
        note="고객 상담 내용과 후속 조치를 기록합니다. 담당자·재연락일을 남겨 누락을 줄입니다.",
        info=[("상담일", 3), ("상담자", 3), ("채널", 3), ("고객 분류", 4)],
        cols=[dict(h="고객명", w=14, a="left"), dict(h="연락처", w=16),
              dict(h="상담 내용", w=34, a="left"), dict(h="요청 사항", w=26, a="left"),
              dict(h="후속 조치", w=24, a="left"), dict(h="재연락일", w=12, fmt="yyyy-mm-dd"),
              dict(h="상태", w=9)],
        rows=8, rowh=24, dv=[dict(col=6, list="완료,진행,대기,종결")],
        notes=["· 고객 개인정보는 상담 목적 범위에서만 쓰고, 보관 기간이 지나면 파기하세요."],
    ))
    add(dict(
        slug="client-visit-log", name="거래처 방문일지", subcat="영업·업무", kind="xlsx",
        sheet="방문일지",
        title="거 래 처 방 문 일 지", subtitle="CLIENT VISIT LOG",
        note="거래처 방문 결과를 기록합니다. 방문 목적과 논의 사항, 다음 약속을 정리합니다.",
        info=[("방문일", 3), ("담당자", 3), ("차량·이동", 4), ("동행", 3)],
        cols=[dict(h="거래처", w=20, a="left"), dict(h="방문자", w=12, a="left"),
              dict(h="방문 목적", w=24, a="left"), dict(h="논의 사항", w=34, a="left"),
              dict(h="다음 약속", w=20, a="left"), dict(h="비용", w=10, fmt="#,##0")],
        rows=8, rowh=24,
        summary=[dict(label="방문 비용 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")])],
        notes=["· 방문 비용은 여비교통비로 정산합니다. 영수증을 함께 보관하세요."],
    ))
    add(dict(
        slug="quote-request", name="견적요청서", subcat="영업·업무", kind="xlsx",
        sheet="견적요청",
        title="견 적 요 청 서", subtitle="REQUEST FOR QUOTATION",
        note="거래처에 견적을 요청할 때 보냅니다. 필요한 품목·수량·납기·조건을 분명히 적습니다.",
        info=[("요청일", 3), ("요청처", 4), ("담당자", 3), ("회신 기한", 3),
              ("납기 희망일", 3), ("결제 조건", 4)],
        cols=[dict(h="번호", w=6), dict(h="품명", w=22, a="left"), dict(h="규격", w=16, a="left"),
              dict(h="수량", w=8, fmt="0.##"), dict(h="단위", w=7),
              dict(h="납기", w=12, fmt="mm-dd"), dict(h="비고", w=20, a="left")],
        rows=8, rowh=22,
        notes=["· 견적에는 부가세 포함 여부, 운송비, 유효기간을 꼭 적어 달라고 요청하세요.",
               "· 회신은 메일로 받아 두면 비교·보관이 쉽습니다."],
        sign=["요청자                    (서명)"],
    ))
    add(dict(
        slug="delivery-request", name="납품요청서", subcat="영업·업무", kind="xlsx",
        sheet="납품요청",
        title="납 품 요 청 서", subtitle="DELIVERY REQUEST",
        note="계약한 물품을 정해진 날짜에 납품해 달라고 요청할 때 씁니다.",
        info=[("요청일", 3), ("거래처", 4), ("계약번호", 3), ("납품지", 4), ("납품일", 3)],
        cols=[dict(h="품명", w=22, a="left"), dict(h="규격", w=16, a="left"),
              dict(h="수량", w=8, fmt="0.##"), dict(h="납품일", w=12, fmt="yyyy-mm-dd"),
              dict(h="납품 담당", w=12, a="left"), dict(h="비고", w=22, a="left")],
        rows=7, rowh=22,
        notes=["· 납품 시 거래명세서·검수확인서를 함께 가져오도록 요청하세요.",
               "· 납품 장소의 출입 절차(차량 등록 등)를 미리 알려 주세요."],
        sign=["요청자                    (서명)          공급처                    (인)"],
    ))
    add(dict(
        slug="delivery-confirmation", name="납품확인서", subcat="영업·업무", kind="xlsx",
        sheet="납품확인",
        title="납 품 확 인 서", subtitle="DELIVERY CONFIRMATION",
        note="물품을 납품받았음을 확인하는 서식입니다. 수량·금액을 확인하고 서명합니다.",
        info=[("납품일", 3), ("공급자", 4), ("수요자", 4), ("계약번호", 3), ("납품 장소", 3)],
        cols=[dict(h="품명", w=24, a="left"), dict(h="규격", w=16, a="left"),
              dict(h="수량", w=8, fmt="0.##"), dict(h="단가", w=11, fmt="#,##0"),
              dict(h="금액", w=12, fmt="#,##0", f='=IF(OR(C{r}="",D{r}=""),"",C{r}*D{r})'),
              dict(h="검수 결과", w=12)],
        rows=7, rowh=22, dv=[dict(col=5, list="합격,조건부합격,불합격")],
        summary=[dict(label="합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fill=FILL_TOTAL)])],
        notes=["· 이 확인서는 대금 청구·정산의 근거가 됩니다. 사본을 양쪽이 보관하세요."],
        sign=["공급자                    (인)          수요자                    (인)"],
    ))
    add(dict(
        slug="service-completion", name="용역완료확인서", subcat="영업·업무", kind="docx",
        title="용 역 완 료 확 인 서", subtitle="SERVICE COMPLETION CERTIFICATE",
        note="용역·공사를 마치고 완료를 확인할 때 씁니다. 계약명·기간·금액과 완료 내용을 적습니다.",
        meta=[("계약명", "", "계약번호", ""), ("용역 기간", "", "완료일", "")],
        fields=[("발주자", "", "수급자", ""), ("계약 금액", "금                원", "정산 금액", "금                원")],
        sections=[dict(h="완료 내용", hint="계약한 범위를 모두 이행했는지 항목별로 적습니다.", lines=4),
                  dict(h="검사 결과", hint="발주자가 확인한 결과와 보완 사항을 적습니다.", lines=2)],
        paras=["위 용역이 계약 내용대로 완료되었음을 확인합니다."],
        sign="발주자",
        notes=["· 하자보수 기간과 담보 내용을 함께 적어 두면 분쟁을 줄일 수 있습니다."],
    ))
    add(dict(
        slug="defect-repair-request", name="하자보수요청서", subcat="영업·업무", kind="xlsx",
        sheet="하자보수",
        title="하 자 보 수 요 청 서", subtitle="DEFECT REPAIR REQUEST",
        note="시공·납품 후 하자가 생겼을 때 보수를 요청합니다. 하자 위치·내용·사진을 남깁니다.",
        info=[("요청일", 3), ("현장·납품처", 4), ("시공사", 4), ("담당자", 3), ("연락처", 3)],
        cols=[dict(h="하자 위치", w=18, a="left"), dict(h="하자 내용", w=34, a="left"),
              dict(h="발생 시기", w=12), dict(h="보수 희망일", w=13, fmt="yyyy-mm-dd"),
              dict(h="사진", w=8), dict(h="처리 상태", w=12)],
        rows=6, rowh=26, dv=[dict(col=5, list="접수,방문예정,보수완료,보류")],
        notes=["· 하자 사진은 날짜가 보이게 찍고, 보수 전·후 사진을 함께 남기세요.",
               "· 하자담보 기간이 지났는지 계약서를 먼저 확인하세요."],
        sign=["요청자                    (서명)          시공사 담당                    (서명)"],
    ))
    add(dict(
        slug="as-log", name="A/S 접수·처리대장", subcat="영업·업무", kind="xlsx",
        sheet="AS대장", orient="landscape",
        title="A / S 접 수 · 처 리 대 장", subtitle="AFTER-SALES SERVICE LOG",
        note="수리·교환 요청을 접수 순서대로 기록합니다. 처리 상태와 비용을 함께 관리합니다.",
        info=[("관리 기간", 4), ("담당", 3), ("제품", 3), ("작성자", 3)],
        cols=[dict(h="접수일", w=12, fmt="yyyy-mm-dd"), dict(h="접수번호", w=12),
              dict(h="고객", w=14, a="left"), dict(h="연락처", w=15),
              dict(h="제품·모델", w=18, a="left"), dict(h="증상", w=28, a="left"),
              dict(h="처리 내용", w=24, a="left"), dict(h="상태", w=10),
              dict(h="비용", w=10, fmt="#,##0")],
        rows=14, rowh=22, dv=[dict(col=7, list="접수,방문예정,수리중,완료,반송")],
        summary=[dict(label="처리 비용 합계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")])],
        notes=["· 무상 수리 기간인지 확인하고, 유상이면 견적 동의를 먼저 받으세요.",
               "· 같은 증상이 반복되면 제품·모델별로 모아 원인을 확인합니다."],
    ))
    add(dict(
        slug="claim-log", name="클레임 처리대장", subcat="영업·업무", kind="xlsx",
        sheet="클레임",
        title="클 레 임 처 리 대 장", subtitle="CLAIM LOG",
        note="고객 불만·클레임을 접수해 처리 결과까지 기록합니다. 담당자와 기한을 정해 둡니다.",
        info=[("기간", 4), ("담당 부서", 3), ("작성자", 3), ("처리 기준", 4)],
        cols=[dict(h="접수일", w=12, fmt="yyyy-mm-dd"), dict(h="고객", w=14, a="left"),
              dict(h="클레임 내용", w=32, a="left"), dict(h="원인", w=22, a="left"),
              dict(h="처리 방안", w=24, a="left"), dict(h="담당", w=10, a="left"),
              dict(h="완료일", w=12, fmt="yyyy-mm-dd"), dict(h="상태", w=9)],
        rows=12, rowh=24, dv=[dict(col=7, list="접수,처리중,완료,보류")],
        notes=["· 클레임은 접수 즉시 번호를 부여하고, 고객에게 처리 기한을 알려 주세요.",
               "· 반복되는 원인은 제품·공정 개선 목록으로 따로 정리합니다."],
    ))
    add(dict(
        slug="project-status", name="프로젝트 진행현황표", subcat="영업·업무", kind="xlsx",
        sheet="프로젝트현황", orient="landscape",
        title="프 로 젝 트 진 행 현 황 표", subtitle="PROJECT STATUS",
        note="여러 프로젝트의 일정·진행률·이슈를 한눈에 봅니다. 진행률과 지연 여부가 자동 표시됩니다.",
        info=[("기준일", 3), ("팀", 3), ("작성자", 3), ("프로젝트 수", 3)],
        cols=[dict(h="프로젝트", w=24, a="left"), dict(h="담당", w=10, a="left"),
              dict(h="시작일", w=12, fmt="yyyy-mm-dd"), dict(h="종료 예정", w=12, fmt="yyyy-mm-dd"),
              dict(h="진행률", w=9, fmt="0%"),
              dict(h="상태", w=10, f='=IF(E{r}>=1,"완료",IF(D{r}<TODAY(),"지연","진행중"))'),
              dict(h="이슈", w=28, a="left"), dict(h="다음 마일스톤", w=26, a="left")],
        rows=10, rowh=24,
        summary=[dict(label="평균 진행률", cells=[dict(col=4, f='=IF(COUNT(E{f}:E{l})=0,"",AVERAGE(E{f}:E{l}))', fmt="0%")])],
        notes=["· 종료 예정일이 지났는데 진행률이 100%가 아니면 '지연'으로 표시됩니다.",
               "· 이슈는 결정이 필요한 것만 적고, 해결책과 요청 사항을 함께 씁니다."],
    ))
    add(dict(
        slug="contract-review", name="계약검토서", subcat="영업·업무", kind="docx",
        title="계 약 검 토 서", subtitle="CONTRACT REVIEW",
        note="계약서를 검토한 결과를 정리합니다. 위험 조항과 수정 요청을 한 장에 모읍니다.",
        meta=[("계약명", "", "검토일", "20    .    .    ."), ("검토자", "", "계약 상대", "")],
        fields=[("계약 기간", "", "계약 금액", ""), ("지급 조건", "", "해지 조건", "")],
        sections=[dict(h="주요 조건", hint="업무 범위·대금·납기·지급 시점을 요약합니다.", lines=3),
                  dict(h="위험·주의 조항", hint="손해배상·비밀유지·경업금지·해지 조항을 확인합니다.", lines=4),
                  dict(h="수정 요청", hint="상대방에게 요청할 문구를 구체적으로 적습니다.", lines=3)],
        sign="검토자",
        notes=["· 금액이 크거나 책임 범위가 넓으면 변호사 검토를 권합니다.",
               "· 구두로 합의한 내용도 계약서에 반영되었는지 확인하세요."],
    ))
    add(dict(
        slug="education-log", name="교육일지", subcat="교육·안전", kind="xlsx",
        sheet="교육일지",
        title="교 육 일 지", subtitle="TRAINING LOG",
        note="사내 교육·안전교육을 실시하고 기록합니다. 참석자와 교육 내용, 이수 여부를 남깁니다.",
        info=[("교육일", 3), ("교육명", 4), ("강사", 3), ("장소", 3), ("교육 시간", 3)],
        cols=[dict(h="성명", w=13, a="left"), dict(h="부서", w=14, a="left"),
              dict(h="직위", w=9), dict(h="서명", w=12), dict(h="이수", w=8),
              dict(h="평가 점수", w=9, fmt="0"), dict(h="비고", w=20, a="left")],
        rows=10, rowh=22, dv=[dict(col=4, list="이수,미이수,보충")],
        summary=[dict(label="이수 인원", cells=[dict(col=4, f='=COUNTIF(E{f}:E{l},"이수")', fmt="0")])],
        notes=["· 산업안전보건법상 정기 안전보건교육은 교육일지·참석자 명단을 3년간 보관합니다.",
               "· 교육 자료와 사진을 함께 보관하면 실시 사실을 증명하기 쉽습니다."],
        sign=["강사                    (서명)          교육 담당                    (서명)"],
    ))
    add(dict(
        slug="lecture-evaluation", name="강의평가서", subcat="교육·안전", kind="xlsx",
        sheet="강의평가",
        title="강 의 평 가 서", subtitle="LECTURE EVALUATION",
        note="교육·강의 만족도를 평가합니다. 항목별 점수와 평균, 개선 의견을 받습니다.",
        info=[("교육명", 4), ("강사", 3), ("평가자", 3), ("일자", 3)],
        cols=[dict(h="평가 항목", w=28, a="left"), dict(h="배점", w=8, fmt="0"),
              dict(h="점수", w=8, fmt="0"), dict(h="의견", w=40, a="left")],
        rows=6, rowh=24,
        fixed=[("내용의 유익성", 20), ("설명의 명확성", 20), ("자료의 충실성", 20),
               ("시간 배분", 20), ("현업 적용 가능성", 20)],
        summary=[dict(label="총점", cells=[dict(col=2, f="=SUM(C{f}:C{l})", fmt="0")]),
                 dict(label="평균", cells=[dict(col=2, f='=IF(COUNT(C{f}:C{l})=0,"",AVERAGE(C{f}:C{l}))', fmt="0.0")])],
        notes=["· 점수는 배점 범위 안에서 매기고, 낮은 점수에는 이유를 적어 주세요."],
    ))
    add(dict(
        slug="training-request", name="교육신청서", subcat="교육·안전", kind="xlsx",
        sheet="교육신청",
        title="교 육 신 청 서", subtitle="TRAINING REQUEST",
        note="외부 교육·세미나·자격증 과정을 신청할 때 씁니다. 비용과 업무 공백을 함께 적습니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("신청일", 3),
              ("교육명", 4), ("교육 기관", 4), ("교육 기간", 4), ("비용", 3)],
        cols=[dict(h="교육 과정", w=26, a="left"), dict(h="기간", w=16, a="left"),
              dict(h="비용", w=12, fmt="#,##0"), dict(h="업무 대체", w=22, a="left"),
              dict(h="기대 효과", w=26, a="left")],
        rows=3, rowh=26,
        summary=[dict(label="교육비 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")])],
        notes=["· 회사 지원 규정(연간 한도·의무 근무 기간)을 먼저 확인하세요.",
               "· 교육 후 보고서·수료증을 제출하는 회사가 많습니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))

    # ============================================ 총무·시설
    add(dict(
        slug="visitor-log", name="방명록", subcat="총무·시설", kind="xlsx",
        sheet="방명록", orient="landscape",
        title="방 명 록", subtitle="VISITOR LOG",
        note="방문객을 기록하는 장부입니다. 방문 목적과 담당자, 출입·퇴실 시간을 남깁니다.",
        info=[("장소", 4), ("일자", 3), ("관리자", 3), ("페이지", 2)],
        cols=[dict(h="시간", w=8), dict(h="성명", w=14, a="left"), dict(h="소속", w=18, a="left"),
              dict(h="연락처", w=15), dict(h="방문 목적", w=24, a="left"),
              dict(h="담당자", w=12, a="left"), dict(h="출입증", w=9),
              dict(h="퇴실 시간", w=10), dict(h="비고", w=14, a="left")],
        rows=16, rowh=21, dv=[dict(col=6, list="발급,미발급")],
        notes=["· 방문객 개인정보는 방문 목적 범위에서만 쓰고, 보관 기간이 지나면 파기하세요.",
               "· 출입증을 받은 방문객은 퇴실 때 반납받습니다."],
    ))
    add(dict(
        slug="vehicle-log", name="차량운행일지", subcat="총무·시설", kind="xlsx",
        sheet="차량운행",
        title="차 량 운 행 일 지", subtitle="VEHICLE LOG",
        note="업무 차량의 운행 거리·주유·비용을 기록합니다. 주행거리와 연비가 자동 계산됩니다.",
        info=[("차량번호", 3), ("운전자", 3), ("기간", 4), ("시작 거리", 4)],
        cols=[dict(h="일자", w=12, fmt="yyyy-mm-dd"), dict(h="출발", w=14, a="left"),
              dict(h="도착", w=14, a="left"), dict(h="목적", w=22, a="left"),
              dict(h="주행 전", w=11, fmt="#,##0"), dict(h="주행 후", w=11, fmt="#,##0"),
              dict(h="거리", w=9, fmt="#,##0", f='=IF(OR(E{r}="",F{r}=""),"",F{r}-E{r})'),
              dict(h="주유량", w=9, fmt="0.0"), dict(h="주유비", w=11, fmt="#,##0")],
        rows=12, rowh=21,
        summary=[dict(label="총 주행거리", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 dict(label="총 주유비", cells=[dict(col=8, f="=SUM(I{f}:I{l})")])],
        notes=["· 주행 전·후 계기판 숫자를 적으면 거리가 자동 계산됩니다.",
               "· 사고·과속이 있으면 비고에 따로 적고 보고하세요."],
        sign=["운전자                    (서명)          차량 담당                    (서명)"],
    ))
    add(dict(
        slug="supply-issue-log", name="물품불출대장", subcat="총무·시설", kind="xlsx",
        sheet="물품불출",
        title="물 품 불 출 대 장", subtitle="SUPPLY ISSUE LOG",
        note="사무용품·소모품을 꺼내 줄 때 기록합니다. 누가 얼마나 쓰는지 확인할 수 있습니다.",
        info=[("창고·보관처", 4), ("기간", 4), ("관리자", 3), ("담당 부서", 3)],
        cols=[dict(h="일자", w=12, fmt="yyyy-mm-dd"), dict(h="품명", w=22, a="left"),
              dict(h="규격", w=14, a="left"), dict(h="요청 수량", w=9, fmt="0.##"),
              dict(h="불출 수량", w=9, fmt="0.##"),
              dict(h="잔여", w=9, fmt="0.##", f='=IF(OR(D{r}="",E{r}=""),"",D{r}-E{r})'),
              dict(h="수령자", w=12, a="left"), dict(h="부서", w=14, a="left"),
              dict(h="비고", w=14, a="left")],
        rows=14, rowh=21,
        notes=["· 재고가 기준 이하로 떨어지면 발주 요청을 올리세요.",
               "· 고가 비품은 자산관리대장에 따로 등록합니다."],
    ))
    add(dict(
        slug="key-log", name="열쇠수령대장", subcat="총무·시설", kind="xlsx",
        sheet="열쇠대장",
        title="열 쇠 수 령 대 장", subtitle="KEY REGISTER",
        note="사무실·창고 열쇠를 빌려주고 반납받은 기록을 남깁니다. 분실 시 책임 소재를 확인할 수 있습니다.",
        info=[("관리 부서", 4), ("관리자", 3), ("기준일", 3), ("보관 장소", 4)],
        cols=[dict(h="열쇠 번호", w=12), dict(h="사용 장소", w=22, a="left"),
              dict(h="수령자", w=14, a="left"), dict(h="수령일", w=12, fmt="yyyy-mm-dd"),
              dict(h="반납일", w=12, fmt="yyyy-mm-dd"), dict(h="서명", w=12),
              dict(h="비고", w=20, a="left")],
        rows=12, rowh=22,
        notes=["· 열쇠 번호와 사용 장소를 미리 정해 두면 분실 시 확인이 쉽습니다.",
               "· 퇴사·부서 이동 때 열쇠 반납을 확인하세요."],
    ))
    add(dict(
        slug="safety-check-log", name="사무실 안전점검일지", subcat="총무·시설", kind="xlsx",
        sheet="안전점검",
        title="사 무 실 안 전 점 검 일 지", subtitle="WORKPLACE SAFETY CHECK",
        note="매일·매주 사무실 안전 상태를 점검합니다. 위험 요소와 조치 결과를 남깁니다.",
        info=[("점검일", 3), ("점검자", 3), ("점검 구역", 4), ("날씨·특이사항", 4)],
        cols=[dict(h="점검 항목", w=30, a="left"), dict(h="결과", w=10),
              dict(h="조치 필요", w=12), dict(h="조치 내용", w=30, a="left"),
              dict(h="완료일", w=12, fmt="yyyy-mm-dd")],
        rows=9, rowh=23,
        fixed=["전기 콘센트·멀티탭", "통로·비상구 적재물", "소화기 위치·압력", "창문·문 잠금", "바닥 미끄럼·전선 정리",
               "정수기·커피머신 전원", "비상연락망 게시", "CCTV·출입문 작동", "기타 위험 요소"],
        dv=[dict(col=1, list="양호,주의,불량")],
        notes=["· '주의·불량'은 조치 담당자와 기한을 정해 바로 처리합니다.",
               "· 5인 이상 사업장은 산업안전보건법에 따른 안전보건 관리가 필요합니다."],
        sign=["점검자                    (서명)          관리 책임자                    (서명)"],
    ))
    add(dict(
        slug="fire-check-log", name="소방시설 점검일지", subcat="총무·시설", kind="xlsx",
        sheet="소방점검",
        title="소 방 시 설 점 검 일 지", subtitle="FIRE EQUIPMENT CHECK",
        note="소화기·감지기 등 소방시설을 자체 점검한 기록입니다. 점검일과 이상 유무를 남깁니다.",
        info=[("건물명", 4), ("점검일", 3), ("점검자", 3), ("관리자", 3)],
        cols=[dict(h="설비", w=22, a="left"), dict(h="설치 위치", w=24, a="left"),
              dict(h="점검 내용", w=28, a="left"), dict(h="결과", w=10),
              dict(h="조치", w=24, a="left"), dict(h="다음 점검일", w=13, fmt="yyyy-mm-dd")],
        rows=8, rowh=23,
        fixed=["소화기", "옥내소화전", "자동화재탐지설비", "비상방송설비", "유도등·비상조명", "피난기구", "방화문", "소방펌프"],
        dv=[dict(col=3, list="정상,이상,교체필요")],
        notes=["· 소방시설 자체점검은 연 1회 이상 실시하고 결과를 소방서에 제출해야 합니다(대상 건물).",
               "· 점검일지와 사진은 2년간 보관하는 것이 좋습니다."],
        sign=["점검자                    (서명)          관리 책임자                    (서명)"],
    ))
    add(dict(
        slug="supply-purchase-request", name="비품관리대장", subcat="총무·시설", kind="xlsx",
        sheet="비품대장",
        title="비 품 관 리 대 장", subtitle="OFFICE EQUIPMENT LEDGER",
        note="책상·컴퓨터·프린터 등 비품의 구입·배치·폐기를 관리합니다. 담당자와 상태를 적습니다.",
        info=[("부서", 3), ("기준일", 3), ("관리자", 3), ("위치", 4)],
        cols=[dict(h="관리번호", w=12), dict(h="품명", w=22, a="left"), dict(h="규격·모델", w=16, a="left"),
              dict(h="구입일", w=12, fmt="yyyy-mm-dd"), dict(h="수량", w=7, fmt="0"),
              dict(h="구입가", w=11, fmt="#,##0"), dict(h="사용자", w=12, a="left"),
              dict(h="상태", w=10), dict(h="비고", w=16, a="left")],
        rows=14, rowh=21, dv=[dict(col=7, list="사용중,수리중,보관,폐기")],
        summary=[dict(label="구입가 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")])],
        notes=["· 관리번호를 라벨로 붙여 두면 실사와 수리가 쉽습니다.",
               "· 고가 비품은 자산관리대장과 함께 관리하세요."],
    ))
    add(dict(
        slug="external-work-request", name="외근신청서", subcat="총무·시설", kind="xlsx",
        sheet="외근신청",
        title="외 근 신 청 서", subtitle="OUTSIDE WORK REQUEST",
        note="사무실 밖에서 업무를 볼 때 미리 신청합니다. 방문처와 연락 가능한 곳을 적습니다.",
        info=[("소속", 3), ("직위", 2), ("성명", 2), ("신청일", 3)],
        cols=[dict(h="일자", w=12, fmt="yyyy-mm-dd"), dict(h="출발", w=8), dict(h="복귀", w=8),
              dict(h="방문처", w=22, a="left"), dict(h="업무 내용", w=30, a="left"),
              dict(h="연락처", w=15), dict(h="교통비", w=10, fmt="#,##0")],
        rows=4, rowh=22,
        summary=[dict(label="교통비 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")])],
        notes=["· 외근 중에는 회사 연락이 닿도록 휴대전화를 켜 두세요.",
               "· 교통비는 영수증을 붙여 정산합니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))

    # ============================================ 병원 다녀온 뒤 회사에 내는 서류
    add(dict(
        slug="sick-leave-request", name="병가 신청서", subcat="인사·총무", kind="xlsx",
        sheet="병가신청",
        title="병 가 신 청 서", subtitle="SICK LEAVE REQUEST",
        note="병원 진료·입원으로 쉬어야 할 때 냅니다. 진단서 제출 여부와 복귀 예정일을 함께 적습니다.",
        info=[("소속", 4), ("직위", 3), ("성명", 3), ("사번", 2), ("신청일", 3)],
        cols=[
            dict(h="구분", w=12, a="center"),
            dict(h="시작일", w=14, a="center", fmt="yyyy-mm-dd"),
            dict(h="종료일", w=14, a="center", fmt="yyyy-mm-dd"),
            dict(h="일수", w=8, a="center", fmt="0.0",
                 f='=IF(OR(B{r}="",C{r}=""),"",C{r}-B{r}+1)'),
            dict(h="진료과", w=14, a="left"), dict(h="병명(진단명)", w=20, a="left"),
            dict(h="진단서", w=10, a="center"), dict(h="비고", w=24, a="left"),
        ],
        rows=3,
        summary=[dict(label="병가 일수 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.0")])],
        dv=[dict(col=0, list="병가,병가연장,입원,공상", title="구분"),
            dict(col=6, list="제출,미제출,해당없음", title="진단서 제출")],
        notes=["· 진단서가 있으면 병원에서 발급받은 원본을 함께 내고 '제출'로 표시하세요.",
               "· 병가 일수·유급 여부는 회사 취업규칙과 근로기준법을 먼저 확인하세요.",
               "· 진단서는 「의료법 시행규칙」 별지 제5호의2서식이 표준입니다(서식왕에서 바로 받을 수 있어요)."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="medical-cert-submit", name="진단서 제출 확인서", subcat="인사·총무", kind="docx",
        title="진 단 서 제 출 확 인 서", subtitle="MEDICAL CERTIFICATE SUBMISSION",
        note="병가·휴직 때 회사에 낸 진단서를 확인받아 두는 서류입니다. 원본 보관과 반환 여부를 남깁니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("제출일", "20    .    .    .", "", "")],
        fields=[("진단서 종류", "진단서 · 상해진단서 · 소견서", "발급일", ""),
                ("발급 병원", "", "진료 기간", "")],
        sections=[dict(h="제출 사유", hint="병가·휴직·업무 복귀 판단 등 회사가 요구한 사유를 적습니다.", lines=2),
                  dict(h="회사 확인 사항", hint="진단서 원본을 받았는지, 개인정보 열람 범위에 동의했는지 적습니다.", lines=2)],
        paras=["위 진단서를 제출하였음을 확인합니다.",
               "진단서 원본은  확인 후 반환  ·  회사 보관  (해당란에 표시)"],
        sign="제출인",
        notes=["· 회사는 진단서 원본을 보관할 때 개인정보 보호를 위해 열람 범위와 보관 기간을 정해 두세요.",
               "· 진단서는 병원에서만 발급할 수 있어 대리 발급이 제한됩니다."],
    ))
    return S


BUILDERS = {"xlsx": build_sheet, "docx": build_doc}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    S = specs()
    if args.list:
        for s in S:
            print(f"{s['slug']:28s} {s['name'][:20]:22s} {s['subcat']:8s} {s['kind']}")
        print(f"{len(S)}종")
        return 0

    os.makedirs(OUT, exist_ok=True)
    entries = []
    for s in S:
        if args.only and args.only not in (s["slug"], s["name"]):
            continue
        ext = "xlsx" if s["kind"] == "xlsx" else "docx"
        fname = f"{s['slug']}.{ext}"
        path = os.path.join(OUT, fname)
        # 기준표가 있는 서식은 VLOOKUP 범위를 실제 행으로 채웁니다
        BUILDERS[s["kind"]](s, path)
        entries.append(civil_entry(s, fname, path))
        print(f"{os.path.getsize(path):8,d}  forms/civil/{fname}")

    if not args.only:
        json.dump(entries, open(os.path.join(ROOT, "data/civil.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print(f"{len(entries)}종 생성")
    return 0


def civil_entry(s, fname, path):
    name = s["name"]
    kw = [w for w in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(w) >= 2]
    kw += {"인사·총무": ["인사", "총무", "직장"], "회계·경리": ["회계", "경리", "정산"],
           "영업·업무": ["영업", "업무", "보고"], "총무·시설": ["총무", "시설", "관리"],
           "교육·안전": ["교육", "안전"], "생활": ["생활", "가계"]}.get(s["subcat"], [])
    return {
        "id": "civil-" + s["slug"],
        "name": name,
        "cat": "민간·회사",
        "subcat": s["subcat"],
        "agency": "서식왕 자체 양식",
        "source": "서식왕 (직접 제작)",
        "basis": "법정 서식 아님 · 회사·직장 관용 양식",
        "kw": list(dict.fromkeys(kw))[:8],
        "note": s.get("note"),
        "formats": [{"type": s["kind"], "url": f"forms/civil/{fname}",
                     "size": os.path.getsize(path),
                     "filename": fname,
                     "label": "엑셀" if s["kind"] == "xlsx" else "워드"}],
        "type": "civil",
    }


if __name__ == "__main__":
    sys.exit(main())
