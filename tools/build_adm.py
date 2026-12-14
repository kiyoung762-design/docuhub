#!/usr/bin/env python3
"""행정규칙(고시·예규) 별지서식 색인 data/adm.json 을 만듭니다.

    python3 tools/build_adm.py            # data/adm.json 갱신
    python3 tools/build_index.py          # forms.js 에 합치기

선택 목록은 data/selection_adm.json, 파일 주소(flSeq)는
data/candidates_adm_pool.json(tools/harvest_adm_byl.py 결과)에서 가져옵니다.
링크 생존 확인은 tools/verify_links.py 가 따로 합니다.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_index import keywords  # noqa: E402

ADM_PAGE = "https://www.law.go.kr/LSW/admRulBylInfoPLinkR.do?bylSeq={bylSeq}&admRulSeq={admRulSeq}"
FORM_URL = "https://www.law.go.kr/LSW/flDownload.do?flSeq={fl}"


def basis_of(row):
    m = re.match(r"^\[([^\]]+)\]", row["title"])
    prefix = m.group(1).strip() if m else ""
    rule = row["rule"].strip()
    return f"「{rule}」" + (f" [{prefix}]" if prefix else "")


def build_entry(sel, row):
    formats = []
    if row.get("pdfFl"):
        formats.append({"type": "pdf", "url": FORM_URL.format(fl=row["pdfFl"])})
    if row.get("hwpFl"):
        formats.append({"type": "hwp", "url": FORM_URL.format(fl=row["hwpFl"])})
    e = {
        "id": "adm-" + row["bylSeq"],
        "name": sel["name"],
        "cat": sel.get("cat", "근로복지·산재"),
        "agency": sel["agency"],
        "source": "법제처 국가법령정보센터 행정규칙 별지서식",
        "basis": basis_of(row),
        "kw": keywords(sel["name"]),
        "page": ADM_PAGE.format(bylSeq=row["bylSeq"], admRulSeq=row["admRulSeq"]),
        "pageLabel": "별지서식 원문·내려받기",
        "formats": formats,
        "type": "adm",
    }
    if sel.get("note"):
        e["note"] = sel["note"]
    return e


def main():
    sel = json.load(open(os.path.join(ROOT, "data/selection_adm.json"), encoding="utf-8"))
    extra = os.path.join(ROOT, "data/selection_adm_corp.json")
    if os.path.isfile(extra):
        sel += json.load(open(extra, encoding="utf-8"))
    pool = {(r["bylSeq"], r["admRulSeq"]): r for r in
            json.load(open(os.path.join(ROOT, "data/candidates_adm_pool.json"), encoding="utf-8"))}
    out, missing = [], []
    for s in sel:
        row = pool.get((s["bylSeq"], s["admRulSeq"]))
        if not row:
            missing.append(s["bylSeq"])
            continue
        if not (row.get("hwpFl") or row.get("pdfFl")):
            missing.append(s["bylSeq"] + "(파일 없음)")
            continue
        out.append(build_entry(s, row))
    if missing:
        print("!! 후보에서 찾지 못한 항목:", ", ".join(missing))
        return 1
    json.dump(out, open(os.path.join(ROOT, "data/adm.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"행정규칙 별지 {len(out)}종 → data/adm.json")
    for e in out:
        print(f"  {e['name'][:38]:38s} | {e['basis'][:52]:52s} | {','.join(f['type'] for f in e['formats'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
