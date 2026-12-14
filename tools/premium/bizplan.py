#!/usr/bin/env python3
"""⑥ 2027 신년도 사업계획서 — forms/premium/2027-신년도-사업계획서.docx"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

FONT = "맑은 고딕"
NAVY = "1F2A44"
NAVY2 = "2C3A5A"
GOLD = "C9A227"
GOLD_D = "8A6D12"
GOLD_BG = "FFF6DF"
CREAM = "FBF8F1"
LINE = "D6DCE6"
SLATE = "5B6577"
INK = "1B2333"
WHITE = "FFFFFF"
LIGHT = "F7F9FC"


def rgb(hex_color):
    return RGBColor.from_string(hex_color)


def set_run_font(run, size=10, bold=False, color=INK, italic=False, spacing=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    if spacing is not None:
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(int(spacing * 20)))
        rpr.append(sp)


def para(doc, text="", size=10, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.LEFT,
         before=0, after=4, line=1.35, italic=False, indent=None, keep=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent is not None:
        pf.left_indent = Cm(indent)
    if keep:
        pf.keep_with_next = True
    if text:
        r = p.add_run(text)
        set_run_font(r, size, bold, color, italic)
    return p


def bottom_border(p, color=GOLD, size=12, space=4):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def no_split(table):
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        el = OxmlElement("w:cantSplit")
        trPr.append(el)


def cell_margins(table, top=60, bottom=60, left=100, right=100):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def table_borders(table, color=LINE, size=4):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def cell_text(cell, text, size=9.5, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.LEFT,
              fill=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, size, bold, color)
    if fill:
        shade(cell, fill)


def make_table(doc, headers, rows, widths, header_fill=NAVY, first_col_bold=False,
               align=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table)
    cell_margins(table)
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        cell_text(cell, h, 9, True, WHITE, WD_ALIGN_PARAGRAPH.CENTER, header_fill)
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:trHeight")
    th.set(qn("w:val"), "440")
    th.set(qn("w:hRule"), "atLeast")
    trPr.append(th)
    for ri, row in enumerate(rows):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Cm(widths[i])
            al = WD_ALIGN_PARAGRAPH.CENTER
            if align and i < len(align):
                al = align[i]
            cell_text(cells[i], str(val), 9.5, first_col_bold and i == 0,
                      INK, al, LIGHT if ri % 2 else None)
        trPr = table.rows[-1]._tr.get_or_add_trPr()
        th = OxmlElement("w:trHeight")
        th.set(qn("w:val"), "380")
        th.set(qn("w:hRule"), "atLeast")
        trPr.append(th)
    no_split(table)
    return table


def add_heading(doc, num, title, lead=""):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"{num}   ")
    set_run_font(r, 15, True, GOLD)
    r2 = p.add_run(title)
    set_run_font(r2, 15, True, NAVY)
    p.style = doc.styles["Heading 1"]
    # 스타일이 서체를 덮지 않도록 다시 지정
    for run in p.runs:
        set_run_font(run, 15, True, GOLD if run is p.runs[0] else NAVY)
    bottom_border(p, GOLD, 10, 3)
    p.paragraph_format.space_after = Pt(8)
    if lead:
        para(doc, lead, 9.5, False, SLATE, after=8)


def callout(doc, title, lines, fill=GOLD_BG, border=GOLD):
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_borders(table, border, 8)
    cell = table.rows[0].cells[0]
    cell.width = Cm(16.6)
    shade(cell, fill)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    set_run_font(r, 10, True, GOLD_D)
    no_split(table)
    for line in lines:
        pp = cell.add_paragraph()
        pp.paragraph_format.space_before = Pt(0)
        pp.paragraph_format.space_after = Pt(2)
        pp.paragraph_format.left_indent = Cm(0.2)
        rr = pp.add_run("· " + line)
        set_run_font(rr, 9.2, False, INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(it)
    run._r.append(sep)
    run._r.append(txt)
    run._r.append(end)
    return run


def style_setup(doc):
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10)
    st.paragraph_format.line_spacing = 1.35
    st.paragraph_format.space_after = Pt(4)
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    for name in ("Heading 1", "Heading 2"):
        s = doc.styles[name]
        s.font.name = FONT
        s.font.color.rgb = rgb(NAVY)
        s.font.bold = True
    # 열 때 필드(목차·페이지) 업데이트
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)


def header_footer(section):
    section.different_first_page_header_footer = True
    hdr = section.header
    p = hdr.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("2027년 신년도 사업계획서")
    set_run_font(r, 8.5, False, SLATE)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), GOLD)
    pbdr.append(bottom)
    pPr.append(pbdr)

    ftr = section.footer
    fp = ftr.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("서식왕 프리미엄  ·  ")
    set_run_font(r1, 8, False, SLATE)
    field(fp, " PAGE ", "1")
    for run in fp.runs[1:]:
        set_run_font(run, 8, False, SLATE)


def cover(doc):
    para(doc, "", after=24)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("2027  B U S I N E S S   P L A N")
    set_run_font(r, 9.5, True, GOLD, spacing=2)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("2027년")
    set_run_font(r, 30, True, NAVY)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("신년도 사업계획서")
    set_run_font(r, 30, True, NAVY)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(28)
    r = p.add_run("한 장으로 보는 내년의 방향과 실행")
    set_run_font(r, 12, False, SLATE)
    bottom_border(p, GOLD, 12, 10)

    table = doc.add_table(rows=0, cols=2)
    table.autofit = False
    rows = [("회사명", "○○ 주식회사"), ("대표", "○○○"),
            ("작성 부서", "경영기획팀"), ("작성일", "2026. 12. ."),
            ("버전", "v1.0 (초안)")]
    for k, v in rows:
        cells = table.add_row().cells
        cells[0].width = Cm(3.4)
        cells[1].width = Cm(9)
        cell_text(cells[0], k, 9.5, True, SLATE)
        cell_text(cells[1], v, 9.5, False, INK)

    para(doc, "", after=16)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    r = p.add_run("서식왕 프리미엄  ·  2027")
    set_run_font(r, 9, False, SLATE)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def toc(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("목차")
    set_run_font(r, 18, True, NAVY)
    bottom_border(p, GOLD, 10, 4)
    para(doc, "문서를 열면 목차가 자동으로 채워집니다. 안 채워지면 목차를 클릭하고 F9를 누르세요.",
         8.5, False, SLATE, after=12)
    p = doc.add_paragraph()
    field(p, ' TOC \\o "1-1" \\h \\z \\u ',
          "목차를 채우려면 여기를 클릭하고 F9(필드 업데이트)를 누르세요.")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def summary(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    r = p.add_run("요약 (Executive Summary)")
    set_run_font(r, 16, True, NAVY)
    bottom_border(p, GOLD, 8, 4)
    para(doc, "읽는 사람이 1분 안에 방향을 잡을 수 있게 세 문장으로 씁니다.", 9, False, SLATE, after=8)
    callout(doc, "이 문서의 쓰임", [
        "표지 → 목차 → 요약 → 본문(7개 장) → 부록 순서입니다.",
        "회색 예시 숫자와 ○○를 우리 회사 값으로 바꿔 쓰세요.",
        "법정 서식이 아닌 참고용 양식입니다. 지원사업 제출용이라면 공고문의 항목을 함께 확인하세요.",
    ])
    callout(doc, "2027년, 우리는 이렇게 갑니다", [
        "매출 4억 원(2026년 대비 +25%)을 목표로, 기존 고객 재구매와 온라인 주문 채널을 두 축으로 삼습니다.",
        "원가율을 3%p 낮추고 고정비를 지키며, 영업이익 5,200만 원을 목표로 합니다.",
        "분기마다 성과를 점검하고, 3분기 추석 시즌에 역량을 집중합니다.",
    ])
    para(doc, "※ 위 숫자는 예시입니다. 우리 회사 실적과 목표로 바꿔 주세요.", 8.5, False, SLATE, after=10)


def section_overview(doc):
    add_heading(doc, "01", "사업 개요", "무엇을, 누구에게, 어떻게 파는 회사인지 한 표로 정리합니다.")
    make_table(doc, ["항목", "내용"], [
        ("사업명", "○○ 주식회사 · ○○ 사업"),
        ("대표 / 설립", "○○○ / 0000년 00월"),
        ("사업 분야", "예: 식품 제조·판매 / 생활 서비스 / 온라인 유통"),
        ("주요 고객", "예: 30~50대 주부, 인근 소상공인"),
        ("판매 채널", "예: 매장, 온라인 스토어, 전화 주문"),
        ("2026년 매출", "320,000,000원 (예시)"),
        ("2027년 목표", "400,000,000원 (예시)"),
    ], [4.0, 12.6], first_col_bold=True, align=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    para(doc, "", after=2)
    para(doc, "한 문장 정의", 10, True, NAVY, before=6, after=4)
    para(doc, "“우리는 ○○한 고객에게 ○○을 ○○하게 제공하는 회사입니다.”", 10.5, False, INK, italic=True)


def section_results(doc):
    add_heading(doc, "02", "2026년 결산과 2027년 목표", "지난해 숫자 위에 올해 목표를 세웁니다.")
    make_table(doc, ["지표", "2026년 실적", "2027년 목표", "증감"], [
        ("매출", "320,000,000원", "400,000,000원", "+25.0%"),
        ("영업이익", "38,000,000원", "52,000,000원", "+36.8%"),
        ("신규 고객", "120명", "160명", "+33.3%"),
        ("재구매율", "42%", "50%", "+8%p"),
        ("객단가", "28,000원", "30,000원", "+7.1%"),
    ], [3.6, 4.6, 4.6, 3.8], align=[WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.CENTER] * 3)
    para(doc, "※ 모든 숫자는 예시입니다. 2026년 결산이 확정되면 실제 값으로 바꾸세요.", 8.5, False, SLATE, before=4)

    para(doc, "", after=2)
    para(doc, "목표를 세운 근거", 10, True, NAVY, before=6, after=4)
    for t in [
        "기존 고객 재구매율을 42%에서 50%로 올리면 매출의 8%p가 방어됩니다.",
        "온라인 채널을 열어 신규 고객 40명을 더 확보합니다.",
        "객단가를 7% 올리면 같은 고객 수로도 매출이 늘어납니다.",
    ]:
        p = para(doc, "· " + t, 10, False, INK, indent=0.4, after=2)


def section_market(doc):
    add_heading(doc, "03", "시장·경쟁 분석", "우리가 서 있는 자리를 냉정하게 봅니다.")
    make_table(doc, ["구분", "핵심 내용"], [
        ("자사 (Company)", "강점: 단골 고객, 빠른 현장 대응 / 약점: 1인 다역, 마케팅 인력 부족"),
        ("고객 (Customer)", "니즈: 신선함·빠른 배송·합리적 가격 / 구매 이유: 믿고 다시 찾는 가게"),
        ("경쟁 (Competitor)", "주변 3곳: 가격 경쟁, 대형 마트: 편의성 / 우리만의 차별점: ○○"),
    ], [4.0, 12.6], first_col_bold=True,
        align=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    para(doc, "", after=2)
    para(doc, "SWOT", 10, True, NAVY, before=6, after=4)
    table = doc.add_table(rows=2, cols=2)
    table.autofit = False
    table_borders(table)
    cell_margins(table)
    quad = [
        ("S · 강점", "단골 고객과 재구매, 현장 대응 속도", "E8F5EC", "1E7B4F"),
        ("W · 약점", "인력 부족, 마케팅 전문성", "FBEAE5", "C0392B"),
        ("O · 기회", "소상공인 지원사업, 온라인 주문 증가", "EAF2FF", "2F5FA8"),
        ("T · 위협", "원자재 가격 상승, 경쟁 심화", "FFF6DF", "8A6D12"),
    ]
    for i, (title, body, fill, color) in enumerate(quad):
        cell = table.rows[i // 2].cells[i % 2]
        cell.width = Cm(8.3)
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        r = p.add_run(title)
        set_run_font(r, 9.5, True, color)
        pp = cell.add_paragraph()
        pp.paragraph_format.space_after = Pt(3)
        rr = pp.add_run(body)
        set_run_font(rr, 9.2, False, INK)
        shade(cell, fill)
    no_split(table)


def section_strategy(doc):
    add_heading(doc, "04", "핵심 전략 3가지", "모두 하려면 아무것도 못 합니다. 세 가지만 고릅니다.")
    strategies = [
        ("전략 1 · 단골을 붙잡는다",
         "기존 고객에게 다시 찾을 이유를 만듭니다. 재방문 쿠폰, 단골 전용 소식, 생일 혜택처럼 돈이 적게 드는 방법부터.",
         "지표: 재구매율 42% → 50%"),
        ("전략 2 · 온라인 주문을 연다",
         "전화·방문 주문을 온라인으로 넓힙니다. 주문 페이지와 배송 동선을 정리하고, 3개월 안에 첫 주문을 받습니다.",
         "지표: 온라인 매출 비중 15%"),
        ("전략 3 · 원가와 시간을 줄인다",
         "매입처를 두 곳으로 나누고, 자주 쓰는 재료는 묶어서 삽니다. 남는 시간은 고객 응대에 씁니다.",
         "지표: 원가율 3%p 절감"),
    ]
    for title, body, metric in strategies:
        table = doc.add_table(rows=1, cols=1)
        table.autofit = False
        table_borders(table, LINE, 4)
        cell = table.rows[0].cells[0]
        cell.width = Cm(16.6)
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        r = p.add_run(title)
        set_run_font(r, 10.5, True, NAVY)
        pp = cell.add_paragraph()
        rr = pp.add_run(body)
        set_run_font(rr, 9.5, False, INK)
        pm = cell.add_paragraph()
        rr = pm.add_run(metric)
        set_run_font(rr, 9.5, True, GOLD_D)
        shade(cell, LIGHT)
        no_split(table)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)


def section_roadmap(doc):
    add_heading(doc, "05", "실행 로드맵", "분기마다 하나의 과제와 하나의 지표를 둡니다.")
    make_table(doc, ["분기", "핵심 과제", "담당", "성과 지표"], [
        ("1분기", "단골 재방문 캠페인", "김민준", "재방문율 45%"),
        ("2분기", "온라인 주문 채널 오픈", "이서연", "온라인 매출 15%"),
        ("3분기", "추석 시즌 패키지", "박지훈", "시즌 매출 +20%"),
        ("4분기", "2028년 계획·예산 확정", "정하늘", "계획 승인"),
    ], [2.6, 7.0, 3.0, 4.0], first_col_bold=True,
        align=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT])
    para(doc, "※ 담당자는 예시입니다. 실제 담당과 기한을 적고, 매월 첫 주에 진척을 확인하세요.", 8.5, False, SLATE, before=4)


def section_budget(doc):
    add_heading(doc, "06", "예산 계획", "매출 목표에 맞춰 쓸 돈을 먼저 정합니다.")
    make_table(doc, ["항목", "예산(원)", "비중", "비고"], [
        ("인건비", "120,000,000", "50%", "기존 인력 유지, 채용 1명"),
        ("재료·매입", "48,000,000", "20%", "매입처 2곳으로 분산"),
        ("마케팅", "36,000,000", "15%", "온라인·재방문 캠페인"),
        ("임차·관리", "24,000,000", "10%", "고정비 유지"),
        ("기타·예비비", "12,000,000", "5%", "돌발 지출 대비"),
        ("합계", "240,000,000", "100%", ""),
    ], [4.0, 5.0, 3.0, 4.6], first_col_bold=True,
        align=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT])
    para(doc, "※ 예시 예산입니다. 실제 지출 계획과 자금 조달 방법(자기자금·대출·지원사업)을 함께 적으세요.", 8.5, False, SLATE, before=4)


def section_risk(doc):
    add_heading(doc, "07", "리스크와 대응", "잘 될 때보다 안 될 때를 먼저 생각합니다.")
    make_table(doc, ["리스크", "영향", "대응", "담당"], [
        ("원자재 가격 상승", "높음", "매입처 2곳 확보, 분기별 단가 점검", "정하늘"),
        ("핵심 인력 이탈", "중간", "직무 매뉴얼화, 처우·근무환경 점검", "김민준"),
        ("매출 채널 편중", "중간", "온라인 채널 육성, 신규 고객 확보", "이서연"),
        ("시즌 수요 변동", "낮음", "시즌 전 재고·인력 계획 수립", "박지훈"),
    ], [4.2, 2.2, 7.2, 3.0], first_col_bold=True,
        align=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER])


def section_appendix(doc):
    doc.add_page_break()
    add_heading(doc, "08", "부록 · 제출 전 체크리스트", "이 항목을 모두 확인하고 제출하세요.")
    checks = [
        "표지의 회사명·대표·작성일이 최신인가요?",
        "2026년 실적 숫자가 결산 자료와 일치하나요?",
        "2027년 목표에 근거(고객 수·객단가·채널)를 적었나요?",
        "핵심 전략이 3개 이하로 정리됐나요?",
        "분기별 담당자와 성과 지표가 정해졌나요?",
        "예산 합계와 비중이 100%로 맞나요?",
        "리스크와 대응이 실제로 실행 가능한가요?",
        "지원사업 제출용이면 공고문의 필수 항목을 모두 담았나요?",
    ]
    for t in checks:
        p = para(doc, "☐  " + t, 10, False, INK, after=3)
        p.paragraph_format.left_indent = Cm(0.4)

    para(doc, "", after=10)
    callout(doc, "함께 쓰면 좋은 서식", [
        "2027 급여관리 프로그램 · 2027 시간외근무수당 관리대장 · 2027 연차·휴가 관리대장 · 2027 인사평가 관리",
        "모두 서식왕 '프리미엄·연말 필수' 카테고리에서 받을 수 있습니다.",
    ], fill="F7F9FC", border=LINE)
    para(doc, "이 문서는 서식왕이 직접 만든 참고용 양식이며 법정 서식이 아닙니다. 지원사업·투자 유치용으로 쓸 때는 해당 기관의 요구 항목과 최신 공고를 함께 확인하세요.", 8.5, False, SLATE, italic=True)


def build(out_dir):
    doc = Document()
    style_setup(doc)
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.2)
    sec.right_margin = Cm(2.2)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(1.8)
    header_footer(sec)

    cover(doc)
    toc(doc)
    summary(doc)
    section_overview(doc)
    section_results(doc)
    section_market(doc)
    section_strategy(doc)
    section_roadmap(doc)
    section_budget(doc)
    section_risk(doc)
    section_appendix(doc)

    cp = doc.core_properties
    cp.title = "2027 신년도 사업계획서"
    cp.subject = "서식왕 프리미엄 · 연말 필수 팩"
    cp.author = "서식왕"
    cp.last_modified_by = "서식왕"
    cp.keywords = "서식왕, 프리미엄, 2027, 사업계획서, 신년도"
    cp.category = "프리미엄·연말 필수"
    cp.comments = "서식왕이 직접 만든 참고용 양식입니다. 법정 서식이 아닙니다."
    path = os.path.join(out_dir, "2027-신년도-사업계획서.docx")
    doc.save(path)
    return path
