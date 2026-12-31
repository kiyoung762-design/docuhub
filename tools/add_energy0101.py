#!/usr/bin/env python3
"""2027-01-01 공식 기관 서식 수확 — 한국에너지공단 검사민원양식(List22).

    python3 tools/add_energy0101.py --collect   # 목록 → data/energy0101.json
    python3 tools/add_energy0101.py --verify    # GET 200 + 시그니처 → data/energy0101_verify.json
    python3 tools/add_energy0101.py --apply     # 통과분만 색인에 (add-only)

원천: https://www.energy.or.kr/front/board/List22.do  (검사민원양식 · 열사용기자재 검사·감정 서식)
파일: https://www.energy.or.kr/commonFile/fileDownload.do?fileNo=<n>&fileSeq=<n>&boardMngNo=22
      (페이지 JS 는 POST 로 보내지만 같은 파라미터의 GET 도 200 + 파일을 준다)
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
CAND = os.path.join(ROOT, "data/energy0101.json")
VER = os.path.join(ROOT, "data/energy0101_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

LIST_URL = "https://www.energy.or.kr/front/board/List22.do"
FILE_URL = "https://www.energy.or.kr/commonFile/fileDownload.do?fileNo=%s&fileSeq=%s&boardMngNo=22"
PAGE_LABEL = "한국에너지공단 검사민원양식"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
KEEP = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx"}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+ㆍ?？★]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": LIST_URL})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def parse_list(s):
    rows = []
    for tr in re.findall(r'<tr class="cnt_txt">(.*?)</tr>', s, re.S):
        num = re.search(r'<td class="tm_n">\s*(\d+)\s*</td>', tr)
        t = re.search(r'<td class="col_tit">.*?<span>(.*?)</span>', tr, re.S)
        if not (num and t):
            continue
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip())
        files = []
        for fno, fseq, cls in re.findall(
                r"fileDownload\('(\d+)','(\d+)','22'\)[^>]*class=\"(\w+)_file", tr):
            files.append({"fileNo": fno, "fileSeq": fseq, "ext": cls})
        rows.append({"num": num.group(1), "title": title, "files": files})
    return rows


def build(rows, old_names):
    out, skipped = [], []
    for r in rows:
        nm = r["title"].replace("★", "").strip()
        nm = re.sub(r"체크$", "", nm).strip()
        nm = nm.replace("정부및공공기관", "정부·공공기관")
        if norm(nm) in old_names:
            nm = "에너지공단 " + nm
        if norm(nm) in old_names:
            skipped.append((r["num"], nm, "기존 색인과 이름 겹침"))
            continue
        fmts = []
        for f in r["files"]:
            typ = KEEP.get(f["ext"])
            if not typ or any(x["type"] == typ for x in fmts):
                continue
            fmts.append({"type": typ, "url": FILE_URL % (f["fileNo"], f["fileSeq"]),
                         "filename": nm.replace(" ", "_") + "." + ("hwp" if typ == "hwp" else typ)})
        if not fmts:
            skipped.append((r["num"], nm, "지원 형식 없음"))
            continue
        kw = list(dict.fromkeys(toks(nm) + ["한국에너지공단", "열사용기자재", "검사", "에너지공단"]))
        out.append(dict(
            id="energy-" + r["num"], name=nm, cat="환경·에너지", agency="한국에너지공단",
            source="한국에너지공단 검사민원양식", basis="한국에너지공단 검사민원양식 · 열사용기자재 검사",
            kw=kw[:14], note="한국에너지공단 검사민원양식(열사용기자재 검사·감정 신청)",
            page=LIST_URL, pageLabel=PAGE_LABEL, type="energy", formats=fmts,
        ))
    return out, skipped


def probe(url, kind, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": LIST_URL})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            head = r.read(16)
            ctype = r.headers.get("Content-Type", "") or ""
            cdisp = r.headers.get("Content-Disposition", "") or ""
            size = int(r.headers.get("Content-Length") or 0)
            status = r.status
    except Exception as ex:  # noqa: BLE001
        return {"ok": False, "status": 0, "why": str(ex)[:60], "size": 0}
    sig_ok = any(head.startswith(s) for s in SIGNATURES.get(kind, ()))
    return {"ok": status == 200 and sig_ok, "status": status, "why": ctype[:40],
            "size": size, "sig": head[:4].hex(), "cdisp": cdisp[:120]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    ent = json.load(open(ENTRIES, encoding="utf-8"))
    old_names = {norm(e["name"]) for e in ent}
    have = {e["id"] for e in ent}

    if args.collect:
        rows = parse_list(fetch(LIST_URL))
        print("목록", len(rows), "행")
        cand, skipped = build(rows, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("후보 %d종 · 제외 %d건" % (len(cand), len(skipped)))
        for s in skipped:
            print("   제외:", s)
        for c in cand:
            print("   ", c["id"], "|", c["name"][:60], "|", [f["type"] for f in c["formats"]])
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
                time.sleep(0.1)
                if r["ok"]:
                    ff = dict(f)
                    if r.get("size"):
                        ff["size"] = r["size"]
                    fmts.append(ff)
                else:
                    bad.append({"type": f["type"], "status": r.get("status"), "why": r.get("why")})
            return e["id"], {"formats": fmts, "bad": bad}

        need = [e for e in todo if e["id"] not in ver or not ver[e["id"]].get("formats")]
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, res in ex.map(one, need):
                ver[eid] = res
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = [e for e in todo if ver.get(e["id"], {}).get("formats")]
        print("통과 %d종 · 실패 %d종" % (len(ok), len(todo) - len(ok)))
        for e in todo:
            print("   ", "OK " if e in ok else "FAIL", e["id"], e["name"][:44],
                  [f["type"] for f in ver.get(e["id"], {}).get("formats", [])],
                  ver.get(e["id"], {}).get("bad"))
        return 0

    if args.apply:
        ver = json.load(open(VER, encoding="utf-8"))
        ok, bad = [], []
        for e in todo:
            v = ver.get(e["id"])
            if not v or not v.get("formats"):
                bad.append(e)
                continue
            ne = dict(e)
            ne["formats"] = v["formats"]
            ok.append(ne)
        print("넣을 항목 %d종 · 탈락 %d종" % (len(ok), len(bad)))
        if bad:
            print("   탈락:", [b["name"] for b in bad])
        if ok:
            total, before = merge_index(ok)
            print("색인 반영: %d종 → %d종" % (before, total))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
