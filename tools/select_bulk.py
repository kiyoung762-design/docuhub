#!/usr/bin/env python3
"""1,000종 대량 확장용 선별 — 법령 별지(data/candidates.json) + 자치법규 별지(data/candidates3.json).

    python3 tools/select_bulk.py            # 선별 + 요약
    python3 tools/select_bulk.py --list     # 고른 목록 출력
    python3 tools/select_bulk.py --law 640 --ordin 390

선별 원칙
  1) 기존 색인(2,394종)에 이미 있는 id·이름은 뺍니다.
  2) 실제로 개인·사업자가 내는 서류만 — 이름이 신청서·신고서·확인서·증명서… 로 끝나는 것.
     별표(표)와 내부 관리용(정원·직제·위원회·시험·예산·감사·대장·명부…)은 뺍니다.
  3) 같은 이름(지자체별 복제 포함)은 한 건만 남깁니다.
  4) 분야별 상한을 두어 한 분야가 색인을 덮지 않게 합니다.

결과: data/selection_bulk.json  [{src, bylSeq, cat, name, note}]
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import select_ordin2 as so2  # noqa: E402
from build_index import form_name  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- 법령: 접두·제외
# 2026-12-18: 통지서·보고서·의뢰서 계열도 개인·사업자가 실제로 내는 서류라 넣습니다.
KEEP_SUF = ("신청서", "신고서", "확인서", "증명서", "계약서", "동의서", "위임장", "청구서", "요청서",
            "서약서", "각서", "확약서", "추천서", "승낙서", "원서", "진단서", "소견서", "처방전",
            "조서", "명세서", "내역서", "산정서", "계산서", "의견서", "감정서", "계획서",
            "통지서", "보고서", "의뢰서", "조사서", "해지서", "이의서", "반성서", "사유서",
            "신고", "신청", "허가", "등록", "인가", "승인", "확인", "교부", "발급", "열람",
            # 2026-12-20(새벽 배치): 실제로 개인·사업자가 받아 쓰는 법정 증명·점검 서식까지
            "등록증", "허가증", "허가서", "승인서", "확인증", "신고증", "인증서", "결과서",
            "점검표", "보증서", "고지서", "영수증", "명세표", "통보서", "정산서", "납부서",
            "수령증", "확인원", "증명원", "신고필증", "인정서")

BAD_TITLE = ("정원", "직제", "위원회", "회의", "심의", "시험", "채용", "승진", "징계", "보수",
             "여비", "예산", "결산", "회계", "감사", "통계", "조사표", "명부", "인계", "공인",
             "직인", "관인", "비밀", "내부", "전결", "표지", "봉투", "라벨", "스티커", "대장",
             "일지", "대조표", "현황", "실적", "수불", "운영계획", "사업계획", "공무원", "임용",
             "선거", "국회", "의회", "군인", "병역", "청사", "관사", "연료", "동원", "예비군",
             "민방위", "훈장", "포상", "상훈", "기록물", "서식목록", "목록", "옥외광고물 표시",
             "표시허가", "지정서", "수첩", "증표", "번호판", "표찰", "배지", "정기검사 결과")

BAD_LAW = ("공무원", "직제", "선거", "국회", "군인", "병역", "보안업무", "기록물", "통계",
           "청사", "관용", "여비", "상훈", "훈장", "포상", "징계", "인사혁신", "감사원",
           "법원공무원", "검찰", "교정", "경호", "비상대비", "민방위", "예비군", "향토예비",
           "재외공관", "외교관", "공증", "사학기관", "회계규칙", "정부청사", "관세평가",
           "국가공무원", "지방공무원", "교육공무원", "경찰공무원", "소방공무원", "군무원",
           "우정", "우체국", "국방", "병무", "방위사업", "군사", "전시", "동원령",
           # 업체·기관 내부 운영 위주
           "선박검사", "선급", "도선", "예선", "측량업", "지적측량", "감정평가사", "변호사",
           "법무사", "세무사", "회계사", "노무사", "행정사", "공인중개사", "경비업", "청원경찰")

# ---------------------------------------------------------------- 분야 규칙
LAW_RULES = [
    ("관세·무역", ["관세법", "자유무역협정", "수출입", "무역", "원산지", "통관", "외국환거래",
                 "대외무역", "수출산업"]),
    ("특허·지식재산", ["특허법", "상표법", "디자인보호법", "실용신안법", "저작권법", "지식재산",
                    "부정경쟁방지", "직무발명"]),
    ("4대보험", ["국민연금법", "국민건강보험법", "보험료징수", "고용보험 및 산업재해보상보험",
               "4대보험", "건강보험", "연금보험료"]),
    ("근로복지·산재", ["산업재해보상보험법", "진폐", "석면피해", "임금채권보장", "근로복지",
                   "퇴직연금", "대지급금", "체불", "근로자복지", "외국인근로자 고용"]),
    ("인사·노무", ["근로기준법", "근로자퇴직급여", "직업안정", "파견근로자", "노동조합",
                "노동관계", "기간제", "단시간근로", "건설근로자", "고용정책", "고용보험법",
                "직업능력", "장애인고용", "남녀고용평등", "근로감독"]),
    ("세무·사업자", ["방문판매", "할부거래", "유통산업", "전자상거래", "가맹사업", "산업집적",
                  "기업부설연구소", "소상공인", "벤처기업", "창업지원", "상가건물",
                  "소득세법", "법인세법", "부가가치세법", "국세기본법", "국세징수법",
                  "상속세 및 증여세법", "조세특례제한법", "지방세법", "지방세기본법",
                  "지방세징수법", "개별소비세법", "주세법", "인지세법", "증권거래세법",
                  "과세자료", "담배사업법", "세무", "국세", "지방세", "세액", "과세"]),
    ("부동산·임대차", ["주택법", "민간임대주택", "부동산거래", "공동주택관리", "건축물대장",
                   "임대차", "전세사기", "부동산 가격공시", "지적", "공간정보", "토지이용",
                   "농지법", "도시개발", "택지", "주거", "재개발", "빈집"]),
    ("건설·설비·안전", ["건축법", "건설산업기본법", "건설기술", "소방", "전기공사업법",
                    "전기안전관리", "전력기술", "승강기", "도시가스", "기계설비", "산업안전보건",
                    "시설물의 안전", "해체", "하자", "액화석유가스", "고압가스", "에너지이용",
                    "한옥", "건축물관리", "산업안전", "중대재해", "가스"]),
    ("환경·에너지", ["생활화학제품", "오존층", "수소경제", "광산피해", "지능형전력망", "자원순환",
                  "폐기물", "물환경보전", "대기환경", "소음", "화학물질", "토양환경",
                  "하수도", "환경영향평가", "자연환경", "야생생물", "탄소", "에너지", "신에너지",
                  "재생에너지", "먹는물", "수도법", "온실가스", "자원순환", "환경기술",
                  "환경분쟁", "전기사업법", "수질", "상수도", "기후"]),
    ("농림·수산·식품", ["인삼산업", "목재", "식물신품종", "농지", "축산", "가축", "식물방역", "종자", "농약", "비료", "수산",
                    "어업", "식품위생", "건강기능식품", "수입식품", "농림", "산림", "임업",
                    "사료", "동물약품", "농어업", "농어촌", "양식", "수산물", "농산물", "식품"]),
    ("교통·자동차·물류", ["수상레저", "어선법", "도로교통법", "자동차관리법", "여객자동차", "화물자동차", "주차장법",
                     "항공", "선박", "철도", "도로법", "운수", "물류", "교통안전", "자전거",
                     "자동차손해배상", "택시", "버스", "화물", "항만", "해운"]),
    ("교육·학교", ["초ㆍ중등교육법", "초·중등교육법", "유아교육법", "평생교육법", "학원의 설립",
                 "특수교육", "학교급식", "교육기본법", "대학", "장학", "교육과정", "고등교육",
                 "직업교육", "교육시설"]),
    ("문화·관광·체육", ["자연유산", "방송법", "전파법", "게임산업", "콘텐츠산업",
                    "관광진흥법", "국민체육진흥법", "도서관법", "문화유산", "문화재",
                    "예술", "영화", "공연", "박물관", "미술", "체육", "관광", "문화"]),
    ("복지·사회서비스", ["국민기초생활", "장애인복지법", "아동복지", "노인복지", "한부모",
                    "사회복지사업", "긴급복지", "자활", "영유아보육", "청소년", "다문화",
                    "북한이탈주민", "국가유공자", "보훈", "참전", "아이돌봄", "사회보장",
                    "노인장기요양", "복지"]),
    ("보건·의료", ["화장품법", "첨단바이오의약품", "의료법", "약사법", "의료기기", "감염병", "검역법", "정신건강", "모자보건",
                "응급의료", "장기등", "구강보건", "마약", "혈액관리", "생명윤리", "보건의료",
                "의료급여", "질병관리", "보건"]),
    ("민원·증명", ["주민등록법", "인감증명법", "가족관계", "여권법", "출입국관리", "국적법",
                "재외동포", "본인서명", "주민등록", "외국인", "체류", "귀화", "주소",
                # 2026-12-18: 10,000종 배치 — 정보공개·행정심판·유실물처럼 개인이 신청하는 민원
                "정보공개", "행정심판", "행정절차", "유실물", "습득물", "국가배상",
                "민원 처리", "진정", "고충"]),
    ("법인·등기", ["비영리법인", "법인설립", "상업등기", "민법", "청산", "합병", "공익법인",
                 "외국법인", "정관"]),
    ("계약·하도급", ["하도급", "도급", "계약", "용역", "물품", "구매", "민간투자"]),
    ("조달·국가계약", ["국가를 당사자로 하는 계약", "조달", "입찰", "나라장터", "계약보증"]),
    ("법원·채권", ["민사집행", "지급명령", "경매", "압류", "공탁", "채권", "소송", "조정",
                 "파산", "회생", "가압류"]),
    ("금융·은행", ["은행법", "금융", "대출", "예금", "보험업법", "자본시장", "전자금융",
                "상호저축", "신용정보"]),
]

TITLE_RULES = [
    ("특허·지식재산", ["특허", "상표", "디자인", "실용신안", "저작권", "지식재산"]),
    ("관세·무역", ["관세", "원산지", "수출", "수입", "통관", "무역"]),
    ("4대보험", ["국민연금", "건강보험", "보험료"]),
    ("근로복지·산재", ["산재", "요양급여", "휴업급여", "장해급여", "유족급여", "진폐", "석면",
                   "대지급금", "체불", "퇴직연금", "근로복지"]),
    ("인사·노무", ["근로계약", "임금", "퇴직", "해고", "취업", "채용", "노동", "직업소개",
                "파견", "근로자"]),
    ("세무·사업자", ["세금", "세액", "과세", "납세", "부가가치세", "소득세", "법인세", "원천징수",
                  "사업자등록", "양도소득", "상속세", "증여세", "지방세", "취득세", "재산세"]),
    ("부동산·임대차", ["임대", "전세", "주택", "부동산", "건축물", "토지", "분양", "입주", "공동주택"]),
    ("건설·설비·안전", ["건축", "건설", "소방", "전기", "승강기", "가스", "설비", "안전", "위험",
                    "해체", "공사", "하자"]),
    ("환경·에너지", ["폐기물", "환경", "대기", "수질", "소음", "화학물질", "에너지", "온실가스",
                  "재활용", "하수"]),
    ("농림·수산·식품", ["농지", "축산", "가축", "수산", "어업", "식품", "농업", "임업", "산림",
                    "종자", "사료"]),
    ("교통·자동차·물류", ["자동차", "운전", "주차", "도로", "여객", "화물", "항공", "선박", "철도"]),
    ("교육·학교", ["학교", "학원", "교육", "장학", "유치원", "대학"]),
    ("문화·관광·체육", ["관광", "문화", "체육", "도서관", "공연", "영화", "박물관"]),
    ("복지·사회서비스", ["복지", "장애인", "노인", "아동", "보육", "기초생활", "한부모", "청소년",
                    "보훈", "유공자"]),
    ("보건·의료", ["의료", "병원", "약국", "의약품", "감염", "보건", "진료", "검역"]),
    ("민원·증명", ["주민등록", "인감", "가족관계", "여권", "외국인", "체류", "국적", "증명"]),
    ("법인·등기", ["법인", "정관", "등기", "합병", "청산"]),
    ("계약·하도급", ["하도급", "도급", "계약", "용역"]),
    ("조달·국가계약", ["입찰", "조달", "보증"]),
    ("법원·채권", ["지급명령", "경매", "압류", "공탁", "채권", "조정"]),
    ("금융·은행", ["은행", "금융", "대출", "예금"]),
]

# 분야별 상한 (법령 별지)
LAW_CAPS = {
    # 2026-12-18(10,000종 배치): 후보가 남아도는 분야는 상한을 올려 더 담습니다
    "세무·사업자": 120, "부동산·임대차": 60, "건설·설비·안전": 90, "복지·사회서비스": 70,
    "보건·의료": 55, "교통·자동차·물류": 75, "환경·에너지": 75, "농림·수산·식품": 75,
    "교육·학교": 40, "문화·관광·체육": 30, "특허·지식재산": 20, "민원·증명": 70,
    "인사·노무": 40, "4대보험": 22, "근로복지·산재": 28, "법인·등기": 18,
    "계약·하도급": 18, "관세·무역": 22, "조달·국가계약": 10, "금융·은행": 8, "법원·채권": 6,
}

# 흔한 실수요 낱말 (점수 가산)
COMMON = ["신청서", "신고서", "확인서", "증명서", "동의서", "위임장", "청구서", "계약서",
          "허가", "등록", "변경", "정정", "재발급", "열람", "교부", "감면", "지원", "급여",
          "보조금", "환급", "반환", "확인", "신고"]

NICHE = ["동물원", "사격장", "제대혈", "담배", "주류", "카지노", "경륜", "경정", "복권",
         "유료직업소개", "비영리법인", "외국법인", "선박", "항공사", "철도사업", "발전사업",
         "원자력", "방사선", "폭발물", "화약", "석유", "광업", "염전", "천일염", "인삼",
         "누에", "양봉", "말산업", "경마", "골프", "스키", "요트", "수상레저"]

NORM_RE = re.compile(r"[\s·ㆍ,\.\-\(\)\[\]{}□○×_/「」？]")


def norm(name):
    return NORM_RE.sub("", name)


def category_for(law, name):
    """법령 이름 → 서식 이름 순으로 분야를 정합니다."""
    for cat, keys in LAW_RULES:
        if any(k in law for k in keys):
            return cat
    for cat, keys in TITLE_RULES:
        if any(k in name for k in keys):
            return cat
    return None


def score(name, law, mapped_cat=None):
    s = 0.0
    if mapped_cat:
        s += 2.0
    if len(name) <= 18:
        s += 1.2
    elif len(name) <= 26:
        s += 0.6
    if re.search(r"(신청서|신고서|확인서|증명서)$", name):
        s += 1.5
    if any(c in name for c in COMMON):
        s += 0.8
    if re.search(r"[(),·ㆍ]| 및 |등$", name):
        s -= 1.0
    if any(n in name or n in law for n in NICHE):
        s -= 2.5
    return s


def law_selection(cand, ent, caps):
    used = {e["id"][4:] for e in ent if e["id"].startswith("law-")}
    old_names = {norm(e["name"]) for e in ent}
    law2cat = collections.defaultdict(collections.Counter)
    for e in ent:
        if e.get("type") == "law":
            m = re.match(r"^「([^」]+)」", e.get("basis", ""))
            if m:
                law2cat[m.group(1)][e["cat"]] += 1

    buckets = collections.defaultdict(list)
    seen = set()
    skipped = collections.Counter()
    for r in cand:
        if r["bylSeq"] in used:
            continue
        title = r["title"]
        if re.match(r"^\[(별표|별도)", title):
            skipped["별표"] += 1
            continue
        name = form_name(title)
        if not name or len(name) < 4:
            skipped["이름"] += 1
            continue
        if not any(name.endswith(k) for k in KEEP_SUF):
            skipped["형식"] += 1
            continue
        flat = norm(name)
        if any(b in flat for b in BAD_TITLE):
            skipped["내부관리"] += 1
            continue
        if any(b in r["law"] for b in BAD_LAW):
            skipped["법령제외"] += 1
            continue
        if flat in seen or flat in old_names:
            skipped["중복"] += 1
            continue
        mapped = None
        if r["law"] in law2cat:
            mapped = law2cat[r["law"]].most_common(1)[0][0]
        cat = mapped or category_for(r["law"], name)
        if not cat or cat not in caps:
            skipped["분야미정"] += 1
            continue
        seen.add(flat)
        buckets[cat].append((score(name, r["law"], mapped), r, name))

    picked = []
    for cat, rows in buckets.items():
        rows.sort(key=lambda x: (-x[0], len(x[2]), x[2]))
        seen_core = []
        for s, r, name in rows:
            core = so2.core(name)
            if any(core == c or (min(len(c), len(core)) >= 4 and (core.startswith(c) or c.startswith(core)))
                   for c in seen_core):
                continue
            if any(so2.similar(name, n, 0.72) for n in seen_core):
                continue
            seen_core.append(core)
            picked.append(("law", r, cat, name))
            if len([p for p in picked if p[2] == cat]) >= caps[cat]:
                break
    return picked, skipped


def ordin_selection(rows, ent, scale):
    old_ids = {e["id"] for e in ent}
    old_names = {norm(e["name"]) for e in ent}
    fams = collections.defaultdict(list)
    for r in rows:
        fams[so2.famkey(r["title"])].append(r)

    picked = []
    used_core = set()
    for cat, cap, keys in so2.BUCKETS:
        cap = min(int(cap * scale), 160)
        cand = []
        for key, group in fams.items():
            name = so2.display(group[0]["title"])
            if not name or len(name) < 4 or len(name) > 40:
                continue
            if not name.endswith(so2.KEEP_SUF):
                continue
            flat = re.sub(r"\s", "", key)
            if any(b in flat for b in so2.BAD):
                continue
            if not any(k in flat for k in keys):
                continue
            best = max(group, key=lambda r: so2.score(r, name, len(group)))
            cand.append((so2.score(best, name, len(group)), key, best, name))
        cand.sort(key=lambda x: -x[0])
        local = []
        local_names = []
        new_n = 0
        for s, key, row, name in cand:
            core = so2.core(name)
            dup = core in used_core
            if not dup:
                for c in local:
                    if min(len(c), len(core)) >= 4 and (core == c or core.startswith(c) or c.startswith(core)):
                        dup = True
                        break
            if dup:
                continue
            sim = False
            for n in local_names:
                if so2.similar(name, n, 0.60):
                    sim = True
                    break
            if sim:
                continue
            local.append(core)
            local_names.append(name)
            used_core.add(core)
            if "ordin-" + row["bylSeq"] in old_ids or norm(name) in old_names:
                continue
            picked.append(("ordin", row, cat, name))
            new_n += 1
            if new_n >= cap:
                break
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--ordin-scale", type=float, default=3.0)
    ap.add_argument("--law-scale", type=float, default=1.0,
                    help="분야별 상한(LAW_CAPS)에 곱할 값 — 후보가 남아돌 때 올립니다")
    ap.add_argument("--out", default="data/selection_bulk.json")
    args = ap.parse_args()

    ent = json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))

    def pool(name):
        path = os.path.join(ROOT, name)
        return json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else []

    # 후보 풀: 1차 수확(candidates.json · candidates3.json) + 쪽 넘김 수확(candidates4 · 5)
    #           + 2026-12-18: 별표 위주로 모아 두고 쓰지 않던 candidates2·2b 도 법령 풀에 넣습니다
    cand = (pool("data/candidates.json") + pool("data/candidates4.json")
            + pool("data/candidates2.json") + pool("data/candidates2b.json")
            + pool("data/candidates6.json") + pool("data/candidates_law7.json")
            + pool("data/candidates_law8.json"))
    cand3 = pool("data/candidates3.json") + pool("data/candidates5.json") + pool("data/candidates7.json")
    caps = {k: max(1, int(round(v * args.law_scale))) for k, v in LAW_CAPS.items()}

    laws, skipped = law_selection(cand, ent, caps)
    ordins = ordin_selection(cand3, ent, args.ordin_scale)

    # 자치법규와 이름이 겹치는 법령 서식은 법령 쪽을 남깁니다
    or_names = {norm(n) for _, _, _, n in ordins}
    before = len(ordins)
    ordins = [p for p in ordins if norm(p[3]) not in {norm(n) for _, _, _, n in laws}]
    dedup_ordin = before - len(ordins)

    allp = laws + [p for p in ordins]
    out = []
    for src, row, cat, name in allp:
        out.append({"src": src, "bylSeq": row["bylSeq"], "cat": cat, "name": name,
                    "ordinSeq": row.get("ordinSeq") if src == "ordin" else None,
                    "law": row.get("law") if src == "law" else row.get("ordin")})

    bycat = collections.Counter(o["cat"] for o in out)
    if args.list:
        cur = None
        for o in sorted(out, key=lambda x: (x["cat"], x["name"])):
            if o["cat"] != cur:
                print(f"\n== {o['cat']} ({bycat[o['cat']]})")
                cur = o["cat"]
            print(f"   {o['name'][:44]:46s} | {str(o['law'])[:52]}")
    print(f"\n법령 별지 {len(laws)} · 자치법규 {len(ordins)}(이름 겹침 제외 {dedup_ordin}) = {len(out)}종")
    for cat, n in bycat.most_common():
        print(f"  {n:3d} {cat}")
    print("\n제외 사유:", dict(skipped.most_common()))
    if not args.list:
        json.dump(out, open(os.path.join(ROOT, args.out), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("저장:", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
