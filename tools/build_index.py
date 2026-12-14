#!/usr/bin/env python3
"""서식왕 색인(forms.js)을 data/candidates.json · data/court.json 의 실제 서식으로 다시 만듭니다.

    python3 tools/build_index.py --dry     # 어떤 항목이 들어가는지 확인만
    python3 tools/build_index.py           # forms.js · data/entries.json 갱신

SELECTION 에 적힌 서식만 들어갑니다. 후보 파일에 없는 번호를 적으면 오류로 멈춥니다.
링크 생존 확인은 tools/verify_links.py 가 따로 합니다.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VERIFIED = "2026-12-14"
CATEGORIES = ["전체", "프리미엄·연말 필수", "부동산·임대차", "세무·사업자", "법인·등기", "인사·노무", "4대보험",
              "근로복지·산재",
              "복지·사회서비스", "보건·의료", "병원·진료", "교육·학교",
              "건설·설비·안전", "계약·하도급", "조달·국가계약", "법원·채권",
              "민원·증명", "환경·에너지", "농림·수산·식품",
              "교통·자동차·물류", "관세·무역", "특허·지식재산", "문화·관광·체육",
              "금융·은행", "보험금 청구", "민간·회사", "자유 양식"]

# 기존 항목의 카테고리만 새 이름으로 옮깁니다 (id 는 그대로 두어 POPULAR·안내 문구가 계속 동작)
CAT_REMAP = {"은행": "금융·은행"}

# 법령 → 실제 서식을 다루는 기관 (제출·관리 기관 기준)
LAW_AGENCY = {
    "소득세법": "국세청", "법인세법": "국세청", "부가가치세법": "국세청",
    "국세기본법": "국세청", "국세징수법": "국세청",
    "상속세 및 증여세법": "국세청", "조세특례제한법": "국세청",
    "지방세법": "행정안전부", "지방세기본법": "행정안전부", "지방세징수법": "행정안전부",
    "근로기준법": "고용노동부", "근로자퇴직급여 보장법": "고용노동부",
    "산업안전보건법": "고용노동부", "직업안정법": "고용노동부",
    "노동조합 및 노동관계조정법": "고용노동부", "임금채권보장법": "근로복지공단",
    "고용보험법": "고용노동부",
    "고용보험 및 산업재해보상보험의 보험료징수 등에 관한 법률": "고용노동부",
    "국민연금법": "국민연금공단", "국민건강보험법": "국민건강보험공단",
    # 근로복지·산재(2026-12-14): 근로복지공단·공단 감독 서식
    "산업재해보상보험법": "근로복지공단",
    "진폐의 예방과 진폐근로자의 보호 등에 관한 법률": "근로복지공단",
    "근로복지기본법": "고용노동부",
    "석면피해구제법": "한국환경산업기술원",
    "건축법": "국토교통부", "건축물대장의 기재 및 관리 등에 관한 규칙": "국토교통부",
    "건축물관리법": "국토교통부", "건설산업기본법": "국토교통부",
    "주택법": "국토교통부", "공동주택관리법": "국토교통부",
    "민간임대주택에 관한 특별법": "국토교통부",
    "부동산 거래신고 등에 관한 법률": "국토교통부",
    "기계설비법": "국토교통부", "승강기 안전관리법": "행정안전부",
    "도시가스사업법": "산업통상부", "전기공사업법": "산업통상부",
    "전기안전관리법": "산업통상부", "전력기술관리법": "산업통상부",
    "소방시설공사업법": "소방청",
    "소방시설 설치 및 관리에 관한 법률": "소방청",
    "주민등록법": "행정안전부", "인감증명법": "행정안전부",
    "여권법": "외교부",
    "상가건물 임대차계약서상의 확정일자 부여 및 임대차 정보제공에 관한 규칙": "법무부",
    "외국인근로자의 고용 등에 관한 법률": "고용노동부",
    "건설근로자의 고용개선 등에 관한 법률": "고용노동부",
    "국가를 당사자로 하는 계약에 관한 법률": "재정경제부",
    "국가채권 관리법": "기획재정부",
    # 2차 확장(2026-12-14): 교육·보건·복지·환경·농림·교통·관세·특허·문화
    "초ㆍ중등교육법": "교육부", "유아교육법": "교육부", "평생교육법": "교육부",
    "학원의 설립ㆍ운영 및 과외교습에 관한 법률": "교육부",
    "장애인 등에 대한 특수교육법": "교육부", "학교급식법": "교육부",
    "영유아보육법": "보건복지부", "의료법": "보건복지부",
    "응급의료에 관한 법률": "보건복지부", "모자보건법": "보건복지부",
    "정신건강증진 및 정신질환자 복지서비스 지원에 관한 법률": "보건복지부",
    "장기등 이식에 관한 법률": "보건복지부", "의료급여법": "보건복지부",
    "감염병의 예방 및 관리에 관한 법률": "질병관리청", "검역법": "질병관리청",
    "약사법": "식품의약품안전처",
    "장애인복지법": "보건복지부", "장애인고용촉진 및 직업재활법": "고용노동부",
    "한부모가족지원법": "보건복지부", "아동수당법": "보건복지부",
    "아동복지법": "보건복지부", "노인복지법": "보건복지부",
    "노인장기요양보험법": "국민건강보험공단", "사회복지사업법": "보건복지부",
    "국민기초생활 보장법": "보건복지부",
    "폐기물관리법": "환경부", "소음ㆍ진동관리법": "환경부", "토양환경보전법": "환경부",
    "화학물질관리법": "환경부", "물환경보전법": "환경부", "하수도법": "환경부",
    "대기환경보전법": "환경부", "자연환경보전법": "환경부",
    "야생생물 보호 및 관리에 관한 법률": "환경부", "환경영향평가법": "환경부",
    "농지법": "농림축산식품부", "농어업경영체 육성 및 지원에 관한 법률": "농림축산식품부",
    "축산법": "농림축산식품부", "가축전염병 예방법": "농림축산식품부",
    "식물방역법": "농림축산식품부", "식품위생법": "식품의약품안전처",
    "건강기능식품에 관한 법률": "식품의약품안전처",
    "수입식품안전관리 특별법": "식품의약품안전처",
    "수산식품산업의 육성 및 지원에 관한 법률": "해양수산부", "수산업법": "해양수산부",
    "임업ㆍ산림 공익기능 증진을 위한 특별법": "산림청",
    "도로교통법": "경찰청", "자동차관리법": "국토교통부",
    "여객자동차 운수사업법": "국토교통부", "화물자동차 운수사업법": "국토교통부",
    "주차장법": "국토교통부", "도로법": "국토교통부", "항공안전법": "국토교통부",
    "선박안전법": "해양수산부", "선박법": "해양수산부",
    "관세법": "관세청", "자유무역협정의 이행을 위한 관세법의 특례에 관한 법률": "관세청",
    "특허법": "특허청", "상표법": "특허청", "디자인보호법": "특허청", "실용신안법": "특허청",
    "관광진흥법": "문화체육관광부", "국민체육진흥법": "문화체육관광부",
    "도서관법": "문화체육관광부", "저작권법": "문화체육관광부",
}

SYNONYMS = [
    ("부가가치세", ["부가세", "vat"]),
    ("원천징수", ["원천세"]),
    ("근로소득", ["연말정산"]),
    ("소득·세액 공제", ["연말정산"]),
    ("임대차", ["전세", "월세", "임대"]),
    ("임대사업자", ["임대사업", "주택임대"]),
    ("지급명령", ["독촉", "독촉장", "지급명령신청"]),
    ("소장", ["민사소송", "소송"]),
    ("근로계약", ["알바", "아르바이트", "근로계약서"]),
    ("퇴직", ["퇴직금", "퇴사"]),
    ("사업자등록", ["사업자"]),
    ("세금계산서", ["세금계산"]),
    ("취득세", ["집살때", "부동산취득"]),
    ("산업안전", ["안전관리", "안전보건"]),
    ("소방", ["소방시설"]),
    ("승강기", ["엘리베이터"]),
    ("가스", ["도시가스"]),
    ("건축물대장", ["건축물대장", "대장"]),
    ("전입", ["전입신고"]),
    ("인감", ["인감증명", "인감도장"]),
    ("주민등록", ["등본", "초본"]),
    ("하도급", ["하도급계약"]),
    ("해고", ["부당해고"]),
    ("육아휴직", ["육아휴직급여"]),
    ("고용보험", ["실업급여", "고용보험료"]),
    ("건설공사", ["공사"]),
    ("해체", ["철거"]),
    ("감리", ["공사감리"]),
    ("기성실적", ["실적증명"]),
    ("어린이", []),
    # 4차 확장(2026-12-14): 환자·개인 관점 병원 서류
    ("진단서", ["진단", "병원", "병원서류", "소견서", "진료"]),
    ("진료기록", ["의무기록", "진료기록사본", "병원", "병원서류", "차트"]),
    ("진료비", ["병원비", "영수증", "진료비세부내역서", "실손", "병원서류"]),
    ("처방전", ["처방", "약", "병원서류"]),
    ("건강검진", ["검진", "건강진단", "병원서류"]),
    ("요양비", ["본인부담", "환급", "건강보험"]),
    ("실손", ["보험금", "보험청구", "실손의료비", "의료비"]),
    ("보험금", ["보험청구", "실손", "청구서"]),
    ("입원", ["퇴원", "입퇴원", "병원서류"]),
    ("연명의료", ["사전연명의료의향서", "호스피스", "웰다잉"]),
    ("장기요양", ["의사소견서", "요양등급"]),
    # 5차 확장(2026-12-14): 근로복지·산재
    ("퇴직연금", ["DC", "DB", "IRP", "퇴직급여", "연금저축"]),
    ("대지급금", ["체불임금", "체불", "임금체불", "도산", "진정"]),
    ("산재", ["산업재해", "요양급여", "휴업급여", "장해급여", "유족급여", "산재보험"]),
    ("진폐", ["폐질환", "진폐증", "분진"]),
    ("석면", ["석면피해", "석면노출"]),
    ("생활안정자금", ["융자", "대출", "생계비", "근로자대출"]),
    ("실업급여", ["수급자격", "구직급여", "실업인정", "고용센터"]),
    ("고용유지", ["휴업수당", "고용유지지원금"]),
    ("장려금", ["지원금", "고용촉진장려금", "고용안정장려금"]),
    ("근로복지기금", ["사내근로복지기금", "공동근로복지기금"]),
]

# 색인에서 빼기로 한 항목(같은 서식이 이미 다른 이름으로 들어 있음)
REMOVE = {"law-18161421", "ordin-1945817"}

# (출처, 키, 카테고리, 이름, 설명)  출처: law = 법제처 별지서식(후보 번호), court = 대법원 양식모음
SELECTION = [
    # ---------------------------------------------------------------- 부동산·임대차
    ("law", "17973315", "부동산·임대차", "주택 임대차 계약 신고서", "임대차 신고제로 보증금·월세 계약을 30일 안에 신고할 때 씁니다."),
    ("law", "17973319", "부동산·임대차", "주택 임대차 계약 변경 신고서", None),
    ("law", "17973321", "부동산·임대차", "주택 임대차 계약 해제 신고서", None),
    ("law", "17973299", "부동산·임대차", "부동산거래계약 신고서", "집·땅을 사고팔 때 30일 안에 거래 신고할 때 씁니다."),
    ("law", "17973309", "부동산·임대차", "부동산거래계약 변경 신고서", None),
    ("law", "17973303", "부동산·임대차", "주택취득자금 조달 및 입주계획서", "투기과열지구 등에서 집을 살 때 자금 출처를 함께 내는 서류입니다."),
    ("law", "18568069", "부동산·임대차", "표준임대차계약서 (민간임대주택)", "등록임대사업자가 임대차계약을 맺을 때 쓰는 법정 표준 양식입니다."),
    ("law", "18568061", "부동산·임대차", "임대차계약 신고서", None),
    ("law", "18567631", "부동산·임대차", "임대사업자 등록신청서", "주택 임대사업자로 등록해 세제 혜택을 받을 때 냅니다."),
    ("law", "18567637", "부동산·임대차", "임대사업자 등록사항 변경신고서", None),
    ("law", "18568013", "부동산·임대차", "임대사업자 등록 말소 신청서", None),
    ("law", "18568071", "부동산·임대차", "임대보증금 일부보증에 대한 임차인 동의서", None),
    ("law", "18024271", "부동산·임대차", "미납국세 등 열람신청서 (주택·상가 임차)", "전세·상가 계약 전에 집주인 세금 체납을 확인할 때 씁니다."),
    ("law", "18185215", "부동산·임대차", "상가건물 임대차 현황서", None),
    ("law", "17484909", "부동산·임대차", "건축물소유자 변경·정정 신청서", None),
    ("law", "17484907", "부동산·임대차", "건축물표시 변경·정정 신청서", None),
    ("law", "17484895", "부동산·임대차", "건축물현황도 열람·발급 신청서", None),
    ("law", "17484923", "부동산·임대차", "건축물부존재증명 발급신청서", None),

    # ---------------------------------------------------------------- 세무·사업자
    ("law", "18161411", "세무·사업자", "이자·배당소득 원천징수영수증", None),
    ("law", "18161431", "세무·사업자", "소득자별 근로소득 원천징수부", "직원별 원천징수 내역을 사업장에서 기록해 두는 장부입니다."),
    ("law", "18161531", "세무·사업자", "종합소득세 과세표준확정신고 및 납부계산서", "매년 5월 종합소득세 신고할 때 쓰는 주 서식입니다."),
    ("law", "18161515", "세무·사업자", "소득·세액 공제신고서 (연말정산)", "직원이 연말정산 때 회사에 내는 공제 신고서입니다."),
    ("law", "18161533", "세무·사업자", "퇴직소득세 과세표준확정신고 및 정산계산서", None),
    ("law", "18161427", "세무·사업자", "간이지급명세서 (근로소득)", None),
    ("law", "18161573", "세무·사업자", "기부금영수증", "기부금을 받은 단체가 기부자에게 발급하는 영수증 서식입니다."),
    ("law", "18044671", "세무·사업자", "매출처별 세금계산서합계표", "부가세 신고 때 매출 세금계산서를 모아 적는 표입니다."),
    ("law", "18044673", "세무·사업자", "매입처별 세금계산서합계표", "부가세 신고 때 매입 세금계산서를 모아 적는 표입니다."),
    ("law", "18044683", "세무·사업자", "간이과세자 부가가치세 신고서", None),
    ("law", "18044613", "세무·사업자", "수정수입세금계산서 발급신청서", None),
    ("law", "18044607", "세무·사업자", "거래사실 확인신청서 (매입자발행세금계산서)", "거래처가 세금계산서를 안 끊어 줄 때 매입자가 발행하기 위해 냅니다."),
    ("law", "18044635", "세무·사업자", "부동산임대공급가액명세서", "건물 임대료를 받는 사업자가 부가세 신고 때 함께 내는 서식입니다."),
    ("law", "18410577", "세무·사업자", "법인세 과세표준 및 세액신고서", None),
    ("law", "18410845", "세무·사업자", "법인설립신고 및 사업자등록신청서", "법인을 새로 만들고 사업자등록까지 한 번에 할 때 씁니다."),
    ("law", "18410719", "세무·사업자", "법인세 중간예납 신고납부계산서", None),
    ("law", "18045797", "세무·사업자", "상속세 과세표준신고 및 자진납부계산서", None),
    ("law", "18045799", "세무·사업자", "증여세 과세표준신고 및 자진납부계산서", None),
    ("law", "18045811", "세무·사업자", "상속세·증여세 연부연납허가 신청서", "세금을 여러 해에 나눠 낼 수 있게 해 달라고 신청할 때 씁니다."),
    ("law", "18068001", "세무·사업자", "과세표준 및 세액의 결정(경정)청구서", "세금이 과하게 나왔을 때 돌려 달라고 청구하는 서식입니다."),
    ("law", "18068011", "세무·사업자", "국세환급금신청서", None),
    ("law", "18068141", "세무·사업자", "과세전적부심사청구서", "세무조사 결과에 이의가 있을 때 과세 전에 다투는 절차 서식입니다."),
    ("law", "18191291", "세무·사업자", "취득세 신고서 (기한 내·기한 후)", "집·차를 사고 60일 안에 취득세를 신고할 때 씁니다."),
    ("law", "18191309", "세무·사업자", "등록에 대한 등록면허세 신고서", None),
    ("law", "18191545", "세무·사업자", "주택 재산세 납부유예 신청서", None),
    ("law", "18502899", "세무·사업자", "지방세 환급금 지급청구서", None),
    ("law", "18502531", "세무·사업자", "취득세·등록면허세 납부확인서", None),
    ("law", "18438063", "세무·사업자", "근로·자녀장려금 신청서", "일하는 저소득 가구가 장려금을 받기 위해 신청하는 서식입니다."),
    ("law", "18437691", "세무·사업자", "중소기업 취업자 소득세 감면신청서", "중소기업에 취업한 청년·경력단절자 등이 감면을 받을 때 냅니다."),
    ("law", "18438173", "세무·사업자", "소규모 개인사업자 부가가치세 감면신청서", None),
    ("law", "18437947", "세무·사업자", "소형주택 임대사업자 세액감면신청서", None),
    ("law", "18437889", "세무·사업자", "양도소득세 분할납부 신청서", None),
    ("law", "18438239", "세무·사업자", "신용카드등 소득공제신청서", None),

    # ---------------------------------------------------------------- 인사·노무
    ("law", "17288035", "인사·노무", "표준근로계약서 (외국인근로자)", "외국인 근로자를 고용할 때 쓰는 고용노동부 표준 양식입니다."),
    ("law", "18680679", "인사·노무", "근로계약 해지서", None),
    ("law", "18680643", "인사·노무", "경영상 이유에 의한 해고계획 신고서", "정리해고를 하려면 노동청에 미리 신고할 때 쓰는 서식입니다."),
    ("law", "18680645", "인사·노무", "부당해고등의 구제 신청서", "부당하게 해고됐을 때 노동위원회에 구제를 신청하는 서식입니다."),
    ("law", "18001627", "인사·노무", "노동조합 설립·변경 신고서", None),
    ("law", "18001661", "인사·노무", "단체협약신고서", None),
    ("law", "18001667", "인사·노무", "노동쟁의조정신청서", None),
    ("law", "18680675", "인사·노무", "임금대장", "직원별 임금을 적어 두는 법정 장부입니다. 3년간 보관해야 합니다."),
    ("law", "16618221", "인사·노무", "건설근로자 경력증명서", "건설 일용직 근로자가 직종별 근무 이력을 증명받을 때 씁니다."),
    ("law", "16618229", "4대보험", "건설근로자 퇴직공제 가입 신청서", "건설현장 일용근로자를 퇴직공제에 가입시킬 때 냅니다."),

    # ---------------------------------------------------------------- 4대보험
    ("law", "18275193", "4대보험", "4대보험 사업장 성립신고서", "직원을 처음 채용해 사업장을 4대보험에 가입할 때 내는 서식입니다."),
    ("law", "18275199", "4대보험", "4대보험 사업장 탈퇴·소멸신고서", "사업을 접거나 직원이 없어 보험관계를 끝낼 때 냅니다."),
    ("law", "18275297", "4대보험", "고용·산재보험 보험료신고서 (보수총액)", "해마다 직원 보수 총액을 신고해 보험료를 정산할 때 씁니다."),
    ("law", "18275413", "4대보험", "자영업자 고용보험가입신청서", "직원 없이 혼자 일하는 사업자가 실업급여를 대비해 가입할 때 냅니다."),
    ("law", "18479369", "4대보험", "육아휴직·육아기 근로시간단축 급여 신청서", None),
    ("law", "18479379", "4대보험", "출산전후휴가 급여등 신청서", None),
    ("law", "17981109", "4대보험", "국민연금가입자 증명서", None),
    ("law", "17981107", "4대보험", "국민연금가입자 증명서 발급 신청서", None),
    ("law", "17981267", "4대보험", "국민연금 반환일시금·사망일시금 지급 청구서", None),
    ("law", "18482129", "4대보험", "건강보험 체납보험료 분할납부 신청서", None),
    ("law", "18482059", "4대보험", "건강보험증 발급·변경 신청서", None),
    ("law", "17981103", "4대보험", "건강보험 지역가입자 자격취득·변동 신고서", None),

    # ---------------------------------------------------------------- 건설·설비·안전
    ("law", "17995153", "건설·설비·안전", "건축·대수선·용도변경 허가 신청서", "건물을 새로 짓거나 크게 고칠 때 구청에 내는 주 서식입니다."),
    ("law", "17995167", "건설·설비·안전", "건축·대수선·용도변경 신고서", None),
    ("law", "17995171", "건설·설비·안전", "가설건축물 축조신고서", "공사용 임시 건물(가설 사무소·창고)을 세울 때 신고합니다."),
    ("law", "17995183", "건설·설비·안전", "착공신고서", "허가받은 건물 공사를 시작할 때 구청에 내는 서식입니다."),
    ("law", "17995185", "건설·설비·안전", "착공연기신청서", None),
    ("law", "17995191", "건설·설비·안전", "사용승인 신청서 (임시 포함)", "공사를 마치고 건물을 쓸 수 있게 승인을 받을 때 냅니다."),
    ("law", "17995201", "건설·설비·안전", "감리보고서", None),
    ("law", "17995205", "건설·설비·안전", "공사 감리자 지정 신청서", None),
    ("law", "17897249", "건설·설비·안전", "건설공사 기성실적증명 신청서", "건설업 등록·면허에 필요한 공사 실적을 증명받을 때 냅니다."),
    ("law", "17897243", "건설·설비·안전", "건설공사대장", "공사 현장마다 도급·하도급 내역을 기록하는 법정 장부입니다."),
    ("law", "17897239", "건설·설비·안전", "건설업 폐업신고서", None),
    ("law", "17897297", "건설·설비·안전", "건설분쟁조정신청서", None),
    ("law", "17653783", "건설·설비·안전", "전기공사업 등록신청서", "전기공사업을 하려면 시·도에 등록할 때 내는 서식입니다."),
    ("law", "17653805", "건설·설비·안전", "전기공사업 등록사항 변경신고서", None),
    ("law", "17653811", "건설·설비·안전", "전기공사업 폐업신고서", None),
    ("law", "17653849", "건설·설비·안전", "전기공사 실적증명서", None),
    ("law", "18430041", "건설·설비·안전", "전기설비 공사계획 신고서", "전기설비를 새로 설치·변경할 때 한국전기안전공사에 내는 신고서입니다."),
    ("law", "18430039", "건설·설비·안전", "전기설비 공사계획 인가 신청서", None),
    ("law", "18560409", "건설·설비·안전", "소방시설업 등록신청서", "소방시설 공사업을 하려면 소방청에 등록할 때 내는 서식입니다."),
    ("law", "18560425", "건설·설비·안전", "소방시설업 등록사항 변경신고서", None),
    ("law", "18560429", "건설·설비·안전", "소방시설업 휴업·폐업·재개업 신고서", None),
    ("law", "18560443", "건설·설비·안전", "소방시설공사 착공 신고서", "소방시설 공사를 시작할 때 소방서에 내는 신고서입니다."),
    ("law", "18560457", "건설·설비·안전", "소방공사감리자 지정신고서", None),
    ("law", "18560489", "건설·설비·안전", "소방시설공사 실적증명서", None),
    ("law", "18682203", "건설·설비·안전", "소방시설등 자체점검 실시결과 보고서", "건물 소방시설을 스스로 점검하고 결과를 소방서에 보고할 때 씁니다."),
    ("law", "18682205", "건설·설비·안전", "소방시설등 자체점검 결과 이행계획서", None),
    ("law", "18682199", "건설·설비·안전", "소방시설등 자체점검 면제·연기 신청서", None),
    ("law", "18646233", "건설·설비·안전", "도시가스 공사계획 신고서", "가스설비 공사를 하기 전에 구청·가스공사에 내는 신고서입니다."),
    ("law", "18646231", "건설·설비·안전", "도시가스 공사계획 승인신청서", None),
    ("law", "18646243", "건설·설비·안전", "도시가스 시공감리 신청서", None),
    ("law", "18098205", "건설·설비·안전", "기계설비공사 착공 전 확인신청서", "냉난방·급배수 같은 기계설비 공사를 시작하기 전에 확인을 받을 때 냅니다."),
    ("law", "18098217", "건설·설비·안전", "기계설비유지관리자 선임·해임 신고서", "건물 기계설비 관리자를 선임하거나 바꿀 때 신고합니다."),
    ("law", "18098243", "건설·설비·안전", "기계설비성능점검업 등록신청서", None),
    ("law", "18344295", "건설·설비·안전", "승강기 설치신고서", "엘리베이터를 설치할 때 구청에 내는 신고서입니다."),
    ("law", "18344299", "건설·설비·안전", "승강기 안전관리자 선임·변경 통보서", None),
    ("law", "18344315", "건설·설비·안전", "승강기 유지관리업 등록신청서", None),
    ("law", "17280171", "건설·설비·안전", "건축물 해체 허가신청서·해체 신고서", "건물을 철거하기 전에 구청 허가나 신고를 할 때 씁니다."),
    ("law", "17280177", "건설·설비·안전", "건축물 해체공사 착공신고서", None),
    ("law", "18339283", "건설·설비·안전", "하자담보책임 종료 확인서", "아파트·건물 하자 보증기간이 끝났음을 확인하는 서식입니다."),
    ("law", "18339289", "건설·설비·안전", "집합건물 하자심사 신청서", "새로 산 집·건물 하자 분쟁을 하자심사분리위원회에 신청할 때 냅니다."),
    ("law", "18339291", "건설·설비·안전", "하자분쟁조정 신청서", None),
    ("law", "18679687", "건설·설비·안전", "건설공사 유해위험방지계획서", "일정 규모 이상 공사 전에 안전 계획을 노동청에 내는 서류입니다."),
    ("law", "18679719", "건설·설비·안전", "유해·위험작업 도급승인 신청서", "위험한 작업을 하도급할 때 노동청 승인을 받는 서식입니다."),
    ("law", "18679859", "건설·설비·안전", "공사 개요서", "산업안전보건관리비 사용계획과 함께 내는 공사 개요 서식입니다."),

    # ---------------------------------------------------------------- 계약·하도급
    ("law", "17897271", "계약·하도급", "재하도급 승낙통보서", None),
    ("law", "17897273", "계약·하도급", "재하도급 계약통보서", None),
    ("law", "17897281", "계약·하도급", "하도급계획서 (입찰 시)", None),

    # ---------------------------------------------------------------- 조달·국가계약
    ("law", "18687649", "조달·국가계약", "경쟁입찰참가통지서", None),
    ("law", "18687653", "조달·국가계약", "입찰참가신청증", None),
    ("law", "18687667", "조달·국가계약", "입찰보증금의 계약보증금 대체납부 신청서", None),

    # ---------------------------------------------------------------- 법원·채권 (대법원 양식모음)
    ("court", "[민사]지급명령신청서(일반)", "법원·채권", "지급명령신청서 (일반)", "빌려준 돈·공사대금을 소송 없이 법원 독촉절차로 받을 때 씁니다."),
    ("court", "[민사]지급명령신청서 표준양식(대여금)", "법원·채권", "지급명령신청서 표준양식 (대여금)", None),
    ("court", "[민사]지급명령신청서 표준양식(보증금)", "법원·채권", "지급명령신청서 표준양식 (보증금)", None),
    ("court", "[민사]지급명령신청서 표준양식(구상금)", "법원·채권", "지급명령신청서 표준양식 (구상금)", None),
    ("court", "[민사]소장", "법원·채권", "민사 소장", "민사소송을 시작할 때 법원에 내는 기본 서류입니다."),
    ("court", "[신청]주택임차권등기명령신청서", "법원·채권", "주택임차권등기명령 신청서", "보증금을 못 받고 이사해야 할 때 임차권을 등기로 남기는 신청서입니다."),
    ("court", "[민사]조정신청서", "법원·채권", "민사 조정신청서", "소송 전에 조정으로 합의를 시도할 때 냅니다(인지대 부담이 적습니다)."),
    ("court", "[민사]제소전 화해신청서", "법원·채권", "제소전 화해신청서", None),
    ("court", "[강제집행]채권압류 및 추심명령 신청서", "법원·채권", "채권압류 및 추심명령 신청서", "판결·지급명령을 받은 뒤 상대 계좌·급여를 압류할 때 씁니다."),
    ("court", "[신청]부동산가압류신청서", "법원·채권", "부동산가압류 신청서", "상대가 재산을 처분하기 전에 묶어 두고 싶을 때 냅니다."),
    ("court", "[강제집행]권리신고 및 배당요구 신청서(주택임대차)", "법원·채권", "권리신고 및 배당요구 신청서 (주택임대차)", "집이 경매로 넘어갔을 때 보증금을 배당받기 위해 냅니다."),
    ("court", "[민사](집행문부여,송달증명,확정증명)신청서", "법원·채권", "집행문부여·송달증명·확정증명 신청서", None),

    # ---------------------------------------------------------------- 민원·증명
    ("law", "18105537", "민원·증명", "전입신고서 (세대 일부 이동·위임용)", None),
    ("law", "18105519", "민원·증명", "주민등록신고서", None),
    ("law", "18105587", "민원·증명", "주민등록증 발급 신청서", None),
    ("law", "18105593", "민원·증명", "주민등록증 재발급 신청서", None),
    ("law", "18105599", "민원·증명", "주민등록증 분실신고서", None),
    ("law", "18105591", "민원·증명", "모바일 주민등록증 발급·재발급 신청서", None),
    ("law", "18503949", "민원·증명", "주민등록번호 변경신청서", None),
    ("law", "18504019", "민원·증명", "전입세대확인서 열람·교부 신청서", None),
    ("law", "18503999", "민원·증명", "주민등록표 등·초본 교부 신청서 (위임용)", "가족·직원 대신 등본을 떼러 갈 때 쓰는 위임용 신청서입니다."),
    ("law", "18504003", "민원·증명", "채권·채무 관계자의 주민등록표 초본 열람 신청서", None),
    ("law", "16765597", "민원·증명", "인감(변경)신고서", "인감도장을 새로 신고하거나 바꿀 때 주민센터에 냅니다."),
    ("law", "16765615", "민원·증명", "인감증명서", None),
    ("law", "16765623", "민원·증명", "인감보호 신청·해지신청서", None),
    ("law", "18173943", "민원·증명", "여권 분실 신고서", None),
    ("law", "18173951", "민원·증명", "여권 기재사항변경 신청서", None),
    ("law", "18173947", "민원·증명", "여권 사실증명 신청서", None),
]

SERVICE_PAGE = ("https://www.law.go.kr/LSW/lsBylInfoPLinkR.do?bylSeq={bylSeq}&lsiSeq={lsiSeq}")
FORM_URL = "https://www.law.go.kr/LSW/flDownload.do?flSeq={fl}"
COURT_LIST = "https://www.scourt.go.kr/nm/minwon/doc/ProDocList.work"
ORDIN_PAGE = "https://www.law.go.kr/LSW/ordinBylInfoPLinkR.do?ordinSeq={ordinSeq}&bylSeq={bylSeq}"
ORDIN_FORM = "https://www.law.go.kr/LSW/flDownload.do?gubun=ELIS&flSeq={fl}"


def clean_title(title):
    return re.sub(r"\s+", " ", title).strip()


def split_prefix(title):
    """'[서식 24] ...' 에서 서식 번호와 이름을 나눕니다."""
    m = re.match(r"^\[(서식[^\]]*|별지[^\]]*|별표[^\]]*|별도[^\]]*)\]\s*(.*)$", title)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", title.strip()


def short_name(name, limit=34):
    name = clean_title(name)
    if len(name) <= limit:
        return name
    # 묶음 서식: 첫 쉼표·괄호 앞까지만 쓰고 '등'을 붙입니다
    cut = len(name)
    for i, ch in enumerate(name):
        if ch in ",(" and i >= 6:
            cut = min(cut, i)
    if cut < len(name):
        head = name[:cut].strip(" ·-")
        return head + " 등"
    return name[:limit].rstrip(" ·-") + "…"


def _unwrap_groups(text):
    """괄호 묶음을 안쪽부터 풀어 냅니다. 선택지 나열은 통째로 버립니다."""
    openers = "([（"
    closers = ")]）"
    out = []
    stack = []
    for ch in text:
        if ch in openers:
            stack.append([ch, []])
        elif ch in closers and stack:
            op, buf = stack.pop()
            inner = "".join(buf)
            if inner.count(",") + inner.count("·") + inner.count("ㆍ") >= 2:
                piece = " "
            else:
                piece = " " + inner + " " if inner else " "
            if stack:
                stack[-1][1].append(piece)
            else:
                out.append(piece)
        else:
            if stack:
                stack[-1][1].append(ch)
            else:
                out.append(ch)
    while stack:  # 닫히지 않은 괄호는 내용만 남깁니다
        op, buf = stack.pop()
        (stack[-1][1] if stack else out).append("".join(buf))
    return "".join(out)


def form_name(title, limit=46):
    """별지 제목에서 사람이 읽기 좋은 이름을 만듭니다."""
    title = clean_title(title)
    m = re.match(r"^\[(서식[^\]]*|별지[^\]]*|별표[^\]]*|별도[^\]]*)\]\s*", title)
    if m:
        title = title[m.end():]
    title = title.replace("□", "")
    first_group = re.search(r"[\(\[（]([^\)\]）]*)[\)\]）]", title)
    title = _unwrap_groups(title)
    title = re.sub(r"\s+", " ", title).strip(" ·-,]")
    if len(title) < 8 and first_group:
        head = re.split(r"[,·ㆍ]", first_group.group(1))[0].strip()
        if head:
            title = head + " 등 " + title
    if len(title) > limit:
        cut = title[:limit]
        if " " in cut:
            cut = cut[:cut.rfind(" ")]
        title = cut.rstrip(" ·-,") + "…"
    return title


def keywords(name, extra=()):
    out = []
    for tok in re.split(r"[^0-9A-Za-z가-힣]+", name):
        if len(tok) >= 2 and tok not in out:
            out.append(tok)
    for word, adds in SYNONYMS:
        if word.replace("·", "") in name.replace("·", ""):
            for a in adds:
                if a not in out:
                    out.append(a)
    for a in extra:
        if a not in out:
            out.append(a)
    return out[:8]


def agency_for(law):
    if law in LAW_AGENCY:
        return LAW_AGENCY[law]
    for key, val in LAW_AGENCY.items():
        if law.startswith(key):
            return val
    return "법제처"


def entry_from_law(row, cat, name_override, note):
    prefix, rest = split_prefix(row["title"])
    name = name_override or form_name(row["title"])
    basis = f"「{row['law']}」" + (f" [{prefix}]" if prefix else "")
    formats = []
    if row.get("pdfFl"):
        formats.append({"type": "pdf", "url": FORM_URL.format(fl=row["pdfFl"])})
    if row.get("hwpFl"):
        formats.append({"type": "hwp", "url": FORM_URL.format(fl=row["hwpFl"])})
    e = {
        "id": "law-" + row["bylSeq"],
        "name": name,
        "cat": cat,
        "agency": agency_for(row["law"]),
        "source": "법제처 국가법령정보센터",
        "basis": basis,
        "kw": keywords(name),
        "page": SERVICE_PAGE.format(bylSeq=row["bylSeq"], lsiSeq=row["lsiSeq"]),
        "pageLabel": "법령 원문·서식 보기",
        "formats": formats,
        "type": "law",
    }
    if note:
        e["note"] = note
    return e


def entry_from_court(row, cat, name_override, note):
    name = name_override or form_name(re.sub(r"^\[[^\]]*\]\s*", "", row["title"]))
    tag = re.match(r"^\[([^\]]*)\]", row["title"])
    tag = tag.group(1) if tag else "민사"
    if tag.startswith("강제집행"):
        tag = "민사집행"
    formats = []
    if row.get("pdfUrl"):
        formats.append({"type": "pdf", "url": row["pdfUrl"]})
    if row.get("hwpUrl"):
        formats.append({"type": "hwp", "url": row["hwpUrl"]})
    e = {
        "id": "court-" + re.sub(r"[^0-9A-Za-z]+", "-", row["hwp"] or row["pdf"])[:24],
        "name": name,
        "cat": cat,
        "agency": "대법원",
        "source": "대법원 전자민원센터 양식모음",
        "basis": f"대법원 전자민원센터 양식모음 · {tag}",
        "kw": keywords(name),
        "page": COURT_LIST,
        "pageLabel": "법원 양식모음 열기",
        "formats": formats,
        "type": "court",
    }
    if note:
        e["note"] = note
    return e


def region_of(ordin):
    """조례명에서 지자체 이름만 뽑습니다 (부산광역시연제구… → 부산광역시 연제구)."""
    text = clean_title(ordin)
    m = re.match(r"^([가-힣]*?(?:특별시|광역시|특별자치시|특별자치도|도))", text)
    if m:
        region = m.group(1)
        rest = text[m.end():].strip()
        m2 = re.match(r"^([가-힣]{1,4}(?:시|군|구))", rest)
        if (m2 and m2.group(1) not in ("도시", "시장", "시설", "시민")
                and not re.match(r"^(조례|규칙|관리|운영|설치|지원)", m2.group(1))):
            region += " " + m2.group(1)
        return region
    m = re.match(r"^([가-힣]{1,4}(?:시|군|구))", text)
    if m:
        after = text[m.end():m.end() + 1]
        if m.group(1).endswith("시") and after in ("장", "설"):
            return "지방자치단체"
        return m.group(1)
    return "지방자치단체"


def entry_from_ordin(row, cat, name, note, agency=None):
    prefix, rest = split_prefix(row["title"])
    nm = name or form_name(row["title"])
    formats = []
    if row.get("hwpFl"):
        formats.append({"type": "hwp", "url": ORDIN_FORM.format(fl=row["hwpFl"])})
    if row.get("pdfFl"):
        formats.append({"type": "pdf", "url": ORDIN_FORM.format(fl=row["pdfFl"])})
    e = {
        "id": "ordin-" + row["bylSeq"],
        "name": nm,
        "cat": cat,
        "agency": agency or region_of(row["ordin"]),
        "source": "법제처 국가법령정보센터 자치법규 별표·서식",
        "basis": f"「{clean_title(row['ordin'])}」" + (f" [{prefix}]" if prefix else ""),
        "kw": keywords(nm),
        "page": ORDIN_PAGE.format(ordinSeq=row["ordinSeq"], bylSeq=row["bylSeq"]),
        "pageLabel": "조례 원문·서식 보기",
        "formats": formats,
        "type": "ordin",
    }
    if note:
        e["note"] = note
    if region_of(row["ordin"]):
        e["region"] = region_of(row["ordin"])
    return e


def load_js_entries():
    """지금 forms.js 에 있는 항목 중 기존 공식·자유 양식을 그대로 가져옵니다."""
    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    return json.loads(m.group(1))


def write_forms(entries):
    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {VERIFIED} KST\n"
            f'window.DOCUHUB_VERIFIED = "{VERIFIED}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(CATEGORIES, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in entries)
    open(os.path.join(ROOT, "forms.js"), "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(entries, open(os.path.join(ROOT, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    bump_asset_version()


def bump_asset_version():
    """forms.js 내용이 바뀌면 index.html 의 ?v= 를 올려 브라우저 캐시를 피합니다."""
    import re
    import time
    path = os.path.join(ROOT, "index.html")
    if not os.path.isfile(path):
        return
    html = open(path, encoding="utf-8").read()
    stamp = time.strftime("%Y%m%d%H%M", time.localtime())
    new = re.sub(r"forms\.js\?v=[0-9A-Za-z]+", "forms.js?v=" + stamp, html)
    if new != html:
        open(path, "w", encoding="utf-8").write(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    cand = {r["bylSeq"]: r for r in json.load(open(os.path.join(ROOT, "data/candidates.json"), encoding="utf-8"))}
    court = {r["title"]: r for r in json.load(open(os.path.join(ROOT, "data/court.json"), encoding="utf-8"))}
    old = load_js_entries()

    free = [e for e in old if e.get("type") in ("free", "premium")]
    # 공단·보험사 서식은 별도 파일에서 그대로 읽습니다 (링크는 verify_links 로 검증)
    extra_groups = []
    for fname in ("nhis.json", "insurers.json", "hira.json", "adm.json", "startbiz.json"):
        path = os.path.join(ROOT, "data", fname)
        if os.path.isfile(path):
            extra_groups.append(json.load(open(path, encoding="utf-8")))
    civil_path = os.path.join(ROOT, "data/civil.json")
    if os.path.isfile(civil_path):
        civil = json.load(open(civil_path, encoding="utf-8"))
    else:
        civil = [e for e in old if e.get("type") == "civil"]
    old_official = {e["id"]: e for e in old
                    if e.get("type") not in ("free", "civil", "premium", "nhis", "ins", "hira", "adm", "startbiz")}

    selection = list(SELECTION)
    ext = os.path.join(ROOT, "data/selection_ext2.json")
    if os.path.isfile(ext):
        # 파일 형식: [카테고리, 후보번호, 이름, 설명] — 출처는 모두 법제처 별지서식
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(ext, encoding="utf-8"))]
    ext3 = os.path.join(ROOT, "data/selection_ext3.json")
    if os.path.isfile(ext3):
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(ext3, encoding="utf-8"))]
    ext4 = os.path.join(ROOT, "data/selection_med.json")
    if os.path.isfile(ext4):
        # 파일 형식: [카테고리, 후보번호, 이름, 설명] — 환자·개인 관점 병원 서류
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(ext4, encoding="utf-8"))]
    labor_sel = os.path.join(ROOT, "data/selection_labor.json")
    if os.path.isfile(labor_sel):
        # 파일 형식: [카테고리, 후보번호, 이름, 설명] — 근로복지·산재(법령 별지)
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(labor_sel, encoding="utf-8"))]
    corp_sel = os.path.join(ROOT, "data/selection_corp.json")
    if os.path.isfile(corp_sel):
        # 파일 형식: [카테고리, 후보번호, 이름, 설명] — 사업자 개설·법인 설립(법령 별지)
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(corp_sel, encoding="utf-8"))]
    court3 = os.path.join(ROOT, "data/selection_court3.json")
    if os.path.isfile(court3):
        selection += [("court", r["title"], r["cat"], r.get("name"), r.get("note"))
                      for r in json.load(open(court3, encoding="utf-8"))]
    ext5 = os.path.join(ROOT, "data/selection_ext5.json")
    if os.path.isfile(ext5):
        # 파일 형식: [카테고리, 후보번호, 이름, 설명] — 2026-12-14 500종 확장(법령 별지)
        selection += [("law", r[1], r[0], r[2], r[3] if len(r) > 3 else None)
                      for r in json.load(open(ext5, encoding="utf-8"))]
    ordin_sel = os.path.join(ROOT, "data/selection_ordin.json")
    ordin_sel2 = os.path.join(ROOT, "data/selection_ordin2.json")
    ordin_rows = {}
    if os.path.isfile(ordin_sel) or os.path.isfile(ordin_sel2):
        ordin_rows = {r["bylSeq"]: r for r in
                      json.load(open(os.path.join(ROOT, "data/candidates3.json"), encoding="utf-8"))}
    if os.path.isfile(ordin_sel):
        selection += [("ordin", r["bylSeq"], r["cat"], r.get("name"), r.get("note"), r)
                      for r in json.load(open(ordin_sel, encoding="utf-8"))]
    if os.path.isfile(ordin_sel2):
        # 자치법규 별지 2차 선별분(2026-12-14 500종 확장)
        selection += [("ordin", r["bylSeq"], r["cat"], r.get("name"), r.get("note"), r)
                      for r in json.load(open(ordin_sel2, encoding="utf-8"))]

    new, missing = [], []
    for item in selection:
        src, key, cat, name, note = item[:5]
        rec = item[5] if len(item) > 5 else {}
        if src == "law":
            row = cand.get(key)
            if not row:
                missing.append(f"law {key} {name}")
                continue
            new.append(entry_from_law(row, cat, name, note))
        elif src == "ordin":
            row = ordin_rows.get(key)
            if not row:
                missing.append(f"ordin {key} {name}")
                continue
            new.append(entry_from_ordin(row, cat, name, note, rec.get("agency")))
        else:
            row = court.get(key)
            if not row:
                missing.append(f"court {key}")
                continue
            new.append(entry_from_court(row, cat, name, note))

    new_ids = {e["id"] for e in new}
    kept = []
    for eid, e in old_official.items():
        if eid in new_ids or eid in REMOVE:
            continue
        e = dict(e)
        e["cat"] = CAT_REMAP.get(e["cat"], e["cat"])
        kept.append(e)
    # 다시 만든 항목은 이전에 붙인 엑셀본(참고)을 그대로 이어받습니다
    for e in new:
        prev = old_official.get(e["id"])
        if prev:
            extra = [f for f in prev.get("formats", []) if f["type"] == "xlsx"]
            if extra:
                e["formats"] = e["formats"] + extra
                e["xlsxOk"] = True

    if missing:
        print("!! 후보에서 찾지 못한 항목:")
        for m in missing:
            print("   ", m)
        return 1

    ids = [e["id"] for e in kept + new + free + civil + [x for g in extra_groups for x in g]]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        print("!! id 중복:", dup)
        return 1

    entries = kept + new + free + civil + [x for g in extra_groups for x in g]
    extra_n = sum(len(g) for g in extra_groups)
    print(f"기존 공식 {len(kept)} · 새 공식 {len(new)} · 자유 {len(free)} · 민간 {len(civil)} "
          f"· 공단·보험사 {extra_n} = {len(entries)}종")
    if args.dry:
        for e in new:
            print(f"  {e['cat']:12s} {e['name'][:34]:34s} | {e['basis'][:50]}")
        return 0
    write_forms(entries)
    print("forms.js · data/entries.json 갱신 완료")
    return 0


if __name__ == "__main__":
    sys.exit(main())
