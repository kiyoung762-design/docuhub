#!/usr/bin/env python3
"""자유 양식 8종(견적서·거래명세표·내용증명·위임장·재직증명서·사직서·사업계획서·차용증)을
실무에서 바로 쓰는 수준으로 다시 만듭니다. 파일 이름은 그대로입니다.

    python3 tools/premium_free.py            # 9개 파일(견적서 2종 포함) 다시 만들기
    python3 tools/premium_free.py --only 차용증

build_forms.py 의 그리기 도구를 그대로 쓰되, 문서 구성은 업무 실무 순서
(문서번호 → 제목 → 당사자 → 항목표 → 금액·조건 → 서명 → 작성요령)로 다시 짰습니다.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_forms import (  # noqa: E402
    BORDER, FILL_BAND, FILL_HEAD, FILL_TOTAL, GRAY, align, font, page_setup, put,
    new_doc, para, doc_title, heading, write_lines, section_note, sign_block,
    kv_table, field_table, group_table, _border, _cell_text, configure_table,
)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Border, Side  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms")

MED = Side(style="medium", color="3F4A5F")
BOX = Border(left=Side(style="thin", color="9AA3B5"), right=Side(style="thin", color="9AA3B5"),
             top=Side(style="thin", color="9AA3B5"), bottom=Side(style="thin", color="9AA3B5"))


def L(i):
    return chr(65 + i) if i < 26 else "A" + chr(65 + i - 26)


# ------------------------------------------------------------------ xlsx 공통
def sheet(n, orient="portrait", widths=None):
    wb = Workbook()
    ws = wb.active
    page_setup(ws, orient)
    for i, w in enumerate(widths or []):
        ws.column_dimensions[L(i)].width = w
    return ws


def topbar(ws, n, left, code, keep):
    put(ws, f"A1:{L(n - 3)}1", left, f=font(9, True, "1B2333"), a=align("left"),
        merge_to=f"{L(n - 3)}1")
    put(ws, f"{L(n - 2)}1:{L(n - 1)}1", f"문서번호 {code}-20-  · 보존 {keep}",
        f=font(8, False, GRAY), a=align("right"), merge_to=f"{L(n - 1)}1")
    ws.row_dimensions[1].height = 18


def title(ws, r, n, text, sub, note=None):
    put(ws, f"A{r}:{L(n - 1)}{r}", text, f=font(22, True), a=align(), merge_to=f"{L(n - 1)}{r}")
    ws.row_dimensions[r].height = 40
    put(ws, f"A{r + 1}:{L(n - 1)}{r + 1}", sub, f=font(8.5, False, GRAY, italic=True),
        a=align(), merge_to=f"{L(n - 1)}{r + 1}")
    ws.row_dimensions[r + 1].height = 15
    if note:
        put(ws, f"A{r + 2}:{L(n - 1)}{r + 2}", note, f=font(8.3, False, "6B7488"),
            a=align(), merge_to=f"{L(n - 1)}{r + 2}")
        ws.row_dimensions[r + 2].height = 16
    put(ws, f"A{r + 3}:{L(n - 1)}{r + 3}", None,
        border=Border(bottom=Side(style="medium", color="3F4A5F")), merge_to=f"{L(n - 1)}{r + 3}")
    ws.row_dimensions[r + 3].height = 9
    return r + 4


def pairs(ws, r, n, items, h=22):
    """라벨·값 쌍. 한 줄에 두 쌍(폭이 넓으면)."""
    per = 2 if n >= 8 else 1
    chunk = -(-n // per)          # 올림: 라벨 칸이 좁아 줄바꿈되는 것을 막습니다
    for i, item in enumerate(items):
        label, value = (item if isinstance(item, (list, tuple)) else (item, None))
        k = i % per
        x = k * chunk
        put(ws, f"{L(x)}{r}", label, f=font(9, True, GRAY), a=align("left"), border=BOX,
            fill=FILL_BAND)
        put(ws, f"{L(x + 1)}{r}", value, f=font(9.6), a=align("left"), border=BOX,
            merge_to=f"{L(min(n - 1, x + chunk - 1))}{r}")
        ws.row_dimensions[r].height = h
        if k == per - 1 or i == len(items) - 1:
            r += 1
    return r


def block(ws, r, n, lines, fill=None, size=9.6, h=None, bold=False, a="left"):
    """여러 줄 글(안내·조건·서명)을 한 칸에 넣습니다."""
    text = "\n".join(lines) if isinstance(lines, (list, tuple)) else lines
    put(ws, f"A{r}:{L(n - 1)}{r}", text, f=font(size, bold), a=align(a, "center"),
        border=BOX, fill=fill, merge_to=f"{L(n - 1)}{r}")
    ws.row_dimensions[r].height = h or (13.5 * (len(text.split("\n"))) + 8)
    return r + 1


def thead(ws, r, cols):
    for i, c in enumerate(cols):
        put(ws, f"{L(i)}{r}", c["h"], f=font(9.2, True), a=align(), border=BOX, fill=FILL_HEAD)
    ws.row_dimensions[r].height = 26
    return r + 1


def tbody(ws, r, cols, nrows, rowh=22, first_fixed=None):
    first = r
    for k in range(nrows):
        rr = first + k
        for i, c in enumerate(cols):
            cell = ws[f"{L(i)}{rr}"]
            cell.value = None
            if c.get("f"):
                cell.value = c["f"].replace("{r}", str(rr)).replace("{s}", str(first))
            cell.font = font(c.get("size", 9.6))
            cell.alignment = align(c.get("a", "center"), "center", True)
            cell.border = BOX
            if c.get("fmt"):
                cell.number_format = c["fmt"]
            if k % 2 == 1:
                cell.fill = FILL_BAND
        if k == 0 and first_fixed:
            ws.cell(row=rr, column=1).value = first_fixed
        ws.row_dimensions[rr].height = rowh
    return first, first + nrows - 1, first + nrows


def total_row(ws, r, n, label_end, label, value, fmt="#,##0", fill=FILL_TOTAL,
              bold=True, size=10.5, value_col=None):
    """label_end: 라벨이 끝나는 열(0부터), value: 금액이 들어갈 열(기본: 오른쪽 끝)."""
    vc = n - 1 if value_col is None else value_col
    put(ws, f"A{r}:{L(label_end)}{r}", label, f=font(9.8, bold), a=align("right"),
        border=BOX, fill=fill, merge_to=f"{L(label_end)}{r}")
    for i in range(label_end + 1, n):
        if i != vc:
            put(ws, f"{L(i)}{r}", None, border=BOX, fill=fill)
    cell = ws[f"{L(vc)}{r}"]
    cell.value = value
    cell.font = font(size, bold)
    cell.alignment = align("right")
    cell.border = BOX
    cell.fill = fill
    cell.number_format = fmt
    ws.row_dimensions[r].height = 23
    return r + 1


def notes(ws, r, n, guide, cautions):
    if guide:
        put(ws, f"A{r}:{L(n - 1)}{r}", "작 성 요 령", f=font(8.6, True, "3F4A5F"),
            a=align("left"), fill=FILL_BAND, border=BORDER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 17
        r += 1
        r = block(ws, r, n, [f"{i + 1}. {g}" for i, g in enumerate(guide)], size=8.4, h=12.6 * len(guide) + 8)
    if cautions:
        put(ws, f"A{r}:{L(n - 1)}{r}", "유 의 사 항", f=font(8.6, True, "3F4A5F"),
            a=align("left"), fill=FILL_BAND, border=BORDER, merge_to=f"{L(n - 1)}{r}")
        ws.row_dimensions[r].height = 17
        r += 1
        r = block(ws, r, n, cautions, size=8.4, h=12.6 * len(cautions) + 8)
    return r


def finish(ws, n, name, path, r):
    ws.sheet_view.showGridLines = False
    ws.print_area = f"A1:{L(n - 1)}{max(r, 1)}"
    ws.oddFooter.left.text = name
    ws.oddFooter.left.size = 7.5
    ws.oddFooter.left.color = GRAY
    ws.oddFooter.center.text = "- &P / &N -"
    ws.oddFooter.center.size = 7.5
    ws.oddFooter.right.text = "서식왕 자유 양식 · 법정 서식 아님"
    ws.oddFooter.right.size = 7.5
    ws.oddFooter.right.color = GRAY
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_options.horizontalCentered = True
    ws.parent.properties.title = name
    ws.parent.properties.creator = "서식왕 (직접 제작한 자유 양식)"
    ws.parent.save(path)
    return path


# ------------------------------------------------------------------ 견적서 (기본형)
def build_quote(path):
    cols = [
        dict(h="번호", w=10), dict(h="품목", w=24, a="left"), dict(h="규격·모델", w=17, a="left"),
        dict(h="단위", w=7), dict(h="수량", w=8, fmt="#,##0"),
        dict(h="단가", w=13, fmt="#,##0"),
        dict(h="공급가액", w=13, fmt="#,##0", f='=IF(OR(E{r}="",F{r}=""),"",E{r}*F{r})'),
        dict(h="세액", w=11, fmt="#,##0", f='=IF(G{r}="","",ROUND(G{r}*0.1,0))'),
        dict(h="비고", w=14, a="left"),
    ]
    n = len(cols)
    ws = sheet(n, "portrait", [c["w"] for c in cols])
    topbar(ws, n, "견적서 (공급자·발주처 2부 작성)", "QUO", "5년")
    r = title(ws, 2, n, "견   적   서", "QUOTATION",
              "아래와 같이 견적합니다. 부가세 포함 여부와 유효기간을 먼저 확인해 주세요.")
    r = pairs(ws, r, n, [
        ("수신처", "                    귀중"), ("견적번호", ""),
        ("참조·담당", ""), ("견적일자", ""),
        ("유효기간", "견적일로부터 30일"), ("납품(납기)", "수주 후      일 이내"),
    ])
    r += 1
    put(ws, f"A{r}:{L(n - 1)}{r}", "공 급 자", f=font(9, True, "3F4A5F"), a=align("left"),
        fill=FILL_BAND, border=BORDER, merge_to=f"{L(n - 1)}{r}")
    ws.row_dimensions[r].height = 17
    r += 1
    r = pairs(ws, r, n, [
        ("상호", ""), ("사업자번호", ""),
        ("대표자", ""), ("업태·종목", ""),
        ("주소", ""), ("연락처", ""),
        ("담당자", ""), ("입금 계좌", ""),
    ])
    r += 1
    first, last, r = tbody(ws, thead(ws, r, cols), cols, 10)
    sum_formula = f"SUM(G{first}:G{last})"
    r = total_row(ws, r, n, 5, "공급가액 합계", f"=IF(COUNT(G{first}:G{last})=0,\"\",{sum_formula})",
                  value_col=6)
    r = total_row(ws, r, n, 6, "부가세 합계 (10%)",
                  f"=IF(COUNT(H{first}:H{last})=0,\"\",SUM(H{first}:H{last}))", fill=FILL_BAND,
                  value_col=7)
    r = total_row(ws, r, n, 7, "합계 금액 (VAT 포함)",
                  f"=IF(COUNT(G{first}:G{last})=0,\"\",{sum_formula}+SUM(H{first}:H{last}))",
                  value_col=8)
    r += 1
    r = pairs(ws, r, n, [
        ("부가세", "☑ 별도   □ 포함"), ("운송비", "□ 공급자 부담   □ 발주자 부담"),
        ("결제 조건", "납품 후 익월 말 현금"), ("보증 기간", "납품일로부터      개월"),
        ("인도조건", "현장 도착도 (하역 조건 확인)"), ("검수방법", "입고 검수 후 7일 내 이의 제기"),
    ])
    r = block(ws, r, n, ["일금                                              원정  (₩                          )"],
              size=10, h=28, a="center")
    r = block(ws, r, n, ["특기사항: "], size=9.3, h=34)
    r = block(ws, r, n, ["위와 같이 견적합니다."], size=10, h=24, a="center")
    r = block(ws, r, n, ["20    년    월    일"], size=10.5, h=26, a="center")
    r = block(ws, r, n, ["공급자 대표이사                    (인)                    (직인)"],
              size=10, h=34, a="center")
    r = notes(ws, r, n,
              ["수신처·건명·납기를 먼저 적고, 품목은 규격·단위까지 정확히 적으면 오배송·단가 분쟁이 줄어듭니다.",
               "단가는 부가세 별도 금액으로 적고, 합계 아래 'VAT 포함' 금액을 함께 보여 주면 결재가 빠릅니다.",
               "유효기간(보통 30일)과 결제 조건(현금·어음·카드, 익월 말 등)을 반드시 적습니다.",
               "같은 조건으로 받은 다른 업체 견적이 있으면 비교표로 정리해 두세요."],
              ["· 이 견적서는 특정 회사의 서식이 아닌 참고용 양식입니다. 거래처가 정한 서식이 있으면 그것을 먼저 쓰세요.",
               "· 부가세를 포함해 적었다면 '부가세 포함'에 체크하고, 합계와 세액이 이중 계산되지 않게 하세요.",
               "· 납품 후 검수 기준과 하자 보증 기간을 적어 두면 대금 청구 때 근거가 됩니다."])
    return finish(ws, n, "견적서(기본형)", path, r)


# ------------------------------------------------------------------ 견적서 (상세형)
def build_quote_detail(path):
    cols = [
        dict(h="공종·품명", w=24, a="left"), dict(h="규격", w=16, a="left"),
        dict(h="단위", w=7), dict(h="수량", w=8, fmt="#,##0.00"),
        dict(h="재료비", w=12, fmt="#,##0"), dict(h="노무비", w=12, fmt="#,##0"),
        dict(h="경비", w=11, fmt="#,##0"),
        dict(h="합계", w=13, fmt="#,##0",
             f='=IF(COUNT(E{r}:G{r})=0,"",SUM(E{r}:G{r}))'),
        dict(h="비고", w=12, a="left"),
    ]
    n = len(cols)
    ws = sheet(n, "landscape", [c["w"] for c in cols])
    topbar(ws, n, "공사·설비 상세견적서 (자재·노무·경비 분리)", "QUO", "5년")
    r = title(ws, 2, n, "공 사 견 적 서 (상세)", "DETAILED QUOTATION",
              "자재비·노무비·경비를 나눠 적는 공사·설비용 견적서입니다. 간접비·이윤·부가세는 아래에서 계산됩니다.")
    r = pairs(ws, r, n, [
        ("공사명", ""), ("현장 위치", ""),
        ("발주처", ""), ("견적번호·일자", ""),
        ("공사 기간", "착공 후      일"), ("유효기간", "30일"),
    ])
    r += 1
    first, last, r = tbody(ws, thead(ws, r, cols), cols, 12)
    r = total_row(ws, r, n, 3, "재료비 합계", f'=IF(COUNT(E{first}:E{last})=0,"",SUM(E{first}:E{last}))', value_col=4)
    r = total_row(ws, r, n, 4, "노무비 합계", f'=IF(COUNT(F{first}:F{last})=0,"",SUM(F{first}:F{last}))', value_col=5)
    r = total_row(ws, r, n, 5, "경비 합계", f'=IF(COUNT(G{first}:G{last})=0,"",SUM(G{first}:G{last}))', value_col=6)
    r = total_row(ws, r, n, 6, "직접공사비 계 (A)",
                  f'=IF(COUNT(H{first}:H{last})=0,"",SUM(H{first}:H{last}))', value_col=7)
    r += 1
    r = pairs(ws, r, n, [
        ("일반관리비율 (%)", "5"), ("이윤율 (%)", "10"),
        ("산업안전보건관리비", ""), ("폐기물 처리비", ""),
        ("지체상금률 (1일)", "0.1%"), ("하자보수 기간", "준공 후      년"),
    ])
    r += 1
    r = block(ws, r, n, [
        "· 일반관리비 = 직접공사비 × 일반관리비율   · 이윤 = (직접공사비 + 일반관리비) × 이윤율",
        "· 부가세는 (직접공사비 + 일반관리비 + 이윤 + 기타 비용) × 10%로 계산합니다.",
        "· 최종 금액은 엑셀에서 직접 계산해 아래 합계에 적어 주세요(공사 규모·발주처 기준이 다릅니다).",
    ], size=8.6, h=46, a="left")
    r += 1
    r = total_row(ws, r, n, 6, "공급가액 (직접비 + 간접비 + 이윤)", None, value_col=8)
    r = total_row(ws, r, n, 6, "부가세 (10%)", None, fill=FILL_BAND, value_col=8)
    r = total_row(ws, r, n, 6, "총 공사금액 (VAT 포함)", None, value_col=8)
    r = block(ws, r, n, ["위와 같이 견적합니다."], size=10, h=24, a="center")
    r = block(ws, r, n, ["20    년    월    일"], size=10.5, h=24, a="center")
    r = block(ws, r, n, ["공급자 대표이사                    (인)                    (직인)"],
              size=10, h=34, a="center")
    r = notes(ws, r, n,
              ["공종은 실제 시공 순서대로 적고, 수량 단위(㎡·m·개·식)를 통일하세요.",
               "노무비는 품셈(표준품셈) 또는 실제 인건비 기준으로 적고, 기준을 비고에 남깁니다.",
               "간접비·이윤·안전관리비·폐기물 처리비를 빠뜨리면 실제로는 손해가 나는 견적이 됩니다.",
               "발주처가 원가계산서를 요구하면 이 표를 그대로 제출할 수 있게 근거를 남겨 두세요."],
              ["· 공사 견적은 현장 실측 후 작성하세요. 도면만 보고 낸 견적은 추가 공사 분쟁이 생깁니다.",
               "· 지체상금·하자보수 조항은 계약서와 같은 수치로 맞춰야 합니다.",
               "· 부가세 포함/별도와 선급금·기성 지급 조건을 계약 전에 문서로 남기세요."])
    return finish(ws, n, "견적서(상세형)", path, r)


# ------------------------------------------------------------------ 거래명세표
def build_statement(path):
    cols = [
        dict(h="월일", w=11), dict(h="품명", w=25, a="left"), dict(h="규격", w=16, a="left"),
        dict(h="수량", w=8, fmt="#,##0"), dict(h="단가", w=12, fmt="#,##0"),
        dict(h="공급가액", w=13, fmt="#,##0", f='=IF(OR(D{r}="",E{r}=""),"",D{r}*E{r})'),
        dict(h="세액", w=11, fmt="#,##0", f='=IF(F{r}="","",ROUND(F{r}*0.1,0))'),
        dict(h="비고", w=14, a="left"),
    ]
    n = len(cols)
    ws = sheet(n, "portrait", [c["w"] for c in cols])
    topbar(ws, n, "거래명세표 (세금계산서 첨부용)", "SAL", "5년")
    r = title(ws, 2, n, "거   래   명   세   표", "STATEMENT OF TRANSACTION",
              "공급자와 공급받는자의 사업자 정보를 정확히 적어야 세금계산서와 금액이 맞습니다.")
    r = pairs(ws, r, n, [
        ("공급자 상호", ""), ("공급받는자 상호", ""),
        ("사업자번호", ""), ("사업자번호", ""),
        ("대표자", ""), ("대표자", ""),
        ("주소", ""), ("주소", ""),
        ("전화", ""), ("전화", ""),
    ])
    r += 1
    r = pairs(ws, r, n, [
        ("작성일자", ""), ("거래 구분", "□ 매출   □ 매입"),
        ("결제 조건", "현금 · 어음 · 카드"), ("청구·영수", "□ 청구   □ 영수"),
    ])
    r += 1
    first, last, r = tbody(ws, thead(ws, r, cols), cols, 10)
    r = total_row(ws, r, n, 4, "공급가액 합계", f'=IF(COUNT(F{first}:F{last})=0,"",SUM(F{first}:F{last}))', value_col=5)
    r = total_row(ws, r, n, 5, "세액 합계", f'=IF(COUNT(G{first}:G{last})=0,"",SUM(G{first}:G{last}))', fill=FILL_BAND, value_col=6)
    r = total_row(ws, r, n, 6, "합계 금액", f'=IF(COUNT(F{first}:F{last})=0,"",SUM(F{first}:F{last})+SUM(G{first}:G{last}))', value_col=7)
    r = block(ws, r, n, ["위와 같이 거래하였음을 확인합니다."], size=10, h=24, a="center")
    r = block(ws, r, n, ["20    년    월    일"], size=10.5, h=24, a="center")
    r = block(ws, r, n, ["공급자                    (인)          공급받는자(수령인)                    (인)"],
              size=10, h=32, a="center")
    r = notes(ws, r, n,
              ["품명은 거래처 발주서·납품서와 같은 이름으로 적어야 대금 대조가 됩니다.",
               "수량·단가·공급가액이 세금계산서와 다르면 수정 발급 사유가 되므로 같은 날 맞춰 두세요.",
               "청구/영수 구분과 결제 조건을 적고, 수령인 서명을 받아 두면 대금 회수 근거가 됩니다."],
              ["· 거래명세표는 세금계산서를 대신하지 못합니다. 세금계산서와 함께 보관하세요.",
               "· 3만 원 이상 현금 거래는 적격증빙(현금영수증)이 있어야 비용으로 인정됩니다.",
               "· 같은 거래를 두 번 청구하지 않도록 청구·영수 표시를 반드시 남기세요."])
    return finish(ws, n, "거래명세표", path, r)


# ------------------------------------------------------------------ docx 공통
def doc_head(d, code, keep, who_line):
    para(d, f"문서번호   {code}-20  -          ·          보존연한 {keep} (권장)",
         size=7.8, color="98A0B2", align_="left", before=0, after=4)
    return d


def kv_group(d, groups, widths=(2.6, 5.6, 2.6, 5.6)):
    """(제목, [(라벨, 값), ...]) 묶음을 4칸 표로."""
    table = d.add_table(rows=0, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for title, rows in groups:
        for label, value in rows:
            cells = table.add_row().cells
            for i, (c, w) in enumerate(zip(cells, widths)):
                c.width = Cm(w)
                txt = title if i == 0 else (label if i == 1 else (value if i == 2 else ""))
                lab = i in (0, 1)
                _cell_text(c, txt, size=9.2 if lab else 10, bold=lab,
                           align_="center" if i == 1 else "left")
                for edge in ("top", "bottom", "left", "right"):
                    _border(c, edge, sz=4, color="C8CEDC")
                if i in (0, 1):
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:val"), "clear")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:fill"), "F3F5FA" if i == 1 else "EDF1F8")
                    c._tc.get_or_add_tcPr().append(shd)
    # 3·4열을 값 칸으로 합칩니다
    for row in table.rows:
        merged = row.cells[2].merge(row.cells[3])
        merged.paragraphs[0].paragraph_format.space_before = Pt(2)
        merged.paragraphs[0].paragraph_format.space_after = Pt(2)
    configure_table(table, list(widths))
    para(d, "", size=4, after=4)
    return table


def guide_block(d, guide, cautions):
    if guide:
        para(d, "작 성 요 령", size=8.8, bold=True, color="3F4A5F", before=10, after=2)
        for i, g in enumerate(guide):
            para(d, f"{i + 1}. {g}", size=8.2, color="4A5568", after=1)
    if cautions:
        para(d, "유 의 사 항", size=8.8, bold=True, color="3F4A5F", before=8, after=2)
        section_note(d, cautions)


# ------------------------------------------------------------------ 차용증
def build_loan(path):
    d = new_doc()
    doc_head(d, "LOAN", "10년", "")
    doc_title(d, "차   용   증", "LOAN AGREEMENT · 금전소비대차")
    para(d, "채권자(빌려주는 사람)와 채무자(빌리는 사람)는 아래와 같이 금전소비대차 계약을 체결하고 "
            "이를 증명하기 위하여 이 차용증을 2부 작성하여 각 1부씩 보관한다.",
         size=9.6, color="4A5568", after=6)
    kv_group(d, [
        ("채권자", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
        ("채무자", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
        ("보증인", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("보증 구분", "□ 연대보증   □ 일반보증")]),
    ])
    table = d.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    rows = [
        ("제1조 (차용금액)", "금              원정  (₩                    )   ※ 이자·수수료 제외 금액"),
        ("제2조 (차용일)", "20    년    월    일   (채권자가 채무자 계좌로 입금한 날)"),
        ("제3조 (변제기일)", "20    년    월    일   ※ 분할 변제 시: 20    .    . 까지           원, 이후 매월    일           원"),
        ("제4조 (이자)", "연        %  (월          원) · 이자 지급일: 매월    일 / 만기일 일시 지급"),
        ("제5조 (지연손해금)", "변제기일을 넘긴 원금에 대하여 연        % (이자제한법상 최고 연 20% 이내)"),
        ("제6조 (변제 방법)", "채권자 지정 계좌로 이체 (은행            계좌번호                    예금주            )"),
        ("제7조 (기한이익 상실)", "채무자가 이자를 2회 이상 연체하거나 담보·신용 상태가 크게 나빠지면 채권자는 기한의 이익을 상실시키고 "
                            "즉시 전액 변제를 청구할 수 있다."),
        ("제8조 (비용 부담)", "이 차용증의 작성·공증·강제집행에 드는 비용은 채무자가 부담한다."),
        ("제9조 (특약 사항)", "① \n② \n③ "),
    ]
    for label, value in rows:
        cells = table.add_row().cells
        cells[0].width = Cm(3.6)
        cells[1].width = Cm(13.2)
        _cell_text(cells[0], label, size=9.3, bold=True, align_="center")
        _cell_text(cells[1], value, size=9.6)
        for edge in ("top", "bottom", "left", "right"):
            _border(cells[0], edge, sz=4, color="C8CEDC")
            _border(cells[1], edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        cells[0]._tc.get_or_add_tcPr().append(shd)
    configure_table(table, [3.6, 13.2])
    para(d, "위 금액을 위 내용대로 차용하였음을 확인합니다.", size=10, before=10, after=4)
    para(d, "20    년    월    일", size=10.5, align_="center", after=4)
    para(d, "채 권 자 :                          (서명 또는 인)", size=10, align_="center", after=2)
    para(d, "채 무 자 :                          (서명 또는 인)", size=10, align_="center", after=2)
    para(d, "보 증 인 :                          (서명 또는 인)", size=10, align_="center", after=8)
    section_note(d, [
        "· 이자는 이자제한법 제2조와 같은 법 시행령이 정한 최고이율(연 20%)을 넘을 수 없습니다. 이를 넘는 약정은 초과 부분이 무효입니다.",
        "· 실제 돈을 보냈다는 증거(계좌이체 내역)와 차용증을 함께 보관해야 나중에 분쟁에서 이깁니다.",
        "· 채권자는 이자소득에 대해 15.4%(소득세 14% + 지방소득세 1.4%)를 원천징수해 신고해야 합니다.",
        "· 금액이 크면 공증(공정증서)을 받아 두세요. 공증된 차용증은 별도 소송 없이 강제집행이 가능합니다.",
        "· 받는 이자에 대해서는 지급하는 쪽이 15.4%(소득세 14% + 지방소득세 1.4%)를 원천징수해 신고하며, 원천징수세액이 1,000원 미만이면 징수하지 않습니다(소득세법 제86조).",
    ])
    d.save(path)
    return path


# ------------------------------------------------------------------ 위임장
def build_attorney(path):
    d = new_doc()
    doc_head(d, "POA", "5년", "")
    doc_title(d, "위   임   장", "POWER OF ATTORNEY")
    para(d, "본인(위임인)은 아래 사람을 대리인(수임인)으로 정하고, 다음 사항에 한하여 권한을 위임합니다.",
         size=10, color="4A5568", after=6)
    kv_group(d, [
        ("위임인", [("성명", ""), ("주민등록번호", ""), ("주소", ""), ("연락처", "")]),
        ("수임인", [("성명", ""), ("생년월일", ""), ("주소", ""), ("위임인과의 관계", "")]),
        ("위임 기간", [("시작일", "20    년    월    일"), ("종료일", "20    년    월    일")]),
    ])
    heading(d, "위임 사항 (해당하는 항목만 적거나 지웁니다)")
    para(d, "1. ", size=10, after=6)
    para(d, "2. ", size=10, after=6)
    para(d, "3. ", size=10, after=6)
    para(d, "위 위임 사항 외의 행위는 일절 위임하지 않으며, 수임인은 위임받은 권한을 다시 다른 사람에게 "
            "재위임할 수 없습니다. 이 위임장은 위임 사항에 한하여 효력이 있습니다.",
         size=9.6, color="4A5568", before=2, after=8)
    heading(d, "위임 사항 작성 예시 (필요 없는 줄은 지우고 사용하세요)")
    para(d, "· 금융: ○○은행 ○○지점 예금계좌(계좌번호 )의 해지 및 잔액 수령에 관한 일체의 행위", size=8.8, color="4A5568", after=1)
    para(d, "· 부동산: ○○시 ○○구 ○○동 ○○-○○ 소재 아파트(전용면적 ㎡)에 관한 매매계약 체결 및 잔금 수령", size=8.8, color="4A5568", after=1)
    para(d, "· 관공서: ○○시청 ○○과에 제출하는 ○○ 신청 및 관련 서류 수령", size=8.8, color="4A5568", after=6)
    para(d, "20    년    월    일", size=10.5, align_="center", before=10, after=4)
    para(d, "위 임 인 :                          (인)", size=10, align_="center", after=2)
    para(d, "수 임 인 :                          (서명 또는 인)", size=10, align_="center", after=8)
    section_note(d, [
        "· 제출처가 정한 위임장 서식이 있으면 그것을 먼저 쓰세요. 금융기관은 자체 양식을 요구하는 경우가 많습니다.",
        "· '일체의 행위'처럼 범위를 넓게 쓰면 예상하지 못한 처분까지 위임됩니다. 필요한 행위만 적으세요.",
        "· 위임인 인감도장으로 날인하고 인감증명서(3개월 이내)와 신분증 사본을 첨부하는 것이 일반적입니다.",
        "· 해외 제출용은 공증 또는 아포스티유 확인이 필요할 수 있으니 제출처에 먼저 확인하세요.",
    ])
    d.save(path)
    return path


# ------------------------------------------------------------------ 재직증명서
def build_employment_cert(path):
    d = new_doc()
    doc_head(d, "HR", "3년", "")
    doc_title(d, "재 직 증 명 서", "CERTIFICATE OF EMPLOYMENT")
    para(d, "발급번호:  HR-20  -          ·          발급일: 20    년    월    일", size=8.6,
         color="6B7488", after=6)
    table = d.add_table(rows=0, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    rows = [
        ("성명", "", "생년월일", ""),
        ("주소", "", "", ""),
        ("소속·부서", "", "직위·직급", ""),
        ("담당 업무", "", "근무 형태", "□ 상근   □ 계약직   □ 파견"),
        ("입사일", "", "재직 기간", "      년      월      일  ~  현재"),
        ("용도", "", "", ""),
        ("제출처", "", "확인 담당자", ""),
    ]
    widths = (2.8, 5.6, 2.8, 5.6)
    for row in rows:
        cells = table.add_row().cells
        if row[0] == "주소" or row[0] == "용도":
            _cell_text(cells[0], row[0], size=9.3, bold=True, align_="center")
            for edge in ("top", "bottom", "left", "right"):
                _border(cells[0], edge, sz=4, color="C8CEDC")
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F3F5FA")
            cells[0]._tc.get_or_add_tcPr().append(shd)
            merged = cells[1].merge(cells[3])
            _cell_text(merged, "", size=10)
        else:
            for i, (c, w) in enumerate(zip(cells, widths)):
                c.width = Cm(w)
                txt = row[i]
                lab = i % 2 == 0
                _cell_text(c, txt, size=9.3 if lab else 10, bold=lab,
                           align_="center" if lab else "left")
                for edge in ("top", "bottom", "left", "right"):
                    _border(c, edge, sz=4, color="C8CEDC")
                if lab:
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:val"), "clear")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:fill"), "F3F5FA")
                    c._tc.get_or_add_tcPr().append(shd)
    configure_table(table, list(widths))
    para(d, "", size=6, after=6)
    para(d, "위 사람은 위와 같이 본 회사에 재직하고 있음을 증명합니다.", size=10.5, align_="center", after=10)
    para(d, "20    년    월    일", size=10.5, align_="center", after=6)
    para(d, "회  사  명 :                                        (직인)", size=9.6, align_="center", after=2)
    para(d, "대 표 자 :                                        (서명 또는 인)", size=9.6, align_="center", after=2)
    para(d, "사업자등록번호 :                    주소 :", size=9.6, align_="center", after=2)
    para(d, "전화 :                    팩스 :                    홈페이지 :", size=9.6, align_="center", after=8)
    section_note(d, [
        "· 은행·관공서는 발급일로부터 3개월 이내의 재직증명서를 요구하는 경우가 많습니다.",
        "· 회사 직인 또는 대표자 서명이 없으면 효력이 인정되지 않을 수 있습니다.",
        "· 용도(예: ○○은행 신용대출 제출용)를 적어야 다른 목적으로 사용되지 않습니다.",
        "· 재직증명서에는 연봉·건강 상태 등 업무와 무관한 정보를 적지 않는 것이 좋습니다.",
    ])
    d.save(path)
    return path


# ------------------------------------------------------------------ 사직서
def build_resignation(path):
    d = new_doc()
    doc_head(d, "HR", "3년", "")
    doc_title(d, "사   직   서", "LETTER OF RESIGNATION")
    kv_group(d, [
        ("작성자", [("소속·부서", ""), ("직위·직책", ""), ("성명", ""), ("사번", "")]),
        ("재직", [("입사일", ""), ("사직 예정일", ""), ("미사용 연차", "      일"), ("퇴직금 정산 계좌", "")]),
    ])
    heading(d, "사직 사유")
    write_lines(d, 3)
    heading(d, "인수인계 계획")
    table = d.add_table(rows=0, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = (5.6, 3.4, 3.4, 4.6)
    head = ("인계할 업무", "인수자", "완료 예정일", "관련 자료·문서 위치")
    cells = table.add_row().cells
    for i, (c, w) in enumerate(zip(cells, widths)):
        c.width = Cm(w)
        _cell_text(c, head[i], size=9, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(c, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        c._tc.get_or_add_tcPr().append(shd)
    for _ in range(4):
        cells = table.add_row().cells
        for c, w in zip(cells, widths):
            c.width = Cm(w)
            _cell_text(c, "", size=9.5)
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")
    configure_table(table, list(widths))
    para(d, "", size=6, after=6)
    para(d, "본인은 위와 같은 사유로 20    년    월    일부로 사직하고자 합니다.", size=10.5, after=4)
    para(d, "그동안 베풀어 주신 지도와 배려에 감사드리며, 퇴사일 전까지 업무 인수인계와 회사 물품 반납을 "
            "마치겠습니다. 미사용 연차와 퇴직금은 근로기준법에 따라 정산해 주시기 바랍니다.",
         size=10, color="4A5568", after=10)
    para(d, "20    년    월    일", size=10.5, align_="center", after=4)
    para(d, "작 성 자 :                          (서명 또는 인)", size=10, align_="center", after=8)
    para(d, "접수 확인 (회사)     접수일: 20    .    .    .     담당자:                     (인)",
         size=9, color="4A5568", align_="center", after=8)
    section_note(d, [
        "· 회사가 정한 사직서 양식이 있으면 그것을 먼저 쓰세요.",
        "· 사직 의사는 서면(내용증명 포함)으로 통지하고 사본을 보관하는 것이 안전합니다.",
        "· 사용자는 근로기준법 제26조에 따라 30일 전 예고 또는 30일분 통상임금을 지급해야 합니다.",
        "· 퇴직금은 퇴직일부터 14일 이내에 지급되어야 하며(근로자퇴직급여 보장법 제9조), 미사용 연차수당도 함께 정산합니다.",
    ])
    d.save(path)
    return path


# ------------------------------------------------------------------ 내용증명
def build_content_cert(path):
    d = new_doc()
    doc_head(d, "LTR", "10년", "")
    doc_title(d, "내 용 증 명", "CERTIFIED LETTER")
    para(d, "이 문서는 우체국에 내용증명으로 접수하여 발송한 사실과 내용을 증명하는 문서입니다. "
            "같은 내용 2부를 작성해 1부는 발신인, 1부는 우체국이 보관합니다.",
         size=9, color="4A5568", after=6)
    kv_group(d, [
        ("발신인", [("성명·상호", ""), ("주소", ""), ("연락처", ""), ("전자우편", "")]),
        ("수신인", [("성명·상호", ""), ("주소", ""), ("연락처", ""), ("관계", "")]),
    ])
    heading(d, "제목")
    para(d, " (예: 대금 지급 촉구 및 내용증명 송달의 건)", size=9.6, color="6B7488", after=4)
    heading(d, "내용")
    para(d, "1. 사실관계", size=9.8, bold=True, after=2)
    write_lines(d, 4)
    para(d, "2. 요구 사항", size=9.8, bold=True, before=6, after=2)
    write_lines(d, 4)
    para(d, "3. 이행 기한", size=9.8, bold=True, before=6, after=2)
    para(d, " 귀하는 이 내용증명을 받은 날부터        일 이내(20    년    월    일까지)에 위 요구 사항을 "
            "이행해 주시기 바랍니다. 기한 내에 이행하지 않으면 법적 절차(지급명령 신청, 소송 등)를 "
            "진행할 수 있음을 알려드립니다.", size=10, after=8)
    para(d, "20    년    월    일", size=10.5, align_="center", before=6, after=4)
    para(d, "발 신 인 :                          (서명 또는 인)", size=10, align_="center", after=8)
    para(d, "첨부: 1.  (예: 거래명세서·계약서 사본)  1부", size=9, after=1)
    para(d, "      2.  (예: 입금 내역)  1부", size=9, after=8)
    section_note(d, [
        "· 내용증명은 '무엇을 언제까지 요구했는지'를 우체국이 증명해 주는 제도입니다. 분쟁에서 결정적 증거가 됩니다.",
        "· 사실관계는 날짜·금액·계약 내용을 정확히 적고, 감정적 표현은 빼고 요구 사항만 명확히 쓰세요.",
        "· 접수는 가까운 우체국 창구에서 하며, 3부 작성해 1부(발신인 보관)에 접수 도장을 받아 두세요.",
        "· 소멸시효(채권 3년)가 임박했다면 내용증명 발송으로 시효가 중단됩니다. 발송 증빙을 꼭 보관하세요.",
    ])
    d.save(path)
    return path


# ------------------------------------------------------------------ 사업계획서 개요
def build_biz_plan(path):
    d = new_doc()
    doc_head(d, "BIZ", "5년", "")
    doc_title(d, "사 업 계 획 서 (개 요)", "BUSINESS PLAN · SUMMARY")
    kv_group(d, [
        ("제출", [("사업명", ""), ("회사·팀명", ""), ("작성자·직위", ""), ("제출일", "20    년    월    일")]),
        ("개요", [("업종", ""), ("사업 형태", "□ 개인   □ 법인   □ 예비창업"), ("사업 기간", ""), ("제출처", "")]),
    ])
    heading(d, "1. 한 장 요약 (먼저 읽는 부분)")
    para(d, "· 무엇을 파는가(제품·서비스): ", size=10, after=2)
    para(d, "· 누구에게 파는가(고객): ", size=10, after=2)
    para(d, "· 왜 우리가 하는가(차별점): ", size=10, after=2)
    para(d, "· 어떻게 돈을 버는가(수익 구조): ", size=10, after=2)
    para(d, "· 필요한 자금과 사용처: ", size=10, after=6)
    heading(d, "2. 시장 및 경쟁 분석")
    write_lines(d, 3)
    heading(d, "3. 제품·서비스와 운영 계획")
    write_lines(d, 3)
    heading(d, "4. 판매·마케팅 계획")
    write_lines(d, 2)
    heading(d, "5. 재무 계획 (3년)")
    table = d.add_table(rows=0, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = (4.4, 3.1, 3.1, 3.1, 3.1)
    head = ("구분 (단위: 천원)", "1년차", "2년차", "3년차", "비고")
    cells = table.add_row().cells
    for i, (c, w) in enumerate(zip(cells, widths)):
        c.width = Cm(w)
        _cell_text(c, head[i], size=9, bold=True, align_="center")
        for edge in ("top", "bottom", "left", "right"):
            _border(c, edge, sz=4, color="C8CEDC")
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F3F5FA")
        c._tc.get_or_add_tcPr().append(shd)
    for label in ("매출액", "매출원가", "판매관리비", "영업이익", "순이익"):
        cells = table.add_row().cells
        for i, (c, w) in enumerate(zip(cells, widths)):
            c.width = Cm(w)
            _cell_text(c, label if i == 0 else "", size=9.5, bold=(i == 0),
                       align_="left" if i == 0 else "center")
            for edge in ("top", "bottom", "left", "right"):
                _border(c, edge, sz=4, color="C8CEDC")
    configure_table(table, list(widths))
    para(d, "", size=6, after=6)
    heading(d, "6. 자금 소요 및 사용 계획")
    write_lines(d, 2)
    heading(d, "7. 위험 요소와 대응")
    write_lines(d, 2)
    section_note(d, [
        "· 심사자는 '한 장 요약'만 먼저 봅니다. 숫자와 고객 정의가 분명하면 나머지는 짧아도 됩니다.",
        "· 매출 추정은 근거(객수 × 객단가 × 영업일수, 시장 규모 등)를 함께 적어야 신뢰를 얻습니다.",
        "· 정부지원사업 제출용은 공고문의 평가 항목·분량·양식을 먼저 확인하고 그 순서대로 다시 구성하세요.",
        "· 사업계획서 수치와 실제 매출이 크게 다르면 지원금 환수 사유가 될 수 있으니 보수적으로 적으세요.",
    ])
    d.save(path)
    return path


BUILDERS = {
    "견적서": ("견적서-기본형.xlsx", build_quote),
    "견적서-상세형": ("견적서-상세형.xlsx", build_quote_detail),
    "거래명세표": ("거래명세표.xlsx", build_statement),
    "내용증명": ("내용증명.docx", build_content_cert),
    "위임장": ("위임장.docx", build_attorney),
    "재직증명서": ("재직증명서.docx", build_employment_cert),
    "사직서": ("사직서.docx", build_resignation),
    "사업계획서": ("사업계획서-개요.docx", build_biz_plan),
    "차용증": ("차용증.docx", build_loan),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for key, (name, fn) in BUILDERS.items():
        if args.only and args.only != key:
            continue
        path = os.path.join(OUT, name)
        fn(path)
        print(f"{os.path.getsize(path):8,d}  forms/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
