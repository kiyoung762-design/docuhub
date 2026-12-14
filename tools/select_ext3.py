#!/usr/bin/env python3
"""3차 확장 선별표(data/selection_ext3.json · data/selection_ordin.json)를 만듭니다.

    python3 tools/select_ext3.py --print        # 고른 항목 보기
    python3 tools/select_ext3.py                # 파일 쓰기

법령 별지서식은 '사람이 실제로 내는 서식류'만 골라 이름 기준으로 중복을 없앱니다.
자치법규 별지는 제목이 일반적인 것(특정 단체 전용이 아닌 것)을 우선합니다.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FORM = re.compile(r"신청서|신고서|확인서|증명서|계약서|동의서|청구서|정산서|보고서|대장")
BAD = re.compile(r"별표|시험|징계|정원|응시원서|평가기준|처리기준|과목|배점|기준표|구분표|"
                 r"명부|수첩|공무원|정원표|위원회|심의|자료|지정|심사|평가|승인|통지|결과|"
                 r"허가증|등록증|면허증|서식|협정|조약|협약|기관|센터|단체|조합|협회|"
                 r"연구원|재단|법인|업체|민원|수수료|과태료|포상|징수|부과")

# 카테고리: (할당 수, [법령 우선순위])
LAW_PLAN = {
    "건설·설비·안전": (24, ["소방시설공사업법 시행규칙", "소방시설 설치 및 관리에 관한 법률 시행규칙",
                        "화재의 예방 및 안전관리에 관한 법률 시행규칙", "다중이용업소의 안전관리에 관한 특별법 시행규칙",
                        "위험물안전관리법 시행규칙", "건축물관리법 시행규칙", "건축법 시행규칙",
                        "공동주택관리법 시행규칙", "기계설비법 시행규칙", "도시가스사업법 시행규칙",
                        "액화석유가스의 안전관리 및 사업법 시행규칙", "전기공사업법 시행규칙",
                        "전기안전관리법 시행규칙", "승강기 안전관리법 시행규칙"]),
    "보건·의료": (16, ["의료기기법 시행규칙", "건강기능식품에 관한 법률 시행규칙", "의료법 시행규칙",
                    "약사법 시행규칙", "디지털의료제품법 시행규칙", "화장품법 시행규칙",
                    "응급의료에 관한 법률 시행규칙", "정신건강증진 및 정신질환자 복지서비스 지원에 관한 법률 시행규칙",
                    "장기등 이식에 관한 법률 시행규칙", "모자보건법 시행규칙"]),
    "농림·수산·식품": (16, ["식품위생법 시행규칙", "축산법 시행규칙", "축산물 위생관리법 시행규칙",
                         "수산업법 시행규칙", "수산식품산업의 육성 및 지원에 관한 법률 시행규칙",
                         "농지법 시행규칙", "식물방역법 시행규칙", "가축전염병 예방법 시행규칙",
                         "농수산물 품질관리법 시행규칙", "농약관리법 시행규칙", "사료관리법 시행규칙"]),
    "교통·자동차·물류": (14, ["여객자동차 운수사업법 시행규칙", "화물자동차 운수사업법 시행규칙",
                          "도로교통법 시행규칙", "자동차관리법 시행규칙", "주차장법 시행규칙",
                          "철도안전법 시행규칙", "항공안전법 시행규칙", "항공사업법 시행규칙",
                          "도로법 시행규칙", "자동차 및 자동차부품의 성능과 기준에 관한 규칙"]),
    "환경·에너지": (12, ["폐기물관리법 시행규칙", "건설폐기물의 재활용촉진에 관한 법률 시행규칙",
                     "화학물질관리법 시행규칙", "화학물질의 등록 및 평가 등에 관한 법률 시행규칙",
                     "소음ㆍ진동관리법 시행규칙", "물환경보전법 시행규칙", "대기환경보전법 시행규칙",
                     "야생생물 보호 및 관리에 관한 법률 시행규칙", "전력기술관리법 시행규칙",
                     "석유 및 석유대체연료 사업법 시행규칙", "전기사업법 시행규칙", "자원순환기본법 시행규칙"]),
    "4대보험": (9, ["고용보험법 시행규칙",
                 "고용보험 및 산업재해보상보험의 보험료징수 등에 관한 법률 시행규칙",
                 "국민연금법 시행규칙", "산업재해보상보험법 시행규칙", "국민건강보험법 시행규칙",
                 "노인장기요양보험법 시행규칙"]),
    "복지·사회서비스": (12, ["장애인 건강권 및 의료접근성 보장에 관한 법률 시행규칙",
                        "국가유공자 등 예우 및 지원에 관한 법률 시행규칙",
                        "전세사기피해자 지원 및 주거안정에 관한 특별법 시행규칙",
                        "아동복지법 시행규칙", "노인복지법 시행규칙", "한부모가족지원법 시행규칙",
                        "입양특례법 시행규칙", "청소년복지 지원법 시행규칙", "긴급복지지원법 시행규칙",
                        "국민기초생활 보장법 시행규칙", "아동수당법 시행규칙"]),
    "세무·사업자": (10, ["지방세기본법 시행규칙", "지방세법 시행규칙", "지방세징수법 시행규칙",
                     "조세특례제한법 시행규칙", "종합부동산세법 시행규칙", "개별소비세법 시행규칙",
                     "상속세 및 증여세법 시행규칙"]),
    "관세·무역": (8, ["자유무역협정의 이행을 위한 관세법의 특례에 관한 법률 시행규칙",
                  "관세법 시행규칙", "수출용원재료에 대한 관세 등 환급에 관한 특례법 시행규칙",
                  "보세사법 시행규칙"]),
    "교육·학교": (6, ["평생교육법 시행규칙", "학원의 설립ㆍ운영 및 과외교습에 관한 법률 시행규칙",
                  "초ㆍ중등교육법 시행규칙", "유아교육법 시행규칙", "학교급식법 시행규칙"]),
    "문화·관광·체육": (6, ["관광진흥법 시행규칙", "국민체육진흥법 시행규칙", "도서관법 시행규칙",
                       "저작권법 시행규칙", "문화재보호법 시행규칙"]),
    "인사·노무": (7, ["산업안전보건법 시행규칙", "건설근로자의 고용개선 등에 관한 법률 시행규칙",
                  "직업안정법 시행규칙", "기간제 및 단시간근로자 보호 등에 관한 법률 시행규칙",
                  "파견근로자 보호 등에 관한 법률 시행규칙", "근로기준법 시행규칙"]),
    "부동산·임대차": (6, ["민간임대주택에 관한 특별법 시행규칙", "주택법 시행규칙",
                     "부동산 거래신고 등에 관한 법률 시행규칙", "공인중개사법 시행규칙"]),
    "민원·증명": (5, ["주민등록법 시행령", "주민등록법 시행규칙", "인감증명법 시행령",
                  "가족관계의 등록 등에 관한 규칙", "출입국관리법 시행규칙"]),
    "특허·지식재산": (4, ["실용신안법 시행규칙", "상표법 시행규칙", "디자인보호법 시행규칙",
                     "특허법 시행규칙"]),
}

# 법원 양식모음에서 더 넣을 것 (가사·민사·회생 — 실제로 많이 찾는 것)
COURT = [
    ("[가사]이혼소장(갈등저감형 - 이혼)", "법원·채권", "이혼소장 (갈등저감형)", "협의이혼이 안 될 때 법원에 내는 이혼 소장입니다."),
    ("[가사]이혼소장(갈등저감형 - 이혼, 위자료, 재산분할)", "법원·채권", "이혼·위자료·재산분할 소장", None),
    ("[가사]이혼조정신청", "법원·채권", "이혼 조정신청서", "소송 전 조정으로 이혼 조건을 정할 때 냅니다."),
    ("[가사]양육비 직접지급명령신청서", "법원·채권", "양육비 직접지급명령 신청서", "양육비를 안 주는 상대방 급여에서 바로 받아내는 절차입니다."),
    ("[가사]재산명시신청서", "법원·채권", "재산명시 신청서 (가사)", "이혼 재산분할 전에 상대 재산 목록을 법원에 내게 하는 신청입니다."),
    ("[가사]기초조사표(조정용, 신청인)", "법원·채권", "가사조정 기초조사표 (신청인)", None),
    ("[민사]항소장", "법원·채권", "항소장", "1심 판결에 불복해 2심에 다시 다툴 때 냅니다."),
    ("[민사]반소장", "법원·채권", "반소장", "상대가 건 소송에 맞소송으로 되받을 때 냅니다."),
    ("[민사]소송비용액확정신청서", "법원·채권", "소송비용액확정 신청서", "이긴 소송의 변호사비·인지대를 상대에게 청구할 때 냅니다."),
    ("[개인회생]채권확정신고서(채권자용)", "법원·채권", "개인회생 채권확정신고서", None),
    ("[개인회생]이의신청서(채권자용)", "법원·채권", "개인회생 이의신청서", None),
    ("[개인파산/면책](수원회생법원) 개인파산, 면책 제증명 및 집행문 신청서", "법원·채권", "개인파산·면책 제증명 신청서", None),
    ("[민사]조정대리허가신청과 위임장(A1934)", "법원·채권", "조정대리허가 신청·위임장", None),
    ("[신청]가압류(가처분)집행 해제신청서", "법원·채권", "가압류·가처분 집행 해제신청서", None),
    ("[민사]이행권고결정에 대한 이의신청서", "법원·채권", "이행권고결정 이의신청서", None),
]

# 자치법규 별지: 카테고리별 키워드 (제목에 이 말이 있으면 그 카테고리로)
ORDIN_PLAN = [
    ("민원·증명", 8, ["허가신청", "신고서", "확인서", "증명서", "교부", "열람"]),
    ("복지·사회서비스", 8, ["지원신청", "급여", "수급", "보조금", "아동", "노인", "장애", "청소년", "한부모"]),
    ("건설·설비·안전", 6, ["건축", "개발행위", "옥외광고물", "공유재산", "도로점용", "하천점용"]),
    ("환경·에너지", 6, ["폐기물", "재활용", "분뇨", "개인하수", "대기", "소음"]),
    ("농림·수산·식품", 5, ["농지", "축산", "가축", "수산", "임업", "산림", "귀농"]),
    ("교통·자동차·물류", 4, ["주차", "여객", "화물", "자전거", "버스", "견인"]),
    ("문화·관광·체육", 3, ["체육", "도서관", "평생교육", "관광", "문화"]),
]


def norm_name(s):
    s = re.sub(r"^\[[^\]]*\]\s*", "", s)
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"\[[^\]]*\]", "", s)
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--law-count", type=int, default=145)
    ap.add_argument("--ordin-count", type=int, default=40)
    args = ap.parse_args()

    law = json.load(open(os.path.join(ROOT, "data/candidates.json"), encoding="utf-8"))
    court = {r["title"]: r for r in json.load(open(os.path.join(ROOT, "data/court.json"), encoding="utf-8"))}
    ordin = json.load(open(os.path.join(ROOT, "data/candidates3.json"), encoding="utf-8"))
    entries = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))
    used_law = {e["id"].split("-", 1)[1] for e in entries if e.get("type") == "law" and "-" in e["id"]}
    used_court = {e["id"] for e in entries if e.get("type") == "court"}
    have = {norm_name(e["name"]) for e in entries}

    out, seen_names = [], set(have)
    for cat, (quota, laws) in LAW_PLAN.items():
        picked = 0
        for law_name in laws:
            if picked >= quota:
                break
            for r in law:
                if picked >= quota:
                    break
                if r.get("law") != law_name or r["bylSeq"] in used_law:
                    continue
                t = re.sub(r"^\s*[\[\(<][^\]\)>]*[\]\)>]\s*", "", r["title"])
                if not FORM.search(t) or BAD.search(t):
                    continue
                nm = norm_name(t)
                if len(nm) < 4 or nm in seen_names:
                    continue
                seen_names.add(nm)
                out.append([cat, r["bylSeq"], "", None])
                picked += 1
        print(f"  {cat:14s} {picked}/{quota}", file=sys.stderr)

    court_out = []
    for title, cat, name, note in COURT:
        if title not in court:
            print(f"!! 법원 양식 없음: {title}", file=sys.stderr)
            continue
        court_out.append({"title": title, "cat": cat, "name": name, "note": note})

    # 자치법규 — 제목이 일반적인 것 우선, 단체·시설 전용은 뒤로
    per = []
    for cat, quota, keys in ORDIN_PLAN:
        got = 0
        for r in ordin:
            if got >= quota:
                break
            t = re.sub(r"^\s*[\[\(<][^\]\)>]*[\]\)>]\s*", "", r["title"])
            if not FORM.search(t) or BAD.search(t):
                continue
            if not any(k in t for k in keys):
                continue
            nm = norm_name(t)
            if len(nm) < 5 or nm in seen_names or len(nm) > 28:
                continue
            if re.search(r"협회|조합|법인|위원회|센터|공사|공단|학교|병원|연구원|재단", t):
                continue
            seen_names.add(nm)
            per.append({"ordinSeq": r["ordinSeq"], "bylSeq": r["bylSeq"], "cat": cat,
                        "name": "", "title": t})
            got += 1
        print(f"  자치 {cat:14s} {got}/{quota}", file=sys.stderr)

    law = out[:args.law_count]
    per = per[:args.ordin_count]
    if args.print:
        for cat, seq, name, note in law:
            row = next(x for x in law if False) if False else None
        print(f"법령 {len(law)} · 법원 {len(court_out)} · 자치 {len(per)} = {len(law) + len(court_out) + len(per)}")
        return 0

    json.dump(law, open(os.path.join(ROOT, "data/selection_ext3.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(court_out, open(os.path.join(ROOT, "data/selection_court3.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(per, open(os.path.join(ROOT, "data/selection_ordin.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"법령 {len(law)} · 법원 {len(court_out)} · 자치 {len(per)} = {len(law) + len(court_out) + len(per)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
