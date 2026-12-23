#!/usr/bin/env python3
"""data/selection_bulk.json 의 서식을 색인에 넣습니다 (add-only).

    python3 tools/add_bulk_official.py --verify 200     # 200개씩 링크 확인(이어서 하기)
    python3 tools/add_bulk_official.py --convert 200    # HWP→XLSX 변환(이어서 하기)
    python3 tools/add_bulk_official.py --apply          # 통과분만 색인에 합치기

품질 규칙
  - HWP·PDF 파일: HTTP 200 + 실제 시그니처(HWP/HWPX/PDF) 통과만 남깁니다.
  - 안내페이지: HTTP 200 이고 내용이 있는 것만. 실패하면 항목에서 뺍니다.
  - 남는 형식이 하나도 없으면 항목을 뺍니다.
결과는 data/bulk_verify.json · data/bulk_convert.json 에 쌓여 이어서 진행됩니다.
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hwp_to_xlsx  # noqa: E402
from build_index import entry_from_law, entry_from_ordin  # noqa: E402
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEL = os.path.join(ROOT, "data/selection_bulk.json")
VERIFY = os.path.join(ROOT, "data/bulk_verify.json")
CONVERT = os.path.join(ROOT, "data/bulk_convert.json")
REPORT = os.path.join(ROOT, "data/bulk_report.json")

# 법령 이름 → 소관 부처 (build_index 의 LAW_AGENCY 로 못 잡을 때)
MINISTRY = [
    ("해양수산", "해양수산부"), ("수산", "해양수산부"), ("어촌", "해양수산부"), ("항만", "해양수산부"),
    ("농림축산", "농림축산식품부"), ("농림", "농림축산식품부"), ("농어촌", "농림축산식품부"),
    ("농촌", "농림축산식품부"), ("농업", "농림축산식품부"), ("축산", "농림축산식품부"),
    ("산림", "산림청"), ("임업", "산림청"),
    ("식품의약품", "식품의약품안전처"), ("식품위생", "식품의약품안전처"), ("의약품", "식품의약품안전처"),
    ("건강기능식품", "식품의약품안전처"),
    ("교육", "교육부"), ("학교", "교육부"),
    ("보건복지", "보건복지부"), ("복지", "보건복지부"), ("아동", "보건복지부"), ("노인", "보건복지부"),
    ("국토교통", "국토교통부"), ("주택", "국토교통부"), ("건축", "국토교통부"),
    ("기후에너지환경", "기후에너지환경부"), ("환경", "환경부"), ("기상", "기상청"),
    ("고용노동", "고용노동부"), ("산업안전", "고용노동부"), ("근로", "고용노동부"),
    ("산업통상", "산업통상부"), ("중소벤처", "중소벤처기업부"), ("소상공인", "중소벤처기업부"),
    ("행정안전", "행정안전부"), ("재난", "행정안전부"), ("지방자치", "행정안전부"),
    ("문화체육관광", "문화체육관광부"), ("문화유산", "국가유산청"), ("문화재", "국가유산청"),
    ("관광", "문화체육관광부"), ("체육", "문화체육관광부"), ("저작권", "문화체육관광부"),
    ("과학기술정보통신", "과학기술정보통신부"), ("연구개발", "과학기술정보통신부"),
    ("정보통신", "과학기술정보통신부"), ("전파", "과학기술정보통신부"),
    ("법무", "법무부"), ("출입국", "법무부"), ("외교", "외교부"), ("재외동포", "외교부"),
    ("통일", "통일부"), ("북한이탈", "통일부"), ("국방", "국방부"), ("병무", "병무청"),
    ("기획재정", "기획재정부"), ("재정경제", "재정경제부"), ("국세", "국세청"), ("관세", "관세청"),
    ("특허", "특허청"), ("상표", "특허청"), ("도로교통", "경찰청"), ("경찰", "경찰청"),
    ("소방", "소방청"), ("질병관리", "질병관리청"), ("감염병", "질병관리청"),
    ("조달", "조달청"), ("공정거래", "공정거래위원회"), ("금융", "금융위원회"),
    ("원자력", "원자력안전위원회"), ("방송통신", "과학기술정보통신부"),
    ("여성가족", "성평등가족부"), ("성평등", "성평등가족부"), ("청소년", "성평등가족부"),
    ("보훈", "국가보훈부"), ("국가유공자", "국가보훈부"), ("인사혁신", "인사혁신처"),
    ("법제", "법제처"), ("해양경찰", "해양경찰청"), ("산림청", "산림청"),
    # 2026-12-18: 법령 별지가 '법제처'로 뭉치던 것을 소관 부처로 (법령 이름의 낱말로 판별)
    ("조세특례", "국세청"), ("소득세", "국세청"), ("법인세", "국세청"), ("부가가치세", "국세청"),
    ("상속세", "국세청"), ("증여세", "국세청"), ("국세기본", "국세청"), ("국세징수", "국세청"),
    ("종합부동산세", "국세청"), ("주세", "국세청"), ("인지세", "국세청"), ("원천징수", "국세청"),
    ("지방세", "행정안전부"), ("주민세", "행정안전부"), ("취득세", "행정안전부"),
    ("자동차관리", "국토교통부"), ("여객자동차", "국토교통부"), ("화물자동차", "국토교통부"),
    ("주차장", "국토교통부"), ("도로법", "국토교통부"), ("도로교통", "경찰청"),
    ("항공안전", "국토교통부"), ("항공기", "국토교통부"), ("공항시설", "국토교통부"),
    ("궤도운송", "국토교통부"), ("철도", "국토교통부"), ("건설기술", "국토교통부"),
    ("부동산 가격공시", "국토교통부"), ("공간정보", "국토교통부"), ("도시개발", "국토교통부"),
    ("주택", "국토교통부"), ("건축", "국토교통부"), ("공동주택", "국토교통부"),
    ("고용보험", "고용노동부"), ("산업재해", "고용노동부"), ("근로기준", "고용노동부"),
    ("근로자퇴직", "고용노동부"), ("직업안정", "고용노동부"), ("파견근로", "고용노동부"),
    ("기간제", "고용노동부"), ("남녀고용", "고용노동부"), ("장애인고용", "고용노동부"),
    ("고압가스", "산업통상부"), ("도시가스", "산업통상부"), ("액화석유가스", "산업통상부"),
    ("전기사업", "산업통상부"), ("전기공사", "산업통상부"), ("전력기술", "산업통상부"),
    ("에너지이용", "산업통상부"), ("신에너지", "산업통상부"), ("재생에너지", "산업통상부"),
    ("하수도", "환경부"), ("수도법", "환경부"), ("물환경", "환경부"), ("대기환경", "환경부"),
    ("폐기물", "환경부"), ("화학물질", "환경부"), ("토양환경", "환경부"), ("소음", "환경부"),
    ("생명윤리", "보건복지부"), ("디지털의료제품", "보건복지부"), ("의료법", "보건복지부"),
    ("약사법", "식품의약품안전처"), ("마약", "식품의약품안전처"), ("혈액관리", "보건복지부"),
    ("장사 등에", "보건복지부"), ("국내입양", "보건복지부"), ("국민연금", "보건복지부"),
    ("국민기초생활", "보건복지부"), ("긴급복지", "보건복지부"), ("아동복지", "보건복지부"),
    ("노인복지", "보건복지부"), ("장애인복지", "보건복지부"), ("한부모", "보건복지부"),
    ("영유아보육", "보건복지부"), ("사회보장", "보건복지부"), ("정신건강", "보건복지부"),
    ("감염병", "질병관리청"), ("검역", "질병관리청"),
    ("공직자윤리", "인사혁신처"), ("공무원", "인사혁신처"),
    ("공유수면", "해양수산부"), ("항만", "해양수산부"), ("어업", "해양수산부"),
    ("수산", "해양수산부"), ("선박", "해양수산부"),
    ("국군포로", "국방부"), ("병역", "병무청"), ("예비군", "국방부"), ("군인", "국방부"),
    ("출입국", "법무부"), ("난민", "법무부"), ("국적", "법무부"),
    ("가족관계", "법원행정처"), ("등기", "법원행정처"), ("민사집행", "법원행정처"),
    ("소송", "법원행정처"), ("공탁", "법원행정처"),
    ("산림", "산림청"), ("임업", "산림청"), ("농지", "농림축산식품부"), ("축산", "농림축산식품부"),
    ("가축", "농림축산식품부"), ("종자", "농림축산식품부"), ("비료", "농림축산식품부"),
    ("식품위생", "식품의약품안전처"), ("건강기능식품", "식품의약품안전처"),
    ("초·중등교육", "교육부"), ("초ㆍ중등교육", "교육부"), ("유아교육", "교육부"),
    ("평생교육", "교육부"), ("학원", "교육부"), ("학교급식", "교육부"),
    ("관광", "문화체육관광부"), ("문화유산", "국가유산청"), ("문화재", "국가유산청"),
    ("체육", "문화체육관광부"), ("저작권", "문화체육관광부"), ("영화", "문화체육관광부"),
    ("특허", "특허청"), ("상표", "특허청"), ("디자인보호", "특허청"), ("실용신안", "특허청"),
    ("소방", "소방청"), ("위험물", "소방청"),
    ("승강기", "행정안전부"), ("재난", "행정안전부"), ("민방위", "행정안전부"),
    ("청소년", "성평등가족부"), ("여성", "성평등가족부"), ("가족", "성평등가족부"),
    ("보훈", "국가보훈부"), ("국가유공자", "국가보훈부"), ("참전", "국가보훈부"),
    ("통일", "통일부"), ("북한이탈", "통일부"),
    ("외교", "외교부"), ("재외동포", "외교부"), ("여권", "외교부"),
    ("공정거래", "공정거래위원회"), ("가맹사업", "공정거래위원회"),
    ("금융", "금융위원회"), ("자본시장", "금융위원회"), ("보험업", "금융위원회"),
    ("은행", "금융위원회"), ("대부업", "금융위원회"),
    ("원자력", "원자력안전위원회"), ("방사선", "원자력안전위원회"),
    ("조달", "조달청"), ("중소기업", "중소벤처기업부"), ("소상공인", "중소벤처기업부"),
    ("벤처", "중소벤처기업부"), ("과학기술", "과학기술정보통신부"), ("정보통신", "과학기술정보통신부"),
    ("전파", "과학기술정보통신부"), ("방송", "과학기술정보통신부"),
    ("기상", "기상청"), ("수문", "기상청"), ("해양", "해양수산부"),
    ("문화", "문화체육관광부"), ("예술", "문화체육관광부"), ("도서관", "문화체육관광부"),
    ("재정", "재정경제부"), ("예산", "재정경제부"), ("회계", "재정경제부"),
    ("관세", "관세청"), ("수출", "산업통상부"), ("수입", "산업통상부"),
    ("무역", "산업통상부"), ("외국환", "재정경제부"), ("원산지", "관세청"),
]

LOCK = threading.Lock()


def ministry_for(law, name=""):
    for key, mini in MINISTRY:
        if key in law:
            return mini
    return "법제처"


def load_json(path, default):
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def build_entries():
    """selection_bulk.json → 색인 항목 목록 (링크 확인 전)."""
    sel = load_json(SEL, [])
    ent = load_json(os.path.join(ROOT, "data/entries.json"), [])
    have = {e["id"] for e in ent}
    cand = {r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates.json"), [])}
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates4.json"), [])})
    cand3 = {r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates3.json"), [])}
    cand3.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates5.json"), [])})
    cand3.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates7.json"), [])})
    # 2026-12-18: 법령 풀에 candidates2·2b 도 합쳤으므로 여기도 같이 읽습니다
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates2.json"), [])})
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates2b.json"), [])})
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates6.json"), [])})
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates_law7.json"), [])})
    cand.update({r["bylSeq"]: r for r in load_json(os.path.join(ROOT, "data/candidates_law8.json"), [])})

    out, missing = [], []
    for s in sel:
        row = (cand if s["src"] == "law" else cand3).get(s["bylSeq"])
        if not row:
            missing.append(f"{s['src']} {s['bylSeq']} {s['name']}")
            continue
        if s["src"] == "law":
            e = entry_from_law(row, s["cat"], s["name"], None)
            e["agency"] = ministry_for(row["law"], s["name"])
        else:
            e = entry_from_ordin(row, s["cat"], s["name"], None, None)
        if e["id"] in have:
            continue
        have.add(e["id"])
        out.append(e)
    if missing:
        print("!! 후보에서 찾지 못한 항목:", len(missing))
        for m in missing[:10]:
            print("   ", m)
    return out


def verify_one(e):
    """항목 하나의 형식·안내페이지를 확인합니다."""
    fmts, bad = [], []
    for fmt in e.get("formats", []):
        res = probe(fmt["url"], fmt["type"])
        if res["ok"]:
            f = dict(fmt)
            if res.get("size"):
                f["size"] = res["size"]
            if res.get("filename"):
                f["filename"] = res["filename"]
            fmts.append(f)
        else:
            bad.append({"type": fmt["type"], "status": res.get("status"), "why": res.get("type", "")})
        time.sleep(0.12)
    page_ok = False
    page_status = 0
    if e.get("page"):
        res = probe(e["page"], "page")
        page_ok = bool(res["ok"])
        page_status = res.get("status", 0)
        time.sleep(0.12)
    return {"id": e["id"], "name": e["name"], "formats": fmts, "bad": bad,
            "pageOk": page_ok, "pageStatus": page_status}


def cmd_verify(limit, workers):
    entries = build_entries()
    done = load_json(VERIFY, {})
    todo = [e for e in entries if e["id"] not in done]
    print(f"확인 대상 {len(entries)}종 · 이미 확인 {len(done)}종 · 남은 {len(todo)}종")
    if limit:
        todo = todo[:limit]
    t0 = time.time()
    ok = fail = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(verify_one, e): e for e in todo}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            r = fut.result()
            with LOCK:
                done[r["id"]] = r
            if r["formats"] and r["pageOk"]:
                ok += 1
            else:
                fail += 1
                print(f"  FAIL {r['name'][:34]:36s} {'page' if not r['pageOk'] else ''} "
                      f"{[b['type'] for b in r['bad']]}")
            if i % 50 == 0:
                print(f"  ... {i}/{len(todo)} ({time.time()-t0:.0f}s)")
                save_json(VERIFY, done)
    save_json(VERIFY, done)
    print(f"확인 {len(todo)}종 · 통과 {ok} · 탈락 {fail} · 누적 {len(done)}종 · {time.time()-t0:.0f}s")
    return 0


def cmd_convert(limit):
    entries = build_entries()
    done = load_json(CONVERT, {})
    todo = [e for e in entries if e["id"] not in done
            and any(f["type"] == "hwp" for f in e.get("formats", []))]
    print(f"변환 대상 {len(todo)}종 (전체 HWP 항목)")
    if limit:
        todo = todo[:limit]
    t0 = time.time()
    tiers = {"clean": 0, "rough": 0, "reject": 0}
    for i, e in enumerate(todo, 1):
        r = hwp_to_xlsx.convert_one(e)
        tier = r.get("tier") if r.get("tier") in tiers else "reject"
        tiers[tier] += 1
        done[e["id"]] = {"tier": tier, "file": r.get("file"), "error": r.get("error")}
        if i % 50 == 0:
            print(f"  ... {i}/{len(todo)} ({time.time()-t0:.0f}s) clean {tiers['clean']} rough {tiers['rough']}")
            save_json(CONVERT, done)
    save_json(CONVERT, done)
    print(f"변환 {len(todo)}종 · clean {tiers['clean']} · 참고용 {tiers['rough']} · 제외 {tiers['reject']} · {time.time()-t0:.0f}s")
    return 0


def cmd_apply():
    entries = build_entries()
    ver = load_json(VERIFY, {})
    con = load_json(CONVERT, {})
    kept, dropped, nover = [], [], []
    for e in entries:
        r = ver.get(e["id"])
        if not r:
            nover.append(e)
            continue
        if not r["pageOk"] or not r["formats"]:
            dropped.append({"id": e["id"], "name": e["name"], "bad": r["bad"],
                            "pageOk": r["pageOk"], "pageStatus": r["pageStatus"]})
            continue
        e = dict(e)
        e["formats"] = r["formats"]
        c = con.get(e["id"])
        if c and c.get("tier") in ("clean", "rough"):
            path = os.path.join(ROOT, c["file"])
            e["formats"].append({
                "type": "xlsx", "url": c["file"], "size": os.path.getsize(path),
                "filename": os.path.basename(path),
                "label": "엑셀" if c["tier"] == "clean" else "엑셀(참고용)",
                "note": c["tier"],
            })
            e["xlsxTier"] = c["tier"]
            e["xlsxOk"] = c["tier"] == "clean"
        kept.append(e)

    print(f"넣을 항목 {len(kept)}종 · 링크 탈락 {len(dropped)}종 · 미확인 {len(nover)}종")
    if dropped:
        print("탈락 예:", ", ".join(d["name"] for d in dropped[:8]))
    if nover:
        print("!! 아직 확인하지 않은 항목이 있습니다. --verify 를 더 돌리세요:", len(nover))
        return 1

    total, before = merge_index(kept)
    save_json(REPORT, {"added": len(kept), "before": before, "total": total,
                       "dropped": dropped, "source": "selection_bulk.json"})
    print(f"색인 반영: {before}종 → {total}종")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", type=int, nargs="?", const=0, help="링크 확인 (숫자=이번에 확인할 개수)")
    ap.add_argument("--convert", type=int, nargs="?", const=0, help="HWP→XLSX 변환")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sel", default="data/selection_bulk.json", help="선별 결과 파일")
    args = ap.parse_args()
    global SEL
    SEL = os.path.join(ROOT, args.sel)
    if args.verify is not None:
        return cmd_verify(args.verify, args.workers)
    if args.convert is not None:
        return cmd_convert(args.convert)
    if args.apply:
        return cmd_apply()
    ap.error("--verify / --convert / --apply 중 하나를 지정하세요")


if __name__ == "__main__":
    sys.exit(main())
