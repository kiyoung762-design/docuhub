#!/usr/bin/env python3
"""경리부 서식(회사 회계·세무·자금)을 그리는 공통 도구.

tools/build_civil.py 의 화면 규격(A4·맑은 고딕·머리글 음영·인쇄영역)을 그대로 잇되,
경리 실무에 필요한 것만 더했습니다.

· 여러 시트를 한 파일에 (일계표 → 월계표, 일보 → 주보 → 월보)
· 위쪽 '전일 이월 / 기준일 / 요율' 입력 줄을 수식에서 {ref:이름} 으로 참조
· 잔액 = 이월 + 누적입금 − 누적출금 (빈 줄이 있어도 이어짐)
· 표준 계정과목 시트 + 계정과목 드롭다운(직접 입력도 허용)
· 차변/대변 합계가 맞는지 스스로 표시하는 검산 줄

법정 서식이 아니라 서식왕이 직접 설계한 참고용 양식입니다. 다른 서식 사이트의
파일을 쓰지 않았고, 표 구성은 회계 실무 관행을 바탕으로 새로 짰습니다.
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
from openpyxl.styles import Border, Side  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/kyungri")

THIN = Side(style="thin", color="B6BECF")
MONEY = "#,##0"
DATE = "yyyy-mm-dd"
PCT = "0.0%"

# ---------------------------------------------------------------- 표준 계정과목
# 일반기업회계기준에서 회사(중소기업)가 실제로 쓰는 계정만 추렸습니다.
# (구분, 계정과목, 주로 쓰는 곳)
ACCOUNTS = [
    ("자산", "현금", "손에 있는 돈. 시재표와 맞춥니다"),
    ("자산", "소액현금", "비상금·소액 지출용 현금"),
    ("자산", "보통예금", "입출금이 자유로운 통장"),
    ("자산", "당좌예금", "수표를 발행하는 계좌"),
    ("자산", "정기예금", "만기가 정해진 예금"),
    ("자산", "외상매출금", "물건·용역을 주고 아직 못 받은 돈"),
    ("자산", "받을어음", "어음으로 받은 매출채권"),
    ("자산", "단기대여금", "1년 안에 돌려받을 대여금"),
    ("자산", "가지급금", "용도만 정하고 먼저 준 돈(정산 필요)"),
    ("자산", "부가세대급금", "매입세액 중 아직 공제 못 한 금액"),
    ("자산", "선급금", "먼저 준 대금(물건은 나중에)"),
    ("자산", "선급비용", "이번 달에 냈지만 다음 기간 비용"),
    ("자산", "선급법인세", "중간예납한 법인세"),
    ("자산", "상품", "사서 그대로 파는 물건"),
    ("자산", "제품", "만들어서 파는 물건"),
    ("자산", "원재료", "제품을 만드는 재료"),
    ("자산", "부재료", "포장·보조 재료"),
    ("자산", "미착품", "사고는 샀는데 아직 안 온 물건"),
    ("자산", "소모품", "쓰다 보면 없어지는 물품 재고"),
    ("자산", "비품", "1년 넘게 쓰는 사무기기·가구"),
    ("자산", "감가상각누계액", "비품·건물의 상각 누계(차감 표시)"),
    ("자산", "임차보증금", "사무실·창고 보증금"),
    ("자산", "전신전화보증금", "통신 가입 보증금"),
    ("자산", "건설중인자산", "만드는 중인 공장·건물"),
    ("자산", "토지", "땅"),
    ("자산", "건물", "건물 본체"),
    ("자산", "구축물", "담장·주차장 등"),
    ("자산", "기계장치", "생산 설비"),
    ("자산", "차량운반구", "업무용 차량"),
    ("자산", "공구와기구", "공구·측정기구"),
    ("부채", "외상매입금", "물건을 받고 아직 안 준 돈"),
    ("부채", "지급어음", "어음으로 준 매입채무"),
    ("부채", "단기차입금", "1년 안에 갚을 차입금"),
    ("부채", "가수금", "임시로 받은 돈(정리 필요)"),
    ("부채", "부가세예수금", "매출세액 중 아직 납부 전 금액"),
    ("부채", "선수금", "먼저 받은 대금(물건은 나중에)"),
    ("부채", "선수수익", "다음 기간 몫으로 받은 돈"),
    ("부채", "미지급금", "받고도 아직 안 준 돈"),
    ("부채", "미지급비용", "이번 달에 발생했지만 다음에 낼 비용"),
    ("부채", "미지급법인세", "결산 후 낼 법인세"),
    ("부채", "예수금", "급여에서 뗀 원천세·4대보험(납부 전)"),
    ("부채", "퇴직급여충당부채", "퇴직금 지급 재원(DB형)"),
    ("부채", "장기차입금", "1년 넘게 갚는 차입금"),
    ("부채", "임대보증금", "세입자에게 받은 보증금"),
    ("자본", "자본금", "주주가 낸 돈"),
    ("자본", "자본잉여금", "주식발행초과금 등"),
    ("자본", "이익잉여금", "쌓인 이익"),
    ("자본", "당기순이익", "이번 기간 이익"),
    ("수익", "매출", "상품·제품·용역 판매"),
    ("수익", "상품매출", "상품 판매"),
    ("수익", "제품매출", "제품 판매"),
    ("수익", "공사수익", "공사 도급 수익"),
    ("수익", "용역매출", "서비스 제공 수익"),
    ("수익", "임대료", "부동산·장비 임대수입"),
    ("수익", "이자수익", "예금 이자"),
    ("수익", "수입수수료", "중개·대행 수수료"),
    ("수익", "잡이익", "그 밖의 소소한 이익"),
    ("수익", "유형자산처분이익", "비품·차량을 비싸게 팔았을 때"),
    ("수익", "외환차익", "환율 변동 이익"),
    ("비용", "상품매입", "판매할 상품 매입"),
    ("비용", "원재료매입", "재료 매입"),
    ("비용", "부재료매입", "부재료 매입"),
    ("비용", "외주가공비", "외주 가공·도급비"),
    ("비용", "노무비", "생산직 인건비"),
    ("비용", "급여", "사무직 급여"),
    ("비용", "상여금", "상여·성과급"),
    ("비용", "퇴직급여", "퇴직급여 전입액"),
    ("비용", "잡급", "일용·임시 인건비"),
    ("비용", "복리후생비", "식대·간식·건강검진"),
    ("비용", "여비교통비", "출장·시내 교통비"),
    ("비용", "접대비", "거래처 접대·경조사비"),
    ("비용", "통신비", "전화·인터넷·휴대폰"),
    ("비용", "수도광열비", "수도·가스"),
    ("비용", "전력비", "전기료"),
    ("비용", "임차료", "사무실·창고 월세"),
    ("비용", "보험료", "화재·차량·배상책임 보험"),
    ("비용", "세금과공과", "재산세·등록세 등 세금"),
    ("비용", "감가상각비", "비품·건물 상각"),
    ("비용", "지급수수료", "세무·법무·전문가 수수료"),
    ("비용", "수수료비용", "카드·은행·송금 수수료"),
    ("비용", "광고선전비", "광고·홍보·전시"),
    ("비용", "판매촉진비", "판촉물·사은품"),
    ("비용", "운반비", "택배·화물 운송"),
    ("비용", "차량유지비", "주유·정비·통행료"),
    ("비용", "소모품비", "사무용품 등 소모품"),
    ("비용", "도서인쇄비", "책·인쇄물"),
    ("비용", "회의비", "회의 다과·장소"),
    ("비용", "교육훈련비", "직원 교육"),
    ("비용", "포장비", "포장재"),
    ("비용", "견본비", "견본품 제작"),
    ("비용", "대손상각비", "못 받은 외상매출금 정리"),
    ("비용", "잡비", "분류하기 어려운 소액 지출"),
    ("비용", "잡손실", "그 밖의 손실"),
    ("비용", "이자비용", "차입금 이자"),
    ("비용", "유형자산처분손실", "자산을 싸게 팔았을 때"),
    ("비용", "외환차손", "환율 변동 손실"),
    ("비용", "법인세비용", "법인세·주민세"),
]

ACCOUNT_RANGE = "계정과목!$B$3:$B$%d" % (2 + len(ACCOUNTS))


def accounts_sheet(wb):
    ws = wb.create_sheet("계정과목")
    page_setup(ws, "portrait")
    ws.sheet_view.showGridLines = False
    for i, w in enumerate([10, 18, 44]):
        ws.column_dimensions[L(i)].width = w
    put(ws, "A1:C1", "표준 계정과목 (참고)", f=font(15, True), a=align(), merge_to="C1")
    ws.row_dimensions[1].height = 30
    for i, h in enumerate(["구분", "계정과목", "주로 쓰는 곳"]):
        put(ws, f"{L(i)}2", h, f=font(9.5, True), a=align(), border=INNER, fill=FILL_HEAD)
    r = 3
    for gubun, name, desc in ACCOUNTS:
        put(ws, f"A{r}", gubun, f=font(9.3), a=align(), border=INNER)
        put(ws, f"B{r}", name, f=font(9.6, True), a=align("left"), border=INNER)
        put(ws, f"C{r}", desc, f=font(9, False, GRAY), a=align("left"), border=INNER)
        r += 1
    note = ("· 회사마다 계정 체계가 다를 수 있습니다. 세무조정·결산 편의를 위해 한 번 정한 이름은 그대로 쓰는 것이 좋습니다.\n"
            "· 계정과목 칸에는 목록에 없는 계정도 직접 적을 수 있습니다(드롭다운은 참고용).")
    put(ws, f"A{r+1}:C{r+1}", note, f=font(8.5, False, GRAY), a=align("left", "top"), merge_to=f"C{r+1}")
    ws.row_dimensions[r + 1].height = 32
    ws.print_area = f"A1:C{r+1}"
    return ws


def _info(ws, r, pairs, n):
    """라벨·값 쌍을 한 줄에 두 쌍씩. 라벨은 두 칸을 합쳐 잘리지 않게 합니다.

    경리 장부는 첫 열(일자)이 좀아 build_civil._info 를 그대로 쓰면 라벨이 잘립니다.
    """
    if not pairs:
        return r
    per = 1 if n < 5 else 2
    base, rem = divmod(n, per)
    widths = [base + (1 if i < rem else 0) for i in range(per)]
    x = 0
    for i, item in enumerate(pairs):
        label = item[0] if isinstance(item, (list, tuple)) else item
        k = i % per
        if k == 0:
            x = 0
        w = widths[k]
        lw = 2 if w >= 4 else 1
        put(ws, f"{L(x)}{r}", label, f=font(9, True, GRAY), a=align("center"), border=INNER,
            fill=FILL_BAND, merge_to=(f"{L(x + lw - 1)}{r}" if lw > 1 else None))
        vx = x + lw
        if vx <= x + w - 1:
            put(ws, f"{L(vx)}{r}", None, f=font(10), a=align("left"), border=INNER,
                merge_to=(f"{L(x + w - 1)}{r}" if x + w - 1 > vx else None))
        x += w
        ws.row_dimensions[r].height = 24
        if k == per - 1 or i == len(pairs) - 1:
            r += 1
    return r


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
    head_h = s.get("headh", 32)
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
            merge_to=(f"{L(top - 1)}{r}" if top > 1 else None))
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


def render_sheet(ws, s, refs=None):
    refs = dict(refs or {})
    cols = s["cols"]
    n = len(cols)
    for i, c in enumerate(cols):
        ws.column_dimensions[L(i)].width = c["w"]
    page_setup(ws, s.get("orient", "portrait"))
    ws.sheet_view.showGridLines = False
    ws.oddFooter.right.text = "서식왕 경리부 양식 · 법정 서식 아님"
    ws.oddFooter.right.size = 8
    ws.oddFooter.right.color = GRAY
    ws.print_options.horizontalCentered = True
    r = bc._title(ws, 1, s, n)
    if s.get("info"):
        r = _info(ws, r, s["info"], n) + 1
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
    return {"first": first, "last": last, "end": r}


def build_book(spec, path):
    wb = Workbook()
    wb.remove(wb.active)
    sheets = spec["sheets"]
    ws_list = []
    for sh in sheets:
        ws = wb.create_sheet(sh.get("name", spec["name"])[:31])
        ws_list.append(ws)
    if spec.get("accounts", True):
        accounts_sheet(wb)
    order = spec.get("render_order") or list(range(len(sheets)))
    layout = {}
    refs = {}
    for idx in order:
        merged = dict(spec.get("base", {}))
        merged.update(sheets[idx])
        merged.setdefault("name", sheets[idx].get("name", spec["name"]))
        merged.setdefault("title", spec["title"])
        ws = ws_list[idx]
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
    wb.properties.creator = "서식왕 (직접 제작한 경리부 양식)"
    wb.properties.description = "법정 서식이 아닌 참고용 양식입니다."
    wb.save(path)
    return layout


# ---------------------------------------------------------------- DOCX
def _doc_table(doc, spec):
    """head·widths·rows·fixed(첫 열에 미리 적는 항목)를 받는 표."""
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
        formats.append({"type": ext, "url": "forms/kyungri/" + name,
                        "size": os.path.getsize(os.path.join(OUT, name)),
                        "filename": name, "label": label})
    return {
        "id": "kyungri-" + spec["slug"],
        "name": spec["name"],
        "cat": spec.get("cat", "회사·경리"),
        "subcat": spec["subcat"],
        "agency": "서식왕 자체 양식 · 경리부",
        "source": "서식왕 (직접 제작)",
        "basis": spec.get("basis", "법정 서식 아님 · 회사 회계·경리 실무 관용 양식"),
        "kw": spec.get("kw", []),
        "note": spec["note"],
        "formats": formats,
        "type": "civil",
    }
