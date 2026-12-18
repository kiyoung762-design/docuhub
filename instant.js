// 서식왕 인터넷 즉시발급 바로가기 — tools/build_instant.py 가 data/instant.json 으로 만듭니다.
// 링크는 tools/probe_urls.py 로 실 HTTP 200 응답을 확인했습니다.
// 2026-12-18 기영님 지시: 흩어져 있던 「방문 없이 바로」 띠 + 별도 탭을 없애고, 도구 줄의
//   「🌐 인터넷 즉시발급 (N종)」 버튼 하나 → 전용 창(8개 분류 칩 + 카드) → 카드를 누르면 공식 발급 페이지가 새 탭.
(function () {
  'use strict';
  var DATA = [{"id": "net-jumin-deungbon","name": "주민등록등본","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "무료","hint": "정부24 → 본인인증 → 등본 선택 → 바로 출력","kw": ["등본","주민등록","세대","전입"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000015"},{"id": "net-jumin-chobon","name": "주민등록초본","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "무료","hint": "같은 화면에서 '초본' 선택 — 주소 변동 이력 포함","kw": ["초본","주민등록","주소변동","이력"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000015"},{"id": "net-jumin-yeolram","name": "주민등록표 열람","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "무료","hint": "세대원·전입 내역 확인용 — 열람은 출력 불가","kw": ["주민등록표","열람","세대원","확인"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000014"},{"id": "net-jeonip","name": "전입세대확인서","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "유료","hint": "임대차 계약 때 집주인 확인용 — 방문 400원, 인터넷 발급 가능","kw": ["전입세대","확인서","임대차","세대"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000305"},{"id": "net-ingam","name": "인감증명서","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "무료","hint": "2024.9.30부터 정부24 발급 — 법원·금융기관 제출용은 방문","kw": ["인감","인감증명","인감도장"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000025"},{"id": "net-bonin-seomyeong","name": "전자본인서명확인서","cat": "주민·가족","issuer": "정부24 · 행정안전부","fee": "무료","hint": "인감 대체 — 최초 1회 주민센터에서 이용 승인","kw": ["본인서명","전자본인서명","인감대체"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13110000048"},{"id": "net-gajok","name": "가족관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "efamily → 인증서 로그인 → 증명서 발급","kw": ["가족관계","가족관계증명","호적"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=01"},{"id": "net-gajok-yeongmun","name": "영문 가족관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "efamily 영문증명서 — 해외 제출·비자용","kw": ["영문","가족관계","해외","비자","유학"],"url": "https://efamily.scourt.go.kr/pt/PtEngFrrpApplrInfoInqW.do?menuFg=08"},{"id": "net-gibon","name": "기본증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "출생·국적·개명 이력 — efamily에서 바로 발급","kw": ["기본증명","출생","개명","국적"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=03"},{"id": "net-honin","name": "혼인관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "혼인·이혼 이력 확인용","kw": ["혼인관계","혼인","이혼"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=04"},{"id": "net-ibyang","name": "입양관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "입양 신고 이력 — efamily 증명서 메뉴","kw": ["입양","입양관계"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=05"},{"id": "net-chinyangja","name": "친양자입양관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "친양자 입양 이력 — efamily 증명서 메뉴","kw": ["친양자","입양관계"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=06"},{"id": "net-jejeok","name": "제적등·초본","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","fee": "무료","hint": "2008년 이전 호적 — efamily 제적부 메뉴","kw": ["제적","제적등본","제적초본","호적"],"url": "https://efamily.scourt.go.kr/pt/PtJjkpApplrInfoInqW.do?menuFg=10"},{"id": "net-jaeoe","name": "재외국민등록부등본","cat": "주민·가족","issuer": "정부24 · 외교부","fee": "무료","hint": "재외국민 등록 사실 증명 — 정부24/재외공관","kw": ["재외국민","등록부","등본"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12600000038"},{"id": "net-saeopja","name": "사업자등록증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "홈택스 민원증명 또는 정부24에서 24시간 발급","kw": ["사업자등록증","사업자등록증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000016"},{"id": "net-saeopja-sasil","name": "사실증명(사업자등록 사실여부)","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "사업자등록 여부만 확인하는 짧은 증명","kw": ["사실증명","사업자등록","사실여부"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000352"},{"id": "net-hyupeop","name": "휴업사실증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "휴업 신고한 사업자 확인용","kw": ["휴업","휴업사실"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000017"},{"id": "net-pyeeop","name": "폐업사실증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "폐업 신고 사실 확인 — 관급 입찰·정산 때","kw": ["폐업","폐업사실"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000019"},{"id": "net-napse","name": "국세 납세증명서","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "국세 완납 증명 — 발급 08~22시","kw": ["납세증명","납세","국세","완납"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000011"},{"id": "net-sodeuk","name": "소득금액증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "종합소득·근로소득 금액 증명 — 연말정산·대출용","kw": ["소득금액","소득","증명","연말정산"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000021"},{"id": "net-bugase","name": "부가가치세 과세표준증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "과세기간 매출 과세표준 증명","kw": ["부가세","부가가치세","과세표준"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000331"},{"id": "net-myeonse","name": "면세사업자 수입금액증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "면세사업자(학원·병의원 등) 수입금액 증명","kw": ["면세","면세사업자","수입금액"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000329"},{"id": "net-pyojun","name": "표준재무제표증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "결산 재무제표 증명 — 관급 심사·대출용","kw": ["재무제표","표준재무제표","결산"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000326"},{"id": "net-woncheon","name": "원천징수영수증·지급명세서","cat": "세금·사업자","issuer": "국세청 홈택스","fee": "무료","hint": "홈택스 → 지급명세서·원천징수 조회 후 출력","kw": ["원천징수","지급명세서","영수증","근로소득"],"url": "https://www.hometax.go.kr"},{"id": "net-yearend","name": "연말정산 간소화 자료","cat": "세금·사업자","issuer": "국세청 홈택스","fee": "무료","hint": "홈택스 → 연말정산 간소화 서비스 → PDF 내려받기","kw": ["연말정산","간소화","소득공제","세액공제"],"url": "https://www.hometax.go.kr"},{"id": "net-jangryeo","name": "근로·자녀장려금 수급사실증명","cat": "세금·사업자","issuer": "국세청 홈택스 · 정부24","fee": "무료","hint": "장려금 받은 사실 증명 — 복지·대출 심사 때","kw": ["근로장려금","자녀장려금","수급사실"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12100000354"},{"id": "net-jibangse-napse","name": "지방세 납세증명서","cat": "세금·사업자","issuer": "위택스 · 정부24","fee": "무료","hint": "재산세·자동차세 등 지방세 완납 증명","kw": ["지방세","납세증명","위택스","재산세","자동차세"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000056"},{"id": "net-semok","name": "지방세 세목별 과세증명서","cat": "세금·사업자","issuer": "위택스 · 정부24","fee": "무료","hint": "세목별(재산세·자동차세 등) 과세 내역 증명","kw": ["세목별","과세증명","지방세","위택스"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000084"},{"id": "net-gwanse","name": "관세 등 납세증명서","cat": "세금·사업자","issuer": "관세청 유니패스 · 정부24","fee": "무료","hint": "수입 물품 관세 완납 증명 — 수출입·입찰용","kw": ["관세","납세증명","수출입"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12200000389"},{"id": "net-geonbo-jagyeok","name": "건강보험 자격득실확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","fee": "무료","hint": "직장·지역 가입 이력 — 페이지에서 발급하기 (로그인 필요)","kw": ["자격득실","건강보험","건보","득실"],"url": "https://www.nhis.or.kr/nhis/minwon/minwonServiceBoard.do?mode=view&articleNo=10945783"},{"id": "net-geonbo-jagyeok-hwagin","name": "건강보험 자격확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","fee": "무료","hint": "지금 직장·지역가입 자격만 확인 — 발급하기 (로그인 필요)","kw": ["자격확인","건강보험","건보","가입자"],"url": "https://www.nhis.or.kr/nhis/minwon/minwonServiceBoard.do?mode=view&articleNo=10945782"},{"id": "net-geonbo-napbu","name": "건강보험료 납부확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","fee": "무료","hint": "연말정산·대출용 — 납부한 보험료 확인","kw": ["납부확인","건강보험료","건보","연말정산"],"url": "https://www.nhis.or.kr/nhis/minwon/minwonServiceBoard.do?mode=view&articleNo=10945785"},{"id": "net-geonbo-wannap","name": "건강보험료 완납증명서","cat": "4대보험·연금","issuer": "국민건강보험공단","fee": "무료","hint": "밀린 보험료 없음 증명 — 입찰·계약 제출용","kw": ["완납","건강보험료","완납증명"],"url": "https://www.nhis.or.kr/nhis/minwon/minwonServiceBoard.do?mode=view&articleNo=10945784"},{"id": "net-nps-gaip","name": "국민연금 가입자 가입증명","cat": "4대보험·연금","issuer": "국민연금공단","fee": "무료","hint": "전자민원 → 증명서 발급 → 가입자 가입증명(국/영문)","kw": ["국민연금","가입증명","연금","가입자"],"url": "https://nps.or.kr/elctcvlcpt/cfdcissu/getOHAC0020M0.do"},{"id": "net-nps-napbu","name": "국민연금 납부확인서","cat": "4대보험·연금","issuer": "국민연금공단","fee": "무료","hint": "전자민원 → 증명서 발급 → 국민연금보험료 납부확인서","kw": ["국민연금","납부확인","연금","보험료"],"url": "https://nps.or.kr/elctcvlcpt/cfdcissu/getOHAC0078M0.do"},{"id": "net-4insure","name": "4대사회보험 가입내역 확인서","cat": "4대보험·연금","issuer": "정부24 · 4대사회보험 정보연계센터","fee": "무료","hint": "국민연금·건강보험·고용·산재 가입 현황 한 번에 — 인증 후 발급","kw": ["4대보험","가입내역","사회보험","이력"],"url": "https://www.gov.kr/portal/service/serviceInfo/B55201500032"},{"id": "net-gojong-pibohum","name": "고용보험 피보험자격 이력내역서","cat": "4대보험·연금","issuer": "근로복지공단 · 정부24","fee": "무료","hint": "실업급여·경력 증빙용 — 토탈서비스·정부24에서 발급","kw": ["고용보험","피보험자격","이력","실업급여"],"url": "https://www.gov.kr/portal/service/serviceInfo/B49000100050"},{"id": "net-sanjaes-wannap","name": "산재·고용보험 완납증명서","cat": "4대보험·연금","issuer": "근로복지공단 · 정부24","fee": "무료","hint": "사업장 고용·산재보험료 체납 없음 증명 — 토탈서비스·정부24","kw": ["산재보험","완납","고용보험","증명"],"url": "https://www.gov.kr/portal/service/serviceInfo/B49000100052"},{"id": "net-comwel-jejeung","name": "고용·산재보험 제증명(사업장)","cat": "4대보험·연금","issuer": "근로복지공단 · 정부24","fee": "무료","hint": "사업장 가입·납부 증명 — 정부24에서 신청","kw": ["고용산재","제증명","사업장","가입"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14920000085"},{"id": "net-gojong-jejeung","name": "고용·산재보험 제증명(근로자·재해자)","cat": "4대보험·연금","issuer": "근로복지공단 · 정부24","fee": "무료","hint": "근로자 가입·납부 증명 — 정부24에서 신청","kw": ["고용산재","제증명","근로자","재해자","가입"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14920000084"},{"id": "net-gojong-sugup","name": "고용보험 수급자격증 재발급","cat": "4대보험·연금","issuer": "고용노동부 · 정부24","fee": "무료","hint": "수급자격증 잃어버렸을 때 재발급","kw": ["수급자격증","재발급","고용보험"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14900000067"},{"id": "net-work24-silup","name": "실업급여 수급자격 신청","cat": "4대보험·연금","issuer": "고용24 (고용노동부)","fee": "무료","hint": "고용24 → 실업급여 → 수급자격 신청서 인터넷 제출","kw": ["실업급여","구직급여","수급자격","실업"],"url": "https://www.work24.go.kr"},{"id": "net-work24-silupinjeong","name": "실업인정 인터넷 신청","cat": "4대보험·연금","issuer": "고용24 (고용노동부)","fee": "무료","hint": "수급 중 실업인정일 당일 00~17시에 전송","kw": ["실업인정","구직활동","실업급여","신고"],"url": "https://www.work24.go.kr"},{"id": "net-deunggi","name": "부동산 등기사항증명서(등기부등본)","cat": "부동산·건축","issuer": "대법원 인터넷등기소","fee": "유료","hint": "인터넷등기소 → 열람·발급 → 등기사항증명서","kw": ["등기부","등기부등본","등기사항","부동산"],"url": "https://www.iros.go.kr/index.jsp"},{"id": "net-deunggi-beobin","name": "법인 등기사항증명서","cat": "부동산·건축","issuer": "대법원 인터넷등기소","fee": "유료","hint": "법인 등기 이력 — 말소사항 포함 선택 가능","kw": ["법인등기","등기사항","법인","증명서"],"url": "https://www.iros.go.kr/index.jsp"},{"id": "net-geonchukdaejang","name": "건축물대장 등본·초본","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "정부24 → 건축물대장 발급 (인터넷 면제)","kw": ["건축물대장","대장","건축물","건축"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000098"},{"id": "net-geonchuk-bujonae","name": "건축물 부존재증명","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "건물 없는 땅 확인 — 태양광·설치 신고 때","kw": ["건축물","부존재","증명","나대지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000701"},{"id": "net-tojidaejang","name": "토지(임야)대장 등본","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "정부24 → 토지(임야)대장 발급 (인터넷 면제)","kw": ["토지대장","임야대장","대장","지적"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000026"},{"id": "net-jijeokdo","name": "지적도(임야도) 등본","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "땅 모양·경계 확인 — 지적도 등본 교부","kw": ["지적도","임야도","지적","열람"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000027"},{"id": "net-tojiyiyong","name": "토지이용계획확인원","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "용도지역·규제 확인 — 설치 가능 여부 판단","kw": ["토지이용계획","용도지역","확인원","토지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000013"},{"id": "net-nongji","name": "농지대장(농지원부)","cat": "부동산·건축","issuer": "정부24 · 농림축산식품부","fee": "무료","hint": "농지 소유·이용 현황 — 태양광 농지 판단","kw": ["농지대장","농지원부","농지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13800000014"},{"id": "net-gongsi","name": "개별공시지가 확인","cat": "부동산·건축","issuer": "정부24 · 국토교통부","fee": "무료","hint": "땅 공시지가 열람 — 부동산공시가격 알리미","kw": ["공시지가","개별공시지가","공시가격","집값"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000012"},{"id": "net-silgeorae","name": "부동산 실거래가 조회","cat": "부동산·건축","issuer": "국토교통부 실거래가 공개시스템","fee": "무료","hint": "아파트·토지·상업용 실거래가 — 계약 전 시세 확인","kw": ["실거래가","시세","아파트","토지","매매"],"url": "https://rt.molit.go.kr"},{"id": "net-cheongyak","name": "주택청약 납입확인서","cat": "부동산·건축","issuer": "청약홈 (한국부동산원)","fee": "무료","hint": "청약홈 → 청약통장 납입 확인 — 청약 자격 증빙","kw": ["청약","주택청약","납입확인","청약통장"],"url": "https://www.applyhome.co.kr"},{"id": "net-gongjang","name": "공장등록증명","cat": "부동산·건축","issuer": "정부24 · 산업통상부","fee": "무료","hint": "공장 등록 사실 증명 — 공장 설립·인허가용","kw": ["공장등록","공장","증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14100000262"},{"id": "net-unjeon-gyeongryeok","name": "운전경력증명서","cat": "운전·경찰","issuer": "정부24 · 경찰청","fee": "무료","hint": "정부24 → 운전경력증명서 발급 신청 (무료)","kw": ["운전경력","운전경력증명","경력","면허"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000049"},{"id": "net-gyotongsago","name": "교통사고사실확인원","cat": "운전·경찰","issuer": "정부24 · 경찰청","fee": "무료","hint": "사고 사실 확인 — 보험·합의 증빙","kw": ["교통사고","사실확인","사고","경찰"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000034"},{"id": "net-beomjoe","name": "범죄·수사경력회보서","cat": "운전·경찰","issuer": "정부24 · 경찰청","fee": "무료","hint": "본인 확인용 — 취업·자격 심사 때 제출","kw": ["범죄경력","수사경력","회보서","경력"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000062"},{"id": "net-myeonheo-jae","name": "운전면허증 재발급","cat": "운전·경찰","issuer": "정부24 · 경찰청","fee": "유료","hint": "면허증 잃어버렸을 때 — 사진 등록 후 신청","kw": ["운전면허","재발급","면허증"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000029"},{"id": "net-myeonheo-gukje","name": "국제운전면허증","cat": "운전·경찰","issuer": "정부24 · 경찰청","fee": "유료","hint": "해외 운전용 — 발급 후 경찰서에서 수령","kw": ["국제운전면허","해외운전","면허"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000028"},{"id": "net-jadongcha-gap","name": "자동차등록원부(갑)","cat": "운전·경찰","issuer": "정부24 · 국토교통부","fee": "무료","hint": "소유자·압류·저당 확인 — 인터넷 발급 무료","kw": ["자동차등록원부","갑","차량","소유자"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000334"},{"id": "net-jadongcha-eul","name": "자동차등록원부(을)","cat": "운전·경찰","issuer": "정부24 · 국토교통부","fee": "무료","hint": "저당권 상세 기록 — 중고차 거래 때 확인","kw": ["자동차등록원부","을","저당","차량"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000334"},{"id": "net-byeongjeok","name": "병적증명서","cat": "병역·출입국","issuer": "정부24 · 병무청","fee": "무료","hint": "병역 이력 증명 — 정부24에서 발급","kw": ["병적","병적증명","병역","군대"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13000000016"},{"id": "net-chulipguk","name": "출입국사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","fee": "무료","hint": "해외 체류 이력 — 출입국 사실 증명","kw": ["출입국","출입국사실","해외체류","사실증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000024"},{"id": "net-oegugin","name": "외국인등록사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","fee": "무료","hint": "외국인등록 사실 증명 — 하이코리아에서도 발급","kw": ["외국인등록","외국인","사실증명","체류"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000027"},{"id": "net-guknae-geoso","name": "국내거소사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","fee": "무료","hint": "재외국민 국내거소 신고 사실 증명","kw": ["국내거소","국내거소신고","사실증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000091"},{"id": "net-gukjeok","name": "국적취득사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","fee": "무료","hint": "귀화·국적 취득 사실 증명","kw": ["국적","국적취득","귀화","증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000103"},{"id": "net-yeogwon","name": "여권 발급 신청","cat": "병역·출입국","issuer": "정부24 · 외교부","fee": "유료","hint": "정부24 여권 신청 → 접수 후 방문 수령(수수료 별도)","kw": ["여권","여권발급","해외여행"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12600000001"},{"id": "net-yeogwon-sasil","name": "여권 사실증명","cat": "병역·출입국","issuer": "정부24 · 외교부","fee": "무료","hint": "여권 발급·유효기간 사실 증명","kw": ["여권","사실증명","유효기간"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12620000001"},{"id": "net-jangaein","name": "장애인증명서","cat": "복지·보건","issuer": "정부24 · 보건복지부","fee": "무료","hint": "장애인 등록 확인 — 감면·지원 신청 때","kw": ["장애인","장애인증명","복지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000273"},{"id": "net-sugeupja","name": "국민기초생활수급자증명서","cat": "복지·보건","issuer": "정부24 · 보건복지부","fee": "무료","hint": "수급자 확인 — 각종 감면·지원 신청","kw": ["수급자","기초생활","수급자증명","복지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000280"},{"id": "net-chasangwi","name": "차상위계층 확인서","cat": "복지·보건","issuer": "정부24 · 보건복지부","fee": "무료","hint": "차상위계층 확인 — 지원 신청 때 제출","kw": ["차상위","차상위계층","확인서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13520000098"},{"id": "net-hanbumo","name": "한부모가족증명서","cat": "복지·보건","issuer": "정부24 · 성평등가족부","fee": "무료","hint": "한부모 지원 신청 때 필요","kw": ["한부모","한부모가족","복지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=10601000001"},{"id": "net-yebangjeopjong","name": "예방접종증명서","cat": "복지·보건","issuer": "정부24 · 질병관리청","fee": "무료","hint": "본인·자녀 접종 이력 — 학교·해외 제출용","kw": ["예방접종","접종","증명서","백신"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000398"},{"id": "net-gukgayugong","name": "국가유공자(유족·가족) 확인서","cat": "복지·보건","issuer": "정부24 · 국가보훈부","fee": "무료","hint": "보훈 대상 확인 — 감면·지원 신청 때","kw": ["국가유공자","유족","보훈","확인서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=11800000014"},{"id": "net-jolop","name": "초·중·고 졸업증명서","cat": "교육·학력","issuer": "정부24 · 교육부 나이스","fee": "무료","hint": "나이스/정부24 → 졸업증명서 발급 (본인 인증)","kw": ["졸업증명","졸업","학교","나이스","학력"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13410000020"},{"id": "net-seongjeok","name": "중·고 성적증명서","cat": "교육·학력","issuer": "정부24 · 교육부 나이스","fee": "무료","hint": "고교 성적 증명 — 취업·입시 제출용","kw": ["성적증명","성적","학교","나이스"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13410000016"},{"id": "net-saenghwal","name": "학교생활기록부(대입전형용)","cat": "교육·학력","issuer": "정부24 · 교육부 나이스","fee": "무료","hint": "대입 전형용 생활기록부 — 본인·보호자 신청","kw": ["생활기록부","학교생활기록부","대입"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13410000019"},{"id": "net-geomjeong","name": "검정고시 합격증명서","cat": "교육·학력","issuer": "정부24 · 교육부 나이스","fee": "무료","hint": "검정고시 합격·과목 합격 증명","kw": ["검정고시","합격증명","성적","학력"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13404000021"},{"id": "net-daehak-jolop","name": "대학 졸업증명서","cat": "교육·학력","issuer": "정부24 · 대학 · 써트피아","fee": "유료","hint": "정부24 신청 → 학교 발급 — 학교별 수수료","kw": ["대학","졸업증명","학위","졸업"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13404000009"},{"id": "net-daehak-seongjeok","name": "대학 성적증명서","cat": "교육·학력","issuer": "정부24 · 대학 · 써트피아","fee": "유료","hint": "정부24 신청 → 학교 발급 — 학교별 수수료","kw": ["대학","성적증명","성적","학점"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13404000008"},{"id": "net-gyoyukbi","name": "교육비납입증명서","cat": "교육·학력","issuer": "정부24 · 교육부 나이스","fee": "무료","hint": "초·중·고 교육비 납입 증명 — 연말정산용","kw": ["교육비","납입증명","연말정산","학교"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13410000018"},{"id": "net-gisul","name": "국가기술자격 취득사항 확인서","cat": "교육·학력","issuer": "대한상공회의소 · 정부24","fee": "유료","hint": "자격 취득 확인 — 취업·입찰 제출용","kw": ["국가기술자격","자격증","확인서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14900000451"},{"id": "net-hagwi","name": "학위증명서(국문)","cat": "교육·학력","issuer": "정부24 · 교육부","fee": "무료","hint": "학점은행·독학사 학위 증명 — 정부24 신청","kw": ["학위","학위증명","학점은행","독학사"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13404000041"}];
  var BY_ID = {};
  DATA.forEach(function (d) { BY_ID[d.id] = d; });
  var CATS = [];
  DATA.forEach(function (d) { if (CATS.indexOf(d.cat) === -1) CATS.push(d.cat); });

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function nz(s) { return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, '').replace(/[()\[\]·ㆍ.,\-]/g, ''); }

  // 카드 하나 — 누르면 그 기관의 공식 발급 페이지가 새 탭으로 바로 열립니다
  // 수수료 배지 — 무료는 금색, 유료는 회색
  function feeBadge(d) {
    var f = String(d.fee || '').trim();
    if (!f) return '';
    var free = f.indexOf('무료') === 0;
    return '<span class="shrink-0 rounded-full px-1.5 py-[1px] text-[9.5px] font-extrabold leading-none ' +
      (free ? 'bg-[#f7edcf] text-[#8a6d1f]' : 'bg-[#eef2f7] text-[#475569]') + '">' + esc(f) + '</span>';
  }

  function card(d) {
    return '<a href="' + esc(d.url) + '" target="_blank" rel="noopener" data-instant="' + esc(d.id) + '" ' +
      'class="group flex items-start gap-2.5 rounded-lg border border-[#e5e7eb] bg-white hover:border-[#1e293b] hover:shadow-[0_2px_10px_rgba(15,23,42,.07)] px-3 py-2.5 transition">' +
      '<span class="shrink-0 w-7 h-7 rounded-md bg-[#f1f5f9] group-hover:bg-[#1e293b] text-[#1e293b] group-hover:text-white flex items-center justify-center transition">' +
        '<i class="fa-solid fa-globe text-[11px]"></i></span>' +
      '<span class="min-w-0 flex-1">' +
        '<span class="flex items-baseline gap-1">' +
          '<span class="block text-[13px] font-bold text-[#0f172a] truncate" title="' + esc(d.name) + '">' + esc(d.name) + '</span>' +
          feeBadge(d) +
        '</span>' +
        '<span class="block text-[10.5px] font-semibold text-[#64748b] truncate">' + esc(d.issuer) + '</span>' +
        '<span class="block text-[10.5px] text-[#475569] leading-snug mt-0.5">' + esc(d.hint) + '</span>' +
      '</span>' +
      '<span class="shrink-0 self-center text-[10.5px] font-bold text-[#1d4ed8] whitespace-nowrap">발급 <i class="fa-solid fa-arrow-up-right-from-square text-[8px]"></i></span>' +
      '</a>';
  }

  function score(d, q) {
    var n = nz(q), name = nz(d.name), issuer = nz(d.issuer);
    if (!n) return 0;
    var s = 0;
    if (name === n) s += 6;
    else if (name.indexOf(n) !== -1) s += 4;
    else if (n.indexOf(name) !== -1 && name.length >= 3) s += 3;
    (d.kw || []).forEach(function (k) {
      var nk = nz(k);
      if (!nk) return;
      if (nk === n) s += 3;
      else if (nk.indexOf(n) !== -1 || n.indexOf(nk) !== -1) s += 2;
    });
    if (issuer.indexOf(n) !== -1) s += 1;
    return s;
  }

  // 검색어가 즉시발급 서류와 맞으면 결과 맨 위에 붙는 카드 — 편의는 그대로, 전체 목록은 버튼 하나로
  function searchHtml(q) {
    var n = nz(q);
    if (!n || n.length < 2) return '';
    var hits = DATA.map(function (d) { return { d: d, s: score(d, q) }; })
      .filter(function (x) { return x.s >= 2; })
      .sort(function (a, b) { return b.s - a.s || a.d.name.length - b.d.name.length; })
      .slice(0, 4);
    if (!hits.length) return '';
    return '<div class="rounded-lg border border-[#1e293b] bg-[#f8fafc] p-3 sm:p-3.5">' +
      '<div class="flex items-center justify-between gap-2">' +
        '<p class="text-[12.5px] sm:text-[13px] font-bold text-[#0f172a]">🌐 인터넷 즉시발급 — 방문 없이 바로</p>' +
        '<button type="button" data-instant-open class="shrink-0 text-[10.5px] font-bold text-[#1d4ed8] hover:underline">전체 ' + DATA.length + '종 보기 <i class="fa-solid fa-arrow-right text-[9px]"></i></button>' +
      '</div>' +
      '<p class="mt-0.5 text-[11px] text-[#64748b] leading-snug">정부24·홈택스·인터넷등기소 같은 공식 사이트에서 바로 발급받는 서류입니다. 누르면 발급 페이지가 새 탭으로 열립니다.</p>' +
      '<div class="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-1.5">' +
        hits.map(function (x) { return card(x.d); }).join('') + '</div></div>';
  }

  function chipsHtml(cat) {
    var base = 'shrink-0 px-2.5 py-1 rounded-full text-[11px] font-bold border transition active:scale-95 ';
    var chips = '<button type="button" data-instant-cat="" class="' + base +
      (!cat ? 'bg-[#0f172a] text-[#f7edcf] border-[#0f172a]' : 'bg-white text-[#334155] border-[#d1d5db] hover:border-[#1e293b]') + '">전체 ' + DATA.length + '</button>';
    CATS.forEach(function (c) {
      var n = DATA.filter(function (d) { return d.cat === c; }).length;
      chips += '<button type="button" data-instant-cat="' + esc(c) + '" class="' + base +
        (cat === c ? 'bg-[#0f172a] text-[#f7edcf] border-[#0f172a]' : 'bg-white text-[#334155] border-[#d1d5db] hover:border-[#1e293b]') + '">' + esc(c) + ' ' + n + '</button>';
    });
    return '<div class="flex gap-1.5 overflow-x-auto no-scrollbar sm:flex-wrap sm:overflow-visible">' + chips + '</div>';
  }

  function bodyHtml(cat) {
    var list = DATA.filter(function (d) { return !cat || d.cat === cat; });
    var groups = {}, order = [];
    list.forEach(function (d) {
      if (!groups[d.cat]) { groups[d.cat] = []; order.push(d.cat); }
      groups[d.cat].push(d);
    });
    var body = order.map(function (c) {
      return '<div class="mt-4 first:mt-3">' +
        '<p class="text-[11px] font-bold text-[#94a3b8] tracking-wide"><span class="inline-block w-1 h-1 rounded-full bg-[#d4af37] align-middle mr-1"></span>' +
        esc(c) + ' <span class="text-[#cbd5e1]">·</span> ' + groups[c].length + '종</p>' +
        '<div class="mt-1.5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">' +
        groups[c].map(function (d) { return card(d); }).join('') + '</div></div>';
    }).join('');
    if (!body) body = '<p class="py-12 text-center text-[12px] text-[#64748b]">이 분류에는 서류가 없습니다.</p>';
    return '<div class="px-3 sm:px-5 pb-4">' + body + '</div>';
  }

  // 분류 칩은 위에 붙어 있고, 아래 카드만 스크롤됩니다
  function panelHtml(cat) {
    return '<div class="sticky top-0 z-10 bg-white/95 backdrop-blur border-b border-[#e5e7eb] px-3 sm:px-5 py-2">' + chipsHtml(cat) + '</div>' +
      bodyHtml(cat);
  }

  var curCat = '';
  function mountPanel(cat) {
    if (typeof cat === 'string') curCat = cat;
    var el = document.getElementById('instant-body');
    if (!el) return;
    el.innerHTML = panelHtml(curCat);
    el.scrollTop = 0;
    var cnt = document.getElementById('instant-count');
    if (cnt) cnt.textContent = DATA.length;
  }

  function isOpen() {
    var m = document.getElementById('instant-modal');
    return !!m && !m.classList.contains('hidden');
  }

  // 🌐 버튼 하나 → 전용 창(분류 칩 + 전체 카드). 카드를 누르면 공식 발급 페이지가 새 탭.
  function openPanel() {
    var m = document.getElementById('instant-modal');
    if (!m) return;
    curCat = '';
    m.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    mountPanel('');
    var x = m.querySelector('[data-instant-close]');
    if (x && x.focus) { try { x.focus({ preventScroll: true }); } catch (e) { x.focus(); } }
  }

  function closePanel() {
    var m = document.getElementById('instant-modal');
    if (!m || m.classList.contains('hidden')) return;
    m.classList.add('hidden');
    document.body.style.overflow = '';
  }

  // 예전 호출(즉시발급 탭·검색)이 남아 있어도 전용 창으로 이어지게
  function showPanel(on) { if (on) openPanel(); else closePanel(); }

  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target.closest('[data-instant-cat],[data-instant-close],[data-instant-open]') : null;
    if (!t) return;
    if (t.hasAttribute('data-instant-close')) { closePanel(); return; }
    if (t.hasAttribute('data-instant-open')) { openPanel(); return; }
    if (t.hasAttribute('data-instant-cat')) { mountPanel(t.getAttribute('data-instant-cat')); }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && isOpen()) closePanel();
  });

  // 주소 끝에 #instant 로 들어오면 바로 열립니다
  if (location.hash === '#instant') openPanel();

  var headCnt = document.getElementById('instant-head-count');
  if (headCnt) headCnt.textContent = DATA.length;
  var cntEl = document.getElementById('instant-count');
  if (cntEl) cntEl.textContent = DATA.length;

  window.SWINSTANT = { data: DATA, cats: CATS, card: card,
    searchHtml: searchHtml, chipsHtml: chipsHtml, panelHtml: panelHtml,
    mountPanel: mountPanel, openPanel: openPanel, closePanel: closePanel,
    showPanel: showPanel, isOpen: isOpen };
})();
