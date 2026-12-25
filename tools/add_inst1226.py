#!/usr/bin/env python3
"""2026-12-26 공식 기관 서식 수확 — 한국소비자원·금융감독원·한국부동산원(보상·임대차분쟁조정)·한국교통안전공단.

    python3 tools/add_inst1226.py            # 후보 미리보기
    python3 tools/add_inst1226.py --verify   # GET 200 + 파일 시그니처 확인 (data/inst1226.json)
    python3 tools/add_inst1226.py --apply    # 확인 통과분만 색인에 합치기 (add-only)

원천 페이지(2026-12-26 수확):
  - 한국소비자원 피해구제 요건 및 양식  https://www.kca.go.kr/odr/pg/ma/pgProcssInfo1.do
  - 한국소비자원 섬유·신발제품 심의안내  https://www.kca.go.kr/odr/pg/ma/pgProcssInfo3.do
  - 금융감독원 금융민원신청 안내        https://www.fss.or.kr/fss/main/contents.do?menuNo=201179
  - 한국부동산원 보상수탁 각종서식       https://www.reb.or.kr/reb/cm/cntnts/cntntsView.do?cntntsId=1157&mi=9758
  - 한국부동산원·LH 임대차분쟁조정 조정서식 https://adrhome.reb.or.kr/adrhome/reb/LO010100/03/10306000000002022101717
  - 한국교통안전공단 항공보안365 신고서식  https://www.avsec365.or.kr/avsc/page.do?cntNo=2040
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
VER = os.path.join(ROOT, "data/inst1226_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:8]


KCA_PAGE1 = "https://www.kca.go.kr/odr/pg/ma/pgProcssInfo1.do"
KCA_PAGE3 = "https://www.kca.go.kr/odr/pg/ma/pgProcssInfo3.do"
KCA = "https://www.kca.go.kr/home/board/downloadlink.do?fno=%s&bid=00000152&did=%s"

# (fno HWP, fno DOCX, 이름 끝말, 분야 kw)
KCA_FIELDS = [
    ("10041557", "10041551", "일반분야", ["일반", "환불", "계약해지"]),
    ("10041554", "10041548", "섬유·신발", ["섬유", "신발", "세탁"]),
    ("10041555", "10041549", "의료", ["의료", "병원", "성형", "치료"]),
    ("10041552", "10041546", "금융", ["금융", "은행", "대출", "보험료"]),
    ("10041553", "10041547", "보험", ["보험", "보험금", "청구"]),
    ("10041556", "10041550", "자동차", ["자동차", "차량", "수리"]),
]

FSS_PAGE = "https://www.fss.or.kr/fss/main/contents.do?menuNo=201179"
FSS_FILE = "https://www.fss.or.kr/fss/cmmn/file/fileDown.do?atchFileId=640d5076c3c3412e8cbd40b50eddd31d&fileSn=%d"
# (fileSn HWP, fileSn PDF, 이름)
FSS_FORMS = [
    (1, 2, "금융민원 신청서"),
    (7, 8, "금융민원 위임장 (개인용)"),
    (9, 10, "금융민원 위임장 (법인용)"),
    (3, 4, "금융민원 개인정보 제3자 제공동의서"),
]

REB_PAGE = "https://www.reb.or.kr/reb/cm/cntnts/cntntsView.do?cntntsId=1157&mi=9758"
REB = "https://www.reb.or.kr/reb/cf/fileDownload.do?fileKey="
# (fileKey, 이름)
REB_FORMS = [
    ("a05cb142e0e45b32d747d01d071d8e52", "토지보상 위임장 (계약체결)"),
    ("ff851b3d1a15594c73b8cc9d8b348466", "토지보상 위임장 (타인계좌 입금의뢰)"),
    ("29e9ca4ea0f6039565cdc7e71e4136db", "토지보상 임대차(전세권설정) 관련 합의서"),
    ("851958967c4ba03aced258d537b43854", "토지보상 영업(거주) 및 지장물 소유 사실 확인서 (이사)"),
    ("a6592c12f6d479a0fd596a91e3d3569f", "토지보상 경작사실 확인서"),
    ("95dadfb5109c23126363029154bdc8f7", "토지보상 영농손실보상금 수령 합의서"),
    ("5c328f99618fcde24560597bc566ad65", "토지보상 분묘연고자(이전) 사실확인(보증)서·각서"),
    ("b8a9003b7193134ff66e36fc8b56a5ec", "토지보상 공과금 납부확인서"),
    ("cafaba46c2be09581a5cb5824cdf3195", "토지보상 잔여지 매수청구서"),
    ("5d156d9913aa30df7a28676b4ef1aaae", "토지보상 이의신청서 (협의 시)"),
    ("70fe445031f534f5ed539d18c6b26850", "토지보상 재결에 대한 이의신청서"),
    ("88f6eb07a2b7ac92803fd5c2db1ff01f", "토지보상 확인서면"),
    ("c38a659fbd8b321e0194b451aee2d68a", "토지보상 정보공개청구서"),
]

ADR_PAGE = "https://adrhome.reb.or.kr/adrhome/reb/LO010100/03/10306000000002022101717"
ADR = "https://adrhome.reb.or.kr/adrhome/reb/userCommonFile/UserTemplateFileDownload.do?seq=%d&template_id=%010d"
ADR_FORMS = [
    "조정신청서", "조정대리허가신청과 위임장", "위임장", "대표자 선정서",
    "대표자 해임·변경서", "조정신청 취하서", "조정서 송달증명원", "제척·기피 신청서",
]

AVSEC_PAGE = "https://www.avsec365.or.kr/avsc/page.do?cntNo=2040"
AVSEC = "https://www.avsec365.or.kr/avsc/download/AVSEC_REPORT(%s).%s"


def build():
    out = []
    add = out.append

    # ── 한국소비자원 피해구제 신청서 6분야 + 필독사항 + 섬유·신발 심의
    for fh, fd, field, extra in KCA_FIELDS:
        name = f"소비자 피해구제 신청서 ({field})"
        add(dict(
            id=f"kca-{fh}", name=name, cat="민원·증명", subcat="소비자 피해구제",
            agency="한국소비자원", source="한국소비자원 피해구제 양식",
            basis="한국소비자원 피해구제 접수 신청서 양식 · " + field,
            kw=list(dict.fromkeys(toks(name) + extra + ["피해구제", "소비자원", "소비자", "분쟁조정", "환불"])),
            note=f"{field} 소비자 피해를 한국소비자원에 피해구제 신청할 때 내는 신청서입니다.",
            page=KCA_PAGE1, pageLabel="한국소비자원 피해구제 양식 열기", type="kca",
            formats=[{"type": "hwp", "url": KCA % (fh, "1003625146")},
                     {"type": "docx", "url": KCA % (fd, "1003625146")}],
        ))
    add(dict(
        id="kca-10036756", name="소비자 피해구제 신청 필독사항 및 작성 안내", cat="민원·증명", subcat="소비자 피해구제",
        agency="한국소비자원", source="한국소비자원 피해구제 양식",
        basis="한국소비자원 피해구제 접수 신청서 양식 · 필독사항",
        kw=["피해구제", "필독사항", "작성안내", "소비자원", "소비자", "분쟁조정", "구비서류"],
        note="피해구제 신청 전에 꼭 읽어야 하는 필독사항과 작성 안내입니다.",
        page=KCA_PAGE1, pageLabel="한국소비자원 피해구제 양식 열기", type="kca",
        formats=[{"type": "hwp", "url": KCA % ("10036756", "1003419054")},
                 {"type": "docx", "url": KCA % ("10036755", "1003419054")}],
    ))
    add(dict(
        id="kca-10041424", name="소비자 피해구제 신청서·심의동의서 (섬유·신발 심의)", cat="민원·증명", subcat="소비자 피해구제",
        agency="한국소비자원", source="한국소비자원 피해구제 양식",
        basis="한국소비자원 섬유·신발제품 심의안내 · 신청서 및 심의동의서",
        kw=["피해구제", "심의동의서", "섬유", "신발", "세탁", "소비자원", "심의"],
        note="섬유·신발 제품 피해를 한국소비자원 섬유·신발제품 심의위원회에 심의 의뢰할 때 내는 서식입니다.",
        page=KCA_PAGE3, pageLabel="한국소비자원 섬유·신발 심의안내 열기", type="kca",
        formats=[{"type": "hwp", "url": KCA % ("10041424", "1003419156")},
                 {"type": "docx", "url": KCA % ("10041425", "1003419156")}],
    ))

    # ── 금융감독원 금융민원 신청 서류
    for sh, sp, name in FSS_FORMS:
        full = "금융감독원 " + name
        add(dict(
            id=f"fss-{sh}", name=full, cat="금융·은행", subcat="금융민원",
            agency="금융감독원", source="금융감독원 금융민원 신청 서류",
            basis="금융감독원 금융민원신청 안내 · 민원신청서서류",
            kw=list(dict.fromkeys(toks(full) + ["금융민원", "금융감독원", "금감원", "분쟁조정", "민원", "1332"])),
            note="은행·보험·증권 금융회사와 분쟁이 있을 때 금융감독원에 민원(분쟁조정)을 낼 때 쓰는 서류입니다.",
            page=FSS_PAGE, pageLabel="금융감독원 금융민원신청 안내 열기", type="fss",
            formats=[{"type": "hwp", "url": FSS_FILE % sh}, {"type": "pdf", "url": FSS_FILE % sp}],
        ))

    # ── 한국부동산원 보상수탁 민원양식함
    for i, (key, name) in enumerate(REB_FORMS, 1):
        add(dict(
            id=f"reb-{key[:8]}", name=name, cat="부동산·임대차", subcat="토지보상",
            agency="한국부동산원", source="한국부동산원 보상수탁 민원양식함",
            basis="한국부동산원 보상수탁 각종서식 · 민원양식함",
            kw=list(dict.fromkeys(toks(name) + ["토지보상", "수용", "보상", "한국부동산원", "공익사업"])),
            note="공익사업으로 토지·물건이 수용될 때 한국부동산원 보상수탁 업무에 내는 서식입니다.",
            page=REB_PAGE, pageLabel="한국부동산원 보상 각종서식 열기", type="reb",
            formats=[{"type": "hwp", "url": REB + key}],
        ))

    # ── 한국부동산원·LH 임대차분쟁조정위원회 조정서식 (주택/상가 × 부동산원/LH)
    groups = [
        ("주택", "주택임대차분쟁조정", "한국부동산원", 0, 0),
        ("주택", "주택임대차분쟁조정", "LH", 0, 16),
        ("상가건물", "상가건물임대차분쟁조정", "한국부동산원", 8, 0),
        ("상가건물", "상가건물임대차분쟁조정", "LH", 8, 16),
    ]
    for kind, sub, org, base, off in groups:
        for i, form in enumerate(ADR_FORMS):
            seq = base + i + 1 + off
            name = f"{sub} {form} ({org} 양식)"
            add(dict(
                id=f"adr-{seq}", name=name, cat="부동산·임대차", subcat="임대차분쟁조정",
                agency="한국부동산원", source="한국부동산원·LH 임대차분쟁조정위원회 조정서식",
                basis=f"한국부동산원·LH {kind}임대차분쟁조정위원회 조정서식 · {org} 양식",
                kw=list(dict.fromkeys(toks(name) + [kind + "임대차", "임대차", "분쟁조정", "조정신청", "한국부동산원", "LH"])),
                note=f"{kind} 임대차 분쟁을 임대차분쟁조정위원회에 조정 신청할 때 쓰는 {form}입니다({org} 양식).",
                page=ADR_PAGE, pageLabel="임대차분쟁조정 조정서식 열기", type="adr",
                formats=[{"type": "hwp", "url": ADR % (seq, seq)}],
            ))

    # ── 한국교통안전공단 항공안전 자율보고서
    for lang, tag in (("국문", "Kor"), ("영문", "Eng")):
        name = f"항공안전 자율보고서 ({lang})"
        add(dict(
            id=f"kotsa-avsec-{tag.lower()}", name=name, cat="교통·자동차·물류", subcat="항공안전",
            agency="한국교통안전공단", source="한국교통안전공단 항공안전 자율보고 서식",
            basis="한국교통안전공단 항공보안365 · 항공안전 자율보고서 서식",
            kw=list(dict.fromkeys(toks(name) + ["항공안전", "자율보고", "항공", "교통안전공단", "보고서"])),
            note="항공안전을 해치거나 해칠 우려가 있는 사건·상황을 한국교통안전공단에 자율보고할 때 쓰는 서식입니다.",
            page=AVSEC_PAGE, pageLabel="항공보안365 신고서식 열기", type="kotsa",
            formats=[{"type": "hwp", "url": AVSEC % (tag, "hwp")},
                     {"type": "pdf", "url": AVSEC % (tag, "pdf")},
                     {"type": "docx", "url": AVSEC % (tag, "docx")}],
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
    have_names = {norm(e["name"]): e["id"] for e in ent}
    clash = [(e["name"], have_names[norm(e["name"])]) for e in cand
             if norm(e["name"]) in have_names and have_names[norm(e["name"])] != e["id"]]
    ids = [e["id"] for e in cand]
    dup = {i for i in ids if ids.count(i) > 1}
    print(f"후보 {len(cand)}종 · 이미 색인에 있음 {sum(1 for e in cand if e['id'] in have)} · 이름 겹침 {len(clash)} · id 중복 {len(dup)}")
    for n, i in clash[:20]:
        print("   이름 겹침:", n, "↔", i)
    for i in sorted(dup):
        print("   id 중복:", i)
    if not (args.verify or args.apply):
        from collections import Counter
        print(" ", Counter(e["agency"] for e in cand))
        print(" ", Counter(e["cat"] for e in cand))
        return 0

    todo = [e for e in cand if e["id"] not in have]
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
        print(f"확인 대상 {len(need)}종 (전체 {len(todo)}종)")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, res in ex.map(one, need):
                ver[eid] = res
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = [e for e in todo if ver.get(e["id"], {}).get("pageOk") and ver.get(e["id"], {}).get("formats")]
        bad = [e for e in todo if e not in ok]
        print(f"통과 {len(ok)}종 · 실패 {len(bad)}종")
        for e in bad[:20]:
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
        if bad:
            print("   탈락:", [b["name"] for b in bad][:10])
        if ok:
            total, before = merge_index(ok)
            print(f"색인 반영: {before}종 → {total}종")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
