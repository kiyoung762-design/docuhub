#!/usr/bin/env python3
"""부서별 분류(dept.js)를 data/entries.json 에서 만듭니다.

    python3 tools/build_dept.py                 # dept.js 생성 + 요약
    python3 tools/build_dept.py --list 경리     # 한 부서의 분류 결과를 전부 출력
    python3 tools/build_dept.py --unmapped      # 어느 부서에도 안 걸린 서식 보기
    python3 tools/build_dept.py --list 경리 --unmapped

forms.js·entries.json·guides.js 는 건드리지 않고, 이름 키워드 규칙(RULES)만으로
각 서식을 7개 부서(경리·인사·총무·관리·건설·자재생산·구매)와 하위 분류에 매핑해
dept.js 를 새로 씁니다. 규칙은 부서 안에서 위에 적은 것부터 먼저 맞는 것을 씁니다
(구체적인 키워드를 위에).

같은 서식이 여러 부서에 필요한 경우(급여명세서 → 경리·인사, 안전점검 → 총무·관리 등)를
살리기 위해, 부서마다 가장 먼저 맞는 규칙을 하나씩 찾은 뒤
 · 가장 길게 맞은 키워드의 부서를 대표 부서로 삼고
 · 나머지 부서는 3글자 이상 키워드로 맞았을 때만 함께 싣습니다.
새 서식이 entries.json 에 들어오면 dept.js 의 rules 를 앱(app.js)이 그대로 다시 적용하므로
dept.js 를 다시 만들지 않아도 부서별 화면에 나타납니다(이 스크립트를 다시 돌리면 미리 계산됩니다).
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(ROOT, "data/entries.json")
OUT = os.path.join(ROOT, "dept.js")
GENERATED = "2026-12-14"

# ---------------------------------------------------------------- 부서·하위 분류
# (하위 분류 이름, [이름 키워드…]) — 위에 있을수록 먼저 맞습니다(구체 → 포괄).
DEPTS = [
    {
        "key": "gyeongni", "name": "경리부", "icon": "🧾",
        "subs": [
            ("재무제표", ["재무제표", "재무상태표", "대차대조표", "손익계산서", "시산표", "결산보고서", "손익"]),
            ("세무회계", ["부가가치세", "세금계산서", "원천징수", "소득세", "법인세", "세액공제", "소득공제",
                       "연말정산", "납세증명", "지방세", "취득세", "등록면허세", "재산세", "기부금영수증",
                       "지급명세서", "과세표준", "상속세", "증여세", "국세환급", "세무", "세금", "면세"]),
            ("급여/퇴직금", ["급여명세", "급여대장", "급여계산", "급여지급", "급여관리", "월급", "임금", "퇴직금",
                         "퇴직소득", "퇴직연금", "상여금", "수당", "4대보험", "고용보험", "건강보험", "국민연금",
                         "산재보험", "일용근로", "근로소득", "원천징수", "x"]),
            ("입출금/전표", ["지출결의", "품의서", "입출금", "입금", "출금", "전표", "법인카드", "가불",
                         "정산서", "사용내역", "자금일보", "통장", "계좌"]),
            ("매입매출", ["매입처", "매입세금계산서", "매입자발행", "매입매출", "매출", "거래명세",
                       "세금계산서합계표", "판매실적", "판매관리", "수주", "납품"]),
            ("대금청구", ["대금청구", "납품대금", "미수금", "미지급금", "수금", "독촉", "외상",
                       "매출채권", "지급청구"]),
            ("비품/자산", ["비품", "자산", "감가상각", "고정자산", "재물조사", "사무용품", "소모품", "물품",
                        "재고", "불출", "도서", "도구"]),
            ("출장관리", ["출장", "여비", "출장비", "출장교통비"]),
            ("회계장부", ["현금출납", "시재", "분개", "전표", "회계", "장부", "예산", "결산", "원가",
                       "자금일보", "어음", "수표", "현금", "예금", "채권연령", "자금현황", "지출결산"]),
        ],
    },
    {
        "key": "insa", "name": "인사부", "icon": "👥",
        "subs": [
            ("인사발령", ["인사발령", "발령", "임명", "승진", "전보", "복직", "파견근무", "전근", "표창", "징계",
                       "경고장", "해임", "취임", "해고", "근로계약해지", "근로계약 해지", "사직", "퇴사",
                       "퇴직면담", "정년", "인사이동", "시말서", "사유서", "경위서"]),
            ("인사기록", ["인사기록", "인사카드", "이력서", "자기소개서", "경력기술서", "경력증명", "재직증명",
                       "사원증", "증명서 발급", "신원", "병적", "학력", "자격취득", "자격상실", "피보험자",
                       "인수인계"]),
            ("근태관리", ["근태", "휴가", "연차", "조퇴", "외출", "병가", "휴직", "결근", "지각", "초과근무",
                       "시간외", "휴일근로", "재택", "시차출퇴근", "근무표", "시프트", "근로시간", "출근",
                       "출퇴근", "탄력근무", "유연근무", "외근", "x"]),
            ("급여/퇴직", ["급여명세", "급여대장", "급여계산", "급여지급", "급여관리", "임금", "퇴직금", "퇴직연금",
                        "상여", "수당", "원천징수", "4대보험", "고용보험", "건강보험", "국민연금", "연말정산", "x"]),
            ("교육훈련", ["교육", "훈련", "연수", "세미나", "강의", "멘토링", "온보딩", "자격증", "직업능력",
                       "직무능력", "신입사원", "사내대학", "평생교육", "직무발명", "집체"]),
            ("채용관리", ["채용", "면접", "오퍼", "수습", "모집", "구인", "입사지원", "근로계약", "인재",
                       "채용제안", "공개채용"]),
            ("문서관리", ["문서", "공문", "기록물", "접수대장", "발송대장", "시행문", "보존", "직인",
                       "인감", "문서대장"]),
            ("업무보고", ["업무일지", "주간", "월간", "일지", "보고서", "회의록", "안건", "진행현황", "보고"]),
        ],
    },
    {
        "key": "chongmu", "name": "총무부", "icon": "🏠",
        "subs": [
            ("차량관리", ["차량", "운행", "주유", "정비", "주차", "자동차보험", "교통사고", "운전", "렌터카", "x"]),
            ("안전보안", ["안전", "소방", "방화", "보안", "경비", "재난", "대피", "위험성", "재해", "폐기물",
                       "환경", "화재", "점검일지", "보건", "x"]),
            ("비품/자산", ["비품", "사무용품", "소모품", "물품", "재물조사", "자산", "재고", "불출", "열쇠",
                        "도서", "명판", "간판", "비치품", "x"]),
            ("경조/복리후생", ["경조", "조의", "축의", "복리후생", "건강검진", "워크숍", "체육", "동호회",
                          "사내행사", "기념품", "선물", "휴양"]),
            ("총무·시설", ["사무실", "시설", "건물", "수리", "청소", "전기", "수도", "냉난방", "관리비",
                        "수선", "냉동", "정기점검", "보일러", "조명", "방명록", "회의실", "통신비"]),
            ("문서관리", ["문서", "공문", "접수대장", "발송대장", "우편", "택배", "등기우편", "직인", "인감",
                       "보존", "내용증명", "위임장", "법인인감", "정관", "주주", "주식인수", "의사록", "x"]),
            ("업무보고", ["업무일지", "주간", "보고", "일지", "회의", "진행현황"]),
        ],
    },
    {
        "key": "gwanri", "name": "관리부", "icon": "📋",
        "subs": [
            ("거래처·고객관리", ["거래처", "고객", "상담", "방문일지", "명함", "대리점", "클레임", "불만",
                            "A/S", "애프터", "판촉", "시장조사", "수주", "영업일보", "영업사원", "x"]),
            ("구매계약", ["구매", "물품구매", "용역", "견적", "단가", "공급계약", "구매계약", "입찰",
                       "보증금", "계약검토", "공급", "x"]),
            ("제조생산", ["생산", "제조", "공정", "작업지시", "검사표", "검사성적", "품질검사", "불량", "품질",
                       "출하", "포장", "5S", "작업표준", "설비", "원자재", "시험", "측정기기", "x"]),
            ("인사관리", ["인사", "근태", "휴가", "채용", "평가", "교육", "급여명세", "급여대장", "징계", "표창"]),
            ("비품관리", ["비품", "사무용품", "소모품", "물품", "불출", "재고", "비치", "x"]),
            ("문서관리", ["문서", "공문", "기록물", "접수대장", "발송대장", "보존", "직인", "x"]),
            ("차량관리", ["차량", "운행", "주차", "주유", "정비"]),
            ("안전보안", ["안전", "소방", "위험성", "재해", "보안", "환경", "폐기물", "점검", "산업재해",
                       "작업중지", "x"]),
            ("업무보고", ["업무일지", "보고", "일지", "주간", "월간", "회의", "진행현황", "계획서"]),
        ],
    },
    {
        "key": "geonseol", "name": "건설부", "icon": "🏗️",
        "subs": [
            ("공사계약", ["공사도급", "도급", "하도급", "공사계약", "계약보증", "하자보수보증", "입찰",
                       "건설업", "재하도급", "공사표준계약", "시공계약", "공사발주"]),
            ("공사대금", ["공사대금", "기성", "노무비", "자재비", "선금", "준공금", "하도급대금", "공사비",
                       "대금청구", "기성금", "준공대금"]),
            ("공사현장", ["현장", "착공", "준공", "감리", "공정", "시공", "건설공사", "공사일지", "사용승인",
                       "검사", "안전관리", "품질", "유해위험", "가설", "건축", "공사개요", "철거", "해체",
                       "공사계획", "설계용역", "소방시설", "소방공사", "전기공사", "전기설비", "기계설비",
                       "승강기", "도시가스", "실적증명", "소방안전관리", "하자보수"]),
            ("자금관리", ["자금", "예산", "지출", "입출금", "가지급", "정산", "원가", "회계"]),
        ],
    },
    {
        "key": "jajaesaengsan", "name": "자재생산", "icon": "🏭",
        "subs": [
            ("발주서검토", ["발주서", "발주검토", "발주요청", "구매요청", "발주", "x"]),
            ("생산계획수립", ["생산계획", "생산일정", "월간생산", "계획수립", "생산수립", "x"]),
            ("자재입출고", ["자재입출고", "입출고", "입고", "출고", "수불", "검수", "재고", "x"]),
            ("설비점검", ["설비", "보전", "정비", "고장이력", "측정기기", "계측", "설비점검", "정기점검", "x"]),
            ("자재관리", ["자재", "원자재", "부재료", "자재대장", "단가", "소요량", "x"]),
            ("생산공정", ["공정", "작업표준", "검사", "품질", "불량", "5S", "작업지시", "공정관리", "x"]),
            ("생산일지", ["생산일보", "생산일지", "작업일지", "생산실적", "x"]),
            ("생산품입출고", ["제품", "완제품", "출하", "납품", "포장", "반품", "출고통보", "x"]),
        ],
    },
    {
        "key": "gumae", "name": "구매부", "icon": "🛒",
        "subs": [
            ("생산계획수립", ["생산계획", "생산일정", "계획수립", "x"]),
            ("자재발주견적", ["견적", "단가", "비교견적", "발주견적", "시장조사", "x"]),
            ("자재구매", ["구매", "발주", "물품구매", "구매품의", "구매요청", "계약서", "계약", "공급", "x"]),
            ("자재입출고", ["입고", "출고", "입출금", "수불", "검수", "재고", "x"]),
            ("비품소모품", ["비품", "소모품", "사무용품", "물품", "불출", "도서", "명판", "x"]),
        ],
    },
]

# ── 2026-12-14 추가: 품질관리·개발·무역·경영·기업일반 부서 (각 부서 신규 서식 대응)
DEPTS += [
    {
        "key": "pumjil", "name": "품질관리부", "icon": "🔬",
        "subs": [
            ("검사·성적서", ["검사 기준서", "검사기준서", "수입검사", "공정검사", "출하검사", "샘플링", "AQL"]),
            ("불량·클레임", ["불량", "클레임", "부적합", "8D", "파레토", "재작업", "선별"]),
            ("시정조치·CAPA", ["CAPA", "시정", "예방조치"]),
            ("계측·공정능력", ["계측기", "교정", "관리도", "SPC", "Cpk", "MSA", "공정능력"]),
            ("심사·인증", ["심사", "인증서", "ISO", "규격 검토"]),
            ("품질비용·목표", ["품질 비용", "품질비용", "품질목표", "품질 KPI", "품질 월보", "품질 일보"]),
        ],
    },
    {
        "key": "gaebal", "name": "개발부", "icon": "💡",
        "subs": [
            ("과제·기획", ["과제 제안", "과제 계획", "로드맵", "기술 동향", "선행기술"]),
            ("연구·실험", ["연구노트", "시험", "시제품", "연구재료", "연구장비"]),
            ("설계관리", ["설계", "ECR", "ECN", "FMEA", "검증"]),
            ("지식재산", ["특허", "지식재산", "발명", "상표"]),
            ("양산이관·게이트", ["양산 이관", "게이트"]),
            ("개발관리", ["개발비", "국책과제", "연구비", "산학", "개발 이슈", "개발 주간", "개발 월간"]),
        ],
    },
    {
        "key": "muyeok", "name": "무역부", "icon": "🌐",
        "subs": [
            ("수출입 계약·견적", ["수출 계약", "수입 계약", "수출 견적", "주문 확인", "프로포마", "에이전트", "총판", "OEM", "주문"]),
            ("인코텀즈·송장", ["인코텀즈", "송장", "패킹리스트", "선적 지시"]),
            ("원산지·통관", ["원산지", "통관", "HS코드", "검사증명", "승인 신청"]),
            ("신용장·결제", ["신용장", "L/C", "결제 조건", "외화", "환율", "부가세 환급"]),
            ("운송·보험", ["선하증권", "항공운송장", "적하보험", "포워더", "물류비", "선적 일정"]),
            ("시장·실적", ["수출 시장", "수출입 실적", "가격표", "전시회", "바이어", "클레임", "분쟁"]),
        ],
    },
    {
        "key": "gyeongyeong", "name": "경영부", "icon": "📈",
        "subs": [
            ("실적·보고", ["경영실적", "월간 경영", "주간 업무", "임원 주간", "결산 요약", "경영 요약", "대시보드"]),
            ("이사회·주주", ["이사회", "주주총회", "배당", "투자자", "주주"]),
            ("자금·손익", ["자금 수지", "자금 조달", "손익", "시나리오", "예산", "제품별 손익", "사업부별"]),
            ("전략·리스크", ["전략", "리스크", "경쟁사", "시장 동향", "신사업", "M&A", "합작", "ESG"]),
            ("투자·평가", ["투자 검토", "성과 스코어카드", "신용등급", "가격 전략", "지시사항"]),
        ],
    },
    {
        "key": "giup", "name": "기업일반", "icon": "📜",
        "subs": [
            ("계약서", ["계약서", "NDA", "MOU", "업무협약", "합의서", "각서", "약정서", "보증서"]),
            ("사규·규정", ["규정", "취업규칙", "정관", "윤리", "방침", "운영규정"]),
            ("공문·문서", ["공문", "시행문", "보고서", "내용증명", "위임장", "확인서", "동의서", "통지서"]),
            ("법무·등기", ["등기", "인허가", "소송", "인감", "지식재산", "기록물"]),
            ("자산·보험·차량", ["비품", "자산", "보험", "차량", "출장"]),
        ],
    },
]

# 카테고리 → 부서 직접 매핑 — 이 카테고리 서식은 키워드보다 카테고리를 우선합니다.
CAT_DEPT = {
    "회사·인사": "insa", "회사·총무": "chongmu", "회사·관리": "gwanri",
    "회사·건설": "geonseol", "회사·자재생산": "jajaesaengsan", "회사·구매": "gumae",
    "회사·품질관리": "pumjil", "회사·개발": "gaebal", "회사·무역": "muyeok",
    "회사·경영": "gyeongyeong", "회사·기업일반": "giup", "회사·경리": "gyeongni",
}

# 부서별 보기에 실을 카테고리 — 회사·사업장 업무에 바로 쓰는 것만.
# 개인 민원·의료·복지·학교 같은 서식은 키워드가 걸려도 뺍니다(직원 개인이 쓰는 서식이라 부서 업무가 아님).
ALLOW_CATS = {
    "민간·회사", "자유 양식", "프리미엄·연말 필수",
    "회사·인사", "회사·총무", "회사·관리", "회사·건설", "회사·자재생산", "회사·구매",
    "회사·경영", "회사·품질관리", "회사·개발", "회사·무역", "회사·기업일반", "회사·경리",
    "세무·사업자", "인사·노무", "4대보험", "근로복지·산재",
    "계약·하도급", "조달·국가계약", "건설·설비·안전",
    "환경·에너지", "교통·자동차·물류", "관세·무역", "농림·수산·식품",
    "민원·증명", "부동산·임대차", "법원·채권", "금융·은행",
}

# 대표 부서가 아닌 곳에도 함께 실을 규칙 — 하위 분류 뒤에 "x" 를 붙입니다.
# 좁은 부서(자재생산·구매)와 부서를 넘나드는 일(급여·안전·문서)에 씁니다.
MAX_DEPTS = 3       # 한 서식이 들어갈 수 있는 부서 수 상한

# 키워드 길이가 같을 때 어느 부서를 대표로 삼을지 — 좁은 부서를 먼저 봅니다.
# (화면에 보이는 순서는 DEPTS 그대로: 경리·인사·총무·관리·건설·자재생산·구매)
TIE_ORDER = ["jajaesaengsan", "gumae", "gyeongni", "insa", "geonseol", "gwanri", "chongmu",
             "pumjil", "gaebal", "muyeok", "gyeongyeong", "giup"]


def norm(s):
    """이름·키워드 비교용 — 공백을 지우고 소문자로."""
    return "".join(str(s or "").lower().split())


def build_rules():
    rules = []
    for d in DEPTS:
        for item in d["subs"]:
            sub, kws = item[0], list(item[1])
            # 키워드 목록 끝의 "x" 는 "다른 부서에도 함께 싣기" 표시입니다
            share = "x" in kws or (len(item) > 2 and item[2] == "x")
            kws = [k for k in kws if k != "x"]
            rules.append({"d": d["key"], "s": sub, "k": kws, "x": share, "dn": d["name"]})
    return rules


def match_entry(name, rules):
    """부서별로 가장 먼저 맞는 규칙 하나 → {deptKey: (sub, keyword, share, ruleIndex)}"""
    n = norm(name)
    best = {}
    for i, r in enumerate(rules):
        if best.get(r["d"]):        # 이 부서는 이미 맞았음 — 부서 안 첫 규칙 우선
            continue
        for kw in r["k"]:
            nk = norm(kw)
            if nk and nk in n:
                best[r["d"]] = (r["s"], kw, r["x"], i)
                break
    return best


def placements(name, rules):
    """서식을 실을 (부서, 하위분류) 목록 — 대표 부서 하나 + "x" 로 표시한 부서."""
    best = match_entry(name, rules)
    if not best:
        return []
    tie = {k: i for i, k in enumerate(TIE_ORDER)}
    ranked = sorted(best.items(), key=lambda kv: (-len(norm(kv[1][1])), tie.get(kv[0], 99)))
    out = []
    for i, (dk, (sub, kw, share, _)) in enumerate(ranked):
        if i == 0 or share:
            out.append((dk, sub))
        if len(out) >= MAX_DEPTS:
            break
    return out


def load():
    with open(ENTRIES, encoding="utf-8") as f:
        return json.load(f)


def build(entries, rules):
    index = {}       # (deptKey, subName) -> [id]
    placed = 0
    unmapped = []
    multi = 0
    for e in entries:
        if e.get("cat") not in ALLOW_CATS:
            unmapped.append(e)
            continue
        dk = CAT_DEPT.get(e.get("cat"))
        if dk:
            d = next((x for x in DEPTS if x["key"] == dk), None)
            sub = None
            if d:
                n = norm(e.get("name", ""))
                for sub_name, kws in d["subs"]:
                    if any(norm(k) and norm(k) in n for k in kws if k != "x"):
                        sub = sub_name
                        break
                sub = sub or d["subs"][0][0]
            pl = [(dk, sub)] if sub else []
        else:
            pl = placements(e.get("name", ""), rules)
        if not pl:
            unmapped.append(e)
            continue
        placed += 1
        if len(pl) > 1:
            multi += 1
        for dk, sub in pl:
            index.setdefault((dk, sub), []).append(e["id"])
    return index, placed, unmapped, multi


def write_js(entries, rules, index, placed, unmapped):
    depts = []
    for d in DEPTS:
        subs = []
        total = 0
        for sub, _kws in d["subs"]:
            ids = index.get((d["key"], sub), [])
            total += len(ids)
            subs.append({"name": sub, "count": len(ids), "items": ids})
        depts.append({"key": d["key"], "name": d["name"], "icon": d["icon"],
                      "count": total, "subs": subs})

    payload = {
        "generated": GENERATED,
        "source": len(entries),
        "placed": placed,
        "unmapped": len(unmapped),
        "depts": depts,
        "cats": sorted(ALLOW_CATS),
        "tie": TIE_ORDER,
        "rules": [{"d": r["d"], "s": r["s"], "k": r["k"], "x": bool(r["x"])} for r in rules],
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 서식왕 부서별 분류 — tools/build_dept.py 가 data/entries.json 으로 만듭니다. 직접 고치지 마세요.\n")
        f.write("// 부서 7개(경리·인사·총무·관리·건설·자재생산·구매) · 이름 키워드 규칙으로 매핑\n")
        f.write("// entries.json 에 서식이 늘면 app.js 가 rules 로 다시 계산하므로 dept.js 는 그대로 써도 됩니다.\n")
        f.write("window.DOCUHUB_DEPT = ")
        f.write(body)
        f.write(";\n")
    return payload


def summary(payload):
    print(f"entries.json {payload['source']}종 → 부서 매핑 {payload['placed']}종 "
          f"(매칭 안 됨 {payload['unmapped']}종)")
    for d in payload["depts"]:
        subs = " · ".join(f"{s['name']} {s['count']}" for s in d["subs"])
        print(f"\n{d['icon']} {d['name']} — {d['count']}종")
        print(f"   {subs}")


def list_dept(payload, name, entries):
    by_id = {e["id"]: e for e in entries}
    for d in payload["depts"]:
        if name not in (d["key"], d["name"], d["name"].replace("부", "")):
            continue
        print(f"{d['icon']} {d['name']} — {d['count']}종")
        for s in d["subs"]:
            print(f"\n [{s['name']}] {s['count']}종")
            for i in s["items"]:
                e = by_id.get(i, {})
                print(f"   - {e.get('name','?')}  ({e.get('cat','')})")
        return
    print(f"'{name}' 부서가 없습니다. 부서: " + ", ".join(d["name"] for d in payload["depts"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", metavar="부서", help="한 부서의 분류 결과 출력 (예: 경리, 인사)")
    ap.add_argument("--unmapped", action="store_true", help="어느 부서에도 안 걸린 서식 보기")
    ap.add_argument("--no-write", action="store_true", help="dept.js 를 쓰지 않고 확인만")
    args = ap.parse_args()

    entries = load()
    rules = build_rules()
    index, placed, unmapped, multi = build(entries, rules)
    payload = None if args.no_write else write_js(entries, rules, index, placed, unmapped)
    if payload is None:
        payload = {
            "source": len(entries), "placed": placed, "unmapped": len(unmapped),
            "depts": [{"key": d["key"], "name": d["name"], "icon": d["icon"],
                       "count": sum(len(index.get((d["key"], s), [])) for s, _ in d["subs"]),
                       "subs": [{"name": s, "count": len(index.get((d["key"], s), [])),
                                 "items": index.get((d["key"], s), [])} for s, _ in d["subs"]]}
                      for d in DEPTS],
        }

    summary(payload)
    print(f"\n여러 부서에 함께 실린 서식: {multi}종")
    if args.list:
        print()
        list_dept(payload, args.list, entries)
    if args.unmapped:
        print("\n=== 매칭 안 됨 ===")
        for e in sorted(unmapped, key=lambda x: (x.get("cat", ""), x.get("name", ""))):
            print(f"  {e.get('cat','')} | {e.get('name','')}")
    if not args.no_write:
        print(f"\n{os.path.relpath(OUT, ROOT)} 갱신")


if __name__ == "__main__":
    main()
