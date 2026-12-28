#!/usr/bin/env python3
"""2026-12-28 공식 기관 서식 수확 — HF 한국주택금융공사 서식자료실(주택담보대출·주택보증·주택연금).

    python3 tools/add_hf1228.py --collect   # 목록·상세 수집 → data/hf1228.json
    python3 tools/add_hf1228.py --verify    # GET 200 + 시그니처 확인 → data/hf1228_verify.json
    python3 tools/add_hf1228.py --apply     # 확인 통과분만 색인에 합치기 (add-only)

원천: https://bank.hf.go.kr/IBPD10M001 (www.hf.go.kr → bank.hf.go.kr)
  - 목록 POST /ns/cc/selTbEba300mNotiList  (bbcTaskDvCd 01 주택담보대출 · 02 주택보증 · 03 주택연금)
  - 상세 POST /ns/cc/selTbEba300mNotiInfo  {formDataUnqSeq}
  - 파일 GET  /ns/cc/file/download/<fileMngUnqId>   (Referer 헤더 필수 — 없으면 HTML 이 온다)
  - 상세 페이지 https://bank.hf.go.kr/IBPD10M002?formDataUnqSeq=<seq>

- '개정 전문'·'서식 일체' 묶음, '약관', '안내말씀', '상품 설명서'는 제외.
- 같은 이름 게시물은 가장 최근 것만. 여러 서식이 한 게시물에 있으면 SPLIT 대로 나눈다.
- 기존 색인과 이름이 겹치면(무상거주사실확인서·위임장·행정정보 공동이용 사전동의서) RENAME 으로 구분해 넣는다.
"""
import argparse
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
CAND = os.path.join(ROOT, "data/hf1228.json")
VER = os.path.join(ROOT, "data/hf1228_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

BASE = "https://bank.hf.go.kr"
LIST_API = BASE + "/ns/cc/selTbEba300mNotiList"
DETAIL_API = BASE + "/ns/cc/selTbEba300mNotiInfo"
FILE_URL = BASE + "/ns/cc/file/download/%s"
DETAIL_PAGE = BASE + "/IBPD10M002?formDataUnqSeq=%s"
PAGE_LABEL = "한국주택금융공사 서식자료실"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
HEAD = {"User-Agent": UA, "Referer": BASE + "/IBPD10M001",
        "Content-Type": "application/json;charset=UTF-8",
        "Accept": "application/json, text/plain, */*", "Origin": BASE}

TABS = [("01", "주택담보대출", "금융·은행"), ("02", "주택보증", "부동산·임대차"), ("03", "주택연금", "금융·은행")]
CAT_BY_TAB = {t[0]: t[2] for t in TABS}
TAB_NAME = {t[0]: t[1] for t in TABS}

SKIP_WORDS = ("개정 전문", "제정 전문", "서식 전문", "서식전문", "서식 일체", "서식일체",
              "약관", "안내말씀", "상품 설명서")
# 중복·구버전 게시물 정리
SKIP_SEQ = {
    "261055",  # [청년전세보증] 자금용도 확인서 — 261058 과 같은 첨부(중복)
    "75047", "75055", "75063",  # 2019 '상품서비스 안내 등' 선택적 동의서 구버전 → 598062(2025) 만
    "75080",  # 개인(신용,민감)정보 선택적 동의서 2020 → 598062(2025) 와 같은 서식
}
# 기존 색인과 이름이 겹치거나 너무 일반적인 이름 → 구분 이름
RENAME = {
    "375470": "무상거주사실확인서(전세지킴보증용)",
    "596395": "행정정보 공동이용 사전동의서(선택적 동의)",
    "596833": "행정정보 공동이용 사전동의서(주택연금용)",
    "597032": "행정정보 공동이용 사전동의서(전세지킴보증용)",
    "13542": "디딤돌대출 해지증서",
    "13540": "보금자리론 해지증서",
    "321526": "유동화자산 사후관리 신청서(조건변경·원금상환유예)",
    "261058": "자금용도 확인서(청년월세대환보증용)",
    "261056": "신용보증 추가 약정서(청년월세대환보증용)",
    "261057": "주거급여 비수급자 확인서(청년월세보증용)",
    "97314": "개인(신용)정보 수집·이용·조회·제공 동의서[필수적 동의](세대주 및 세대원용)",
}
# 한 게시물에 서로 다른 서식이 여러 개 → (이름, [fileMngUnqId])
SPLIT = {
    "599883": [
        ("대출거래추가약정서(전입의무 유예·구입용도 보금자리론)", ["96105"]),
        ("대출거래추가약정서(전입의무 유예·수도권 규제지역 아파트)", ["96102"]),
        ("개인(신용)정보 수집·이용 동의서(전입유예 매도인 등 제3자용)", ["96103"]),
    ],
    "181821": [
        ("근저당권변경계약서", ["45926"]),
        ("직인날인요청서", ["45927"]),
        ("위임장(한국주택금융공사 등기업무용)", ["45928"]),
        ("이관증명서", ["45929"]),
        ("해지증서(한국주택금융공사 등기업무용)", ["45930"]),
    ],
    "175326": [
        ("주택청약(종합)저축 거래확인서(국민은행)", ["45196"]),
        ("주택청약(종합)저축 거래확인서(기업은행)", ["45197"]),
        ("주택청약(종합)저축 거래확인서(농협은행)", ["45198"]),
        ("주택청약(종합)저축 거래확인서(신한은행)", ["45199"]),
    ],
    "70624": [
        ("근질권설정 계약서", ["96756"]),
        ("근질권설정 승낙서", ["96757"]),
        ("근질권설정 통지서", ["96758"]),
        ("통지행위 등 위임장", ["96759"]),
    ],
    "70627": [
        ("채권양도 승낙서", ["96765"]),
    ],
    "592594": [
        ("전세지킴보증 확약서(전세보증금반환보증 신규취급용)", ["93035"]),
        ("전세지킴보증 확약서(전세보증금반환보증 기한연장용)", ["93036"]),
    ],
    "596551": [
        ("전세보증금반환보증 철회·해지 신청서(전세금반환대출 연계형·임차인용)", ["93033"]),
        ("전세보증금반환보증 철회·해지 신청서(전세금반환대출 연계형·임대인용)", ["93034"]),
    ],
    "592592": [
        ("전세지킴보증 위임장(공사용)", ["90728"]),
        ("전세지킴보증 위임장(은행용)", ["90729"]),
    ],
    "222228": [
        ("자의분양에 관한 확약서", ["64203"]),
        ("근로자 자의에 의한 분양 확인서", ["64204"]),
    ],
    "785": [
        ("개인(신용)정보 수집·이용·조회·제공 동의서[상품서비스 안내 등]", ["74407"]),
        ("개인(신용)정보 수집·이용·조회·제공 동의서(요약)[상품서비스 안내 등]", ["74408"]),
    ],
}
# SPLIT 게시물이라도 이 파일은 뺀다 (다른 게시물의 같은 서식과 중복)
DROP_FILES = {"96767"}  # 통지행위 등 위임장 — 70624 의 96759 와 같은 서식

TYPE_BY_EXT = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx", "xlsx": "xlsx"}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+ㆍ？?]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def post_json(url, body, referer, timeout=40):
    h = dict(HEAD)
    h["Referer"] = referer
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h, method="POST")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(1.5)


def fetch_list():
    items = []
    for dv, _, _ in TABS:
        page = 1
        while True:
            body = {"pageNum": page, "rowPerPage": 45, "searchType": "ALL", "searchKeyword": "",
                    "bbcTaskDvCd": dv, "formDataDtalClcd": "ALL",
                    "vocFaqClCdList": ["01", "02", "03", "06", "10", "11", "99"]}
            d = post_json(LIST_API, body, BASE + "/IBPD10M001")
            dd = d["_data_"]
            lst = dd.get("list", [])
            items.extend([dict(it, task=dv) for it in lst])
            total = int(dd.get("totalRecordCount", 0))
            if page * 45 >= total or not lst:
                break
            page += 1
            time.sleep(0.3)
    return items


def fetch_details(items):
    def one(it):
        seq = it["formDataUnqSeq"]
        try:
            d = post_json(DETAIL_API, {"formDataUnqSeq": seq}, BASE + "/IBPD10M002")
            return seq, d["_data_"]
        except Exception as ex:  # noqa: BLE001
            return seq, {"error": str(ex)[:80]}
    out = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for seq, d in ex.map(one, items):
            out[seq] = d
    return out


def clean_title(s):
    s = re.sub(r"\s+", " ", s or "").strip()
    s = re.sub(r"^\[보이스아이코드 적용\]\s*", "", s)
    return s


def build_candidates(items, details, old_names):
    # 1) 게시물 정리: 묶음·약관·안내·설명서 제외
    kept = []
    for it in items:
        title = clean_title(it["cntsTtleNm"])
        if any(w in title for w in SKIP_WORDS):
            continue
        kept.append((title, it))
    # 2) 이름이 같으면 가장 최근 게시물만
    latest = {}
    for title, it in kept:
        k = norm(title)
        prev = latest.get(k)
        if prev is None or (it["fstRegTsFmt"], it["formDataUnqSeq"]) > (prev[1]["fstRegTsFmt"], prev[1]["formDataUnqSeq"]):
            latest[k] = (title, it)
    out, skipped, seen = [], [], set()
    seqs = sorted(latest.values(), key=lambda x: (x[1]["task"], x[1]["fstRegTsFmt"], x[1]["formDataUnqSeq"]), reverse=True)
    for title, it in sorted(seqs, key=lambda x: (x[1]["task"], x[1]["fstRegTsFmt"])):
        seq = it["formDataUnqSeq"]
        if seq in SKIP_SEQ:
            skipped.append((seq, title, "중복·구버전"))
            continue
        d = details.get(seq) or {}
        files = d.get("atchFileList") or []
        if not files:
            skipped.append((seq, title, "첨부 없음"))
            continue
        byid = {f["fileMngUnqId"]: f for f in files}
        task = it["task"]
        cat = CAT_BY_TAB[task]
        if seq in SPLIT:
            groups = [(nm, ids) for nm, ids in SPLIT[seq] if ids[0] in byid and ids[0] not in DROP_FILES]
        else:
            nm = RENAME.get(seq, title)
            groups = [(nm, [f["fileMngUnqId"] for f in files])]
        for gi, (nm, ids) in enumerate(groups):
            if norm(nm) in old_names:
                skipped.append((seq, nm, "기존 색인과 이름 겹침"))
                continue
            if norm(nm) in seen:
                skipped.append((seq, nm, "후보끼리 이름 겹침"))
                continue
            fmts = []
            used_t = set()
            for fid in ids:
                if fid not in byid:
                    continue
                fn = byid[fid]["dwldPathNm"]
                ext = fn.rsplit(".", 1)[-1].lower() if "." in fn else ""
                typ = TYPE_BY_EXT.get(ext)
                if not typ or typ in used_t:
                    continue
                used_t.add(typ)
                fmts.append(dict(type=typ, url=FILE_URL % fid, filename=fn))
            if not fmts:
                skipped.append((seq, nm, "지원 형식 없음"))
                continue
            seen.add(norm(nm))
            eid = "hf-" + seq if len(SPLIT.get(seq, [])) <= 1 and gi == 0 else "hf-%s-%d" % (seq, gi + 1)
            kw = list(dict.fromkeys(toks(nm) + ["한국주택금융공사", TAB_NAME[task], "HF"]))
            note = "한국주택금융공사 %s 서식 · %s" % (TAB_NAME[task], title)
            if len(note) > 120:
                note = note[:118].rstrip() + "…"
            out.append(dict(
                id=eid, name=nm, cat=cat, agency="한국주택금융공사",
                source="한국주택금융공사 서식자료실",
                basis="한국주택금융공사 서식자료실 · " + TAB_NAME[task],
                kw=kw[:12], note=note,
                page=DETAIL_PAGE % seq, pageLabel=PAGE_LABEL, type="hf",
                formats=fmts, _date=it["fstRegTsFmt"], _title=title, _seq=seq,
            ))
    return out, skipped


def probe_hf(url, kind, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": BASE + "/IBPD10M002"})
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
        items = fetch_list()
        print("목록", len(items), "건")
        details = fetch_details(items)
        bad = [s for s, d in details.items() if "error" in d]
        print("상세 실패", len(bad))
        cand, skipped = build_candidates(items, details, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("후보 %d종 · 제외 %d건" % (len(cand), len(skipped)))
        from collections import Counter
        print(" ", Counter(c["cat"] for c in cand))
        for s in skipped:
            print("   제외:", s[0], s[1][:50], "—", s[2])
        return 0

    cand = json.load(open(CAND, encoding="utf-8"))
    todo = [c for c in cand if c["id"] not in have]
    print("후보 %d종 · 신규 %d종" % (len(cand), len(todo)))

    if args.verify:
        ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}

        def one(e):
            fmts = []
            bad = []
            for f in e["formats"]:
                r = probe_hf(f["url"], f["type"])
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
