#!/usr/bin/env python3
"""이미 만들어진 docx 서식 맨 위에 문서번호·결재란을 끼워 넣습니다 (배포 보조 도구).

build_corp_docs.py 처럼 자체 그리기 함수로 만든 문서(정관·의사록 등)는
서식 정의(spec)를 새 틀로 다시 그릴 수 없어, 만들어진 파일의 맨 앞에
문서 관리 정보만 덧붙입니다. 본문은 건드리지 않습니다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx import Document  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

import premium_dsl as P  # noqa: E402
from build_forms import _border, _cell_text, configure_table, para  # noqa: E402


def _approval_table(doc, labels):
    n = len(labels)
    table = doc.add_table(rows=2, cols=n * 2)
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
        th.set(qn("w:val"), str(int(__import__("docx").shared.Cm(h).twips)))
        th.set(qn("w:hRule"), "atLeast")
        trPr.append(th)
    configure_table(table, widths)
    return table


def add_header(path, s):
    doc = Document(path)
    body = doc.element.body
    labels = P.approval_labels(s)
    code, keep = P.sub_meta(s)

    made = []
    p = para(doc, f"문서번호   {code}-20  -          ·          보존연한 {keep} (권장)",
             size=7.8, color="98A0B2", align_="left", before=0, after=3)
    made.append(p._p)
    if labels:
        made.append(_approval_table(doc, labels)._tbl)
    for el in reversed(made):
        body.remove(el)
        body.insert(0, el)
    doc.save(path)
    return path
