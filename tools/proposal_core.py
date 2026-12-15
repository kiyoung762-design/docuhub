#!/usr/bin/env python3
"""서식왕 「제안서」 시리즈를 그리는 공통 도구.

sales_core.py 의 표·시트 규격(A4·맑은 고딕·머리글 음영·인쇄영역)을 그대로 잇고,
제안서에 필요한 것만 더했습니다.

· 맨 위 문서 관리 줄(문서번호·보존연한)과 결재란(담당 → 팀장 → 부서장 → 대표)
· 본문 뒤 「작 성 요 령」·「유 의 사 항」 — 제안서를 처음 쓰는 사람이 바로 따라 쓰도록
· xlsx 는 sales_core.build_book 그대로 (여러 시트·수식·드롭다운·사용안내 시트)

법정 서식이 아니라 서식왕이 직접 설계한 참고용 양식입니다. 다른 서식 사이트의
파일을 쓰지 않았고, 표 구성은 제안·입찰 실무 관행을 바탕으로 새로 짰습니다.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_civil as bc  # noqa: E402
import sales_core as sc  # noqa: E402
from build_forms import (  # noqa: E402
    new_doc, doc_title, para, heading, write_lines, sign_block, section_note,
    _border, _cell_text, configure_table,
)
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/proposal")

DOC_PREFIX = "PRP"          # 제안서 계열 문서번호 접두어
RETENTION = "5년"           # 계약·거래 판단 근거로 남는 문서라 5년을 권장값으로 둡니다
APPROVAL = ["담당", "팀장", "부서장", "대표"]


# ---------------------------------------------------------------- 문서 관리 줄·결재란
def doc_band(doc, s):
    labels = s.get("approval", APPROVAL)
    keep = s.get("retain", RETENTION)
    para(doc, f"문서번호   {DOC_PREFIX}-20  -          ·          보존연한 {keep} (권장)",
         size=7.8, color="98A0B2", align_="left", before=0, after=3)
    if not labels:
        return
    n = len(labels)
    table = doc.add_table(rows=2, cols=n * 2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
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
    for row, h in zip(table.rows, (0.85, 1.2)):
        trPr = row._tr.get_or_add_trPr()
        th = OxmlElement("w:trHeight")
        th.set(qn("w:val"), str(int(Cm(h).twips)))
        th.set(qn("w:hRule"), "atLeast")
        trPr.append(th)
    configure_table(table, widths)


def write_guide(doc, s):
    """작성요령·유의사항 — 본문 뒤에 붙입니다. 제안서는 처음 쓰는 사람이 많습니다."""
    guide = s.get("guide") or []
    notes = s.get("notes") or []
    if guide:
        p = para(doc, "작 성 요 령", size=8.8, bold=True, color="3F4A5F", before=12, after=2)
        for r in p.runs:
            r.font.bold = True
        for i, g in enumerate(guide):
            text = re.sub(r"^\s*\d+\.\s*", "", g)   # spec 에 번호를 적어 둔 경우 중복 방지
            para(doc, f"{i + 1}. {text}", size=8.2, color="4A5568", after=1, indent=0.0)
    if notes:
        para(doc, "유 의 사 항", size=8.8, bold=True, color="3F4A5F", before=9, after=2)
        section_note(doc, notes)


# ---------------------------------------------------------------- DOCX
AVAIL_CM = sc.AVAIL_CM


def _table(doc, spec):
    spec = dict(spec)
    spec["widths"] = sc._fit(spec["widths"])
    tb = bc._data_table(doc, spec)
    # 미리 적어 두는 첫 열(항목명·구분 등) — docx 표도 xlsx 처럼 채워 둡니다
    fixed = spec.get("fixed") or []
    if fixed and len(tb.rows) > 1:
        for k, item in enumerate(fixed[:len(tb.rows) - 1]):
            cell = tb.rows[k + 1].cells[0]
            text = item[0] if isinstance(item, (list, tuple)) else item
            _cell_text(cell, text, size=9.2, align_="left")
    return tb


def build_doc(spec, path):
    d = new_doc()
    if spec.get("band", True):
        doc_band(d, spec)
    blocks = spec["blocks"]
    for kind, value in blocks:
        if kind == "title":
            title, sub = value if isinstance(value, (list, tuple)) else (value, None)
            doc_title(d, title, sub)
        elif kind in ("meta", "kv"):
            bc._four(d, value)
        elif kind == "para":
            para(d, value, size=10.5, before=4, after=4)
        elif kind == "para_b":
            para(d, value, size=10.5, bold=True, before=6, after=3)
        elif kind == "small":
            para(d, value, size=9, color="4A5568", before=2, after=3)
        elif kind == "right":
            para(d, value, size=10.5, align_="right", before=2, after=2)
        elif kind == "center":
            para(d, value, size=10.5, align_="center", before=2, after=4)
        elif kind == "heading":
            heading(d, value)
        elif kind == "lines":
            write_lines(d, value if isinstance(value, int) else 3)
        elif kind == "table":
            _table(d, value)
        elif kind == "sign":
            sign_block(d, who=value)
        elif kind == "note":
            section_note(d, value)
        elif kind == "check":
            head, items = value
            widths = sc._fit([1.4, 12.0, 3.6])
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
                    _cell_text(cells[i], t, size=9.5,
                               align_="center" if i == 0 else "left")
                    for edge in ("top", "bottom", "left", "right"):
                        _border(cells[i], edge, sz=4, color="C8CEDC")
            configure_table(tb, widths)
            para(d, "", size=4, after=4)
        elif kind == "pagebreak":
            d.add_page_break()
        else:
            raise ValueError("모르는 블록: " + kind)
    write_guide(d, spec)
    d.save(path)
    return path


# ---------------------------------------------------------------- XLSX
def build_book(spec, path):
    return sc.build_book(spec, path)


# ---------------------------------------------------------------- 색인 항목
def entry(spec, files):
    """forms.js·entries.json 에 넣을 항목. files: [(파일명, 라벨)]"""
    formats = []
    for name, label in files:
        ext = name.rsplit(".", 1)[1]
        formats.append({"type": ext, "url": "forms/proposal/" + name,
                        "size": os.path.getsize(os.path.join(OUT, name)),
                        "filename": name, "label": label})
    return {
        "id": spec.get("id", "proposal-" + spec["slug"]),
        "name": spec["name"],
        "cat": spec.get("cat", "민간·회사"),
        "subcat": spec.get("subcat", "제안서"),
        "agency": spec.get("agency", "서식왕 자체 양식 · 제안서 시리즈"),
        "source": "서식왕 (직접 제작)",
        "basis": spec.get("basis", "법정 서식 아님 · 제안·입찰 실무 관용 양식"),
        "kw": spec.get("kw", []),
        "note": spec["note"],
        "formats": formats,
        "type": "civil",
    }
