#!/usr/bin/env python3
"""2027-01-02 공식 기관 서식 수확 — 한국무역보험공사(K-SURE) 신청서류 게시판.

    python3 tools/add_ksure0102.py --collect   # 목록·상세 수집 → data/ksure0102.json
    python3 tools/add_ksure0102.py --verify    # GET 200 + 시그니처 확인 → data/ksure0102_verify.json
    python3 tools/add_ksure0102.py --apply     # 확인 통과분만 색인에 합치기 (add-only)

원천: https://www.ksure.or.kr/rh-kr/bbs/i-336/list.do?pageIndex=1&pageItm=100  (GET, 전체 85건)
상세: https://www.ksure.or.kr/rh-kr/bbs/i-336/detail.do?ntt_sn=<sn>             (GET)
파일: https://www.ksure.or.kr/rh-kr/bbs/i-336/down.do?bbs_id=1012&atfile_sn=<n>&data_ty_cd=A&ntt_sn=<sn>

- 게시물 대부분이 '전체.zip' 한 개만 첨부 → ZIP 은 앱 형식 밖이라 제외.
- 개별 hwp/hwpx/pdf/docx/xlsx 첨부가 있는 게시물만 수확한다.
- 같은 서식의 hwpx·docx·pdf 는 한 항목의 formats 로 묶는다(hwpx→hwp, hwp, pdf, docx, xlsx).
- 안내문·작성방법안내·GUIDE 는 서식이 아니라 제외.
- 기존 색인과 이름이 겹치지 않도록 RENAME 으로 구분하고, 한 게시물에 서식이 여럿이면
  ntt_sn 기반 id 에 -1, -2 … 접미를 붙여 id 가 고유하도록 한다.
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
RAW = os.path.join(ROOT, "data/ksure0102_raw.json")
CAND = os.path.join(ROOT, "data/ksure0102.json")
VER = os.path.join(ROOT, "data/ksure0102_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

BASE = "https://www.ksure.or.kr"
LIST_URL = BASE + "/rh-kr/bbs/i-336/list.do?pageIndex=1&pageItm=100"
DETAIL_URL = BASE + "/rh-kr/bbs/i-336/detail.do?ntt_sn=%s"
PAGE_LABEL = "한국무역보험공사 신청서류 보기"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# 게시물 전체를 건너뛰는 번호: 73 안내문 3종 · 112 신용조사 준비안내 · 52 채무상환 독촉안내
SKIP_POSTS = {73, 112, 52}

# 파일 이름 조각으로 제외 (안내·가이드·샘플)
SKIP_FRAG = ("작성방법안내", "GUIDE", "작성안내", "안내문")

# (ntt_sn, 정리한 파일 기본이름) → 최종 서식 이름
RENAME = {
    (119, "은행별 포괄보증 특약 청약서"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 청약서",
    (119, "수출신용보증(포괄매입) 은행별 포괄보증 특약 전문"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 전문",
    (119, "은행별 포괄보증 특약 신용보증약정서"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 신용보증약정서",
    (119, "은행별 포괄보증 특약 포괄보증한도 해지 신청서"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 포괄보증한도 해지 신청서",
    (119, "은행별 포괄보증 특약 개별보증한도 해지 신청서"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 개별보증한도 해지 신청서",
    (119, "은행별 포괄보증 특약 신용보증조건 변경 신청서"): "수출신용보증(포괄매입) 은행별 포괄보증 특약 신용보증조건 변경 신청서",
    (107, "(법인기업)수출신용보증(선적후)신규증액청약서류"): "(법인기업) 수출신용보증(선적후) 신규·증액 청약서류",
    (107, "(개인기업)수출신용보증(선적후)신규증액청약서류"): "(개인기업) 수출신용보증(선적후) 신규·증액 청약서류",
    (85, "단기수출보험(수출채권유동화)청약서"): "단기수출보험(수출채권유동화) 청약서",
    (84, "단기수출보험(농수산물패키지)청약서"): "단기수출보험(농수산물패키지) 청약서",
    (106, "선적후 신용보증조건변경신청서"): "수출신용보증(선적후) 신용보증조건변경신청서",
    (102, "수출신용보증(매입)신용보증조건변경신청서"): "수출신용보증(매입) 신용보증조건변경신청서",
    (102, "보증상대방변경확약서"): "수출신용보증(매입) 보증상대방 변경확약서",
    (99, "수출신용보증(포괄매입)신용보증조건변경신청서"): "수출신용보증(포괄매입) 신용보증조건변경신청서",
    (99, "수출신용보증(포괄매입)보증상대방변경확약서"): "수출신용보증(포괄매입) 보증상대방 변경확약서",
    (94, "만기연장승인신청서"): "수출신용보증(Nego) 만기연장 승인신청서",
    (94, "수출신용보증(Nego)신용보증조건변경신청서"): "수출신용보증(Nego) 신용보증조건변경신청서",
    (92, "포괄보험특약 가입신청서"): "단기수출보험(선적후) 포괄보험특약 가입신청서",
    (92, "준포괄보험특약 청약서"): "단기수출보험(선적후) 준포괄보험특약 청약서",
    (91, "보상한도신청서 일반위탁가공"): "단기수출보험(선적후) 보상한도 신청서(일반위탁가공)",
    (91, "보상한도신청서 중계무역"): "단기수출보험(선적후) 보상한도 신청서(중계무역)",
    (91, "보상한도신청서 재판매"): "단기수출보험(선적후) 보상한도 신청서(재판매)",
    (90, "EDI표준양식(코드포함)"): "단기수출보험(선적후) EDI 표준양식(코드포함)",
    (90, "KTNET XML EDI양식"): "단기수출보험(선적후) KTNET XML EDI양식",
    (90, "확약서"): "단기수출보험(선적후) EDI 확약서",
    (87, "단기수출보험(중소중견Plus)청약서"): "단기수출보험(중소중견Plus+) 청약서",
    (86, "단기수출보험(수출채권유동화)매입통지서"): "단기수출보험(수출채권유동화) 매입통지서",
    (86, "단기수출보험(수출채권유동화) 보험계약자(매입은행)변경신청서"): "단기수출보험(수출채권유동화) 보험계약자(매입은행) 변경신청서",
    (77, "분할상환계획서"): "환변동보험 분할상환계획서",
    (70, "해외자원개발펀드보험(융자등)"): "해외자원개발펀드보험 청약서(융자등)",
    (70, "해외자원개발펀드보험(주식등)"): "해외자원개발펀드보험 청약서(주식등)",
    (70, "해외자원개발펀드보험(수익권등)"): "해외자원개발펀드보험 청약서(수익권등)",
    (56, "수입보험 보상심사 제출서류"): "수입보험(금융기관용·글로벌공급망) 보상심사 제출서류",
    (34, "해외채권회수불능확인신청서"): "해외채권 회수불능 확인신청서",
    (36, "채권관련서류"): "해외채권 회수대행 채권 관련 서류",
    (37, "채권양도증서 수출자및매입은행용"): "채권양도증서(수출자 및 매입은행용)",
    (37, "채권양도증서 매입은행용"): "채권양도증서(매입은행용)",
    (37, "채권양도증서 수출자용"): "채권양도증서(수출자용)",
    (38, "해외투자보험 보상심사 제출서류"): "해외투자보험(주식·대출금·보증채무) 보상심사 제출서류",
}

EXT_TYPE = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx", "xlsx": "xlsx"}
TYPE_ORDER = {"hwp": 1, "pdf": 2, "docx": 3, "xlsx": 4}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+ㆍ?？]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def clean_base(filename):
    b = filename.rsplit(".", 1)[0]
    b = b.replace("_", " ")
    b = re.sub(r"^\d+\.\s*", "", b)
    b = re.sub(r"\s+", " ", b).strip()
    return b


def clean_title(t):
    t = re.sub(r"^\[[^\]]*\]\s*", "", t).strip()
    return t


def parse_list(d):
    items = []
    for sn, t in re.findall(r'data-ntt-sn="(\d+)"[^>]*>(.*?)</a>', d, re.S):
        title = " ".join(re.sub(r"<[^>]+>", " ", t).split())
        items.append({"sn": int(sn), "title": html.unescape(title)})
    seen, out = set(), []
    for it in items:
        if it["sn"] in seen:
            continue
        seen.add(it["sn"])
        out.append(it)
    return out


def parse_detail(d):
    files = []
    for href, fn in re.findall(r'<a href="(\./down\.do\?[^"]+)"[^>]*title="([^"]+) 다운로드"', d):
        url = BASE + "/rh-kr/bbs/i-336/" + href.replace("./", "").replace("&amp;", "&")
        files.append({"url": url, "name": html.unescape(fn)})
    return files


def collect():
    d = fetch(LIST_URL)
    items = parse_list(d)
    print("목록", len(items), "건")
    raw = []
    for i, it in enumerate(items, 1):
        it["files"] = []
        if it["sn"] not in SKIP_POSTS:
            try:
                it["files"] = parse_detail(fetch(DETAIL_URL % it["sn"]))
            except Exception as ex:  # noqa: BLE001
                print("   상세 실패", it["sn"], str(ex)[:60])
            time.sleep(0.12)
        raw.append(it)
        if i % 20 == 0:
            print("   …", i, "/", len(items), flush=True)
    json.dump(raw, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return raw


def build(raw, old_names):
    out, skipped = [], []
    for post in raw:
        sn, title = post["sn"], post["title"]
        if sn in SKIP_POSTS:
            continue
        groups, order = {}, []
        for f in post["files"]:
            fn = f["name"]
            ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
            if ext not in EXT_TYPE:
                continue
            if any(s in fn for s in SKIP_FRAG):
                skipped.append((sn, fn, "안내·가이드"))
                continue
            base = clean_base(fn)
            if base not in groups:
                groups[base] = []
                order.append(base)
            groups[base].append((EXT_TYPE[ext], f))
        for gi, base in enumerate(order):
            nm = RENAME.get((sn, base), base)
            k = norm(nm)
            if k in old_names:
                skipped.append((sn, nm, "기존 색인과 이름 겹침"))
                continue
            fmts, used = [], set()
            for typ, f in sorted(groups[base], key=lambda x: TYPE_ORDER[x[0]]):
                if typ in used:
                    continue
                used.add(typ)
                fmts.append({"type": typ, "url": f["url"], "filename": f["name"]})
            eid = "ksure-%d" % sn + ("" if len(order) == 1 else "-%d" % (gi + 1))
            kw = list(dict.fromkeys(toks(nm) + ["한국무역보험공사", "무역보험", "K-SURE"]))
            out.append(dict(
                id=eid, name=nm, cat="금융·은행", agency="한국무역보험공사",
                source="한국무역보험공사 신청서류",
                basis="한국무역보험공사 신청서류 · " + clean_title(title),
                kw=kw[:12],
                note="한국무역보험공사 신청서류 · " + title,
                page=DETAIL_URL % sn, pageLabel=PAGE_LABEL, type="ksure",
                formats=fmts, _sn=sn, _post=title,
            ))
    # 같은 이름(정규화) 중복은 첫 항목만
    seen, final = set(), []
    for e in out:
        k = norm(e["name"])
        if k in seen:
            skipped.append((e["_sn"], e["name"], "후보끼리 이름 겹침"))
            continue
        seen.add(k)
        final.append(e)
    return final, skipped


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
        cand, skipped = build(raw, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        from collections import Counter
        print("후보 %d종 · 제외 %d건" % (len(cand), len(skipped)))
        print(" ", Counter(f["type"] for c in cand for f in c["formats"]))
        for s in skipped:
            print("   제외:", s[0], s[1][:50], "—", s[2])
        for c in cand:
            print("   ", c["id"], "|", c["name"][:56], "|", [f["type"] for f in c["formats"]])
        return 0

    cand = json.load(open(CAND, encoding="utf-8"))
    ids = [c["id"] for c in cand]
    assert len(ids) == len(set(ids)), "후보 id 중복"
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
                print("   실패:", e["id"], e["name"][:44], ver.get(e["id"], {}).get("bad"))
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
            print("   탈락:", [b["name"] for b in bad][:20])
        if ok:
            total, before = merge_index(ok)
            print("색인 반영: %d종 → %d종" % (before, total))
            ent2 = json.load(open(ENTRIES, encoding="utf-8"))
            ids2 = [x["id"] for x in ent2]
            print("고유 id:", len(ids2), "== 전체:", len(ids2) == len(set(ids2)))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
