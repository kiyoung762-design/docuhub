#!/usr/bin/env python3
"""2026-12-28 공식 기관 서식 수확 — KAMCO 한국자산관리공사 온비드 서식자료.

    python3 tools/add_onbid1228.py --collect   # 목록·상세 수집 → data/onbid1228.json
    python3 tools/add_onbid1228.py --verify    # GET 200 + 시그니처 확인 → data/onbid1228_verify.json
    python3 tools/add_onbid1228.py --apply     # 확인 통과분만 색인에 합치기 (add-only)

원천: https://www.onbid.co.kr/op/btbdguid/datacntr/fmatdata/FmatDataInqController/mvmnFmatDataClg.do
  - 목록 POST /op/btbdguid/datacntr/fmatdata/FmatDataInqController/inqFmatDataClg.do  (전체 71건)
  - 상세 GET  /op/btbdguid/datacntr/fmatdata/FmatDataInqController/mvmnFmatDataDtl.do?gnrBtbdLstNo=…&rn=1
  - 파일 GET  /op/cm/syc/filemng/filemngprcs/FileMngPrcsController/dnldFile.do?atchFileLstNo=…&atchSn=…&hashCrpsNo=…

- hwp/hwpx/pdf/docx/xlsx 만. .doc·.jpg 첨부만 있는 게시물은 제외.
- 기존 색인과 이름이 겹치는 7건(차액납부신청서·전자송달 이용신청서 등 법령 별지와 같은 일반명)과
  '안내문' 3건은 제외. 이름이 겹치는 입찰 서식은 RENAME 으로 구분.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, "data/onbid1228.json")
VER = os.path.join(ROOT, "data/onbid1228_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

BASE = "https://www.onbid.co.kr"
LIST_PAGE = BASE + "/op/btbdguid/datacntr/fmatdata/FmatDataInqController/mvmnFmatDataClg.do"
LIST_API = BASE + "/op/btbdguid/datacntr/fmatdata/FmatDataInqController/inqFmatDataClg.do"
DETAIL_PAGE = (BASE + "/op/btbdguid/datacntr/fmatdata/FmatDataInqController/mvmnFmatDataDtl.do"
               "?gnrBtbdLstNo=%s&rn=1")
FILE_URL = (BASE + "/op/cm/syc/filemng/filemngprcs/FileMngPrcsController/dnldFile.do"
            "?atchFileLstNo=%s&atchSn=%s&hashCrpsNo=%s")
PAGE_LABEL = "온비드 서식자료 열기"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

TYPE_BY_EXT = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx", "xlsx": "xlsx"}
# 목록 분류(btbdLstMclsCd) → 서식왕 카테고리
CAT_BY_CLS = {
    "0001": "민원·증명",   # 온비드 이용
    "0002": "부동산·임대차",  # 국유재산
    "0003": "법원·채권",   # 압류재산
    "0004": "부동산·임대차",  # 수탁재산
    "0005": "부동산·임대차",  # 유입자산/수탁담보주택
}
CLS_NAME = {"0001": "온비드 이용", "0002": "국유재산", "0003": "압류재산",
            "0004": "수탁재산", "0005": "유입자산·수탁담보주택"}

SKIP_SEQ = {
    # 기존 색인(법령 별지·대법원·자치법규)과 이름이 겹침
    "99519", "74269", "61691", "22945", "20018", "63010", "23758",
}
SKIP_TITLE_WORDS = ("안내문",)
RENAME = {
    "20021": "대리입찰신청서(국유재산)",
    "13035": "대리입찰신청서(수탁재산)",
    "20022": "공동입찰참가신청서(국유재산)",
    "1496": "공동입찰참가신청서(수탁재산)",
    "27946": "공동입찰참가신청서(이용기관 입찰용)",
    "47522": "공동입찰참가신청서(캠코 공유재산)",
    "47523": "대리입찰신청서(캠코 공유재산)",
    "47524": "미성년자 입찰 참가 동의서(캠코 공유재산)",
    "23759": "수령증(압류재산)",
    "23760": "부기문(압류재산)",
}
# 한 게시물에 서로 다른 서식 여러 개 → (이름, [(file명 일부)])
SPLIT = {
    "73615": [("국유재산 대부신청서", ["대부신청서"]), ("국유재산 매수신청서", ["매수신청서"])],
    "22947": [
        ("국유재산 매매계약서(분할 납부)", ["분할 납부"]),
        ("국유재산 매매계약서(전액 일시 납부)", ["전액 일시 납부"]),
        ("국유재산 매매변경 계약서", ["매매변경"]),
        ("국유재산 매매계약 특약사항", ["특약사항"]),
    ],
    "51991": [
        ("배분계산서 원안에 대한 이의제기서(지방세)", ["지방세"]),
        ("배분에 대한 이의제기서(국세)", ["국세"]),
    ],
}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+ㆍ？?]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def fetch(url, data=None, referer=LIST_PAGE, timeout=40):
    h = {"User-Agent": UA, "Referer": referer, "Accept": "text/html,application/json,*/*;q=0.8"}
    if data is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        h["X-Requested-With"] = "XMLHttpRequest"
        data = urllib.parse.urlencode(data).encode()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(1.2)


def fetch_list():
    raw = fetch(LIST_API, {"pageIndex": 1, "pageUnit": 200, "rn": "", "gnrBtbdLstNo": "",
                           "srchBtbdLstMclsCd": "", "swd": "", "inpTxt01": ""})
    return json.loads(raw)["btbdDataVOList"]


def fetch_detail(it):
    no = it["gnrBtbdLstNo"]
    h = fetch(DETAIL_PAGE % no)
    files = []
    seen = set()
    for m in re.finditer(r"fn_downloadAttachFile\('(\d+)','(\d+)','([^']*)'\)", h):
        key = (m.group(1), m.group(2))
        if key in seen:
            continue
        seen.add(key)
        back = h[max(0, m.start() - 700):m.start()]
        nm = re.findall(r"<a title='([^']+)'>", back)
        files.append({"atchFileLstNo": m.group(1), "atchSn": m.group(2), "hash": m.group(3),
                      "name": nm[-1] if nm else ""})
    return no, files


def build_candidates(posts, details, old_names):
    out, skipped, seen = [], [], set()
    for it in posts:
        no = it["gnrBtbdLstNo"]
        title = re.sub(r"\s+", " ", it.get("btbdTitlNm") or "").strip()
        if any(w in title for w in SKIP_TITLE_WORDS):
            skipped.append((no, title, "안내문"))
            continue
        if no in SKIP_SEQ:
            skipped.append((no, title, "기존 색인과 이름 겹침"))
            continue
        files = details.get(no) or []
        cls = it.get("btbdLstMclsCd") or ""
        cat = CAT_BY_CLS.get(cls, "민원·증명")
        if no in SPLIT:
            groups = []
            for nm, keys in SPLIT[no]:
                ids = [f for f in files if any(k in f["name"] for k in keys)]
                groups.append((nm, ids))
        else:
            groups = [(RENAME.get(no, title), files)]
        for gi, (nm, fs) in enumerate(groups):
            if norm(nm) in old_names:
                skipped.append((no, nm, "기존 색인과 이름 겹침"))
                continue
            if norm(nm) in seen:
                skipped.append((no, nm, "후보끼리 이름 겹침"))
                continue
            fmts, used_t = [], set()
            for f in fs:
                ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else ""
                typ = TYPE_BY_EXT.get(ext)
                if not typ or typ in used_t:
                    continue
                used_t.add(typ)
                fmts.append(dict(type=typ, url=FILE_URL % (f["atchFileLstNo"], f["atchSn"], f["hash"]),
                                 filename=f["name"]))
            if not fmts:
                skipped.append((no, nm, "지원 형식 없음"))
                continue
            seen.add(norm(nm))
            eid = "onbid-" + no if len(groups) == 1 else "onbid-%s-%d" % (no, gi + 1)
            kw = list(dict.fromkeys(toks(nm) + ["한국자산관리공사", "캠코", CLS_NAME.get(cls, "")]))
            kw = [k for k in kw if k]
            note = "한국자산관리공사(캠코) 온비드 서식 · %s" % CLS_NAME.get(cls, title)
            out.append(dict(
                id=eid, name=nm, cat=cat, agency="한국자산관리공사",
                source="한국자산관리공사 온비드 서식자료",
                basis="한국자산관리공사(캠코) 온비드 서식자료 · " + CLS_NAME.get(cls, ""),
                kw=kw[:12], note=note,
                page=DETAIL_PAGE % no, pageLabel=PAGE_LABEL, type="onbid",
                formats=fmts, _date=it.get("crtDt"), _title=title,
            ))
    return out, skipped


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
        posts = fetch_list()
        print("목록", len(posts), "건")
        details = {}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for no, files in ex.map(fetch_detail, posts):
                details[no] = files
        cand, skipped = build_candidates(posts, details, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("후보 %d종 · 제외 %d건" % (len(cand), len(skipped)))
        from collections import Counter
        print(" ", Counter(c["cat"] for c in cand))
        for s in skipped:
            print("   제외:", s[0], s[1][:46], "—", s[2])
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
                    bad.append({"type": f["type"], "status": r.get("status"), "why": r.get("type")})
            rp = probe(e["page"], "page")
            return e["id"], {"formats": fmts, "bad": bad, "pageOk": bool(rp["ok"]), "pageStatus": rp.get("status", 0)}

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
