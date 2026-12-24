#!/usr/bin/env python3
"""관공서별 분류(agency.js)를 data/entries.json 에서 만듭니다.

    python3 tools/build_agency.py                 # agency.js 생성 + 요약
    python3 tools/build_agency.py --list 지자체    # 한 묶음의 분류 결과를 전부 출력
    python3 tools/build_agency.py --unmapped      # 어느 묶음에도 안 걸린 서식 보기

부서별(dept.js)과 같은 방식이지만, 기준이 서식 이름이 아니라 **발급 기관(agency)**
입니다. 색인의 공식 서식에는 agency(소관 부처·지자체·공단 등)가 들어 있으므로
그 값으로 상위 묶음(탭)을 고르고, 묶음 안에서는 기관·분야·이름 키워드로 하위
분류를 고릅니다.

새 서식이 entries.json 에 들어오면 agency.js 의 grules·srules 를 앱(agency-ui.js)이
그대로 다시 적용하므로 agency.js 를 다시 만들지 않아도 관공서별 화면에 나타납니다.
"""
import argparse
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(ROOT, "data/entries.json")
OUT = os.path.join(ROOT, "agency.js")
GENERATED = "2026-12-15"

# ---------------------------------------------------------------- 지자체
# 광역 순서 = 화면 탭 안 순서. (시도 이름, [기초자치단체 이름…])
SIDO = [
    ("서울특별시", ["종로구", "중구", "용산구", "성동구", "광진구", "동대문구", "중랑구", "성북구",
                "강북구", "도봉구", "노원구", "은평구", "서대문구", "마포구", "양천구", "강서구",
                "구로구", "금천구", "영등포구", "동작구", "관악구", "서초구", "강남구", "송파구", "강동구"]),
    ("부산광역시", ["중구", "서구", "동구", "영도구", "부산진구", "동래구", "남구", "북구", "해운대구",
                "사하구", "금정구", "강서구", "연제구", "수영구", "사상구", "기장군"]),
    ("대구광역시", ["중구", "동구", "서구", "남구", "북구", "수성구", "달서구", "달성군", "군위군"]),
    ("인천광역시", ["중구", "동구", "미추홀구", "연수구", "남동구", "부평구", "계양구", "서구",
                "검단구", "제물포구", "영종구", "강화군", "옹진군"]),
    ("광주광역시", ["동구", "서구", "남구", "북구", "광산구"]),
    ("대전광역시", ["동구", "중구", "서구", "유성구", "대덕구"]),
    ("울산광역시", ["중구", "남구", "동구", "북구", "울주군"]),
    ("세종특별자치시", []),
    ("경기도", ["수원시", "성남시", "고양시", "용인시", "부천시", "안산시", "안양시", "남양주시",
             "화성시", "평택시", "의정부시", "시흥시", "파주시", "광주시", "김포시", "이천시",
             "양주시", "오산시", "구리시", "안성시", "포천시", "의왕시", "하남시", "여주시",
             "동두천시", "과천시", "군포시", "광명시", "양평군", "가평군", "연천군"]),
    ("강원특별자치도", ["춘천시", "원주시", "강릉시", "동해시", "태백시", "속초시", "삼척시", "홍천군",
                  "횡성군", "영월군", "평창군", "정선군", "철원군", "화천군", "양구군", "인제군",
                  "양양군"]),
    ("충청북도", ["청주시", "충주시", "제천시", "보은군", "옥천군", "영동군", "증평군", "진천군",
              "괴산군", "음성군", "단양군"]),
    ("충청남도", ["천안시", "공주시", "보령시", "아산시", "서산시", "논산시", "계룡시", "당진시",
              "금산군", "부여군", "서천군", "청양군", "홍성군", "예산군", "태안군"]),
    ("전북특별자치도", ["전주시", "군산시", "익산시", "정읍시", "남원시", "김제시", "완주군", "진안군",
                  "무주군", "장수군", "임실군", "순창군", "고창군", "부안군"]),
    ("전라남도", ["목포시", "여수시", "순천시", "나주시", "광양시", "담양군", "곡성군", "구례군",
              "고흥군", "보성군", "화순군", "장흥군", "강진군", "해남군", "영암군", "무안군",
              "함평군", "영광군", "장성군", "완도군", "진도군", "신안군"]),
    ("경상북도", ["포항시", "경주시", "김천시", "안동시", "구미시", "영주시", "영천시", "상주시",
              "문경시", "경산시", "의성군", "청송군", "영양군", "영덕군", "청도군", "고령군",
              "성주군", "칠곡군", "예천군", "봉화군", "울진군", "울릉군"]),
    ("경상남도", ["창원시", "진주시", "통영시", "사천시", "김해시", "밀양시", "거제시", "양산시",
              "의령군", "함안군", "창녕군", "남해군", "하동군", "산청군", "함양군", "거창군", "합천군"]),
    ("제주특별자치도", ["제주시", "서귀포시"]),
    ("전남광주통합특별시", ["목포시", "여수시", "순천시", "나주시", "광양시", "동구", "서구", "남구",
                    "북구", "광산구"]),
]
# 이름이 겹쳐 어느 광역인지 가릴 수 없는 기초자치단체는 따로 세운다(강원·경남 고성군 등).
AMBIGUOUS = {"고성군"}

LOCAL_RE = r"(특별시|광역시|특별자치시|특별자치도|도|시|군|구)$"

# ---------------------------------------------------------------- 상위 묶음(탭)
# match.a : 발급 기관(agency)에 이 말이 들어 있으면 이 묶음 (위에서부터 먼저 맞는 것)
# match.e : 발급 기관이 정확히 이 값
# subs    : 묶음 안 하위 분류. a=기관 키워드, e=기관 정확값, c=분야(cat), k=서식 이름 키워드
GROUPS = [
    {
        "key": "local", "name": "지자체", "icon": "🏙️",
        "desc": "시청·군청·구청이 내는 서식 — 주민센터·민원실 창구 서식",
        "match": {"local": True},
        "subs": [{"name": sido, "a": [sido] + [m for m in munis if m not in AMBIGUOUS]}
                 for sido, munis in SIDO]
        + [{"name": "고성군", "a": ["고성군"]},
           {"name": "지자체 공통", "a": ["지방자치단체"]}],
    },
    {
        "key": "gukse", "name": "국세청", "icon": "🧾",
        "desc": "세무서 신고·증명 서식 — 종합소득세·부가세·연말정산",
        "match": {"a": ["국세청"]},
        "subs": [
            {"name": "사업자등록·휴폐업", "k": ["사업자등록", "사업자 단위", "휴업", "폐업", "과세전환",
                                        "간이과세", "납세지", "고유번호", "비영리법인"]},
            {"name": "원천징수·지급명세서", "k": ["원천징수", "지급명세서"]},
            {"name": "세금계산서·영수증", "k": ["세금계산서", "영수증", "매출전표", "기부금영수증", "계산서합계표"]},
            {"name": "부가가치세", "k": ["부가가치세", "부가세", "매입자발행", "매입처별", "매출처별"]},
            {"name": "소득세·연말정산", "k": ["소득세", "연말정산", "소득공제", "장려금", "소득확인"]},
            {"name": "법인세", "k": ["법인세", "연결납세", "미환류", "법인과세"]},
            {"name": "양도·상속·증여세", "k": ["양도", "상속세", "증여세", "물납", "연부연납", "가업승계"]},
            {"name": "임대주택·부동산 특례", "k": ["임대주택", "임대사업자", "1세대1주택", "주택임대",
                                       "상가임대", "주택청약", "무주택", "1주택", "미분양", "농어촌주택",
                                       "조합원입주권", "주택담보"]},
            {"name": "감면·공제 신청", "k": ["감면", "세액공제", "공제신청", "특례", "환급", "충당", "교체"]},
            {"name": "납세증명·확인서", "k": ["납세증명", "증명서", "확인서", "열람", "납입증명", "이자비용"]},
            {"name": "신고·청구·심사", "k": ["신고", "청구", "심사", "경정", "결정", "정산"]},
            {"name": "그 밖의 국세청 서식"},
        ],
    },
    {
        "key": "labor", "name": "고용노동부", "icon": "👷",
        "desc": "근로계약·취업규칙부터 고용보험·실업급여까지 — 근로복지공단 포함",
        "match": {"a": ["고용노동부", "근로복지공단", "산업안전보건공단", "장애인고용공단"]},
        "subs": [
            {"name": "근로계약·취업규칙", "e": ["고용노동부"],
             "k": ["근로계약", "취업규칙", "단체협약", "노동조합", "노동쟁의"]},
            {"name": "임금·퇴직·해고", "e": ["고용노동부"],
             "k": ["임금", "해고", "퇴직", "구제", "체불", "생계비"]},
            {"name": "근로시간·휴가·출산", "e": ["고용노동부"],
             "k": ["휴가", "휴직", "출산", "육아", "난임", "근로시간"]},
            {"name": "4대보험 신고·보험료", "e": ["고용노동부"],
             "k": ["4대보험", "보험료", "보험관계", "피보험자", "보수총액", "자격취득", "자격상실",
                   "근로내용", "사업장", "고용보험"]},
            {"name": "실업급여·수급", "e": ["고용노동부"],
             "k": ["실업", "수급자격", "구직", "상병급여", "고용보험카드"]},
            {"name": "고용지원금·장려금", "e": ["고용노동부"],
             "k": ["지원금", "장려금", "고용유지", "직업능력", "일학습", "융자", "대부"]},
            {"name": "산업안전·건강진단", "e": ["고용노동부"],
             "k": ["산업재해", "안전", "보건", "건강진단", "유해", "위험", "석면", "물질안전",
                   "건설공사", "공사 개요", "근로자 건강"]},
            {"name": "퇴직연금·복지기금", "e": ["고용노동부"], "k": ["퇴직연금", "근로복지기금"]},
            {"name": "근로복지공단", "e": ["근로복지공단"]},
            {"name": "산업안전보건공단", "e": ["산업안전보건공단"]},
            {"name": "한국장애인고용공단", "e": ["한국장애인고용공단"]},
            {"name": "장애인 고용", "e": ["고용노동부"], "k": ["장애인"]},
            {"name": "그 밖의 고용노동부 서식", "e": ["고용노동부"]},
        ],
    },
    {
        "key": "insur", "name": "4대보험공단", "icon": "💙",
        "desc": "건강보험공단·심평원·국민연금공단 — 자격득실·보험료·진료비 서식",
        "match": {"a": ["국민건강보험공단", "건강보험심사평가원", "국민연금공단"]},
        "subs": [
            {"name": "국민건강보험공단", "e": ["국민건강보험공단"]},
            {"name": "건강보험심사평가원", "e": ["건강보험심사평가원"]},
            {"name": "국민연금공단", "e": ["국민연금공단"]},
            {"name": "공단 공통", "e": ["국민연금공단·건강보험공단"]},
        ],
    },
    {
        "key": "land", "name": "국토교통부", "icon": "🏗️",
        "desc": "부동산 거래신고·임대사업자·건축허가·자동차·여객운송 서식",
        "match": {"a": ["국토교통부"]},
        "subs": [
            {"name": "주택 임대차·거래신고", "k": ["임대차", "부동산거래", "임대사업자", "임대주택",
                                     "주택취득", "주택건설", "주택조합", "분양", "임대보증금", "임대차계약"]},
            {"name": "건축·건설", "k": ["건축", "착공", "사용승인", "사용검사", "감리", "하자", "해체",
                                  "가설건축물", "건설업", "건설공사", "기계설비", "건축물"]},
            {"name": "하도급", "k": ["하도급"]},
            {"name": "자동차·정비", "k": ["자동차", "이륜", "정비", "경매", "저속전기"]},
            {"name": "여객·화물운송", "k": ["여객", "화물", "운송", "터미널", "운전자격", "택시", "버스"]},
            {"name": "주차장", "k": ["주차장"]},
            {"name": "도로·항공", "k": ["도로", "항공", "드론", "무인항공기"]},
            {"name": "그 밖의 국토교통부 서식"},
        ],
    },
    {
        "key": "central", "name": "부처·청", "icon": "🏢",
        "desc": "보건복지부·행정안전부·환경부·소방청 등 중앙부처와 그 산하기관",
        "match": {"all": True},
        "subs": [],   # 기관(agency)마다 하나씩 — 아래에서 자동으로 채웁니다
    },
    {
        "key": "court", "name": "법원·등기소", "icon": "⚖️",
        "desc": "대법원 전자민원센터 양식·대한법률구조공단 법률서식 — 지급명령·소장·등기 신청서",
        "match": {"a": ["대법원", "등기소", "법원", "대한법률구조공단"]},
        "subs": [
            {"name": "대한법률구조공단 법률서식", "e": ["대한법률구조공단"]},
            {"name": "법원 서식", "e": ["대법원"]},
            {"name": "등기소 서식", "e": ["대법원 등기소"]},
            {"name": "법원·시군구 공통", "e": ["법원·시군구"]},
        ],
    },
    {
        "key": "law", "name": "법령 별지", "icon": "📜",
        "desc": "법제처 국가법령정보센터가 배포하는 법령 별지·별표 서식",
        "match": {"a": ["법제처"]},
        "subs": [
            {"name": "보건·의료", "c": ["보건·의료"]},
            {"name": "병원·진료", "c": ["병원·진료"]},
            {"name": "건설·설비·안전", "c": ["건설·설비·안전"]},
            {"name": "복지·사회서비스", "c": ["복지·사회서비스"]},
            {"name": "민원·증명", "c": ["민원·증명"]},
            {"name": "농림·수산·식품", "c": ["농림·수산·식품"]},
            {"name": "세무·사업자", "c": ["세무·사업자"]},
            {"name": "부동산·임대차", "c": ["부동산·임대차"]},
            {"name": "교육·학교", "c": ["교육·학교"]},
            {"name": "교통·자동차·물류", "c": ["교통·자동차·물류"]},
            {"name": "환경·에너지", "c": ["환경·에너지"]},
            {"name": "문화·관광·체육", "c": ["문화·관광·체육"]},
            {"name": "그 밖의 법령 서식"},
        ],
    },
    {
        "key": "finance", "name": "은행·보험사", "icon": "🏦",
        "desc": "은행 서식함과 손해보험사 청구·신고 서식",
        "match": {"a": ["은행", "화재", "손해보험", "생명보험"]},
        "subs": [],   # 기관마다 하나씩 — 자동
    },
    {
        "key": "own", "name": "자체 양식", "icon": "🖊️",
        "desc": "서식왕이 직접 만든 회사·사무 양식 (법정 서식 아님 · 참고용)",
        "match": {"a": ["서식왕"]},
        "subs": [
            {"name": "경리부", "e": ["서식왕 자체 양식 · 경리부"]},
            {"name": "인사부", "e": ["서식왕 인사부"]},
            {"name": "영업부", "e": ["서식왕 자체 양식 · 영업부"]},
            {"name": "총무부", "e": ["서식왕 총무부"]},
            {"name": "기업일반", "e": ["서식왕 기업일반"]},
            {"name": "관리부", "e": ["서식왕 관리부"]},
            {"name": "건설부", "e": ["서식왕 건설부"]},
            {"name": "자재생산부", "e": ["서식왕 자재생산부"]},
            {"name": "기획비서실", "e": ["서식왕 자체 양식 · 기획비서실"]},
            {"name": "경영부", "e": ["서식왕 경영부"]},
            {"name": "구매부", "e": ["서식왕 구매부"]},
            {"name": "무역부", "e": ["서식왕 무역부"]},
            {"name": "품질관리부", "e": ["서식왕 품질관리부"]},
            {"name": "개발부", "e": ["서식왕 개발부"]},
            {"name": "서비스부", "e": ["서식왕 서비스부"]},
            {"name": "프리미엄", "e": ["서식왕 프리미엄"]},
            {"name": "자체 양식", "e": ["서식왕 자체 양식"]},
        ],
    },
]

FALLBACK = "central"


def norm(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def load():
    with open(ENTRIES, encoding="utf-8") as f:
        return json.load(f)


def group_of(e):
    """기관 이름으로 상위 묶음을 고릅니다. 받는 곳(all) 묶음은 항상 맨 마지막."""
    agency = e.get("agency") or ""
    # ① 기관 이름을 콕 집은 규칙(국세청·법원·은행…)을 먼저
    for g in GROUPS:
        m = g["match"]
        if m.get("all") or m.get("local"):
            continue
        if "a" in m and any(k and k in agency for k in m["a"]):
            return g
    # ② 그다음 지자체(시·군·구·도) 이름
    for g in GROUPS:
        if g["match"].get("local") and (agency == "지방자치단체" or re.search(LOCAL_RE, agency)):
            return g
    return next(g for g in GROUPS if g["key"] == FALLBACK)


def sub_match(s, agency, cat, name):
    """하위 분류 규칙 하나를 봅니다.

    e/a 는 '어느 기관의 서식인가'(범위), c/k 는 '그 안에서 어떤 서식인가'(조건)입니다.
    둘 다 있으면 둘 다 맞아야 하고, 한쪽만 있으면 그것만 맞으면 됩니다.
    """
    if "e" in s and agency not in s["e"]:
        return False
    if "a" in s and not any(k and k in agency for k in s["a"]):
        return False
    if "c" in s and cat not in s["c"]:
        return False
    if "k" in s and not any(k and k in name for k in s["k"]):
        return False
    return True


def sub_of(g, e):
    agency = e.get("agency") or ""
    cat = e.get("cat") or ""
    name = e.get("name") or ""
    for s in g["subs"]:
        if sub_match(s, agency, cat, name):
            return s["name"]
    if g["subs"]:
        return g["subs"][-1]["name"]
    return agency or "기타"


def build_central_subs(entries):
    """부처·청 / 은행·보험사 묶음은 기관마다 하위 분류를 하나씩 만듭니다."""
    for key in ("central", "finance"):
        g = next(x for x in GROUPS if x["key"] == key)
        seen = {}
        for e in entries:
            if group_of(e) is not g:
                continue
            seen[e.get("agency") or "기타"] = seen.get(e.get("agency") or "기타", 0) + 1
        ordered = sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))
        g["subs"] = [{"name": a, "e": [a]} for a, _ in ordered]
        g["subs"].append({"name": "그 밖의 기관", "e": []})


def build(entries):
    build_central_subs(entries)
    index = {}
    unmapped = []
    for e in entries:
        g = group_of(e)
        if not g:
            unmapped.append(e)
            continue
        s = sub_of(g, e)
        index.setdefault((g["key"], s), []).append(e["id"])
    return index, unmapped


def payload_of(entries, index):
    groups = []
    placed = 0
    for g in GROUPS:
        subs = []
        total = 0
        for s in g["subs"]:
            ids = index.get((g["key"], s["name"]), [])
            total += len(ids)
            subs.append({"name": s["name"], "count": len(ids), "items": ids})
        placed += total
        groups.append({"key": g["key"], "name": g["name"], "icon": g["icon"],
                       "desc": g["desc"], "count": total, "subs": subs})

    grules = []
    for g in GROUPS:
        r = {"g": g["key"]}
        if "a" in g["match"]:
            r["a"] = g["match"]["a"]
        if g["match"].get("local"):
            r["local"] = True
        if g["match"].get("all"):
            r["all"] = True
        grules.append(r)

    srules = []
    for g in GROUPS:
        for s in g["subs"]:
            r = {"g": g["key"], "s": s["name"]}
            for k in ("a", "e", "c", "k"):
                if s.get(k):
                    r[k] = s[k]
            srules.append(r)

    return {
        "generated": GENERATED,
        "source": len(entries),
        "placed": placed,
        "unmapped": len(entries) - placed,
        "groups": groups,
        "grules": grules,
        "srules": srules,
        "localRe": LOCAL_RE,
        "fallback": FALLBACK,
    }


def write_js(payload):
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("// 서식왕 관공서별 분류 — tools/build_agency.py 가 data/entries.json 으로 만듭니다. 직접 고치지 마세요.\n")
        f.write("// 발급 기관(agency) 으로 상위 묶음(탭)을, 묶음 안에서는 기관·분야·이름 키워드로 하위 분류를 고릅니다.\n")
        f.write("// entries.json 에 서식이 늘면 agency-ui.js 가 grules·srules 로 그 자리에서 분류합니다.\n")
        f.write("window.DOCUHUB_AGENCY = ")
        f.write(body)
        f.write(";\n")


def summary(payload):
    print(f"entries.json {payload['source']}종 → 관공서 묶음 {payload['placed']}종 "
          f"(분류 안 됨 {payload['unmapped']}종)")
    for g in payload["groups"]:
        subs = " · ".join(f"{s['name']} {s['count']}" for s in g["subs"] if s["count"])
        print(f"\n{g['icon']} {g['name']} — {g['count']}종")
        print(f"   {subs}")


def list_group(payload, name, entries):
    by_id = {e["id"]: e for e in entries}
    for g in payload["groups"]:
        if name not in (g["key"], g["name"], g["name"].replace("부", "")):
            continue
        print(f"{g['icon']} {g['name']} — {g['count']}종")
        for s in g["subs"]:
            if not s["count"]:
                continue
            print(f"\n [{s['name']}] {s['count']}종")
            for i in s["items"]:
                e = by_id.get(i, {})
                print(f"   - {e.get('name', '?')}  ({e.get('agency', '')})")
        return
    print(f"'{name}' 묶음이 없습니다. 묶음: " + ", ".join(g["name"] for g in payload["groups"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", metavar="묶음", help="한 묶음의 분류 결과 출력 (예: 지자체, 국세청)")
    ap.add_argument("--unmapped", action="store_true", help="분류 안 된 서식 보기")
    ap.add_argument("--no-write", action="store_true", help="agency.js 를 쓰지 않고 확인만")
    args = ap.parse_args()

    entries = load()
    index, unmapped = build(entries)
    payload = payload_of(entries, index)
    if not args.no_write:
        write_js(payload)
    summary(payload)
    if args.list:
        print()
        list_group(payload, args.list, entries)
    if args.unmapped:
        print("\n=== 분류 안 됨 ===")
        for e in unmapped:
            print(f"  {e.get('agency', '')} | {e.get('name', '')}")
    if not args.no_write:
        print(f"\n{os.path.relpath(OUT, ROOT)} 갱신")


if __name__ == "__main__":
    main()
