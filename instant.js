// 서식왕 인터넷 즉시발급 바로가기 — tools/build_instant.py 가 data/instant.json 으로 만듭니다.
// 링크는 tools/probe_urls.py 로 실 HTTP 200 응답을 확인했습니다.
// 2026-12-18 기영님 지시: 흩어져 있던 「방문 없이 바로」 띠 + 별도 탭을 없애고, 도구 줄의
//   「🌐 인터넷 즉시발급 (N종)」 버튼 하나 → 전용 창(8개 분류 칩 + 카드) → 카드를 누르면 공식 발급 페이지가 새 탭.
(function () {
  'use strict';
  var DATA = [{"id": "net-jumin-deungbon","name": "주민등록등본","cat": "주민·가족","issuer": "정부24 · 행정안전부","hint": "정부24 → 본인인증 → 등본 선택 → 바로 출력(무료)","kw": ["등본","주민등록","세대","전입","주민등록등본"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000015"},{"id": "net-jumin-chobon","name": "주민등록초본","cat": "주민·가족","issuer": "정부24 · 행정안전부","hint": "같은 민원 화면에서 '초본' 선택 — 주소 변동 이력 포함","kw": ["초본","주민등록","주소변동","이력"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000015"},{"id": "net-jeonip","name": "전입세대확인서","cat": "주민·가족","issuer": "정부24 · 행정안전부","hint": "임대차 계약 때 집주인 확인용 — 건당 300~500원","kw": ["전입세대","전입","확인서","임대차","세대"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000305"},{"id": "net-ingam","name": "인감증명서","cat": "주민·가족","issuer": "정부24 · 행정안전부","hint": "인감 신고가 되어 있어야 함 — 인터넷 발급 무료","kw": ["인감","인감증명","인감도장","증명서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000025"},{"id": "net-bonin-seomyeong","name": "전자본인서명확인서","cat": "주민·가족","issuer": "정부24 · 행정안전부","hint": "인감증명 대체 — 최초 1회는 주민센터에서 이용 승인","kw": ["본인서명","서명","인감대체","확인서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13110000048"},{"id": "net-gajok","name": "가족관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","hint": "efamily → 인증서 로그인 → 증명서 발급(무료)","kw": ["가족관계","가족관계증명","증명서","호적"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=01"},{"id": "net-gibon","name": "기본증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","hint": "출생·국적·개명 이력 — efamily에서 바로 발급","kw": ["기본증명","출생","개명","국적","증명서"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=03"},{"id": "net-honin","name": "혼인관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","hint": "혼인·이혼 이력 확인용 — efamily에서 발급","kw": ["혼인관계","혼인","이혼","증명서"],"url": "https://efamily.scourt.go.kr/pt/PtFrrpApplrInfoInqW.do?menuFg=04"},{"id": "net-ibyang","name": "입양관계증명서","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","hint": "efamily 증명서 발급 메뉴에서 선택","kw": ["입양","입양관계","친양자","증명서"],"url": "https://efamily.scourt.go.kr/index.jsp"},{"id": "net-jejeok","name": "제적등·초본","cat": "주민·가족","issuer": "법원 전자가족관계등록시스템","hint": "2008년 이전 호적 — efamily에서 열람·발급","kw": ["제적","제적등본","제적초본","호적"],"url": "https://efamily.scourt.go.kr/index.jsp"},{"id": "net-saeopja","name": "사업자등록증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 사업자등록증명 (24시간)","kw": ["사업자등록증","사업자등록증명","사업자","증명"],"url": "https://www.hometax.go.kr"},{"id": "net-hyupeop","name": "휴업사실증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 휴업사실증명","kw": ["휴업","휴업사실","증명"],"url": "https://www.hometax.go.kr"},{"id": "net-pyeeop","name": "폐업사실증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 폐업사실증명","kw": ["폐업","폐업사실","증명"],"url": "https://www.hometax.go.kr"},{"id": "net-napse","name": "국세 납세증명서","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 납세증명서 (08~22시)","kw": ["납세증명","납세","국세","완납"],"url": "https://www.hometax.go.kr"},{"id": "net-sodeuk","name": "소득금액증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 소득금액증명","kw": ["소득금액","소득","증명","연말정산"],"url": "https://www.hometax.go.kr"},{"id": "net-bugase","name": "부가가치세 과세표준증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 부가세 과세표준증명","kw": ["부가세","부가가치세","과세표준","증명"],"url": "https://www.hometax.go.kr"},{"id": "net-myeonse","name": "면세사업자 수입금액증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 면세사업자 수입금액증명","kw": ["면세","수입금액","증명"],"url": "https://www.hometax.go.kr"},{"id": "net-pyojun","name": "표준재무제표증명","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 민원증명 → 표준재무제표증명","kw": ["재무제표","표준재무제표","증명","결산"],"url": "https://www.hometax.go.kr"},{"id": "net-woncheon","name": "원천징수영수증·지급명세서","cat": "세금·사업자","issuer": "국세청 홈택스","hint": "홈택스 → 지급명세서·원천징수 조회 후 출력","kw": ["원천징수","지급명세서","영수증","근로소득"],"url": "https://www.hometax.go.kr"},{"id": "net-jibangse-napse","name": "지방세 납세증명서","cat": "세금·사업자","issuer": "위택스 · 행정안전부","hint": "위택스 → 지방세 증명 → 납세증명서 발급","kw": ["지방세","납세증명","위택스","재산세","자동차세"],"url": "https://www.wetax.go.kr/main.do"},{"id": "net-semok","name": "지방세 세목별 과세증명서","cat": "세금·사업자","issuer": "위택스 · 행정안전부","hint": "위택스 → 세목별 과세증명서 (재산세·자동차세 등)","kw": ["세목별","과세증명","지방세","위택스"],"url": "https://www.wetax.go.kr/main.do"},{"id": "net-geonbo-jagyeok","name": "건강보험 자격득실확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","hint": "건보공단 → 민원 → 증명서 발급 → 자격득실확인서","kw": ["자격득실","건강보험","건보","득실","확인서"],"url": "https://www.nhis.or.kr/nhis/index.do"},{"id": "net-geonbo-jagyeok-hwagin","name": "건강보험 자격확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","hint": "현재 직장·지역가입 자격만 확인 — 건보공단 증명서 발급","kw": ["자격확인","건강보험","건보","가입자"],"url": "https://www.nhis.or.kr/nhis/index.do"},{"id": "net-geonbo-napbu","name": "건강보험료 납부확인서","cat": "4대보험·연금","issuer": "국민건강보험공단","hint": "연말정산·대출용 — 건보공단 증명서 발급","kw": ["납부확인","건강보험료","건보","연말정산"],"url": "https://www.nhis.or.kr/nhis/index.do"},{"id": "net-nps-gaip","name": "국민연금 가입자 가입증명","cat": "4대보험·연금","issuer": "국민연금공단","hint": "국민연금 → 전자민원 → 가입증명 발급","kw": ["국민연금","가입증명","연금","가입자"],"url": "https://www.nps.or.kr/gate.do"},{"id": "net-4insure","name": "4대사회보험 가입내역확인서","cat": "4대보험·연금","issuer": "4대사회보험 정보연계센터","hint": "4대보험 가입 이력 한 번에 — 공동인증서 필요","kw": ["4대보험","가입내역","사회보험","이력"],"url": "https://www.4insure.or.kr/pbiz/main/main.do"},{"id": "net-gojong-pibohum","name": "고용보험 피보험자격 이력내역서","cat": "4대보험·연금","issuer": "4대사회보험 정보연계센터","hint": "실업급여·경력 증빙용 — 고용보험 이력 조회","kw": ["고용보험","피보험자격","이력","실업급여"],"url": "https://www.4insure.or.kr/pbiz/main/main.do"},{"id": "net-sanjaes-wannap","name": "산재·고용보험 완납증명서","cat": "4대보험·연금","issuer": "4대사회보험 정보연계센터","hint": "입찰·계약 때 제출 — 완납 사실 증명","kw": ["산재보험","완납","고용보험","증명"],"url": "https://www.4insure.or.kr/pbiz/main/main.do"},{"id": "net-deunggi","name": "부동산 등기사항증명서(등기부등본)","cat": "부동산·건축","issuer": "대법원 인터넷등기소","hint": "인터넷등기소 → 열람·발급 → 등기사항증명서","kw": ["등기부","등기부등본","등기사항","등기","부동산"],"url": "https://www.iros.go.kr/index.jsp"},{"id": "net-beobin-deunggi","name": "법인 등기사항증명서","cat": "부동산·건축","issuer": "대법원 인터넷등기소","hint": "법인 등기 이력 — 인터넷등기소에서 발급","kw": ["법인등기","등기사항","법인","증명서"],"url": "https://www.iros.go.kr/index.jsp"},{"id": "net-geonchukdaejang","name": "건축물대장 등본·초본","cat": "부동산·건축","issuer": "정부24 · 국토교통부","hint": "정부24 → 건축물대장 발급 (인터넷 무료)","kw": ["건축물대장","대장","건축물","건축"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000098"},{"id": "net-tojidaejang","name": "토지(임야)대장 등본","cat": "부동산·건축","issuer": "정부24 · 국토교통부","hint": "정부24 → 토지(임야)대장 발급 (인터넷 무료)","kw": ["토지대장","임야대장","대장","지적"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000026"},{"id": "net-tojiyiyong","name": "토지이용계획확인원","cat": "부동산·건축","issuer": "정부24 · 국토교통부","hint": "땅 용도 확인 — 정부24 토지이용계획확인 신청","kw": ["토지이용계획","용도지역","확인원","토지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=15000000013"},{"id": "net-gongsi","name": "개별공시지가확인원","cat": "부동산·건축","issuer": "부동산공시가격 알리미 · 국토교통부","hint": "공시지가·공시가격 열람 — 부동산공시가격 알리미","kw": ["공시지가","개별공시지가","공시가격","집값"],"url": "https://www.realtyprice.kr/notice/main/main.do"},{"id": "net-unjeon-gyeongryeok","name": "운전경력증명서","cat": "운전·경찰","issuer": "정부24 · 경찰청","hint": "정부24 → 운전경력증명서 발급 신청 (무료)","kw": ["운전경력","운전경력증명","경력","면허"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13200000049"},{"id": "net-gyotongsago","name": "교통사고사실확인원","cat": "운전·경찰","issuer": "정부24 · 경찰청","hint": "정부24 민원 검색에서 '교통사고사실확인원' 검색","kw": ["교통사고","사실확인","사고","경찰"],"url": "https://www.gov.kr/portal/minwon/search"},{"id": "net-beomjoe","name": "범죄·수사경력회보서","cat": "운전·경찰","issuer": "정부24 · 경찰청","hint": "정부24 민원 검색에서 '범죄경력회보서' 검색","kw": ["범죄경력","수사경력","회보서","경력"],"url": "https://www.gov.kr/portal/minwon/search"},{"id": "net-byeongjeok","name": "병적증명서","cat": "병역·출입국","issuer": "정부24 · 병무청","hint": "병역 이력 증명 — 정부24에서 발급","kw": ["병적","병적증명","병역","군대"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13000000016"},{"id": "net-chulipguk","name": "출입국사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","hint": "해외 체류 이력 — 정부24에서 발급","kw": ["출입국","출입국사실","해외체류","사실증명"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000024"},{"id": "net-oegugin","name": "외국인등록사실증명","cat": "병역·출입국","issuer": "정부24 · 법무부","hint": "외국인등록 사실 증명 — 정부24/하이코리아","kw": ["외국인등록","외국인","사실증명","체류"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=12700000027"},{"id": "net-jangaein","name": "장애인증명서","cat": "복지·보건","issuer": "정부24 · 보건복지부","hint": "장애인 등록 확인 — 정부24에서 발급","kw": ["장애인","장애인증명","복지","증명서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000273"},{"id": "net-sugeupja","name": "국민기초생활수급자증명서","cat": "복지·보건","issuer": "정부24 · 보건복지부","hint": "수급자 확인 — 정부24에서 발급(무료)","kw": ["수급자","기초생활","수급자증명","복지"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000280"},{"id": "net-hanbumo","name": "한부모가족증명서","cat": "복지·보건","issuer": "정부24 · 성평등가족부","hint": "한부모 지원 신청 때 필요 — 정부24에서 발급","kw": ["한부모","한부모가족","복지","증명서"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=10601000001"},{"id": "net-yebangjeopjong","name": "예방접종증명서","cat": "복지·보건","issuer": "정부24 · 질병관리청","hint": "예방접종도우미/정부24에서 본인·보호자가 직접 출력","kw": ["예방접종","접종","증명서","백신"],"url": "https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=14600000398"},{"id": "net-jolop","name": "초·중·고 졸업증명서","cat": "교육·학력","issuer": "교육부 나이스 대국민서비스","hint": "나이스 → 졸업증명서 발급 (본인 인증)","kw": ["졸업증명","졸업","학교","나이스","학력"],"url": "https://www.neis.go.kr/nxuiPortal/index.html"},{"id": "net-geomjeong","name": "검정고시 합격·성적증명서","cat": "교육·학력","issuer": "교육부 나이스 대국민서비스","hint": "나이스 → 검정고시 합격증명서 발급","kw": ["검정고시","합격증명","성적","학력"],"url": "https://www.neis.go.kr/nxuiPortal/index.html"},{"id": "net-daehak","name": "대학 졸업·성적증명서","cat": "교육·학력","issuer": "한국대학교육협의회 써트피아","hint": "써트피아 → 대학 선택 → 졸업·성적증명서 발급","kw": ["대학","졸업증명","성적증명","학위","써트피아"],"url": "https://www.certpia.com"}];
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
  function card(d) {
    return '<a href="' + esc(d.url) + '" target="_blank" rel="noopener" data-instant="' + esc(d.id) + '" ' +
      'class="group flex items-start gap-2.5 rounded-lg border border-[#e5e7eb] bg-white hover:border-[#1e293b] hover:shadow-[0_2px_10px_rgba(15,23,42,.07)] px-3 py-2.5 transition">' +
      '<span class="shrink-0 w-7 h-7 rounded-md bg-[#f1f5f9] group-hover:bg-[#1e293b] text-[#1e293b] group-hover:text-white flex items-center justify-center transition">' +
        '<i class="fa-solid fa-globe text-[11px]"></i></span>' +
      '<span class="min-w-0 flex-1">' +
        '<span class="block text-[13px] font-bold text-[#0f172a] truncate" title="' + esc(d.name) + '">' + esc(d.name) + '</span>' +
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

  // 🌐 버튼 하나 → 전용 창(8개 분류 + 47종). 카드를 누르면 공식 발급 페이지가 새 탭.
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
