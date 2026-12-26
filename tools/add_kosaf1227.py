#!/usr/bin/env python3
"""2026-12-27 공식 기관 서식 수확 2 — 한국장학재단(KOSAF) 자료실 + 복지로(복지NOW) 학자금대출 서식.

    python3 tools/add_kosaf1227.py --verify   # GET 200 + 시그니처 확인 → data/kosaf1227_verify.json
    python3 tools/add_kosaf1227.py --apply    # 확인 통과분만 색인에 합치기 (add-only)

파일: https://www.kosaf.go.kr/ko/download.do?pPath=HP.BRD.UPLOAD&pSeq_No=…&pFile_No=…
      https://bokjiro.go.kr/ssis-tbu/CmmFileUtil/getDownload.do?atcflId=…&atcflSn=1
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = os.path.join(ROOT, "data/kosaf1227_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

KS = "https://www.kosaf.go.kr/ko/download.do?pPath=HP.BRD.UPLOAD&pSeq_No=%s&pFile_No=%s"
KVIEW = ("https://www.kosaf.go.kr/ko/data.do?mode=view&searchStr=&searchType=&page=1"
         "&ctgrId1=%s&ctgrId2=&seqNo=%s")
BJ = "https://bokjiro.go.kr/ssis-tbu/CmmFileUtil/getDownload.do?atcflId=%s&atcflSn=1"

CAT = "교육·학교"


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def ks(seq, c, files, page=None):
    return dict(page=page or (KVIEW % (c, seq)), formats=files)


def build():
    out = []
    add = out.append

    add(dict(
        id="kosaf-21200", name="자발적 상환 의사 확인서 (학자금대출)", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 일반상환학자금(학점은행제)",
        kw=["자발적", "상환", "의사확인서", "학자금대출", "조기상환", "한국장학재단"],
        note="학자금대출을 스스로 먼저 갚겠다는 의사를 밝히는 확인서로, 대출상환 상담센터 상담 뒤 작성·서명해 보냅니다.",
        page=KVIEW % ("0000000002", "21200"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("21200", "1"), filename="붙임. 자발적 상환 의사 확인서(양식).hwp"),
                 dict(type="pdf", url=KS % ("21200", "2"), filename="붙임. 자발적 상환 의사 확인서(양식).pdf")],
    ))
    add(dict(
        id="kosaf-18347", name="제3자 서면동의 위임장 (학자금대출·상환 정보)", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 일반상환학자금(학점은행제)",
        kw=["제3자", "서면동의", "위임장", "학자금대출", "상환정보", "한국장학재단"],
        note="학자금대출·상환 정보를 제3자가 조회·수령할 수 있도록 위임할 때 쓰는 서면동의 위임장 양식입니다.",
        page=KVIEW % ("0000000002", "18347"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="pdf", url=KS % ("18347", "1"), filename="붙임_제3자 서면동의 위임장(양식).pdf")],
    ))
    add(dict(
        id="kosaf-20091", name="제3자 학자금대출 상환용 자동이체계좌 등록·변경 신청서", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 일반상환학자금(학점은행제)",
        kw=["제3자", "자동이체", "계좌등록", "계좌변경", "학자금대출", "상환", "한국장학재단"],
        note="채무자가 아닌 제3자 명의 계좌로 학자금대출 상환 자동이체를 등록·변경할 때 내는 신청서입니다.",
        page=KVIEW % ("0000000002", "20091"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("20091", "2"),
                      filename="제3자 자동이체계좌 등록 및 변경 서류(일반, 학점은행제 학습자, 농촌)_작성부분표기본.hwpx")],
    ))
    add(dict(
        id="kosaf-20637", name="(신용회복) 분할상환 약정 자동이체 서류 (일반분할상환)", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 취업후상환학자금",
        kw=["신용회복", "분할상환", "약정", "자동이체", "학자금대출", "한국장학재단"],
        note="신용회복 지원을 받아 학자금대출을 분할상환 약정할 때 자동이체에 필요한 서식입니다.",
        page=KVIEW % ("0000000001", "20637"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("20637", "1"), filename="일반분할상환_수기_자동이체필요서류.hwpx")],
    ))
    add(dict(
        id="kosaf-21049", name="농촌출신대학(원)생 학자금대출 보호자 확인서 (2026년 2학기)", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 농촌출신대학(원)생학자금대출",
        kw=["농촌", "학자금대출", "보호자", "확인서", "개인정보", "동의", "한국장학재단"],
        note="농촌출신대학(원)생 학자금대출 신청 시 보호자가 개인정보 수집·이용·제공에 동의하는 확인서 양식입니다.",
        page=KVIEW % ("0000000003", "21049"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("21049", "1"),
                      filename="붙임 2026년 2학기 농촌출신대학(원)생 학자금대출 보호자 확인서 양식.hwp")],
    ))
    add(dict(
        id="kosaf-13856", name="대학생 연합생활관 입주생 등록카드", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 연합생활관",
        kw=["연합생활관", "입주생", "등록카드", "기숙사", "입사", "한국장학재단"],
        note="대학생 연합생활관(은행권·고양)에 입사할 때 내는 입주생 등록카드입니다.",
        page=KVIEW % ("0000000004", "13856"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("13856", "1"), filename="1. 입주생 등록카드.hwp"),
                 dict(type="pdf", url=KS % ("13856", "2"), filename="2. 입주생 등록카드.pdf")],
    ))
    add(dict(
        id="kosaf-11699", name="대학생 연합생활관 관생위원 지원 제출서류 양식", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 연합생활관",
        kw=["연합생활관", "관생위원", "지원", "제출서류", "기숙사", "한국장학재단"],
        note="대학생 연합생활관(은행권·고양) 관생위원에 지원할 때 내는 제출서류 양식입니다.",
        page=KVIEW % ("0000000004", "11699"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("11699", "1"),
                      filename="대학생_연합생활관(은행권_고양)_관생위원_지원_제출서류_양식2025.hwpx")],
    ))
    add(dict(
        id="kosaf-15375", name="푸른등대 재능봉사 캠프 멘토(팀) 활동계획서", cat=CAT,
        agency="한국장학재단", source="한국장학재단 자료실",
        basis="한국장학재단 자료실 · 인재육성(푸른등대 NH농협은행 대학생 재능봉사 캠프)",
        kw=["푸른등대", "재능봉사", "캠프", "멘토", "활동계획서", "장학", "한국장학재단"],
        note="푸른등대 NH농협은행 대학생 재능봉사 캠프 멘토(팀)에 지원할 때 쓰는 활동계획서 양식입니다.",
        page=KVIEW % ("0000000005", "15375"), pageLabel="한국장학재단 자료실 열기", type="kosaf",
        formats=[dict(type="hwp", url=KS % ("15375", "1"),
                      filename="붙임2. 멘토(팀) 활동계획서(멘토 작성용_팀별 1부).hwp")],
    ))
    add(dict(
        id="bokjiro-1283", name="학자금대출 거래약정서 (일반상환)", cat=CAT,
        agency="한국장학재단", source="복지로(복지NOW) 서비스 서식·자료",
        basis="복지로 일반 상환 학자금대출 서비스 서식 · 한국장학재단",
        kw=["학자금대출", "거래약정서", "일반상환", "대출약정", "한국장학재단", "복지로"],
        note="일반 상환 학자금대출을 실행할 때 대출 조건과 상환 방법을 정하는 거래약정서입니다.",
        page="https://welfare.gonow.kr/services/WLF00003276", pageLabel="복지로 서비스 열기", type="kosaf",
        formats=[dict(type="hwp", url=BJ % "1283GOWF16GOWF161283", filename="학자금대출 거래약정서(일반상환).hwp")],
    ))
    add(dict(
        id="bokjiro-1280", name="학자금대출 거래약정서 (취업 후 상환·ICL)", cat=CAT,
        agency="한국장학재단", source="복지로(복지NOW) 서비스 서식·자료",
        basis="복지로 취업 후 상환 학자금대출 서비스 서식 · 한국장학재단",
        kw=["학자금대출", "거래약정서", "취업후상환", "ICL", "대출약정", "한국장학재단", "복지로"],
        note="취업 후 상환(ICL) 학자금대출을 실행할 때 대출 조건과 상환 방법을 정하는 거래약정서입니다.",
        page="https://welfare.gonow.kr/services/WLF00003277", pageLabel="복지로 서비스 열기", type="kosaf",
        formats=[dict(type="hwp", url=BJ % "1280GOWF16GOWF161280", filename="학자금대출 거래약정서(ICL).hwp")],
    ))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    cand = build()
    ent = json.load(open(ENTRIES, encoding="utf-8"))
    have = {e["id"] for e in ent}
    names = {norm(e["name"]): e["id"] for e in ent}
    clash = [(c["name"], names[norm(c["name"])]) for c in cand if norm(c["name"]) in names and names[norm(c["name"])] != c["id"]]
    ids = [c["id"] for c in cand]
    dup = {i for i in ids if ids.count(i) > 1}
    print(f"후보 {len(cand)}종 · 이미 색인 {sum(1 for c in cand if c['id'] in have)} · 이름 겹침 {len(clash)} · id 중복 {len(dup)}")
    for n, i in clash:
        print("   이름 겹침:", n, "↔", i)
    if not (args.verify or args.apply):
        return 0

    todo = [c for c in cand if c["id"] not in have]
    ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}

    def one(e):
        res = {"formats": [], "pageOk": False, "pageStatus": 0}
        for f in e["formats"]:
            r = probe(f["url"], f["type"])
            time.sleep(0.05)
            if r["ok"]:
                ff = dict(f)
                if r.get("size"):
                    ff["size"] = r["size"]
                res["formats"].append(ff)
            else:
                res.setdefault("bad", []).append({"type": f["type"], "status": r.get("status"), "why": r.get("type", "")})
        r = probe(e["page"], "page")
        res["pageOk"] = bool(r["ok"])
        res["pageStatus"] = r.get("status", 0)
        return e["id"], res

    if args.verify:
        need = [e for e in todo if e["id"] not in ver or not ver[e["id"]].get("pageOk") or not ver[e["id"]].get("formats")]
        print(f"확인 대상 {len(need)}종")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, res in ex.map(one, need):
                ver[eid] = res
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = [e for e in todo if ver.get(e["id"], {}).get("pageOk") and ver.get(e["id"], {}).get("formats")]
        bad = [e for e in todo if e not in ok]
        print(f"통과 {len(ok)}종 · 실패 {len(bad)}종")
        for e in bad:
            print("   실패:", e["id"], e["name"][:40], ver.get(e["id"], {}).get("bad"), ver.get(e["id"], {}).get("pageStatus"))
        return 0

    if args.apply:
        ok, bad = [], []
        for e in todo:
            v = ver.get(e["id"])
            if not v or not v.get("pageOk") or not v.get("formats"):
                bad.append(e)
                continue
            ne = dict(e)
            ne["formats"] = v["formats"]
            ok.append(ne)
        print(f"넣을 항목 {len(ok)}종 · 탈락 {len(bad)}종")
        if ok:
            total, before = merge_index(ok)
            print(f"색인 반영: {before}종 → {total}종")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
