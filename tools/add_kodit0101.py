#!/usr/bin/env python3
"""2027-01-01 공식 기관 서식 수확 — 신용보증기금(KODIT) 업무서식 게시판 6종.

    python3 tools/add_kodit0101.py --collect   # 목록 수집 → data/kodit0101.json
    python3 tools/add_kodit0101.py --verify    # GET 200 + 시그니처 확인 → data/kodit0101_verify.json
    python3 tools/add_kodit0101.py --apply     # 확인 통과분만 색인에 합치기 (add-only)

원천: https://www.kodit.co.kr/kodit/na/ntt/selectNttList.do?bbsId=<bbs>&mi=<mi>&currPage=<page>
파일: https://www.kodit.co.kr/common/nttFileDownload.do?fileKey=<32hex>   (GET, Referer 불필요)
게시판: 56 보증용 · 58 보험용 · 59 산업기반신용보증용 · 60 금융기관용 · 57 개인신용정보주체 권리행사용 · 264 창업기업용

- 약관·안내문·매뉴얼·가이드·이용절차·설명서는 서식이 아니라 제외.
- .doc 전용 행(지원 형식 없음)은 제외. hwp/hwpx/pdf 만 색인.
- 게시판이 다르면 같은 이름이 겹칠 수 있어 날짜가 가장 최근인 행만 남긴다.
- 기존 색인과 이름이 겹치면 RENAME 으로 구분한다.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import SIGNATURES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, "data/kodit0101.json")
VER = os.path.join(ROOT, "data/kodit0101_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

LIST_URL = "https://www.kodit.co.kr/kodit/na/ntt/selectNttList.do?bbsId=%s&mi=%s&currPage=%s"
FILE_URL = "https://www.kodit.co.kr/common/nttFileDownload.do?fileKey=%s"
PAGE_URL = "https://www.kodit.co.kr/kodit/na/ntt/selectNttList.do?bbsId=%s&mi=%s"
PAGE_LABEL = "신용보증기금 업무서식"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# (bbsId, mi, 게시판 이름, 분야)
BOARDS = [
    ("56", "2662", "보증용", "금융·은행"),
    ("58", "2664", "보험용", "금융·은행"),
    ("59", "2665", "산업기반신용보증용", "금융·은행"),
    ("60", "2666", "금융기관용", "금융·은행"),
    ("57", "2667", "개인신용정보주체 권리행사용", "민원·증명"),
    ("264", "2663", "창업기업용", "회사·경영"),
]
BOARD_NAME = {b[0]: b[2] for b in BOARDS}
CAT_BY_BOARD = {b[0]: b[3] for b in BOARDS}

SKIP_WORDS = ("약관", "안내문", "매뉴얼", "가이드", "이용절차", "설명서", "해설")
KEEP_WITH = ("확인서", "청약서")  # '약관교부 및 중요사항 설명 확인서' 처럼 약관을 인용하는 서식은 남김

# 게시판·번호별로 행 하나에 서로 다른 서식이 여럿일 때: (이름, [파일명 조각(소문자)…])
SPLIT = {
    ("56", "19"): [
        ("M&A기본계획서(3억원 초과용)", ["3억원 초과용)"]),
        ("M&A기본계획서(3억원 이하용)", ["3억원 이하용)"]),
    ],
    ("56", "9"): [
        ("사업계획서(나들가게)", ["사업계획서(나들가게).hwp"]),
    ],
    ("56", "14"): [
        ("지식재산보증 지식재산 보유 현황 및 판매계획", ["보유 현황 및 판매계획"]),
    ],
}
# 기존 색인과 이름이 겹치거나 너무 일반적인 이름 → 구분 이름
RENAME = {
    ("59", "4"): "신용보증기금 고객정보 활용동의서",
    ("57", "2"): "신용정보 정정신청서(신용보증기금)",
    ("57", "1"): "신용정보 열람신청서(신용보증기금)",
    ("60", "17"): "신용보증기금 신용보증신청서(금융기관용)",
    ("60", "5"): "보증채무이행청구서(신용보증기금)",
    ("60", "4"): "송금요청서(신용보증기금)",
    ("60", "10"): "대위변제증서(신용보증기금)",
    ("60", "8"): "지명채권양도통지서(신용보증기금)",
    ("60", "9"): "어음상 권리 양도증서(신용보증기금)",
    ("56", "25"): "신보 기업개요표",
    ("56", "26"): "신보 기업개요표(작성 예시)",
    ("56", "7"): "신보 시설투자계획서",
    ("56", "6"): "신보 자금사용내역서",
    ("56", "5"): "신보 계약이행완료 확인서",
    ("56", "4"): "신보 건설공사대금 지급액 확인서",
    ("56", "2"): "신용보증 조건변경 신청서(신용보증기금)",
    ("56", "1"): "신보 금융거래확인서",
    ("56", "17"): "보증해지금액 조정 요청서(신용보증기금)",
    ("56", "27"): "보증료 환급계좌 등록 신청서(신용보증기금)",
    ("264", "3"): "사업자등록신청서(창업기업보증용)",
    ("264", "5"): "법인설립신고 및 사업자등록신청서(창업기업보증용)",
    ("264", "4"): "법인설립신고서(창업기업보증용)",
    ("264", "1"): "정관(창업기업보증용)",
    ("264", "17"): "사업계획서(창업기업보증용)",
    ("264", "18"): "사업계획서(혁신스타트업보증용)",
    ("264", "16"): "사업계획서(예비창업가 육성보증용)",
    ("264", "6"): "신보 창업스쿨 수강신청서",
    ("58", "25"): "매출채권보험 청약서(신용보증기금)",
    ("58", "24"): "어음보험 청약서(신용보증기금)",
    ("58", "19"): "매출채권보험 보험해지 신청서",
    ("58", "14"): "보험금지급청구서(다사랑·한사랑보험용)",
    ("58", "13"): "보험금지급청구서(어음보험용)",
    ("58", "12"): "보험금지급청구서(하나보험용)",
    ("58", "11"): "보험금지급청구서(일석e조보험용)",
    ("59", "2"): "산업기반신용보증신청서(SOC보증부)",
    ("59", "5"): "산업기반신용보증 금융거래확인서(신용보증기금)",
    ("59", "3"): "산업기반신용보증 조건변경신청서",
    ("59", "1"): "산업기반신용보증 기업개요표",
    ("60", "19"): "조기 대위변제 동의서(새출발기금 신청차주용)",
    ("60", "16"): "신용보증신청서(은행권청년창업재단 수탁보증)",
    ("56", "29"): "확약서(예비창업가 육성보증용)",
    ("56", "30"): "ESG 현황조사표(신용보증기금)",
    ("56", "22"): "책임경영이행약정 설명서",
    ("56", "28"): "온비즈 사용 매뉴얼",
    ("56", "3"): "국세청 홈택스 서비스 이용절차",
    ("56", "11"): "중소기업 건강진단 신청서",
    ("56", "15"): "지식재산보증 자금사용내역서",
    ("56", "13"): "지식재산보증 R&D 성과보고서",
    ("56", "12"): "지식재산보증 IP초기기업 지원프로그램 사업계획서",
    ("56", "14"): "지식재산보증 지식재산 보유 현황 및 판매계획",
    ("60", "2"): "자동신용보증 실행해지통지서",
    ("264", "15"): "고객정보 활용동의서(청년창업재단 수탁보증·순수개인·재단제출용)",
    ("264", "14"): "고객정보 활용동의서(청년창업재단 수탁보증·법인기업·재단제출용)",
    ("264", "13"): "고객정보 활용동의서(청년창업재단 수탁보증·개인기업·재단제출용)",
    ("264", "12"): "고객정보 활용동의서(청년창업재단 수탁보증·순수개인·신보제출용)",
    ("264", "11"): "고객정보 활용동의서(청년창업재단 수탁보증·법인기업·신보제출용)",
    ("264", "10"): "고객정보 활용동의서(청년창업재단 수탁보증·개인기업·신보제출용)",
    ("264", "8"): "사업계획서(청년창업특례보증용)",
    ("264", "7"): "창업기업 사업계획서(스타트업보증용)",
}
TYPE_BY_EXT = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx", "xlsx": "xlsx"}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+ㆍ?？]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def parse_page(d):
    trs = re.findall(r"<tr>(.*?)</tr>", d, re.S)
    rows = []
    for tr in trs:
        if "bbs_tit" not in tr:
            continue
        t = re.search(r'<td class="bbs_tit">(.*?)</td>', tr, re.S)
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip())
        num = re.search(r'<td class="mobNone">\s*(\d+)\s*</td>', tr)
        date = re.search(r"(20\d\d\.\d\d\.\d\d)", tr)
        files, seen = [], set()
        for key, fn in re.findall(r'/common/nttFileDownload\.do\?fileKey=([0-9a-f]+)"[^>]*>\s*<img[^>]*title=\'([^\']*)\'', tr):
            fn = html.unescape(fn).strip()
            if key in seen:
                continue
            seen.add(key)
            files.append({"key": key, "name": fn})
        rows.append({"num": num.group(1) if num else "", "title": title,
                     "date": date.group(1) if date else "", "files": files})
    return rows


def collect():
    out = []
    for bbs, mi, bname, cat in BOARDS:
        for page in range(1, 12):
            d = fetch(LIST_URL % (bbs, mi, page))
            rows = parse_page(d)
            if not rows:
                break
            for r in rows:
                r.update(bbs=bbs, mi=mi, board=bname, cat=cat)
                out.append(r)
            if len(rows) < 10:
                break
            time.sleep(0.25)
    return out


def wanted_files(row):
    """행에서 색인할 (이름, [파일…]) 목록을 만든다. 빈 목록이면 제외."""
    key = (row["bbs"], row["num"])
    title = row["title"]
    if key in SPLIT:
        groups = []
        for nm, frags in SPLIT[key]:
            fl = [f for f in row["files"] if any(fr in f["name"] for fr in frags)]
            groups.append((nm, fl))
        return groups
    for w in SKIP_WORDS:
        if w in title and not any(k in title for k in KEEP_WITH):
            return []
    if title.startswith("관련법령"):
        return []
    nm = RENAME.get(key, title)
    return [(nm, row["files"])]


def build(raw, old_names):
    # 1) 같은 이름(정규화)은 날짜가 가장 최신인 행만
    latest = {}
    for r in raw:
        groups = wanted_files(r)
        if not groups:
            continue
        for nm, fl in groups:
            k = norm(nm)
            prev = latest.get(k)
            if prev is None or (r["date"], r["bbs"], r["num"]) > (prev[0]["date"], prev[0]["bbs"], prev[0]["num"]):
                latest[k] = (r, nm, fl)
    out, skipped, seen = [], [], set()
    for k, (r, nm, fl) in latest.items():
        if k in old_names:
            skipped.append((r["bbs"], r["num"], nm, "기존 색인과 이름 겹침"))
            continue
        if k in seen:
            skipped.append((r["bbs"], r["num"], nm, "후보끼리 이름 겹침"))
            continue
        fmts, used = [], set()
        for f in fl:
            ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else ""
            typ = TYPE_BY_EXT.get(ext)
            if not typ or typ in used:
                continue
            used.add(typ)
            fmts.append({"type": typ, "url": FILE_URL % f["key"], "filename": f["name"]})
        if not fmts:
            skipped.append((r["bbs"], r["num"], nm, "지원 형식 없음(" + ", ".join(f["name"].rsplit(".", 1)[-1] for f in fl) + ")"))
            continue
        seen.add(k)
        eid = "kodit-" + r["bbs"] + "-" + r["num"]
        if (r["bbs"], r["num"]) in SPLIT:
            gi = [g[0] for g in SPLIT[(r["bbs"], r["num"])]].index(nm)
            eid = eid + "-" + str(gi + 1)
        cat = r["cat"]
        kw = list(dict.fromkeys(toks(nm) + ["신용보증기금", "신보", r["board"]] + (["보증"] if cat == "금융·은행" else [])))
        note = "신용보증기금 %s 서식 · %s" % (r["board"], r["date"])
        out.append(dict(
            id=eid, name=nm, cat=cat, agency="신용보증기금",
            source="신용보증기금 업무서식", basis="신용보증기금 업무서식 · " + r["board"],
            kw=kw[:14], note=note,
            page=PAGE_URL % (r["bbs"], r["mi"]), pageLabel=PAGE_LABEL, type="kodit",
            formats=fmts, _board=r["board"], _date=r["date"], _title=r["title"],
        ))
    return out, skipped


def probe(url, kind, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            head = r.read(16)
            ctype = r.headers.get("Content-Type", "") or ""
            size = int(r.headers.get("Content-Length") or 0)
            status = r.status
    except Exception as ex:  # noqa: BLE001
        return {"ok": False, "status": 0, "why": str(ex)[:60], "size": 0}
    sig_ok = any(head.startswith(s) for s in SIGNATURES.get(kind, ()))
    return {"ok": status == 200 and sig_ok, "status": status, "why": ctype[:40],
            "size": size, "sig": head[:4].hex()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    ent = json.load(open(ENTRIES, encoding="utf-8"))
    old_names = {norm(e["name"]) for e in ent}
    have = {e["id"] for e in ent}

    if args.collect:
        raw = collect()
        print("목록", len(raw), "행")
        json.dump(raw, open(os.path.join(ROOT, "data/kodit0101_raw.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        cand, skipped = build(raw, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        from collections import Counter
        print("후보 %d종 · 제외 %d건" % (len(cand), len(skipped)))
        print(" ", Counter(c["cat"] for c in cand))
        print(" ", Counter(c["type"] for c in cand), Counter(f["type"] for c in cand for f in c["formats"]))
        for s in skipped:
            print("   제외:", s[0], s[1], s[2][:50], "—", s[3])
        for c in cand:
            print("   ", c["id"], "|", c["name"][:52], "|", [f["type"] for f in c["formats"]])
        return 0

    cand = json.load(open(CAND, encoding="utf-8"))
    todo = [c for c in cand if c["id"] not in have]
    print("후보 %d종 · 신규 %d종" % (len(cand), len(todo)))

    if args.verify:
        ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}

        def one(e):
            fmts, bad = [], []
            for f in e["formats"]:
                r = probe(f["url"], f["type"])
                time.sleep(0.05)
                if r["ok"]:
                    ff = dict(f)
                    if r.get("size"):
                        ff["size"] = r["size"]
                    fmts.append(ff)
                else:
                    bad.append({"type": f["type"], "status": r.get("status"), "why": r.get("why")})
            return e["id"], {"formats": fmts, "bad": bad}

        need = [e for e in todo if e["id"] not in ver or not ver[e["id"]].get("formats")]
        print("확인 대상 %d종" % len(need))
        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, res in ex.map(one, need):
                ver[eid] = res
                done += 1
                if done % 20 == 0:
                    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    print("   …", done, "/", len(need), flush=True)
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = [e for e in todo if ver.get(e["id"], {}).get("formats")]
        print("통과 %d종 · 실패 %d종" % (len(ok), len(todo) - len(ok)))
        for e in todo:
            if e not in ok:
                print("   실패:", e["id"], e["name"][:40], ver.get(e["id"], {}).get("bad"))
        return 0

    if args.apply:
        ver = json.load(open(VER, encoding="utf-8"))
        ok, bad = [], []
        for e in todo:
            v = ver.get(e["id"])
            if not v or not v.get("formats"):
                bad.append(e)
                continue
            ne = {k: vv for k, vv in e.items() if not k.startswith("_")}
            ne["formats"] = v["formats"]
            ok.append(ne)
        print("넣을 항목 %d종 · 탈락 %d종" % (len(ok), len(bad)))
        if bad:
            print("   탈락:", [b["name"] for b in bad][:10])
        if ok:
            total, before = merge_index(ok)
            print("색인 반영: %d종 → %d종" % (before, total))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
