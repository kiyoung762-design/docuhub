#!/usr/bin/env python3
"""서식왕 파워포인트(.pptx) 양식 — 제안서 10종 · 지명원 8종.

    python3 tools/build_pptx.py              # forms/pptx/ 에 전부 생성 + 미리보기 HTML
    python3 tools/build_pptx.py --only proposal   # 제안서만
    python3 tools/build_pptx.py --only profile    # 지명원만

- 16:9 와이드(13.333×7.5in), 한글 글꼴 '맑은 고딕'
- 표지 → 목차 → 본문 … 순서로 실제 발표에 쓸 수 있는 슬라이드 구성
- 값은 ○○·(주)○○○○ 처럼 자리표시자로 두어 회사 정보만 바꿔 쓰게 했습니다
- 미리보기: previews/pptx/<파일>.pptx.html (슬라이드 요약을 덱 색으로 그린 정적 HTML)
"""
import argparse
import html
import json
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/pptx")
PREV = os.path.join(ROOT, "previews/pptx")
FONT = "맑은 고딕"


def C(h):
    return RGBColor.from_string(h.lstrip("#"))


# ---------------------------------------------------------------- 색
PALETTES = {
    # 딥네이비 + 로열골드 — 공공·건설·설비 제안서
    "navy": {"dark": C("#0F172A"), "dark2": C("#1E293B"), "accent": C("#C9A227"),
             "accent2": C("#8A6D1F"), "soft": C("#F7F4EC"), "line": C("#DDE3EC"),
             "ink": C("#111827"), "gray": C("#64748B"), "light": C("#FFFFFF"),
             "tint": C("#F4F6FA")},
    # 모던 블루 — IT·마케팅·용역
    "blue": {"dark": C("#0B2545"), "dark2": C("#13315C"), "accent": C("#1D4ED8"),
             "accent2": C("#1E3A8A"), "soft": C("#EFF4FF"), "line": C("#D7E0F0"),
             "ink": C("#0F172A"), "gray": C("#5B6B84"), "light": C("#FFFFFF"),
             "tint": C("#F5F8FF")},
    # 딥그린 + 골드 — 태양광·신재생
    "green": {"dark": C("#0B2E23"), "dark2": C("#14483A"), "accent": C("#C9A227"),
              "accent2": C("#0F766E"), "soft": C("#F1F6F2"), "line": C("#D5E2D9"),
              "ink": C("#10241C"), "gray": C("#5C6B63"), "light": C("#FFFFFF"),
              "tint": C("#F4F8F5")},
}


# ---------------------------------------------------------------- 기본 도형·글자
def txt(slide, x, y, w, h, text, size=14, bold=False, color=None, align=PP_ALIGN.LEFT,
        spacing=1.2, anchor=MSO_ANCHOR.TOP, italic=False, font=FONT, space_after=0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if space_after:
            p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        f = r.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.italic = italic
        f.color.rgb = color or C("#111827")
    return tb


def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0, shape=MSO_SHAPE.RECTANGLE,
         radius=None, dash=None):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sh.adjustments[0] = radius or 0.08
        except Exception:  # noqa: BLE001
            pass
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
        if dash:
            sh.line.dash_style = dash
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def hline(slide, x, y, w, color, lw=2.0):
    from pptx.enum.shapes import MSO_CONNECTOR
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y),
                                    Inches(x + w), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(lw)
    return ln


def vline(slide, x, y, h, color, lw=2.0):
    from pptx.enum.shapes import MSO_CONNECTOR
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y),
                                    Inches(x), Inches(y + h))
    ln.line.color.rgb = color
    ln.line.width = Pt(lw)
    return ln


def set_cell(cell, text, size=10.5, bold=False, color=None, align=PP_ALIGN.CENTER,
             fill=None, font=FONT, spacing=1.15, anchor=MSO_ANCHOR.MIDDLE):
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.04)
    cell.margin_bottom = Inches(0.04)
    cell.vertical_anchor = anchor
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        f = r.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = color or C("#111827")


def table(slide, x, y, w, rows, col_w, header=True, size=10.5, row_h=0.34,
          pal=None, aligns=None, head_fill=None, head_color=None, band=True):
    """rows: [[셀,…], …] — 첫 줄이 머리글."""
    pal = pal or PALETTES["navy"]
    n_r, n_c = len(rows), len(rows[0])
    gf = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(row_h * n_r))
    tbl = gf.table
    try:
        tbl.horz_banding = False
        tbl.first_row = header
    except Exception:  # noqa: BLE001
        pass
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(cw)
    for ri, row in enumerate(rows):
        tbl.rows[ri].height = Inches(row_h)
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            head = header and ri == 0
            if head:
                fill = head_fill or pal["dark"]
                color = head_color or pal["light"]
                bold = True
                al = PP_ALIGN.CENTER
            else:
                fill = C("#FFFFFF") if (not band or ri % 2 == 1) else pal["tint"]
                color = pal["ink"]
                bold = False
                al = (aligns[ci] if aligns else PP_ALIGN.CENTER)
            set_cell(cell, val, size=size, bold=bold, color=color, align=al, fill=fill)
    return tbl


# ---------------------------------------------------------------- 공통 틀
def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def footer(slide, spec, page, total):
    pal = spec["pal"]
    hline(slide, 0.9, 6.93, 11.53, pal["line"], 0.75)
    txt(slide, 0.9, 7.0, 7.0, 0.24, spec["title_short"] + "  ·  " + spec["company_line"],
        size=8.5, color=pal["gray"])
    txt(slide, 10.4, 7.0, 2.0, 0.24, f"{page:02d} / {total:02d}", size=8.5,
        color=pal["gray"], align=PP_ALIGN.RIGHT)


def section_head(slide, spec, no, title, kicker=""):
    pal = spec["pal"]
    rect(slide, 0.9, 0.72, 0.1, 0.86, fill=pal["accent"])
    txt(slide, 1.16, 0.66, 1.2, 0.34, no, size=10.5, bold=True, color=pal["accent"])
    txt(slide, 1.16, 0.94, 9.8, 0.62, title, size=25, bold=True, color=pal["dark"])
    if kicker:
        txt(slide, 1.16, 1.62, 10.6, 0.34, kicker, size=11.5, color=pal["gray"])
    hline(slide, 0.9, 2.02, 11.53, pal["line"], 0.75)


def bullet_rows(slide, x, y, w, items, pal, size=12, gap=0.0, num_color=None, title_size=12):
    """items: [(제목, 설명), …] — 골드 점 + 제목 + 설명."""
    cy = y
    for t, d in items:
        rect(slide, x, cy + 0.09, 0.11, 0.11, fill=num_color or pal["accent"],
             shape=MSO_SHAPE.OVAL)
        txt(slide, x + 0.28, cy, w - 0.28, 0.3, t, size=title_size, bold=True, color=pal["dark"])
        txt(slide, x + 0.28, cy + 0.32, w - 0.28, 0.6, d, size=size, color=pal["gray"],
            spacing=1.35)
        cy += 1.06 + gap
    return cy


# ---------------------------------------------------------------- 제안서
def cover_proposal(prs, spec):
    pal = spec["pal"]
    s = blank(prs)
    rect(s, 0, 0, 13.333, 7.5, fill=pal["dark"])
    # 왼쪽 세로 밴드 + 얇은 골드 선
    rect(s, 0, 0, 0.36, 7.5, fill=pal["dark2"])
    rect(s, 0.36, 0, 0.045, 7.5, fill=pal["accent"])
    # 우상단 라벨
    txt(s, 1.5, 0.95, 4.0, 0.3, spec["eyebrow"], size=11, bold=True, color=pal["accent"])
    hline(s, 1.5, 1.36, 1.4, pal["accent"], 2.2)

    txt(s, 1.5, 2.28, 10.2, 1.9, spec["cover_title"], size=46, bold=True, color=pal["light"],
        spacing=1.14)
    txt(s, 1.5, 4.12, 9.8, 0.9, spec["cover_sub"], size=15, color=C("#CBD5E1"), spacing=1.45)
    hline(s, 1.5, 5.28, 6.2, C("#334155"), 1.0)
    txt(s, 1.5, 5.5, 5.2, 0.3, "제안 대상", size=9.5, bold=True, color=pal["accent"])
    txt(s, 1.5, 5.78, 5.6, 0.4, spec["client"], size=13, bold=True, color=pal["light"])
    txt(s, 7.7, 5.5, 4.7, 0.3, "제출", size=9.5, bold=True, color=pal["accent"])
    txt(s, 7.7, 5.78, 4.7, 1.1, spec["submit"], size=11.5, color=C("#CBD5E1"), spacing=1.5)
    txt(s, 1.5, 6.95, 10.0, 0.26,
        "본 양식은 서식왕 제안서 양식입니다 · ○○ 부분을 회사 정보로 바꿔 쓰세요",
        size=7.5, color=C("#64748B"))
    return s


def toc(prs, spec):
    pal = spec["pal"]
    s = blank(prs)
    txt(s, 0.9, 0.66, 3.0, 0.3, "CONTENTS", size=10.5, bold=True, color=pal["accent"])
    txt(s, 0.9, 0.98, 6.0, 0.8, "목차", size=30, bold=True, color=pal["dark"])
    hline(s, 0.9, 1.86, 11.53, pal["line"], 1.0)
    cols = spec["toc"]
    for i, (no, title, desc) in enumerate(cols):
        cx = 0.9 + (i % 2) * 5.86
        cy = 2.32 + (i // 2) * 1.42
        txt(s, cx, cy, 0.75, 0.5, no, size=19, bold=True, color=pal["accent"])
        txt(s, cx + 0.78, cy + 0.02, 4.7, 0.34, title, size=15, bold=True, color=pal["dark"])
        txt(s, cx + 0.78, cy + 0.42, 4.7, 0.5, desc, size=10.5, color=pal["gray"], spacing=1.3)
        hline(s, cx, cy + 1.08, 4.9, pal["line"], 0.6)
    footer(s, spec, 2, spec["total"])
    return s


def slide_background(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "01", spec["bg_title"], spec["bg_kicker"])
    # 왼쪽: 현황
    txt(s, 0.9, 2.3, 5.4, 0.3, "현황", size=10, bold=True, color=pal["accent"])
    bullet_rows(s, 0.9, 2.66, 5.5, spec["bg_points"], pal, size=11, title_size=11.5)
    # 오른쪽: 과제 박스
    rect(s, 6.9, 2.26, 5.53, 3.9, fill=pal["soft"], line=pal["line"], lw=0.75,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.03)
    txt(s, 7.2, 2.5, 5.0, 0.3, "해결해야 할 과제", size=10, bold=True, color=pal["accent2"])
    cy = 2.94
    for i, (t, d) in enumerate(spec["needs"], 1):
        txt(s, 7.2, cy, 0.4, 0.3, f"{i:02d}", size=10.5, bold=True, color=pal["accent2"])
        txt(s, 7.62, cy, 4.55, 0.3, t, size=11.5, bold=True, color=pal["dark"])
        txt(s, 7.62, cy + 0.3, 4.55, 0.55, d, size=10, color=pal["gray"], spacing=1.3)
        cy += 1.06
    footer(s, spec, page, spec["total"])
    return s


def slide_solution(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "02", spec["sol_title"], spec["sol_kicker"])
    cards = spec["sol_cards"]
    cw, gap = 3.66, 0.28
    for i, (t, d, tag) in enumerate(cards):
        cx = 0.9 + i * (cw + gap)
        rect(s, cx, 2.3, cw, 3.55, fill=C("#FFFFFF"), line=pal["line"], lw=0.75,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
        rect(s, cx, 2.3, cw, 0.09, fill=pal["accent"] if i == 0 else pal["dark2"])
        txt(s, cx + 0.34, 2.62, 1.0, 0.3, f"0{i+1}", size=10, bold=True, color=pal["accent"])
        txt(s, cx + 0.34, 2.98, cw - 0.68, 0.7, t, size=15.5, bold=True, color=pal["dark"],
            spacing=1.2)
        hline(s, cx + 0.34, 3.86, 0.9, pal["accent"], 1.6)
        txt(s, cx + 0.34, 4.02, cw - 0.68, 1.3, d, size=10.5, color=pal["gray"], spacing=1.42)
        txt(s, cx + 0.34, 5.36, cw - 0.68, 0.3, tag, size=9, bold=True, color=pal["accent2"])
    footer(s, spec, page, spec["total"])
    return s


def slide_process(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "03", spec["proc_title"], spec["proc_kicker"])
    steps = spec["steps"]
    n = len(steps)
    x0, w = 0.9, 11.53
    sw = w / n
    for i, (t, d) in enumerate(steps):
        cx = x0 + i * sw
        shp = MSO_SHAPE.PENTAGON if i == 0 else MSO_SHAPE.CHEVRON
        rect(s, cx, 2.36, sw - 0.06, 0.86, fill=pal["dark"] if i % 2 == 0 else pal["dark2"],
             shape=shp)
        txt(s, cx + 0.18, 2.55, sw - 0.5, 0.3, f"STEP {i+1}", size=8.5, bold=True,
            color=pal["accent"], align=PP_ALIGN.CENTER)
        txt(s, cx + 0.1, 2.78, sw - 0.34, 0.34, t, size=11 if n > 4 else 12, bold=True,
            color=pal["light"], align=PP_ALIGN.CENTER)
        txt(s, cx + 0.12, 3.42, sw - 0.36, 1.3, d, size=9.5, color=pal["gray"], spacing=1.35,
            align=PP_ALIGN.CENTER)
    rect(s, 0.9, 4.86, 11.53, 1.3, fill=pal["tint"], line=pal["line"], lw=0.75,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
    txt(s, 1.2, 5.06, 2.4, 0.3, "핵심 관리", size=9.5, bold=True, color=pal["accent2"])
    txt(s, 1.2, 5.34, 10.9, 0.62, spec["proc_note"], size=10.5, color=pal["ink"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_schedule(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "04", spec["sched_title"], spec["sched_kicker"])
    rows = [["단계", "기간", "주요 활동", "산출물"]] + spec["sched_rows"]
    table(s, 0.9, 2.3, 7.0, rows, [1.15, 1.15, 3.0, 1.7], size=9.5, row_h=0.52,
          pal=pal, aligns=[PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.LEFT])
    # 오른쪽 간트
    txt(s, 8.25, 2.3, 4.2, 0.3, "공정표", size=9.5, bold=True, color=pal["accent2"])
    weeks = 12
    total_w = max(st + ln - 1 for _, st, ln in spec["gantt"])
    gx, gy, gw = 8.25, 2.72, 4.18
    cw = gw / weeks
    for w_ in range(weeks):
        rect(s, gx + w_ * cw, gy, cw - 0.02, 0.26,
             fill=pal["dark"] if w_ % 2 == 0 else pal["dark2"])
        txt(s, gx + w_ * cw, gy + 0.05, cw - 0.02, 0.2, str(w_ + 1), size=7, bold=True,
            color=pal["light"], align=PP_ALIGN.CENTER)
    spans = spec["gantt"]  # [(라벨, 시작주, 길이), …]
    for i, (label, start, length) in enumerate(spans):
        yy = gy + 0.4 + i * 0.62
        rect(s, gx, yy, gw, 0.44, fill=pal["tint"], line=None)
        bx = gx + (start - 1) / total_w * gw
        bw = max(0.34, length / total_w * gw - 0.03)
        rect(s, bx, yy + 0.07, bw, 0.3,
             fill=pal["accent"] if i % 2 == 0 else pal["dark2"],
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.25)
        txt(s, bx + 0.06, yy + 0.12, max(0.5, bw - 0.1), 0.22, label, size=7.5, bold=True,
            color=pal["light"])
    txt(s, 0.9, 5.62, 11.5, 0.9, spec["sched_note"], size=10, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_effect(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "05", spec["eff_title"], spec["eff_kicker"])
    cw, gap = 3.66, 0.28
    for i, (value, label) in enumerate(spec["kpis"]):
        cx = 0.9 + i * (cw + gap)
        rect(s, cx, 2.26, cw, 1.5, fill=pal["soft"], line=pal["line"], lw=0.75,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
        txt(s, cx + 0.34, 2.44, cw - 0.68, 0.6, value, size=26, bold=True, color=pal["accent2"])
        txt(s, cx + 0.34, 3.06, cw - 0.68, 0.55, label, size=10.5, color=pal["gray"],
            spacing=1.28)
    txt(s, 0.9, 3.98, 5.0, 0.3, "정량·정성 효과", size=10, bold=True, color=pal["accent2"])
    bullet_rows(s, 0.9, 4.3, 11.4, spec["effects"], pal, size=10, title_size=11.5)
    footer(s, spec, page, spec["total"])
    return s


def slide_price(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "06", spec["price_title"], spec["price_kicker"])
    rows = [["품명", "규격·사양", "수량", "단가", "금액"]] + spec["price_rows"]
    tbl = table(s, 0.9, 2.3, 7.7, rows, [1.86, 2.27, 0.72, 1.25, 1.6], size=9, row_h=0.46,
                pal=pal, aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER,
                                 PP_ALIGN.RIGHT, PP_ALIGN.RIGHT])
    # 합계 띠 — 표 아래 한 줄로
    ty = 2.3 + 0.46 * len(rows) + 0.14
    rect(s, 0.9, ty, 7.7, 0.52, fill=pal["dark"], shape=MSO_SHAPE.ROUNDED_RECTANGLE,
         radius=0.08)
    band_label = pal["accent"] if pal["accent"] != C("#1D4ED8") else C("#93C5FD")
    txt(s, 1.15, ty + 0.13, 3.0, 0.28, "합계 금액", size=9.5, bold=True, color=band_label)
    txt(s, 4.1, ty + 0.11, 4.3, 0.3, "금  ○,○○○,○○○ 원  (부가세 별도)", size=11.5, bold=True,
        color=C("#FFFFFF"), align=PP_ALIGN.RIGHT)
    # 우측 요약
    rect(s, 9.4, 2.3, 3.03, 2.9, fill=C("#FFFFFF"), line=pal["line"], lw=0.75,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
    txt(s, 9.7, 2.5, 2.5, 0.3, "견적 요약", size=10, bold=True, color=pal["accent2"])
    rows2 = ["공급가액", "부가세(10%)", "합계금액"]
    cy = 2.88
    for i, label in enumerate(rows2):
        txt(s, 9.7, cy, 1.4, 0.28, label, size=9.5, color=pal["gray"])
        txt(s, 11.0, cy, 1.15, 0.28, "○,○○○,○○○", size=9.5, color=pal["ink"],
            align=PP_ALIGN.RIGHT, bold=(i == 2))
        cy += 0.42
        if i < 2:
            hline(s, 9.7, cy - 0.06, 2.45, pal["line"], 0.5)
    hline(s, 9.7, cy - 0.06, 2.45, pal["accent"], 1.4)
    txt(s, 9.7, cy + 0.06, 2.45, 0.5, spec["price_terms"], size=8.5, color=pal["gray"],
        spacing=1.3)
    txt(s, 0.9, 5.9, 11.5, 0.85, spec["price_note"], size=9.5, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_closing(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    rect(s, 0, 0, 13.333, 2.5, fill=pal["dark"])
    txt(s, 0.9, 0.72, 8.0, 0.34, spec["closing_eyebrow"], size=10, bold=True, color=pal["accent"])
    txt(s, 0.9, 1.08, 10.5, 0.9, spec["closing_title"], size=27, bold=True, color=pal["light"])
    rows = [["구분", "내용", "구분", "내용"]] + spec["contact_rows"]
    table(s, 0.9, 2.86, 11.53, rows, [1.35, 4.4, 1.35, 4.43], size=9.5, row_h=0.42,
          pal=pal, aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    txt(s, 0.9, 5.6, 11.5, 0.8, spec["closing_msg"], size=11.5, color=pal["ink"], spacing=1.4)
    txt(s, 0.9, 6.5, 11.5, 0.34, "※ 이 양식은 서식왕(제안서·지명원 PPTX)에서 내려받았습니다. 회사 정보와 금액을 확인한 뒤 사용하세요.",
        size=8, color=pal["gray"])
    footer(s, spec, page, spec["total"])
    return s


# ---------------------------------------------------------------- 지명원
def cover_profile(prs, spec):
    pal = spec["pal"]
    s = blank(prs)
    rect(s, 0, 0, 13.333, 7.5, fill=pal["light"])
    rect(s, 0, 0, 5.1, 7.5, fill=pal["dark"])
    rect(s, 5.1, 0, 0.06, 7.5, fill=pal["accent"])
    # 왼쪽 회사 정보
    txt(s, 0.9, 1.1, 3.8, 0.3, spec["eyebrow"], size=10, bold=True, color=pal["accent"])
    hline(s, 0.9, 1.5, 1.2, pal["accent"], 2.2)
    txt(s, 0.9, 1.9, 3.9, 1.3, spec["company"], size=30, bold=True, color=pal["light"],
        spacing=1.18)
    txt(s, 0.9, 3.3, 3.9, 0.9, spec["tagline"], size=12, color=C("#CBD5E1"), spacing=1.45)
    txt(s, 0.9, 4.62, 3.9, 0.3, "대표이사", size=8.5, bold=True, color=pal["accent"])
    txt(s, 0.9, 4.88, 3.9, 0.3, "○○○", size=12, color=pal["light"])
    txt(s, 0.9, 5.42, 3.9, 0.3, "사업자등록번호", size=8.5, bold=True, color=pal["accent"])
    txt(s, 0.9, 5.68, 3.9, 0.3, "○○○-○○-○○○○○", size=12, color=pal["light"])
    txt(s, 0.9, 6.9, 4.0, 0.3, "2026", size=9, bold=True, color=C("#64748B"))
    # 오른쪽 제목
    txt(s, 5.7, 2.5, 7.0, 0.34, "COMPANY PROFILE", size=11, bold=True, color=pal["accent"])
    txt(s, 5.7, 2.92, 7.0, 2.0, spec["cover_title"], size=40, bold=True, color=pal["dark"],
        spacing=1.16)
    hline(s, 5.7, 4.9, 2.0, pal["accent"], 2.0)
    txt(s, 5.7, 5.14, 6.8, 1.0, spec["cover_sub"], size=12.5, color=pal["gray"], spacing=1.5)
    txt(s, 5.7, 6.86, 6.8, 0.3, "본 양식은 서식왕 지명원 양식입니다 · ○○ 부분을 회사 정보로 바꿔 쓰세요",
        size=7.5, color=pal["gray"])
    return s


def slide_overview(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "01", "회사 개요", "우리 회사의 기본 정보를 한 장으로 보여 줍니다")
    rows = [["항목", "내용", "항목", "내용"]] + spec["overview"]
    table(s, 0.9, 2.3, 11.53, rows, [1.5, 4.35, 1.5, 4.18], size=10, row_h=0.54,
          pal=pal, aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    txt(s, 0.9, 5.95, 11.5, 1.0, spec["overview_note"], size=10.5, color=pal["gray"],
        spacing=1.4)
    footer(s, spec, page, spec["total"])
    return s


def slide_history(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "02", "연혁", "설립부터 지금까지의 주요 발자취")
    nodes = spec["history"]
    y = 4.15
    hline(s, 1.0, y, 11.3, pal["line"], 2.0)
    step = 11.3 / (len(nodes) - 1)
    for i, (year, text) in enumerate(nodes):
        cx = 1.0 + i * step
        up = i % 2 == 0
        rect(s, cx - 0.11, y - 0.11, 0.22, 0.22, fill=pal["accent"], shape=MSO_SHAPE.OVAL)
        tx = min(max(cx - 1.05, 0.42), 13.333 - 0.42 - 2.1)
        if up:
            txt(s, cx - 0.7, y - 0.62, 1.4, 0.3, year, size=12, bold=True,
                color=pal["accent2"], align=PP_ALIGN.CENTER)
            txt(s, tx, y - 1.62, 2.1, 0.95, text, size=9.5, color=pal["ink"],
                spacing=1.3, align=PP_ALIGN.CENTER)
        else:
            txt(s, cx - 0.7, y + 0.34, 1.4, 0.3, year, size=12, bold=True,
                color=pal["accent2"], align=PP_ALIGN.CENTER)
            txt(s, tx, y + 0.72, 2.1, 0.95, text, size=9.5, color=pal["ink"],
                spacing=1.3, align=PP_ALIGN.CENTER)
    txt(s, 0.9, 6.1, 11.5, 0.7, spec["history_note"], size=10, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_org(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "03", "조직도", "현장을 움직이는 사람과 역할")
    # 대표
    rect(s, 5.2, 2.3, 2.85, 0.72, fill=pal["dark"], shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    txt(s, 5.2, 2.44, 2.85, 0.3, "대표이사  ○○○", size=12, bold=True, color=pal["light"],
        align=PP_ALIGN.CENTER)
    txt(s, 5.2, 2.7, 2.85, 0.24, spec["org_head_role"], size=8, color=pal["accent"],
        align=PP_ALIGN.CENTER)
    rect(s, 6.56, 3.02, 0.035, 0.34, fill=pal["line"])
    hline(s, 2.1, 3.36, 9.05, pal["line"], 1.2)
    units = spec["org_units"]
    cw = 2.9
    gap = 0.42
    total_w = len(units) * cw + (len(units) - 1) * gap
    x0 = (13.333 - total_w) / 2
    for i, (name, role, teams) in enumerate(units):
        cx = x0 + i * (cw + gap)
        vline(s, cx + cw / 2, 3.36, 0.3, pal["line"], 1.2)
        rect(s, cx, 3.66, cw, 0.6, fill=pal["dark2"], shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             radius=0.1)
        txt(s, cx, 3.78, cw, 0.28, name, size=11.5, bold=True, color=pal["light"],
            align=PP_ALIGN.CENTER)
        txt(s, cx, 4.02, cw, 0.2, role, size=8, color=pal["accent"], align=PP_ALIGN.CENTER)
        for j, tm in enumerate(teams):
            ty = 4.42 + j * 0.52
            rect(s, cx + 0.22, ty, cw - 0.44, 0.42, fill=pal["tint"], line=pal["line"], lw=0.6,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
            txt(s, cx + 0.22, ty + 0.09, cw - 0.44, 0.26, tm, size=9.5, color=pal["ink"],
                align=PP_ALIGN.CENTER)
    txt(s, 0.9, 6.1, 11.5, 0.7, spec["org_note"], size=9.5, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_license(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "04", "보유 면허·인증", "발주처가 먼저 확인하는 자격 요건")
    rows = [["면허·인증명", "등록번호", "발급기관", "취득일", "비고"]] + spec["licenses"]
    table(s, 0.9, 2.3, 11.53, rows, [3.05, 2.6, 2.6, 1.65, 1.63], size=9.5, row_h=0.5,
          pal=pal, aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER,
                           PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    txt(s, 0.9, 5.62, 5.6, 0.3, "이런 서류를 함께 냅니다", size=9.5, bold=True, color=pal["accent2"])
    txt(s, 0.9, 5.92, 11.5, 1.0, spec["license_docs"], size=9.5, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_works(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "05", "주요 실적", "같은 업종에서 해 본 일이 가장 큰 증거입니다")
    rows = [["사업명", "발주처", "기간", "규모(금액)"]]
    rows += spec["works"]
    table(s, 0.9, 2.3, 11.53, rows, [4.9, 3.0, 2.1, 1.53], size=9.5, row_h=0.56,
          pal=pal, aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT])
    txt(s, 0.9, 5.92, 11.5, 0.9, spec["works_note"], size=9.5, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_capacity(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "06", "보유 장비·기술인력", "말이 아니라 장비와 사람으로 보여 줍니다")
    txt(s, 0.9, 2.3, 5.6, 0.3, "주요 보유 장비", size=10, bold=True, color=pal["accent2"])
    rows = [["장비명", "규격·용량", "수량", "용도"]] + spec["equip"]
    table(s, 0.9, 2.64, 5.55, rows, [1.9, 1.55, 0.65, 1.45], size=9, row_h=0.5,
          pal=pal, aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    txt(s, 6.88, 2.3, 5.5, 0.3, "기술인력 현황", size=10, bold=True, color=pal["accent2"])
    rows2 = [["구분", "자격·면허", "인원", "경력"]]
    rows2 += spec["staff"]
    table(s, 6.88, 2.64, 5.54, rows2, [1.2, 2.15, 0.7, 1.49], size=9, row_h=0.5,
          pal=pal, aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    txt(s, 0.9, 5.72, 11.5, 1.1, spec["capacity_note"], size=9.5, color=pal["gray"], spacing=1.35)
    footer(s, spec, page, spec["total"])
    return s


def slide_location(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    section_head(s, spec, "07", "오시는 길", "방문·현장 미팅 전에 한 번 봐 주세요")
    # 지도 자리
    rect(s, 0.9, 2.3, 6.3, 3.6, fill=pal["tint"], line=pal["line"], lw=0.75,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.03)
    txt(s, 0.9, 4.0, 6.3, 0.34, "지도·약도를 여기에 붙이세요", size=11, bold=True,
        color=pal["gray"], align=PP_ALIGN.CENTER)
    txt(s, 0.9, 4.36, 6.3, 0.3, "(캡처한 지도를 붙여 넣거나 주소를 크게 적어 주세요)",
        size=9, color=pal["gray"], align=PP_ALIGN.CENTER)
    rows = spec["contact_rows"]
    cy = 2.34
    for label, value in rows:
        txt(s, 7.55, cy, 1.35, 0.3, label, size=9, bold=True, color=pal["accent2"])
        txt(s, 8.95, cy, 3.5, 0.55, value, size=10.5, color=pal["ink"], spacing=1.3)
        cy += 0.66
        hline(s, 7.55, cy - 0.14, 4.9, pal["line"], 0.5)
    txt(s, 7.55, cy + 0.06, 4.9, 0.8, spec["location_note"], size=9, color=pal["gray"],
        spacing=1.3)
    footer(s, spec, page, spec["total"])
    return s


def slide_profile_closing(prs, spec, page):
    pal = spec["pal"]
    s = blank(prs)
    rect(s, 0, 0, 13.333, 7.5, fill=pal["dark"])
    rect(s, 0, 0, 0.36, 7.5, fill=pal["dark2"])
    rect(s, 0.36, 0, 0.045, 7.5, fill=pal["accent"])
    txt(s, 1.5, 1.5, 9.5, 0.34, "THANK YOU", size=11, bold=True, color=pal["accent"])
    hline(s, 1.5, 1.92, 1.4, pal["accent"], 2.2)
    txt(s, 1.5, 2.5, 10.0, 1.8, spec["closing_title"], size=34, bold=True, color=pal["light"],
        spacing=1.2)
    txt(s, 1.5, 4.4, 9.8, 1.4, spec["closing_msg"], size=12.5, color=C("#CBD5E1"),
        spacing=1.55)
    hline(s, 1.5, 6.1, 6.0, C("#334155"), 1.0)
    txt(s, 1.5, 6.28, 6.0, 0.3, spec["company"], size=12, bold=True, color=pal["accent"])
    txt(s, 1.5, 6.6, 9.0, 0.3,
        "대표전화 ○○○-○○○○-○○○○  ·  이메일 ○○○@○○○.co.kr  ·  " + spec["homepage"],
        size=9, color=C("#94A3B8"))
    return s


# ---------------------------------------------------------------- 조립
def build_proposal(spec):
    pal = PALETTES[spec["palette"]]
    spec = dict(spec, pal=pal, total=9, title_short=spec["name"],
                company_line="(주)○○○○")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    spec["pal"] = pal
    cover_proposal(prs, spec)
    toc(prs, spec)
    slide_background(prs, spec, 3)
    slide_solution(prs, spec, 4)
    slide_process(prs, spec, 5)
    slide_schedule(prs, spec, 6)
    slide_effect(prs, spec, 7)
    slide_price(prs, spec, 8)
    slide_closing(prs, spec, 9)
    return prs, spec


def build_profile(spec):
    pal = PALETTES[spec["palette"]]
    spec = dict(spec, pal=pal, total=9, title_short=spec["name"], company_line=spec["company"])
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    cover_profile(prs, spec)
    slide_overview(prs, spec, 2)
    slide_history(prs, spec, 3)
    slide_org(prs, spec, 4)
    slide_license(prs, spec, 5)
    slide_works(prs, spec, 6)
    slide_capacity(prs, spec, 7)
    slide_location(prs, spec, 8)
    slide_profile_closing(prs, spec, 9)
    return prs, spec


# ---------------------------------------------------------------- 미리보기 HTML
HEX = {
    "navy": {"dark": "#0F172A", "dark2": "#1E293B", "accent": "#C9A227", "soft": "#F7F4EC",
             "line": "#DDE3EC", "ink": "#111827", "gray": "#64748B", "tint": "#F4F6FA"},
    "blue": {"dark": "#0B2545", "dark2": "#13315C", "accent": "#1D4ED8", "soft": "#EFF4FF",
             "line": "#D7E0F0", "ink": "#0F172A", "gray": "#5B6B84", "tint": "#F5F8FF"},
    "green": {"dark": "#0B2E23", "dark2": "#14483A", "accent": "#C9A227", "soft": "#F1F6F2",
              "line": "#D5E2D9", "ink": "#10241C", "gray": "#5C6B63", "tint": "#F4F8F5"},
}


def collect(slide):
    items = []
    for sh in slide.shapes:
        try:
            if sh.has_text_frame and sh.text_frame.text.strip():
                sizes = [r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs
                         if r.font.size is not None]
                mx = max(sizes) if sizes else 10
                lines = [ln.strip() for ln in sh.text_frame.text.split("\n") if ln.strip()]
                if lines:
                    items.append((mx, lines))
            elif sh.has_table:
                rows = []
                for r in sh.table.rows:
                    cells = [c.text.strip() for c in r.cells]
                    rows.append("  |  ".join(c for c in cells if c))
                items.append((9, [x for x in rows if x]))
        except Exception:  # noqa: BLE001
            continue
    return items


def preview_html(spec, path, prs):
    pal = HEX[spec["palette"]]
    esc = html.escape
    cards = []
    for i, slide in enumerate(prs.slides, 1):
        items = collect(slide)
        if not items:
            continue
        items.sort(key=lambda x: -x[0])
        title = " ".join(items[0][1])
        body = []
        for _, lines in items[1:]:
            for ln in lines:
                if ln != title and ln not in body:
                    body.append(ln)
        body = body[:26]
        cover = (i == 1)
        if cover:
            box = (f'<div class="sl cover" style="background:{pal["dark"]}">'
                   f'<div class="band" style="background:{pal["dark2"]}"></div>'
                   f'<div class="gold" style="background:{pal["accent"]}"></div>'
                   f'<div class="no" style="color:{pal["accent"]}">{i:02d}</div>'
                   f'<div class="t" style="color:#fff">{esc(title)}</div>'
                   f'<div class="b" style="color:#CBD5E1">'
                   + "<br>".join(esc(x) for x in body[:12]) +
                   '</div></div>')
        else:
            head = ""
            if body:
                head = f'<div class="hd" style="color:{pal["accent"]}">{esc(body[0])}</div>'
            lines = body[1:] if body and len(body[0]) < 40 else body
            box = (f'<div class="sl" style="border-color:{pal["line"]}">'
                   f'<div class="top" style="background:{pal["dark"]}">'
                   f'<span class="no2" style="color:{pal["accent"]}">{i:02d}</span>'
                   f'<span class="t2">{esc(title)}</span></div>'
                   f'{head}<div class="b" style="color:{pal["gray"]}">'
                   + "<br>".join(esc(x) for x in lines[:22]) +
                   f'</div><div class="ft" style="color:{pal["gray"]}">{esc(spec["name"])}'
                   f'  ·  {i:02d} / 09</div></div>')
        cards.append(box)
    size_kb = max(1, int(os.path.getsize(path) / 1024))
    doc = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(spec["name"])} · PPTX 미리보기 · 서식왕</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#eef1f6;font-family:"Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",sans-serif;color:#0f172a}}
.top{{background:#0f172a;color:#fff;padding:16px 18px 14px}}
.top h1{{margin:0;font-size:16px;letter-spacing:-.01em}}
.top p{{margin:6px 0 0;font-size:11.5px;color:#CBD5E1}}
.top .btn{{display:inline-flex;align-items:center;gap:6px;margin-top:12px;background:#C9A227;color:#1a1300;
  font-size:12px;font-weight:800;padding:9px 14px;border-radius:6px;text-decoration:none}}
.wrap{{padding:14px;display:grid;gap:12px;max-width:960px;margin:0 auto}}
.sl{{position:relative;background:#fff;border:1px solid #dde3ec;border-radius:8px;padding:0 0 12px;overflow:hidden;
  box-shadow:0 1px 2px #0f172a12}}
.sl .top{{background:#0f172a;padding:1px 0 0}}
.sl .top{{display:flex;align-items:center;gap:8px;padding:8px 12px}}
.no2{{font-size:11px;font-weight:900}}
.t2{{color:#fff;font-size:12.5px;font-weight:800}}
.hd{{padding:10px 12px 0;font-size:11px;font-weight:800}}
.sl .b{{padding:8px 12px 0;font-size:11px;line-height:1.6;word-break:keep-all}}
.sl .ft{{padding:8px 12px 0;font-size:9.5px;opacity:.75}}
.cover{{padding:0;min-height:190px}}
.cover .band{{position:absolute;left:0;top:0;width:22px;height:100%}}
.cover .gold{{position:absolute;left:22px;top:0;width:3px;height:100%}}
.cover .no{{position:absolute;right:14px;top:12px;font-size:11px;font-weight:900}}
.cover .t{{padding:40px 22px 0 44px;font-size:17px;font-weight:900;line-height:1.45;white-space:pre-line}}
.cover .b{{padding:10px 22px 22px 44px;font-size:11px;line-height:1.6}}
.note{{max-width:960px;margin:0 auto 24px;padding:0 16px;font-size:10.5px;color:#64748b;line-height:1.6}}
</style></head><body>
<div class="top"><h1>{esc(spec["name"])}</h1>
<p>{len(prs.slides)}장 구성 · 16:9 와이드 · {size_kb:,}KB · PowerPoint(.pptx)</p>
<a class="btn" href="{esc(spec["rel"])}" download>⬇ PPTX 내려받기</a></div>
<div class="wrap">{''.join(cards)}</div>
<p class="note">이 화면은 슬라이드 내용을 요약해 보여 주는 미리보기입니다. 글꼴·여백은 실제 PPTX(맑은 고딕 기준)와 조금 다를 수 있습니다.
○○ 부분을 회사 정보로 바꿔 쓰세요.</p>
<script>
/* 앱은 이 HTML 을 iframe(srcdoc)으로 넣어 base 가 앱 루트라 forms/… 가 그대로 맞습니다.
   파일을 직접 열었을 때(base 가 previews/…)만 두 단계 위로 바꿔 줍니다. */
(function () {{
  var a = document.querySelector(".btn");
  if (!a) return;
  if (document.baseURI.indexOf("/previews/") > -1) {{
    a.setAttribute("href", "../../" + a.getAttribute("href"));
  }}
}})();
</script>
</body></html>"""
    os.makedirs(PREV, exist_ok=True)
    out = os.path.join(PREV, os.path.basename(spec["rel"]) + ".html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    return out


# ---------------------------------------------------------------- 색인 항목
KW_COMMON = ["PPT", "PPTX", "파워포인트", "피피티", "프레젠테이션", "슬라이드", "발표자료"]
NOTE_P = "표지·목차·배경·솔루션·공정·일정·기대효과·견적·연락 순서의 9장. ○○만 회사 정보로 바꿔 쓰세요."
NOTE_D = "표지·개요·연혁·조직도·면허·실적·장비·오시는 길 순서의 9장. 회사 정보만 채우면 바로 제출할 수 있습니다."


def entry_of(spec, path, kind):
    rel = "forms/pptx/" + os.path.basename(path)
    kws = KW_COMMON + [spec["name"], spec["name"].replace(" 지명원", "").replace(" 제안서", "")]
    if kind == "proposal":
        kws += ["제안서", "사업제안", "제안", "수주", "입찰"]
    else:
        kws += ["지명원", "회사소개서", "회사소개", "프로필", "company profile", "수주", "입찰"]
    kw = []
    for k in kws:
        if k and k not in kw:
            kw.append(k)
    return {
        "id": spec["id"], "name": spec["name"], "cat": "제안서·지명원",
        "subcat": "제안서" if kind == "proposal" else "지명원",
        "agency": "서식왕 자체 양식", "source": "서식왕 (직접 제작 · PowerPoint)",
        "basis": "법정 서식 아님 · 서식왕 제작 PPTX 양식",
        "kw": kw, "note": NOTE_P if kind == "proposal" else NOTE_D,
        "formats": [{"type": "pptx", "url": rel, "size": os.path.getsize(path),
                     "filename": spec["name"] + ".pptx", "label": "파워포인트(PPTX)"}],
        "type": "pptx", "xlsxTier": None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("proposal", "profile"))
    ap.add_argument("--index", action="store_true", help="색인(forms.js·entries.json)에도 합칩니다")
    args = ap.parse_args()

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pptx_specs as SP

    os.makedirs(OUT, exist_ok=True)
    jobs = []
    if args.only != "profile":
        jobs += [(s, "proposal") for s in SP.PROPOSALS]
    if args.only != "proposal":
        jobs += [(s, "profile") for s in SP.PROFILES]

    entries, made = [], []
    for spec, kind in jobs:
        prs, full = (build_proposal if kind == "proposal" else build_profile)(spec)
        path = os.path.join(OUT, spec["id"] + ".pptx")
        prs.save(path)
        full["rel"] = "forms/pptx/" + os.path.basename(path)
        prev = preview_html(full, path, prs)
        entries.append(entry_of(full, path, kind))
        made.append((spec["name"], os.path.getsize(path), len(prs.slides), os.path.basename(prev)))
        print(f"  {spec['name']:22s} {os.path.getsize(path)//1024:4d}KB · {len(prs.slides)}장 · {os.path.basename(prev)}")

    print(f"\nPPTX {len(made)}종 생성 → {OUT}")
    if args.index:
        from build_service import merge_index
        total, before = merge_index(entries)
        print(f"색인 반영: {before}종 → {total}종")
    json.dump([{"name": n, "size": s, "slides": c, "preview": p} for n, s, c, p in made],
              open(os.path.join(ROOT, "data/pptx-report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
