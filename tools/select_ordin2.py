#!/usr/bin/env python3
"""자치법규 별표·서식 후보(data/candidates3.json)에서 실생활·사업에 닿는 서식을 골라
data/selection_ordin2.json 을 만듭니다. build_index.py 가 이 파일을 읽습니다.

    python3 tools/select_ordin2.py            # 선별 + 저장
    python3 tools/select_ordin2.py --list     # 고른 목록만 출력

선별 기준
  1) 같은 서식이 여러 지자체에 중복된 것은 한 건만 남깁니다(이름 핵심어 클러스터).
  2) 개인·사업자가 실제로 내는 서류(신청·신고·허가·확인·계약·동의·청구·추천) 위주.
     내부 관리용(대장·결의서·조서·통지서·영수증·현황·실적)은 뺍니다.
  3) 주제별 상한을 두어 한 주제가 색인을 덮지 않게 합니다.
  4) 대표는 여러 지자체가 쓰는 서식 > 이름이 읽기 쉬운 것 > 최근 시행 조례 순으로 고릅니다.
"""
import argparse
import collections
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REGION = (r"서울특별시|부산광역시|대구광역시|인천광역시|광주광역시|대전광역시|울산광역시|"
          r"세종특별자치시|경기도|강원특별자치도|강원도|충청북도|충청남도|전북특별자치도|"
          r"전라북도|전라남도|경상북도|경상남도|제주특별자치도|전남광주통합특별시")
REG = re.compile(r"^(?:" + REGION + r")")
# 이름 앞의 지자체 이름은 뒤에 띄어쓰기가 있을 때만 뗍니다("태백시립도서관"→"립도서관" 방지)
REG_ANY = re.compile(r"^(?:" + REGION + r"|[가-힣]{2,4}(?:시|군|구))\s+")

KEEP_SUF = ("신청서", "신고서", "허가서", "확인서", "증명서", "계약서", "동의서", "위임장",
            "청구서", "추천서", "승낙서", "신고", "허가", "신청", "각서", "서약서", "원서")

BAD = ("대장", "결의서", "수불", "영수증", "고지서", "통지서", "통보서", "조서", "검토서",
       "심의서", "위원회", "회의", "명부", "접수부", "관리부", "인계", "공인", "직인", "관인",
       "내부", "비밀", "전결", "규정", "위탁", "수탁", "현황", "실적", "예정", "회계", "예산",
       "수입", "지출", "정산", "운영계획", "사업계획", "이행확약", "협약서", "표지", "이력",
       "카드", "스티커", "라벨", "봉투", "장비", "물품", "비품", "출입증",
       # 개인·소상공인과 거리가 먼 운영·업체 서식
       "여객자동차", "마을버스", "화물자동차공영차고지", "버스운송", "통근버스", "시내버스",
       "농어촌버스", "화물차고지", "버스공영차고지", "여객선", "임업", "양식", "어선",
       "위탁운영", "수탁운영", "지정신청", "업체지정", "기관지정", "단체구성", "선수추천",
       "공무원", "임용", "공인", "의회", "주민투표", "조례청구", "정책실명", "민원후견",
       "업무대행", "유치", "전세버스", "승강장", "정류소", "관광객", "청구인", "신분증명서",
       "포상수여", "재직", "경력증명", "모범납세", "민원업무", "민원처리", "민원담당",
       "자율주행", "공판장", "유통센터", "시험어업", "수산종자", "검역장", "강사",
       "장난감도서관", "입학원서", "시설물사용")

# 주제 묶음: (카테고리, 상한, 포함 키워드) — 위에서부터 먼저 배정합니다.
BUCKETS = [
    ("부동산·임대차", 40, ["임대주택", "공동주택", "입주", "임대차", "보증금", "빈집", "주거",
                       "재개발", "재건축", "정비", "주택", "공유재산", "대부", "토지", "개발행위",
                       "도시개발", "환지", "점용", "하천", "공원", "녹지"]),
    ("건설·설비·안전", 38, ["건축", "건설", "소방", "설비", "도시가스", "전기", "승강기", "해체",
                        "슬레이트", "위험", "안전", "재난", "놀이시설", "굴착", "도로", "교량",
                        "터널", "시설물", "옥외광고", "간판", "가설", "한옥", "미술작품"]),
    ("환경·에너지", 40, ["폐기물", "재활용", "음식물류", "하수", "분뇨", "오수", "정화조", "대기",
                      "소음", "악취", "수질", "환경", "에너지", "태양광", "빗물", "탄소", "녹색",
                      "소각", "매립", "상수도", "수도", "슬레이트"]),
    ("농림·수산·식품", 42, ["농업", "농지", "농기계", "농산물", "축산", "가축", "수산", "어업",
                        "귀농", "귀어", "농어업", "농어촌", "원예", "종자", "비료", "퇴비",
                        "저온저장", "축사", "식품", "위생", "급식", "야생동물", "산림"]),
    ("교통·자동차·물류", 26, ["주차", "견인", "택시", "자동차", "자전거", "교통", "운전", "면허",
                          "여객", "화물", "버스"]),
    ("복지·사회서비스", 52, ["노인", "장애인", "아동", "청소년", "보육", "출산", "긴급복지",
                         "기초생활", "저소득", "다문화", "한부모", "생활안정", "복지", "돌봄",
                         "봉사", "후원", "요양", "어르신", "경로당", "독거", "조손", "위기가구",
                         "주민소득", "자활", "수급자", "양육", "보행", "틀니", "보청기", "간병",
                         "수당", "입양"]),
    ("보건·의료", 20, ["보건", "의료", "건강", "예방접종", "방역", "감염", "결핵", "치매",
                    "정신", "구강", "모자", "진료", "약국", "혈액", "장기요양", "재활"]),
    ("교육·학교", 20, ["학교", "교육", "장학", "도서관", "평생", "학원", "대학", "입학", "유치원",
                    "어린이집", "교복", "학습", "영재", "방과후", "늘봄", "작은도서관"]),
    ("문화·관광·체육", 20, ["문화", "관광", "체육", "예술", "공연", "축제", "전시", "박물관",
                         "미술", "향토", "유산", "종교", "수련", "스포츠", "휴양", "문학관"]),
    ("세무·사업자", 30, ["세금", "지방세", "과태료", "세외수입", "납부", "감면", "지방보조",
                      "보조금", "기부", "기업", "투자", "창업", "공장", "산업단지", "특산품",
                      "공동상표", "인증", "소상공", "시장", "상인", "상가", "전통시장", "옥외광고"]),
    ("민원·증명", 20, ["증명", "확인서", "민원", "주민", "인감", "전입", "여권", "가족관계",
                    "출생", "사망", "본인서명", "등본", "초본", "위임", "동의서", "서약",
                    "도로명", "주소"]),
    ("인사·노무", 10, ["근로", "고용", "노무", "임금", "직원", "채용", "일자리", "직업", "기능"]),
    ("계약·하도급", 8, ["계약", "도급", "구매", "입찰", "조달", "대행"]),
]

STOP = ["신청서", "신고서", "허가서", "확인서", "계약서", "동의서", "청구서", "추천서", "신청",
        "신고", "허가", "등록", "변경", "신규", "갱신", "연장", "지원", "사업", "운영", "관리",
        "시설", "사용", "이용", "교부", "지급", "보조금", "지원금", "발급", "재발급"]


def strip_prefix(t):
    t = re.sub(r"\s+", " ", t).strip()
    for _ in range(5):
        t2 = re.sub(r"^[\(\[<【［〔]\s*(?:별지|별표|서식)?\s*[^\)\]>】］〕]{0,14}[\)\]>】］〕]\s*", "", t)
        t2 = re.sub(r"^(?:별지|별표)\s*제?\s*\d+호?\s*(?:서식)?\s*", "", t2)
        t2 = re.sub(r"^서식\s*\d+\s*", "", t2)
        t2 = re.sub(r"^\[\s*개정[^\]]*\]\s*", "", t2)
        t2 = re.sub(r"^[\d]+(?=[가-힣])", "", t2)
        t2 = re.sub(r"^[_\-]\s*", "", t2)
        if t2 == t:
            break
        t = t2
    return t.strip()


def display(t):
    t = strip_prefix(t)
    t = re.sub(r"\(제\s*\d+\s*조[^\)]*\)\s*$", "", t)
    t = re.sub(r"^[\]\}\)>】]+\s*", "", t)
    t = re.sub(r"^\d+[.)]\s*", "", t)
    t = re.sub(r"^(?:20\d\d\s*학년도|\d\s*학년도|\d{4}\s*년도|년도|금년도)\s*", "", t)
    t = re.sub(r"[\[\]{}□○]{1,}\s*", "", t)
    t = re.sub(r"[\s]+", " ", t).strip(" ._-·,")
    t = REG_ANY.sub("", t, count=1)          # 지자체 이름은 카드에서 따로 보여 줍니다
    t = re.sub(r"\s+", " ", t).strip(" ._-·,")
    return t


def famkey(t):
    t = display(t)
    return re.sub(r"[\s·ㆍ,\.\-\(\)\[\]{}□○×_/「」？]", "", t)


def core(name):
    x = re.sub(r"[\s·ㆍ,\.\-\(\)\[\]{}□○×_/「」？]", "", name)
    for s in sorted(STOP, key=len, reverse=True):
        x = x.replace(s, "")
    return x or re.sub(r"[\s]", "", name)


def similar(a, b, limit=0.6):
    def bg(s):
        s = re.sub(r"\s", "", s)
        return {s[i:i + 2] for i in range(len(s) - 1)} or {s}
    A, B = bg(a), bg(b)
    return len(A & B) / len(A | B) >= limit


def score(row, name, count):
    s = min(count, 12) * 2.0
    if " " in name:
        s += 1.5
    if len(name) <= 22:
        s += 1.0
    if re.search(r"(신청서|신고서|허가서)$", name):
        s += 1.5
    if re.search(r"\(|,|ㆍ|및|등", name):
        s -= 0.8
    m = re.search(r"(\d{4})\.", row.get("ordinMeta", ""))
    if m:
        s += (int(m.group(1)) - 2015) * 0.4
    if REG.match(row["ordin"]):
        s += 1.0
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    rows = json.load(open(os.path.join(ROOT, "data/candidates3.json"), encoding="utf-8"))
    fams = collections.defaultdict(list)
    for r in rows:
        fams[famkey(r["title"])].append(r)

    picked, used_core = [], set()
    for cat, cap, keys in BUCKETS:
        cand = []
        for key, group in fams.items():
            name = display(group[0]["title"])
            if not name or len(name) < 4 or len(name) > 40:
                continue
            if not name.endswith(KEEP_SUF):
                continue
            flat = re.sub(r"\s", "", key)
            if any(b in flat for b in BAD):
                continue
            if not any(k in flat for k in keys):
                continue
            best = max(group, key=lambda r: score(r, display(r["title"]), len(group)))
            cand.append((score(best, name, len(group)), key, best, name))
        cand.sort(key=lambda x: -x[0])
        local, local_names = [], []
        for s, key, row, name in cand:
            ck = core(name)
            if ck in used_core or any(ck == c or ck.startswith(c) or c.startswith(ck)
                                      for c in local if min(len(c), len(ck)) >= 4):
                continue
            if any(similar(name, n, 0.60) for n in local_names):
                continue
            local.append(ck)
            local_names.append(name)
            picked.append((cat, row, name))
            used_core.add(ck)
            if len(local) >= cap:
                break

    # 사람이 손본 목록: 빼기·이름 다듬기 (data/ordin2_curate.json)
    cur_path = os.path.join(ROOT, "data/ordin2_curate.json")
    if os.path.isfile(cur_path):
        cur = json.load(open(cur_path, encoding="utf-8"))
        drop = set(cur.get("drop", []))
        rename = cur.get("rename", {})
        names = {n for _, _, n in picked}
        for d in sorted(drop - names):
            print(f"?? 빼기 목록에 없는 이름: {d}")
        before = len(picked)
        picked = [(c, r, rename.get(n, n)) for c, r, n in picked if n not in drop]
        print(f"손보기: {before} → {len(picked)} (뺀 {before - len(picked)}건)")
        seen_names = set()
        uniq = []
        for c, r, n in picked:
            if n in seen_names:
                continue
            seen_names.add(n)
            uniq.append((c, r, n))
        picked = uniq

    # 기존 색인(997종)과 id·이름이 겹치는 것은 뺍니다
    ent_path = os.path.join(ROOT, "data/entries.json")
    if os.path.isfile(ent_path):
        ent = json.load(open(ent_path, encoding="utf-8"))
        old_ids = {e["id"] for e in ent}
        old_names = {e["name"] for e in ent}
        before = len(picked)
        picked = [(c, r, n) for c, r, n in picked
                  if "ordin-" + r["bylSeq"] not in old_ids and n not in old_names]
        print(f"기존 색인 중복 제외: {before} → {len(picked)}")

    picked.sort(key=lambda x: (x[0], x[2]))
    bycat = collections.Counter(c for c, _, _ in picked)

    if args.list:
        cur = None
        for cat, row, name in picked:
            if cat != cur:
                print(f"\n== {cat} ({bycat[cat]})")
                cur = cat
            print(f"   {name:40s} | {row['ordin'][:44]}")
        print(f"\n총 {len(picked)}종")
        return 0

    out = [{"cat": cat, "bylSeq": row["bylSeq"], "ordinSeq": row["ordinSeq"], "name": name,
            "note": None, "ordinTitle": row["ordin"], "srcTitle": row["title"]}
           for cat, row, name in picked]
    if not args.list:
        json.dump(out, open(os.path.join(ROOT, "data/selection_ordin2.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"{len(out)}종 선별 → data/selection_ordin2.json")
        for cat, n in bycat.most_common():
            print(f"  {n:3d} {cat}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
