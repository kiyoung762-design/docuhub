#!/usr/bin/env python3
"""공사 착공·준공 계열 '법령 별지 원본' 3종을 색인에 넣습니다.

    python3 tools/add_constr_official.py --dry
    python3 tools/add_constr_official.py

- 위험저수지·댐 정비사업 착공계 (저수지·댐의 안전관리 및 재해예방에 관한 법률 시행규칙 별지 제4호서식)
- 위험저수지·댐 정비사업 준공계 (같은 규칙 별지 제6호서식)
- 현장배치확인표 (건설산업기본법 시행규칙 별지 제25호서식)
HWP·PDF 를 내려받아 시그니처까지 확인한 것만 넣고, 가능하면 엑셀 변환본도 붙입니다.
색인은 add-only — data/civil.json 은 건드리지 않습니다.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hwp_to_xlsx  # noqa: E402
from build_service import merge_index  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORM = "https://www.law.go.kr/LSW/flDownload.do?flSeq={fl}"
PAGE = "https://www.law.go.kr/LSW/lsBylInfoPLinkR.do?bylSeq={bylSeq}&lsiSeq={lsiSeq}"

ITEMS = [
    {
        "id": "law-13695115",
        "name": "위험저수지·댐 정비사업 착공계",
        "cat": "건설·설비·안전",
        "agency": "행정안전부",
        "basis": "「저수지·댐의 안전관리 및 재해예방에 관한 법률 시행규칙」 [별지 제4호서식]",
        "kw": ["착공계", "착공", "정비사업", "저수지", "댐", "사업시행자", "공정표"],
        "note": "댐·저수지 정비사업 시행자가 시·도지사에게 내는 착공계. 일반 공사는 서식왕 「착공계」를 쓰세요.",
        "bylSeq": "13695115", "lsiSeq": "235337",
        "hwpFl": "107283127", "pdfFl": "107283129",
    },
    {
        "id": "law-13695119",
        "name": "위험저수지·댐 정비사업 준공계",
        "cat": "건설·설비·안전",
        "agency": "행정안전부",
        "basis": "「저수지·댐의 안전관리 및 재해예방에 관한 법률 시행규칙」 [별지 제6호서식]",
        "kw": ["준공계", "준공", "준공검사", "정비사업", "저수지", "댐"],
        "note": "댐·저수지 정비사업 준공검사 신청용 준공계. 일반 공사·납품은 서식왕 「준공계(납품완료계)」를 쓰세요.",
        "bylSeq": "13695119", "lsiSeq": "235337",
        "hwpFl": "107283139", "pdfFl": "107283141",
    },
    {
        "id": "law-17897285",
        "name": "현장배치확인표(건설기술인 현장 배치)",
        "cat": "건설·설비·안전",
        "agency": "국토교통부",
        "basis": "「건설산업기본법 시행규칙」 [별지 제25호서식]",
        "kw": ["현장배치확인표", "배치확인", "건설기술인", "현장대리인", "현장기술인", "기술인 배치"],
        "note": "건설기술인을 배치하면 배치일부터 7일 이내에 발주자 확인을 받는 표(시행규칙 제31조). 착공계와 함께 내면 좋습니다.",
        "bylSeq": "17897285", "lsiSeq": "282375",
        "hwpFl": "160097347", "pdfFl": "160097349",
    },
]


def check(url, kind):
    """내려받아 HTTP 200 + 파일 시그니처를 확인하고 크기를 돌려줍니다."""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": hwp_to_xlsx.UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        data = r.read()
    if kind == "hwp" and not data.startswith(b"\xd0\xcf\x11\xe0"):
        raise RuntimeError("HWP 시그니처 아님")
    if kind == "pdf" and not data.startswith(b"%PDF"):
        raise RuntimeError("PDF 시그니처 아님")
    return len(data)


def build_entry(it, sizes):
    fmts = []
    if it.get("pdfFl"):
        fmts.append({"type": "pdf", "url": FORM.format(fl=it["pdfFl"]), "size": sizes.get("pdf")})
    if it.get("hwpFl"):
        fmts.append({"type": "hwp", "url": FORM.format(fl=it["hwpFl"]), "size": sizes.get("hwp")})
    return {
        "id": it["id"], "name": it["name"], "cat": it["cat"], "agency": it["agency"],
        "source": "법제처 국가법령정보센터", "basis": it["basis"], "kw": it["kw"],
        "note": it["note"],
        "page": PAGE.format(bylSeq=it["bylSeq"], lsiSeq=it["lsiSeq"]),
        "pageLabel": "법령 원문·서식 보기",
        "formats": fmts, "type": "law",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-xlsx", action="store_true")
    args = ap.parse_args()

    old = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    have = {e["id"] for e in old}
    print(f"기존 색인 {len(old)}종")

    entries = []
    for it in ITEMS:
        if it["id"] in have and it["id"] not in {"law-13695115", "law-13695119", "law-17897285"}:
            print("!! 이미 있는 id:", it["id"])
            return 1
        sizes = {}
        for kind, fl in (("hwp", it.get("hwpFl")), ("pdf", it.get("pdfFl"))):
            url = FORM.format(fl=fl)
            try:
                sizes[kind] = check(url, kind)
            except Exception as e:  # noqa: BLE001
                print(f"!! {it['name']} {kind} 확인 실패: {e}")
                return 1
        try:
            pg = check(PAGE.format(bylSeq=it["bylSeq"], lsiSeq=it["lsiSeq"]), "html")
        except Exception as e:  # noqa: BLE001
            print(f"!! {it['name']} 안내페이지 확인 실패: {e}")
            return 1
        print(f"  ok  {it['name']:28s} hwp {sizes['hwp']:>6d}B · pdf {sizes.get('pdf', 0):>6d}B · page {pg:>6d}B")
        entries.append(build_entry(it, sizes))

    if args.dry:
        return 0

    if not args.no_xlsx:
        for e in entries:
            r = hwp_to_xlsx.convert_one(e)
            tier = r.get("tier")
            if tier in ("clean", "rough"):
                path = os.path.join(ROOT, r["file"])
                e["formats"].append({
                    "type": "xlsx", "url": r["file"], "size": os.path.getsize(path),
                    "filename": os.path.basename(path),
                    "label": "엑셀" if tier == "clean" else "엑셀(참고용)",
                    "note": tier,
                })
                e["xlsxTier"] = tier
                e["xlsxOk"] = tier == "clean"
                print(f"  엑셀 {tier:5s} {r['file']}")
            else:
                print(f"  엑셀 제외({tier}) {e['name']} — {r.get('error', '')}")

    total, before = merge_index(entries)
    print(f"색인 반영: {before}종 → {total}종")
    return 0


if __name__ == "__main__":
    sys.exit(main())
