/* 서식왕 — 검색·렌더링 (의존성 없음) */
(function () {
  'use strict';

  var FORMS = window.DOCUHUB_FORMS || [];
  var CATS = window.DOCUHUB_CATEGORIES || ['전체'];
  var VERIFIED = window.DOCUHUB_VERIFIED || '';

  // 요청 보내기 엔드포인트 (회원가입 없는 폼 백엔드). 주소 교체는 이 한 곳만 고치면 됩니다.
  // 요청은 구글 폼으로 전송 (submitRequest 안의 FORM_ID 참고)

  // 카테고리별 색 (칩·배지·카드 테두리에 함께 사용)
  // 분류는 글자로 구분하고, 색은 한 가지(포인트)만 쓴다 — 서식 전문 서비스처럼 정갈하게
  var THEME = {
    '전체':            { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '부동산·임대차':    { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '세무·사업자':      { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '법인·등기':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '인사·노무':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '4대보험':          { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '근로복지·산재':    { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '복지·사회서비스':  { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '보건·의료':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '병원·진료':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '보험금 청구':      { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '교육·학교':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '환경·에너지':      { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '농림·수산·식품':   { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '교통·자동차·물류': { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '관세·무역':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '특허·지식재산':    { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '문화·관광·체육':   { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '건설·설비·안전':   { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '계약·하도급':      { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '조달·국가계약':    { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '법원·채권':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '민원·증명':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '금융·은행':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '회사·영업':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '회사·기획비서':    { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '회사·경리':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '회사·서비스':      { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '민간·회사':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '자유 양식':        { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '제안서·지명원':     { fg: '#334155', bg: '#ffffff', bd: '#e5e7eb', solid: '#1e293b' },
    '프리미엄·연말 필수': { fg: '#92400e', bg: '#fffbeb', bd: '#fcd34d', solid: '#b45309' }
  };
  function theme(cat) { return THEME[cat] || THEME['전체']; }
  // 화면 아이콘 — 이모지 대신 선 아이콘 하나로 통일(부서·관공서·가이드 공용)
  var ICON_MAP = {
    '🧾':'fa-file-invoice','💰':'fa-coins','📊':'fa-chart-column','🔧':'fa-screwdriver-wrench',
    '👥':'fa-users','📨':'fa-envelope-open-text','🏠':'fa-house','⚖':'fa-scale-balanced',
    '🔒':'fa-lock','🔐':'fa-key','💸':'fa-money-bill-transfer','🩺':'fa-stethoscope',
    '🚗':'fa-car','🛒':'fa-cart-shopping','📜':'fa-scroll','🧮':'fa-calculator',
    '🔎':'fa-magnifying-glass','🛡':'fa-shield-halved','🎁':'fa-gift','🏥':'fa-hospital',
    '🪪':'fa-id-card','📱':'fa-mobile-screen','⚡':'fa-bolt','🏦':'fa-building-columns',
    '🏗':'fa-helmet-safety','🖊':'fa-pen','✍':'fa-signature','🔴':'fa-stamp','💾':'fa-box-archive',
    '🏢':'fa-building','🏛':'fa-landmark','📄':'fa-file-lines','📝':'fa-pen-to-square'
  };
  function swIcon(e) {
    var key = String(e == null ? '' : e).replace(/\uFE0F/g, '').trim();
    var cls = ICON_MAP[key] || 'fa-file-lines';
    return '<i class="fa-solid ' + cls + '" aria-hidden="true"></i>';
  }
  window.SW_ICON = swIcon;


  var SOURCES = [
    { name: '법제처 국가법령정보센터', desc: '법령 별지서식 원본 (HWP·PDF)', url: 'https://www.law.go.kr/LSW/lsBylSc.do?menuId=9&subMenuId=55&tabMenuId=261&tabMenuIdx=1&section=bylNm&outmax=60&pg=1&selSort=30asc&query=' },
    { name: '대법원 전자민원센터', desc: '법원 양식모음 (소장·지급명령 등)', url: 'https://www.scourt.go.kr/nm/minwon/doc/ProDocList.work' },
    { name: '고용노동부', desc: '표준근로계약서·표준취업규칙', url: 'https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=20250300356' },
    { name: '근로복지공단 서식자료실', desc: '산재·고용보험·임금채권·복지 융자 서식 (HWP·PDF)', url: 'https://www.comwel.or.kr/comwel/info/data/papr/papr_lst.jsp' },
    { name: '근로복지공단 퇴직연금', desc: '퇴직연금 규약·수급 서식', url: 'https://pension.comwel.or.kr' },
    { name: '공정거래위원회', desc: '업종별 표준하도급계약서', url: 'https://www.ftc.go.kr/www/selectBbsNttList.do?bordCd=202&key=203' },
    { name: '정부24', desc: '민원 안내·온라인 신청', url: 'https://www.gov.kr' },
    { name: '나라장터', desc: '전자입찰·계약 서식', url: 'https://www.g2b.go.kr' },
    { name: 'KB국민은행', desc: '서식·약관·설명서', url: 'https://obank.kbstar.com/quics?page=C040226' },
    { name: '신한은행', desc: '자료실 > 업무양식', url: 'https://www.shinhan.com/hpe/index.jsp#050505010000' },
    { name: '우리은행', desc: '필요서류·민원서식', url: 'https://spot.wooribank.com/pot/Dream?withyou=CQFNT0046' },
    { name: '하나은행', desc: '서식자료실', url: 'https://www.kebhana.com/cont/customer/customer07/customer0701/index.jsp' },
    { name: 'IBK기업은행', desc: '서식·약관·설명서', url: 'https://www.ibk.co.kr/agree/listAgree.ibk?category=ALL&clsfcd=A&pageId=CM01030100' }
  ];

  // 법정 별지서식이 없는(자유 양식) 검색어 → 대신 보여 줄 공식 서식
  var FREE_FORM_HINTS = [
    { words: ['견적서', '견적', '거래명세표', '거래명세', '청구서'], ids: ['free-quote', 'free-statement', 'goods-contract'],
      tip: '견적서·거래명세표는 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 발주처가 정산 근거를 요구하면 아래 공식 계약서·세금계산서 서식을 함께 쓰세요.' },
    { words: ['내용증명'], ids: ['free-content-cert'],
      tip: '내용증명은 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 우체국 내용증명 우편 요령도 양식 안에 담았습니다.' },
    { words: ['차용증', '차용', '금전소비대차'], ids: ['free-loan'],
      tip: '차용증은 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 금액이 크면 공증을 함께 알아보세요.' },
    { words: ['사직서', '사직', '퇴사'], ids: ['free-resignation', 'labor-contract'],
      tip: '사직서는 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 회사 규정에 정한 서식이 있으면 그쪽을 먼저 쓰세요.' },
    { words: ['재직증명서', '재직', '경력증명서'], ids: ['free-employment-cert'],
      tip: '재직증명서는 회사가 발급하는 문서라 정해진 법정 서식이 없습니다. 서식왕 자유 양식에 회사 직인을 찍어 쓰세요.' },
    { words: ['위임장', '위임'], ids: ['free-attorney', 'seal-delegate'],
      tip: '위임장은 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 금융기관·관공서는 자체 서식을 요구하는 경우가 많아요.' },
    { words: ['휴가신청서', '휴가', '연차', '반차', '병가'], ids: ['civil-leave-request', 'civil-annual-leave-status'],
      tip: '휴가신청서는 법정 서식이 없어 서식왕이 회사 관용 양식을 직접 만들었습니다. 일수는 시작일·종료일을 넣으면 자동 계산됩니다.' },
    { words: ['지출결의서', '지출', '결의서', '품의서'], ids: ['civil-expense-voucher', 'civil-purchase-approval'],
      tip: '지출결의서·품의서는 회사마다 양식이 달라 정해진 법정 서식이 없습니다. 서식왕 민간·회사 양식을 회사 규정에 맞게 고쳐 쓰세요.' },
    { words: ['회의록', '회의', '속기'], ids: ['civil-meeting-minutes'],
      tip: '회의록은 정해진 법정 서식이 없습니다. 안건·결정 사항·담당자·기한을 남기는 서식왕 양식을 쓰세요.' },
    { words: ['업무일지', '일지', '주간보고', '업무보고'], ids: ['civil-daily-work-log', 'civil-weekly-report'],
      tip: '업무일지·주간보고서는 회사 관용 양식입니다. 진행률·다음 계획을 함께 적으면 보고가 쉬워집니다.' },
    { words: ['급여명세서', '급여', '월급명세', '급여대장'], ids: ['civil-payroll-statement', 'civil-payroll-ledger'],
      tip: '급여명세서는 근로기준법상 교부 의무가 있습니다. 서식왕 민간 양식으로 지급·공제 내역을 정리하세요.' },
    { words: ['발주서', '발주', '구매요청'], ids: ['civil-purchase-order', 'civil-purchase-request'],
      tip: '발주서·구매요청서는 회사 관용 양식입니다. 수량×단가와 부가세가 자동 계산됩니다.' },
    { words: ['재고', '재고관리', '입출고'], ids: ['civil-stock-ledger', 'civil-goods-receipt'],
      tip: '재고관리대장은 회사 관용 장부입니다. 전월 재고·입고·출고를 넣으면 재고가 자동 계산됩니다.' },
    { words: ['방명록', '방문'], ids: ['civil-visitor-log'],
      tip: '방명록은 회사·시설 관용 양식입니다. 방문객 개인정보는 목적 범위에서만 쓰고 파기하세요.' },
    { words: ['시말서', '경위서', '사유서'], ids: ['civil-incident-statement', 'civil-reason-letter'],
      tip: '시말서·사유서는 법정 서식이 아닙니다. 사실과 재발 방지 대책 중심으로 적으세요.' },
    { words: ['업무인수인계', '인수인계'], ids: ['civil-handover-note'],
      tip: '업무인수인계서는 회사 관용 양식입니다. 계정 비밀번호는 문서에 적지 마세요.' },
    { words: ['퇴직금', '퇴직금계산'], ids: ['civil-severance-calc', 'law-18680675'],
      tip: '퇴직금 계산표로 예상액을 확인하고, 실제 지급 전에는 노무사 확인을 권합니다.' },
    { words: ['경조사비', '경조금', '경조'], ids: ['civil-family-event-allowance'],
      tip: '경조사비 지급신청서는 회사 규정에 따라 금액이 다릅니다. 기준표는 예시이니 회사 규정으로 고쳐 쓰세요.' },
    { words: ['사업계획서'], ids: ['free-biz-plan'],
      tip: '사업계획서는 정해진 법정 서식이 없습니다. 지원사업마다 요구 항목이 다르니 공고문의 양식을 함께 확인하세요.' },
    { words: ['근로계약', '알바', '아르바이트', '직원 채용'], ids: ['labor-contract', 'free-resignation', 'four-insure-in', 'work-rules-standard'],
      tip: '근로계약은 고용노동부가 배포하는 표준근로계약서를 쓰면 근로기준법 제17조의 필수 기재사항이 빠지지 않아요.' }
  ];

  // 첫 화면·기본 목록에서 먼저 보여 줄 서식 (실무에서 자주 찾는 순)
  var POPULAR = ['bid-apply', 'labor-contract', 'biz-reg', 'seal-delegate', 'subcontract-notice',
    'tax-invoice', 'four-insure-in', 'goods-contract', 'bid-reg-cert', 'work-rules-standard',
    'ftc-construction', 'fixed-date-house', 'vat-return', 'passport',
    'law-17973315', 'law-18161515', 'law-18044671', 'court-1670304988643-143628-hwp',
    'free-quote', 'free-statement', 'free-content-cert', 'free-attorney', 'free-resignation',
    'civil-leave-request', 'civil-expense-voucher', 'civil-meeting-minutes', 'civil-payroll-statement'];

  var state = { q: '', cat: '전체', dept: '' };
  var LAST_PLAN = null;

  var $ = function (id) { return document.getElementById(id); };

  function norm(s) {
    return String(s || '')
      .toLowerCase()
      .replace(/[\u318d\u00b7\u2027\u30fb\uff65]/g, '')
      .replace(/[\s\-_/()[\],.·•]/g, '')
      .trim();
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function kb(bytes) {
    if (!bytes) return '';
    if (bytes < 1024 * 1024) return Math.max(1, Math.round(bytes / 1024)) + 'KB';
    return (bytes / 1024 / 1024).toFixed(1) + 'MB';
  }

  function haystack(f) {
    return norm([f.name, f.agency, f.basis, f.cat, (f.kw || []).join(' '), f.note, f.source].join(' '));
  }

  function tokens(q) {
    return String(q).trim().split(/\s+/).filter(Boolean).map(norm).filter(Boolean);
  }

  // ---------- 검색 보조: 조사 떼기 · 초성 · 동의어 · 비슷한 서식 ----------
  // "사직서를" → "사직서", "근로계약은" → "근로계약" 처럼 흔한 조사만 떼어 냅니다.
  var JOSA = ['으로서', '으로써', '에서는', '에게서', '이라고', '이라는', '에서', '에게',
    '한테', '으로', '라고', '부터', '까지', '보다', '처럼', '만큼', '이나', '라도',
    '이랑', '하고', '을', '를', '이', '가', '은', '는', '의', '에', '와', '과', '로', '도', '만', '요'];
  function stripJosa(t) {
    for (var i = 0; i < JOSA.length; i++) {
      var j = JOSA[i];
      if (t.length - j.length >= 2 && t.slice(-j.length) === j) {
        // '신고' 처럼 조사가 아닌 말꼬리는 건드리지 않는다
        if (j.length === 1 && '이가은는의에도만요'.indexOf(j) !== -1 && t.length <= 3) return t;
        return t.slice(0, -j.length);
      }
    }
    return t;
  }

  // 문서 종류를 가리키는 말 — 동의어로 펼치면 결과가 너무 넓어집니다
  var GENERIC_WORDS = ['신청서', '신고서', '증명서', '계약서', '동의서', '확인서', '신청', '신고', '증명', '계약', '동의'];

  // 자주 쓰는 다른 이름 → 색인에서 찾을 말
  var SYN = {
    '근로계약': ['근로계약서', '표준근로계약서', '근로계약'],
    '알바': ['근로계약서', '근로계약', '아르바이트'],
    '아르바이트': ['근로계약서', '근로계약'],
    '사직': ['사직서', '사직원', '퇴직'],
    '퇴사': ['사직서', '퇴직'],
    '퇴직': ['퇴직금', '사직서', '퇴직'],
    '해고': ['해고', '부당해고', '근로'],
    '임금': ['임금', '체불', '급여'],
    '체불': ['체불', '임금체불'],
    '폐업': ['폐업', '휴업', '폐업신고'],
    '개업': ['개업', '사업자등록'],
    '사업자': ['사업자등록', '사업자'],
    '부가세': ['부가가치세', '부가세'],
    '부가가치세': ['부가가치세', '부가세'],
    '연말정산': ['연말정산', '소득세', '근로소득'],
    '종소세': ['종합소득세', '소득세'],
    '전세': ['임대차', '전세', '주택임대차'],
    '월세': ['임대차', '월세', '주택임대차'],
    '보증금': ['임대차', '보증금', '전세'],
    '확정일자': ['확정일자', '임대차'],
    '등기': ['등기', '등기부', '부동산'],
    '집': ['주택', '임대차', '부동산'],
    '이혼': ['이혼', '협의이혼', '가사'],
    '양육': ['양육', '친권', '후견'],
    '상속': ['상속', '유언', '상속재산'],
    '가족관계': ['가족관계', '증명서', '등록'],
    '주민등록': ['주민등록', '초본', '등본'],
    '등본': ['등본', '주민등록', '초본'],
    '초본': ['초본', '주민등록'],
    '인감': ['인감', '인감증명', '직인'],
    '도장': ['인감', '직인', '인감증명'],
    '여권': ['여권', '여권발급'],
    '운전면허': ['운전면허', '면허'],
    '차량': ['자동차', '차량', '이전등록', '말소'],
    '자동차': ['자동차', '차량', '이전등록'],
    '상표': ['상표', '상표등록'],
    '특허': ['특허', '실용신안', '디자인'],
    '실업급여': ['실업급여', '고용보험', '수급'],
    '고용보험': ['고용보험', '실업급여', '4대보험'],
    '건강보험': ['건강보험', '국민건강보험', '4대보험'],
    '출산': ['출산', '육아', '출산급여'],
    '육아': ['육아', '출산', '보육'],
    '장애': ['장애인', '장애', '복지'],
    '기초생활': ['기초생활', '수급', '복지'],
    '계약서': ['계약서', '계약'],
    '동의서': ['동의서', '동의'],
    '신고서': ['신고서', '신고'],
    '증명서': ['증명서', '증명'],
    '신청서': ['신청서', '신청'],
    '위임': ['위임장', '위임'],
    '내용증명': ['내용증명', '증명내용'],
    '차용': ['차용증', '차용'],
    '견적': ['견적서', '견적'],
    '거래명세': ['거래명세표', '거래명세서'],
    '세금계산서': ['세금계산서', '계산서'],
    '법인': ['법인', '법인설립', '법인등기'],
    '전입': ['전입', '전입신고', '주민등록'],
    '출입국': ['출입국', '체류', '외국인'],
    '진단서': ['진단서', '진단', '병원', '병원서류', '소견서'],
    '병원': ['병원', '병원서류', '진료', '진단서', '진료비'],
    '병원서류': ['병원', '병원서류', '진단서', '진료기록', '진료비', '입퇴원'],
    '진료': ['진료', '진료기록', '진료비', '병원서류', '진료확인서'],
    '실손': ['실손', '실손의료비', '보험금', '보험금청구서', '의료비'],
    '보험금': ['보험금', '보험금청구서', '실손', '청구서'],
    '입퇴원': ['입퇴원', '입원', '퇴원', '병원서류'],
    '처방전': ['처방전', '처방', '약'],
    '건강검진': ['건강검진', '검진', '건강진단'],
    '연명의료': ['연명의료', '사전연명의료의향서', '호스피스'],
    '산재': ['산재', '산업재해', '요양급여']
  };

  var CHO = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  function choseong(s) {
    var out = '';
    for (var i = 0; i < s.length; i++) {
      var code = s.charCodeAt(i);
      if (code >= 0xAC00 && code <= 0xD7A3) out += CHO[Math.floor((code - 0xAC00) / 588)];
      else if (/[a-z0-9]/.test(s.charAt(i))) out += s.charAt(i);
    }
    return out;
  }

  function bigrams(s) {
    var out = {};
    for (var i = 0; i < s.length - 1; i++) out[s.slice(i, i + 2)] = 1;
    return out;
  }
  // 문서 종류만 겹치는 것은 '비슷하다'고 보지 않습니다
  var STOP_BI = { '서식': 1, '양식': 1, '신청': 1, '청서': 1, '신고': 1, '증명': 1, '계약': 1, '서류': 1, '동의': 1, '확인': 1, '발급': 1 };

  // 질의의 두 글자 묶음이 상대 이름 안에 얼마나 들어 있는지 (0~1), 흔한 꼬리는 빼고
  function cover(a, b) {
    if (!a || !b) return 0;
    if (a === b) return 1;
    if (a.length < 2 || b.length < 2) return (a.indexOf(b) !== -1 || b.indexOf(a) !== -1) ? 0.8 : 0;
    var A = bigrams(a), B = bigrams(b), hit = 0, nA = 0;
    for (var k in A) { nA++; if (B[k] && !STOP_BI[k]) hit++; }
    return nA ? hit / nA : 0;
  }

  // 두 글자 묶음이 얼마나 겹치는지 (0~1) — 이름이 조금 달라도 비슷한 서식을 찾습니다
  function dice(a, b) {
    if (!a || !b) return 0;
    if (a === b) return 1;
    if (a.length < 2 || b.length < 2) return (a.indexOf(b) !== -1 || b.indexOf(a) !== -1) ? 0.8 : 0;
    var A = bigrams(a), B = bigrams(b), hit = 0, n = 0;
    for (var k in A) { n++; if (B[k]) hit++; }
    for (var k2 in B) if (!A[k2]) n++;
    return n ? (2 * hit) / n : 0;
  }

  function queryPlan(q) {
    var raw = String(q || '').trim();
    var compact = raw.replace(/\s+/g, '');
    var toks = tokens(raw).map(stripJosa).filter(Boolean);
    var nq = norm(raw);
    var nqS = stripJosa(nq);
    var isCho = /^[ㄱ-ㅎ]+$/.test(compact);
    var syn = {};
    toks.concat([nq, nqS]).forEach(function (t) {
      (SYN[t] || []).forEach(function (w) { syn[norm(w)] = 1; });
      // '전세보증금'처럼 동의어가 질의에 붙어 있으면 그 말도 함께 찾습니다
      // (신청서·증명서 같은 문서 종류 말은 넣지 않습니다 — 결과가 너무 넓어져요)
      Object.keys(SYN).forEach(function (k) {
        if (GENERIC_WORDS.indexOf(k) !== -1) return;
        if (k.length >= 2 && t.length > k.length && t.indexOf(k) !== -1) {
          (SYN[k] || []).forEach(function (w) { syn[norm(w)] = 1; });
        }
      });
    });
    var hint = null, hintWord = '';
    // 2026-12-28: '국제운전면허'·'국제면허'는 구체적인 이름이라 '운전면허→면허' 동의어로 넓히지 않는다
    // (넓히면 등록면허세 같은 무관한 서식까지 100여 건이 섞인다)
    if (nq.indexOf('국제운전면허') !== -1 || nq.indexOf('국제면허') !== -1) {
      delete syn['면허'];
      delete syn['운전면허'];
    }
    for (var i = 0; i < FREE_FORM_HINTS.length; i++) {
      for (var j = 0; j < FREE_FORM_HINTS[i].words.length; j++) {
        var w = norm(FREE_FORM_HINTS[i].words[j]);
        if (w && (nq.indexOf(w) !== -1 || nqS.indexOf(w) !== -1)) { hint = FREE_FORM_HINTS[i]; hintWord = w; break; }
      }
      if (hint) break;
    }
    return { raw: raw, toks: toks, nq: nq, nqS: nqS, cho: compact, isCho: isCho,
      syn: Object.keys(syn), hint: hint, hintWord: hintWord, freeBias: !!hint };
  }

  function scoreFormPlan(f, plan) {
    var name = norm(f.name);
    var hay = haystack(f);
    var score = 0;
    var nq = plan.nqS || plan.nq;

    if (name === nq) score += 1000;
    else if (name.indexOf(plan.nq) === 0 || name.indexOf(nq) === 0) score += 700;
    else if (name.indexOf(plan.nq) !== -1 || name.indexOf(nq) !== -1) score += 500;

    (f.kw || []).forEach(function (k) {
      var nk = norm(k);
      if (!nk) return;
      var nkMin = Math.max(3, Math.ceil((plan.nq || '').length * 0.6));
      if (nk === plan.nq) score += 320;
      else if (plan.nq && nk.indexOf(plan.nq) !== -1) score += 220;
      else if (plan.nq && plan.nq.indexOf(nk) !== -1 && nk.length >= nkMin) score += 160;
    });

    // 동의어 — '근로계약'으로 '표준근로계약서'를, '사직'으로 '사직서'를 찾습니다
    plan.syn.forEach(function (w) {
      if (!w || w.length < 2) return;
      if (name.indexOf(w) !== -1) score += w.length >= 3 ? 150 : 90;
      else if (hay.indexOf(w) !== -1 && w.length >= 3) score += 70;
    });

    // 초성 — 'ㅅㅈㅅ' → 사직서
    if (plan.isCho) {
      var cn = choseong(name);
      if (cn.indexOf(plan.cho) === 0) score += 340;
      else if (cn.indexOf(plan.cho) !== -1) score += 260;
    }

    if (!score && plan.nq) {
      if (norm(f.basis).indexOf(plan.nq) !== -1) score += 120;
      if (norm(f.agency).indexOf(plan.nq) !== -1) score += 110;
    }

    if (plan.toks.length > 1) {
      var all = plan.toks.every(function (t) { return hay.indexOf(t) !== -1 || (SYN[t] || []).some(function (w) { return hay.indexOf(norm(w)) !== -1; }); });
      if (!all) return -1;
      score += 60;
    } else if (plan.nq && score === 0) {
      return -1;
    }
    if (plan.freeBias && (f.type === 'free' || f.type === 'premium')) score += 40;
    return score;
  }

  function scoreForm(f, toks, q) {
    var name = norm(f.name);
    var nq = norm(q);
    var score = 0;
    if (name === nq) score += 1000;
    else if (name.indexOf(nq) === 0) score += 700;
    else if (name.indexOf(nq) !== -1) score += 500;

    (f.kw || []).forEach(function (k) {
      var nk = norm(k);
      if (!nk) return;
      if (nk === nq) score += 320;
      else if (nq && nk.indexOf(nq) !== -1) score += 220;
      else if (nq && nq.indexOf(nk) !== -1 && nk.length >= 2) score += 160;
    });

    if (!score && nq) {
      if (norm(f.basis).indexOf(nq) !== -1) score += 120;
      if (norm(f.agency).indexOf(nq) !== -1) score += 110;
    }

    if (toks.length > 1) {
      var hay = haystack(f);
      var all = toks.every(function (t) { return hay.indexOf(t) !== -1; });
      if (!all) return -1;
      score += 60;
    } else if (nq && score === 0) {
      return -1;
    }
    return score;
  }

  function filtered() {
    var q = state.q.trim();
    var pool = FORMS.filter(function (f) {
      return state.cat === '전체' || f.cat === state.cat;
    });
    if (!q) {
      var order = {};
      CATS.forEach(function (c, i) { order[c] = i; });
      var rank = {};
      POPULAR.forEach(function (id, i) { rank[id] = i; });
      var rk = function (f) { return rank[f.id] == null ? 900 : rank[f.id]; };
      return pool.slice().sort(function (a, b) {
        return (rk(a) - rk(b)) || (order[a.cat] - order[b.cat]) || a.name.localeCompare(b.name, 'ko');
      });
    }
    var plan = queryPlan(q);
    LAST_PLAN = plan;
    return pool
      .map(function (f) { return { f: f, s: scoreFormPlan(f, plan) }; })
      .filter(function (x) { return x.s >= 0; })
      .sort(function (a, b) { return b.s - a.s || a.f.name.localeCompare(b.f.name, 'ko'); })
      .map(function (x) { return x.f; });
  }

  // ---------- 렌더 ----------
  function renderChips() {
    // 2026-12-28 메인 단순화 — 인기 검색 태그 6개를 앞에 두고, 나머지는 옆으로 스크롤
    var chips = [
      { label: '임대차 신고', q: '임대차' },
      { label: '근로계약서', q: '근로계약서' },
      { label: '내용증명', q: '내용증명' },
      { label: '퇴직금', q: '퇴직' },
      { label: '지급명령', q: '지급명령' },
      { label: '차용증', q: '차용증' },
      { label: '사업자등록', q: '사업자등록' },
      { label: '부가가치세', q: '부가가치세' },
      { label: '4대보험', q: '4대보험' },
      { label: '정관', q: '정관' },
      { label: '견적서', q: '견적서' },
      { label: '대지급금', q: '대지급금' },
      { label: '하도급', q: '하도급' },
      { label: '상표출원', q: '상표등록출원' },
      { label: '장애인 등록', q: '장애인 등록' },
      { label: '예방접종증명', q: '예방접종' },
      { label: '검정고시', q: '검정고시' }
    ];
    $('quick-chips').innerHTML = chips.map(function (c) {
      return '<button type="button" data-q="' + escapeHtml(c.q) + '" class="chip shrink-0 whitespace-nowrap px-3.5 py-1.5 rounded-full text-[11.5px] sm:text-xs font-semibold">' +
        escapeHtml(c.label) + '</button>';
    }).join('');
    Array.prototype.forEach.call($('quick-chips').querySelectorAll('.chip'), function (b) {
      b.addEventListener('click', function () { setQuery(b.getAttribute('data-q')); });
    });
  }

  // ---------- 💬 상황별 말풍선 검색 (사람 말로 1초 찾기) ----------
  var SITUATIONS = [
    { label: '보증금 안 줄 때', q: '임대차' },
    { label: '알바·퇴사할 때', q: '알바' },
    { label: '돈 떼였을 때', guide: 'payment-order' },
    { label: '해외 운전할 때', guide: 'intl-license' },
    { label: '가게 처음 열 때', guide: 'sole-prop' },
    { label: '가족에게 재산 줄 때', q: '증여' },
    { label: '아프고 쉬어야 할 때', q: '병가' },
    { label: '차 사고 났을 때', q: '교통사고' },
    { label: '월급 못 받았을 때', guide: 'unpaid-wages' },
    { label: '이사 갈 때', guide: 'move-house' },
    { label: '폐업할 때', guide: 'close-business' },
    { label: '상표 내고 싶을 때', guide: 'trademark' }
  ];
  function guideTitleOf(id) {
    var list = (window.SEOGUIDE && window.SEOGUIDE.data) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i].title;
    return '';
  }
  function renderSituationChips() {
    var box = $('situation-chips');
    if (!box) return;
    box.innerHTML = '<span class="bubble-lead shrink-0" aria-hidden="true">💬 이런 상황일 때</span>' +
      SITUATIONS.map(function (c, i) {
        return '<button type="button" data-sit="' + i + '" class="bubble-chip">' + escapeHtml(c.label) + '</button>';
      }).join('');
    Array.prototype.forEach.call(box.querySelectorAll('[data-sit]'), function (b) {
      b.addEventListener('click', function () {
        var c = SITUATIONS[Number(b.getAttribute('data-sit'))];
        if (!c) return;
        if (c.guide && window.SEOGUIDE) {
          window.SEOGUIDE.open(c.guide, '');
          showSearchToast('', 0, '✅ 「' + (guideTitleOf(c.guide) || c.label) + '」 가이드를 열었어요');
          return;
        }
        var input = $('search-input');
        if (!input) return;
        input.value = c.q;
        $('clear-btn').classList.remove('hidden');
        window.runSearchNow();
      });
    });
  }

  function renderTabs() {
    var counts = {};
    FORMS.forEach(function (f) { counts[f.cat] = (counts[f.cat] || 0) + 1; });
    $('category-tabs').innerHTML = CATS.map(function (c) {
      var n = c === '전체' ? FORMS.length : (counts[c] || 0);
      if (!n && c !== '전체') return '';
      var t = theme(c);
      var active = state.cat === c;
      var style = active
        ? 'background:linear-gradient(180deg,#24324d 0%,#0f172a 100%);color:#f7edcf;border-color:#d4af37'
        : 'background:#ffffff;color:#475569;border-color:#e8e2d5';
      return '<button type="button" role="tab" aria-selected="' + active + '" data-cat="' + escapeHtml(c) + '" ' +
        'class="shrink-0 px-3 sm:px-3.5 py-1.5 sm:py-2 rounded-full text-[11.5px] sm:text-[12.5px] font-semibold border transition active:scale-95" ' +
        'style="' + style + '">' + escapeHtml(c) +
        ' <span style="opacity:.7;font-weight:700;font-size:.9em">' + n.toLocaleString('ko-KR') + '</span></button>';
    }).join('');
    Array.prototype.forEach.call($('category-tabs').querySelectorAll('.tab, [data-cat]'), function (b) {
      b.addEventListener('click', function () {
        state.cat = b.getAttribute('data-cat');
        state.q = '';
        var input = $('search-input');
        if (input && input.value) { input.value = ''; }
        var clear = $('clear-btn');
        if (clear) clear.classList.add('hidden');
        state.dept = '';
        renderTabs();
        render();
        renderDeptMode();
      });
    });
    var dtab = $('category-tabs').querySelector('[data-dept-tab]');
    if (dtab) {
      dtab.addEventListener('click', function () { enterDept(state.dept || ''); });
    }
  }

  var FILE_STYLE = {
    pdf: { cls: 'btn-coral', icon: 'fa-file-pdf', label: 'PDF 바로 보기' },
    hwp: { cls: '', icon: 'fa-file-lines', label: 'HWP 편집', bg: '#059669' },
    xlsx: { cls: '', icon: 'fa-file-excel', label: '엑셀', bg: '#f59e0b', fg: '#422006' },
    docx: { cls: '', icon: 'fa-file-word', label: 'DOCX', bg: '#243043' },
    pptx: { cls: '', icon: 'fa-file-powerpoint', label: 'PPTX', bg: '#0f172a', fg: '#ffffff' }
  };

  function fileBtn(fmt, form) {
    var st = FILE_STYLE[fmt.type] || FILE_STYLE.hwp;
    var url = String(fmt.url || '');
    var isLocal = url.indexOf('http') !== 0;
    var attrs = isLocal
      ? ' download="' + escapeHtml(fmt.filename || '') + '"'
      : ' target="_blank" rel="noopener"';
    var title = (fmt.filename ? fmt.filename + ' 내려받기' : '원본 내려받기');
    if (fmt.type === 'xlsx' && form && form.type === 'premium') {
      title = '자동계산 프로그램 내려받기 — 노란 칸만 채우면 계산됩니다';
    } else if (fmt.type === 'docx' && form && form.type === 'premium') {
      title = '문서 내려받기 — 예시 값과 ○○를 우리 회사 것으로 바꿔 쓰세요';
    } else if (fmt.type === 'xlsx') title = (fmt.label && fmt.label.indexOf('참고') >= 0
      ? '엑셀 참고본 내려받기 — 서체·여백이 원본과 다릅니다. 제출은 HWP·PDF 원본'
      : '엑셀 편집본 내려받기 — 표 구조를 그대로 옮겼습니다. 제출은 HWP·PDF 원본');
    var style = st.cls ? '' : 'background:' + st.bg + ';color:' + (st.fg || '#fff') + ';';
    return '<a href="' + escapeHtml(url) + '"' + attrs + ' style="' + style + '" data-sw-dl="' + escapeHtml(fmt.type || '') + '"' +
      ' class="inline-flex items-center gap-1.5 px-3 py-2 rounded-md ' + st.cls + ' text-[11.5px] sm:text-xs font-semibold shadow-sm transition active:scale-95" title="' + escapeHtml(title) + '">' +
      '<i class="fa-solid ' + st.icon + ' text-[10px]"></i>' + escapeHtml(fmt.label || st.label) +
      (fmt.size ? '<span style="opacity:.72" class="font-bold">' + kb(fmt.size) + '</span>' : '') + '</a>';
  }

  // ---------- 서식 요청 → 요청 게시판(requests.html) ----------
  // 2026-12-15: 구글 폼으로 보내던 요청을 앱 안 공개 게시판으로 옮겼다.
  //   · 게시판이 Firestore form_requests 에 기록하고, 서식팀이 검토해 status 를 바꾼다.
  //   · 아래 REQ/modal/submitRequest 코드는 이전 구글 폼 경로(버튼에서 떼어 냄) — 기록용으로 남긴다.
  var REQ = { open: false, form: null, kind: 'free' };

  // 게시판 주소 만들기 (요청 내용을 미리 채워 넘긴다)
  function boardUrl(params) {
    var parts = [];
    Object.keys(params || {}).forEach(function (k) {
      var v = params[k];
      if (v == null || v === '') return;
      parts.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    });
    return 'requests.html' + (parts.length ? '?' + parts.join('&') : '');
  }

  function requestKindLabel(kind) {
    if (kind === 'excel') return '엑셀판 요청';
    if (kind === 'new') return '새 서식 요청';
    return '양식 수정 요청';
  }

  function openRequest(id, kind) {
    var f = idOf(id);
    if (!f) return;
    // 게시판에서 이 서식 이름·종류를 미리 채워 연다
    var k = kind || (f.type === 'free' ? 'free' : 'excel');
    location.href = boardUrl({ title: f.name, kind: k, formid: f.id, formname: f.name });
  }
  window.openRequest = openRequest;

  function closeRequest() {
    REQ.open = false;
    $('request-modal').classList.add('hidden');
    document.body.style.overflow = '';
  }
  window.closeRequest = closeRequest;

  // 검색 결과가 없을 때 — 검색어를 그대로 요청서에 채워 한 번에 보냅니다.
  function openNewRequest(query) {
    var q = String(query == null ? (state.q || state.cat) : query).trim();
    // 검색어를 그대로 채워 게시판으로 넘긴다 (게시판이 요청을 받는다)
    location.href = boardUrl({ title: q, kind: 'new' });
  }
  window.openNewRequest = openNewRequest;

  function submitRequest() {
    var f = REQ.form;
    var isNew = REQ.kind === 'new';
    var body = $('req-body').value.trim();
    var status = $('req-status');
    var name = ($('req-name').value || '').trim();
    if (isNew) {
      if (name.length < 2) {
        status.textContent = '찾는 서식 이름을 한 줄만 적어 주세요.';
        status.className = 'req-status req-warn';
        status.classList.remove('hidden');
        $('req-name').focus();
        return;
      }
    } else if (!f) {
      return;
    } else if (body.length < 2) {
      status.textContent = '어떤 부분을 바꾸고 싶은지 한 줄만 적어 주세요.';
      status.className = 'req-status req-warn';
      status.classList.remove('hidden');
      $('req-body').focus();
      return;
    }
    $('req-submit').disabled = true;
    $('req-submit').textContent = '보내는 중…';
    status.classList.add('hidden');
    // 구글 폼으로 직접 전송 (formResponse, 숨은 iframe — 이메일 주소 노출 없음)
    var FORM_ID = '1FAIpQLScm5oio8o4_rhwkGyfZdew3wT3fOD7hlG0ToZs30FjdKzkAaw';
    var iframeName = 'req-hidden-frame';
    var ifr = document.createElement('iframe');
    ifr.name = iframeName; ifr.style.display = 'none';
    document.body.appendChild(ifr);
    var gform = document.createElement('form');
    gform.method = 'POST';
    gform.action = 'https://docs.google.com/forms/d/e/' + FORM_ID + '/formResponse';
    gform.target = iframeName;
    function addField(n, v) { var i = document.createElement('input'); i.type = 'hidden'; i.name = n; i.value = v; gform.appendChild(i); }
    addField('entry.1394172312', '[' + requestKindLabel(REQ.kind) + '] ' + (isNew ? name : f.name));
    addField('entry.1532672843', body || (isNew ? ('검색어: ' + (REQ.query || name) + ' — 색인에 없던 서식이에요') : ''));
    document.body.appendChild(gform);
    gform.submit();
    setTimeout(function () {
      try { document.body.removeChild(gform); document.body.removeChild(ifr); } catch (e) {}
      status.innerHTML = '<i class="fa-solid fa-circle-check mr-1"></i>요청이 서식왕 팀에게 전달됐어요. ' +
        (isNew ? '찾아서 올리면 앱에서 알려 드릴게요.' : '반영되면 앱에서 알려 드릴게요.');
      status.className = 'req-status req-ok';
      status.classList.remove('hidden');
      $('req-body').value = '';
      $('req-submit').textContent = '보냈어요';
      if (isNew) $('req-submit').disabled = true;
      // 보낸 요청을 '내 요청'에 남긴다(로그인했으면 계정에도)
      try {
        logRequest(isNew ? name : ((f && f.name) || name || '서식 요청'),
          requestKindLabel(REQ.kind), body || (isNew ? ('검색어: ' + (REQ.query || name)) : ''));
      } catch (e) { }
    }, 1200);
  }
  window.submitRequest = submitRequest;

  /* ── 내 요청 기록 + 구글 로그인(선택) ────────────────────────────────
     보낸 요청을 이 기기에 남기고, 로그인하면 계정과 기기 사이에 잇는다.
     로그인하지 않아도 지금처럼 요청만 보내고 끝난다. */
  var REQ_LOG_KEY = 'seosikwang_requests_v1';
  var REQ_COL = 'requests';

  function loadReqLog() {
    try { var a = JSON.parse(localStorage.getItem(REQ_LOG_KEY) || '[]'); return Array.isArray(a) ? a : []; }
    catch (e) { return []; }
  }
  function saveReqLog(a) {
    try { localStorage.setItem(REQ_LOG_KEY, JSON.stringify(a.slice(0, 200))); } catch (e) { }
  }
  function reqCountPaint() {
    var n = loadReqLog().length;
    var el = document.getElementById('reqCount');
    if (!el) return n;
    el.textContent = n > 99 ? '99+' : String(n);
    el.style.display = n ? '' : 'none';
    return n;
  }
  function reqDateText(ms) {
    try {
      var d = new Date(ms);
      return (d.getMonth() + 1) + '.' + d.getDate() + ' ' + ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
    } catch (e) { return ''; }
  }
  function logRequest(title, kind, body) {
    var id = 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    var item = { id: id, title: title, kind: kind || '', body: body || '', at: Date.now() };
    var list = loadReqLog();
    list.unshift(item);
    saveReqLog(list);
    reqCountPaint();
    try { if (window.PKL && window.PKL.user()) window.PKL.put(REQ_COL, id, item); } catch (e) { }
  }
  function openMyRequests() {
    // 게시판의 '내 요청' 탭이 이 기기 기록까지 대신한다
    location.href = 'requests.html#mine';
    return;
  }
  window.openMyRequests = openMyRequests;

  function mergeReqFromCloud() {
    try { if (!window.PKL || !window.PKL.user()) return; } catch (e) { return; }
    window.PKL.pull(REQ_COL).then(function (remote) {
      var list = loadReqLog();
      var have = {};
      list.forEach(function (x) { have[x.id] = true; });
      var added = 0;
      Object.keys(remote).forEach(function (id) {
        var d = remote[id] || {};
        if (!have[id]) { d.id = id; list.push(d); added += 1; }
      });
      var push = list.filter(function (x) { return !remote[x.id]; })
        .map(function (x) { return { id: x.id, data: x }; });
      if (added) {
        list.sort(function (a, b) { return (b.at || 0) - (a.at || 0); });
        saveReqLog(list);
        reqCountPaint();
        shareToast('계정의 요청 ' + added + '건을 이 기기에 담았어요');
      }
      if (push.length) window.PKL.putMany(REQ_COL, push);
    }).catch(function () { });
  }

  function requestBtn(f, kind) {
    var excel = kind === 'excel';
    // 자유·민간 양식은 창을 띄우지 않고 [바로 다시 만들기] — 누르면 새 문서 초안이 바로 나온다.
    // (프리미엄 자동계산 양식은 계산 구조가 달라 기존 요청 흐름을 그대로 둔다)
    if (!excel && window.REMAKE && f.type !== 'premium') {
      return '<button type="button" data-remake="' + escapeHtml(f.id) + '"' +
        ' style="background:#eef2ff;border-color:#c7d2fe;color:#3730a3"' +
        ' class="w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-md border text-[11px] font-semibold transition hover:brightness-[.98] active:scale-[.99]"' +
        ' title="고르는 창 없이 바로 새 문서를 만들어 드립니다">' +
        '<i class="fa-solid fa-wand-magic-sparkles text-[10px]"></i>바로 다시 만들기</button>';
    }
    var label = excel ? '엑셀판 요청' : '이 양식 다시 만들기 요청';
    var icon = excel ? 'fa-file-excel' : 'fa-pen-to-square';
    var style = excel
      ? 'background:#f8fafc;border-color:#e5e7eb;color:#92400e'
      : 'background:#fff1f2;border-color:#fecdd3;color:#be123c';
    return '<button type="button" onclick="openRequest(\'' + escapeHtml(f.id) + '\', \'' + (excel ? 'excel' : 'free') + '\')"' +
      ' style="' + style + '" class="w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-md border text-[11px] font-semibold transition hover:brightness-[.98] active:scale-[.99]">' +
      '<i class="fa-solid ' + icon + ' text-[10px]"></i>' + label + '</button>';
  }

  // ---------- 카톡 공유 (서식 링크 · 앱) ----------
  // 급똥·산타박스와 같은 카카오 앱 키/웹 도메인(kiyoung762-design.github.io)을 쓴다.
  // 1) Kakao.Share 피드 카드 → 2) OS 공유 시트(navigator.share) → 3) 클립보드 복사 순으로 내려간다.
  var KAKAO_KEY = '560058eeac56bf51018986bbd66d431c';
  var KAKAO_SDK = 'https://t1.kakaocdn.net/kakao_js_sdk/2.7.4/kakao.min.js';
  var IOS_HINT = '아이폰은 사파리로 열어 주세요';

  // 앱 폴더 주소(끝에 /) — 공유 링크의 기준
  function appUrl() {
    try { return location.href.split('#')[0].split('?')[0].replace(/[^/]*$/, ''); }
    catch (e) { return './'; }
  }

  var kakaoSdkPromise = null;
  function initKakaoShare() {
    try {
      if (!window.Kakao || typeof window.Kakao.init !== 'function') return false;
      if (!window.Kakao.Share) { try { window.Kakao.init(KAKAO_KEY); } catch (e) {} }
      return !!(window.Kakao.Share && window.Kakao.isInitialized && window.Kakao.isInitialized());
    } catch (e) {
      return false;
    }
  }
  function ensureKakaoSdk() {
    if (initKakaoShare()) return Promise.resolve(true);
    if (kakaoSdkPromise) return kakaoSdkPromise;
    kakaoSdkPromise = new Promise(function (resolve) {
      var s = document.createElement('script');
      s.src = KAKAO_SDK;
      s.async = true;
      s.onload = function () { resolve(initKakaoShare()); };
      s.onerror = function () { resolve(false); };
      document.head.appendChild(s);
    });
    return kakaoSdkPromise;
  }

  function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(text); return true; }
    } catch (e) {}
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }

  var shareToastTimer = null;
  function shareToast(msg) {
    var t = $('share-toast');
    if (t) {
      t.textContent = msg;
      t.classList.remove('hidden');
      clearTimeout(shareToastTimer);
      shareToastTimer = setTimeout(function () { t.classList.add('hidden'); }, 2200);
      return;
    }
    console.log('[서식왕] ' + msg);
  }

  /* 검색 완료 토스트 — 엔터·찾기 버튼으로 명시적으로 검색했을 때만 잠깐 띄운다 */
  var searchToastTimer = null;
  function showSearchToast(q, n, customText) {
    var t = $('search-toast');
    if (!t) return;
    t.textContent = customText ? customText : (n > 0
      ? '✅ 「' + q + '」 검색되었습니다 (' + n.toLocaleString('ko-KR') + '건)'
      : '「' + q + '」 검색 결과가 없습니다');
    t.classList.remove('on');
    void t.offsetWidth;
    t.classList.add('on');
    clearTimeout(searchToastTimer);
    searchToastTimer = setTimeout(function () { t.classList.remove('on'); }, 2500);
  }

  function copyFallbackShare(payload) {
    if (copyText(payload.text)) { shareToast('공유 문구를 복사했어요. 카카오톡에 붙여넣어 보내세요.'); return true; }
    shareToast('공유 링크: ' + payload.url);
    return false;
  }

  // 3단 폴백으로 보낸다. true 면 '보낼 길을 찾았다'는 뜻.
  function sendShare(payload) {
    return ensureKakaoSdk().then(function (ready) {
      if (ready) {
        try {
          window.Kakao.Share.sendDefault({
            objectType: 'feed',
            content: {
              title: payload.title,
              description: payload.description,
              imageUrl: payload.imageUrl,
              link: payload.link
            },
            buttons: [{ title: payload.buttonText, link: payload.link }]
          });
          shareToast('카카오톡으로 보냅니다.');
          return true;
        } catch (e) {}
      }
      if (navigator.share) {
        return navigator.share({ title: payload.title, text: payload.text, url: payload.url })
          .then(function () { return true; })
          .catch(function (e) {
            if (e && e.name === 'AbortError') return true; // 사용자가 공유를 닫음
            return copyFallbackShare(payload);
          });
      }
      return copyFallbackShare(payload);
    });
  }

  function clip(s, n) {
    var v = String(s == null ? '' : s).trim();
    return v.length > n ? v.slice(0, n - 1) + '…' : v;
  }

  // 카드의 서식 하나를 친구에게 보낸다 — 받는 사람은 그 서식이 바로 보이는 서식왕으로 들어온다
  function shareForm(id) {
    var f = idOf(id);
    if (!f) return false;
    var url = appUrl() + '?id=' + encodeURIComponent(f.id);
    var title = clip('[서식왕] ' + f.name, 90);
    var bits = [];
    if (f.type === 'free') bits.push('자유 양식 · 참고용');
    if (f.type === 'civil') bits.push('민간·회사 양식 · 참고용');
    if (f.type === 'premium') bits.push('프리미엄 자동계산 · 직접 제작');
    if (f.type === 'pptx') bits.push('파워포인트(PPTX) 양식 · 직접 제작');
    if (f.basis) bits.push(clip(f.basis, 60));
    if (f.agency) bits.push(clip(f.agency, 30));
    bits.push(IOS_HINT);
    var description = bits.filter(Boolean).join(' · ');
    var first = (f.formats || [])[0];
    var text = [title, description, url]
      .concat(first && first.url ? ['파일: ' + first.url] : [])
      .join('\n');
    return sendShare({
      title: title,
      description: description,
      imageUrl: appUrl() + 'icons/icon-512.png',
      link: { mobileWebUrl: url, webUrl: url },
      url: url,
      buttonText: '서식왕에서 열기',
      text: text
    });
  }
  window.shareForm = shareForm;

  // 앱 자체를 알린다 — 아이폰 설치 동선(카톡 공유 → 카톡에서 열기 → 사파리로 열기)의 첫 단추
  function shareApp() {
    var url = appUrl();
    var title = '서식왕 — 원서식을 한 곳에서';
    var description = '법정 서식은 기관이 배포한 원본 그대로 연결해 드려요. ' + IOS_HINT;
    return sendShare({
      title: title,
      description: description,
      imageUrl: appUrl() + 'icons/icon-512.png',
      link: { mobileWebUrl: url, webUrl: url },
      url: url,
      buttonText: '서식왕 열기',
      text: [title, description, url].join('\n')
    });
  }
  window.shareApp = shareApp;

  function shareBtn(f) {
    return '<button type="button" onclick="shareForm(\'' + escapeHtml(f.id) + '\')" title="이 서식을 카카오톡으로 공유" ' +
      'class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-md bg-[#f8fafc] hover:bg-[#fffbeb] text-[#92400e] border border-[#e5e7eb] text-[11px] font-semibold transition active:scale-95">' +
      '<i class="fa-solid fa-share-nodes text-[10px]"></i>공유</button>';
  }

  // ---------- 🙋 선배 경리 한 줄 팁 (자세히·미리보기 상단 말풍선) ----------
  // 거짓 법령 단정 없이, 실무에서 바로 챙길 한 줄만. 서식 이름 → 분야 순서로 매칭한다(총 25종).
  var SENIOR_TIPS = [
    { re: /국제운전면허|국제면허/, tip: '반명함 말고 여권용 사진(3.5×4.5cm)만 돼요!' },
    { re: /내용증명/, tip: '3통 출력해서 우체국에 가져가야 1통씩 보관·발송돼요' },
    { re: /지급명령/, tip: '상대 주소를 모르면 지급명령이 어려워요 — 주민등록상 주소를 먼저 확인해 보세요' },
    { re: /차용증|대여금청구/, tip: '원금·이자·갚을 날을 숫자로 적고, 송금 내역을 함께 남겨 두면 든든해요' },
    { re: /확정일자|주택임대차|임대차.*(신고|해제|변경)|전입신고/, tip: '계약서 원본에 주소·주민등록번호가 빠짐없이 적혀 있어야 접수가 수월해요' },
    { re: /근로계약서|근로계약/, tip: '시급·근무시간·휴일을 숫자로 꼭 적어 주세요 — 빠지면 나중에 다툼이 생겨요' },
    { re: /부가가치세|부가세|종합소득세|연말정산|소득세/, tip: '홈택스의 매출·매입·영수증 자료와 한 번 대조하면 빠진 계산서를 찾기 쉬워요' },
    { re: /사직서|사직원|퇴사|퇴직금|퇴직자/, tip: '퇴사 사실을 문자로 한 번 남겨 두면 나중에 증빙이 돼요' },
    { re: /4대보험|자격상실|자격취득|건강보험.*신고|국민연금.*신고/, tip: '입사일·퇴사일과 신고서의 취득일·상실일을 한 번 더 맞춰 보세요' },
    { re: /법인.*(설립|등기)|등기.*신청서|대표이사.*변경|본점.*이전|임원.*변경/, tip: '법인 이름·본점 주소·대표자 이름은 등기사항증명서와 한 글자도 다르지 않게!' },
    { re: /상표|특허|실용신안|디자인.*등록/, tip: '출원 전에 KIPRIS에서 비슷한 상표·특허가 있는지 먼저 찾아보세요' },
    { re: /사고.*합의|교통사고|차량.*사고|자동차.*사고/, tip: '쌍방 이름·연락처·차량번호·합의금을 모두 적고 서명까지 받아 두세요' },
    { re: /자동차.*(이전|등록|말소)|중고차|자동차세/, tip: '매매계약서와 열쇠·서류를 넘길 때 영수증을 한 장 받아 두면 안전해요' },
    { re: /진단서|소견서|의무기록|진료확인|입퇴원/, tip: '어디에 낼 용도인지 말하고, 몇 통 필요한지 미리 말해 두면 한 번에 받아요' },
    { re: /실손|보험금|진료비.*(청구|영수증)/, tip: '영수증·세부내역서·진단서를 한 번에 사진으로 남겨 두면 청구가 빨라요' },
    { re: /산업재해|산재|재해조사|요양급여/, tip: '다친 날짜·시간·장소와 목격자를 적어 두면 처리에 도움이 돼요' },
    { re: /입찰|조달|하도급|건설|안전|공사|착공|준공|안전보건/, tip: '공고문·현장 서류는 마감 시간과 이름·날짜·서명을 먼저 확인하면 헛수고를 줄여요' },
    { re: /위임장|동의서|확인서/, tip: '위임하는 사람의 서명이나 인장을 빠뜨리지 말고, 위임 범위를 구체적으로 적어 주세요' },
    { re: /견적서|거래명세|세금계산서|급여명세|지출결의|매출.*표|정산서|대금청구서/, tip: '거래처 상호·사업자번호·대표자명을 사업자등록증과 똑같이 맞추면 정산이 편해요' },
    { re: /회의록|업무보고|기안|공문|품의서|보고서|휴가|연차|반차|조퇴|출장/, tip: '날짜·담당자·기한을 숫자로 적고, 결재선과 대신할 사람을 먼저 확인하면 처리가 빨라요' },
    { re: /계약서|합의서/, tip: '금액은 아라비아 숫자 옆에 한글로도 적으면 깔끔해요' }
  ];
  var SENIOR_TIPS_CAT = [
    { cat: /^세무·사업자$/, tip: '사업자번호·발급일 한 번 더 맞춰 보면 반려 확 줄어요' },
    { cat: /^법원·채권$/, tip: '사건번호·당사자 이름·주민번호 오타가 반려 1순위예요' },
    { cat: /^민원·증명$/, tip: '서명 vs 도장, 신분증 지참 여부는 제출처에 꼭 한 번 확인!' }
  ];
  var SENIOR_TIP_DEFAULT = '제출처·마감일·서명 칸을 먼저 확인하고, 금액과 날짜는 숫자로 적어 두세요';
  function seniorTip(f) {
    if (!f) return '';
    if (f.__swTip) return f.__swTip;
    var name = String(f.name || '');
    var cat = String(f.cat || '');
    var hay = name + ' ' + cat;
    var tip = '', i;
    for (i = 0; i < SENIOR_TIPS.length; i++) {
      if (SENIOR_TIPS[i].re.test(hay)) { tip = SENIOR_TIPS[i].tip; break; }
    }
    if (!tip) {
      for (i = 0; i < SENIOR_TIPS_CAT.length; i++) {
        if (SENIOR_TIPS_CAT[i].cat.test(cat)) { tip = SENIOR_TIPS_CAT[i].tip; break; }
      }
    }
    if (!tip && /(신청서|신고서|확인서)$/.test(name)) tip = '서명 vs 도장, 신분증 지참 여부는 제출처에 꼭 한 번 확인!';
    if (!tip) tip = SENIOR_TIP_DEFAULT;
    try { f.__swTip = tip; } catch (e) {}
    return tip;
  }

  function card(f, idx) {
    var useStag = typeof idx === 'number' && idx >= 0;
    var stagStyle = useStag ? '--d:' + (Math.min(idx, 7) * 30) + 'ms;' : '';
    var isPremium = f.type === 'premium';
    var isFree = f.type === 'free' || f.type === 'civil' || f.type === 'pptx' || isPremium;
    var t = theme(f.cat);
    var fmts = (f.formats || []).slice();
    var order = { pptx: 0, pdf: 1, hwp: 2, xlsx: 3, docx: 4 };
    var sorted = fmts.slice().sort(function (a, b) {
      return (order[a.type] == null ? 9 : order[a.type]) - (order[b.type] == null ? 9 : order[b.type]);
    });
    function pick(type) {
      for (var i = 0; i < fmts.length; i++) if (fmts[i].type === type) return fmts[i];
      return null;
    }
    var pdf = pick('pdf'), hwp = pick('hwp'), xlsx = pick('xlsx'), docx = pick('docx');
    var pptx = pick('pptx');
    var hasHwp = !!hwp, hasXlsx = !!xlsx;

    // 카드에 드러나는 행동은 두 개뿐 — 미리보기(창으로 보기)와 다운로드(고쳐 쓸 원본 파일).
    // 형식 선택·원본 페이지·공유·요청은 '자세히'를 열면 나옵니다.
    var pv = previewPlan(f);
    var previewHref = pv.kind === 'page' ? pv.url : '';
    var previewLabel = pv.label || '원본 보기';
    var previewIcon = pv.icon || 'fa-arrow-up-right-from-square';
    var dlFmt = isFree ? (pptx || xlsx || docx || pdf || hwp) : (hwp || pdf || xlsx || docx);
    var dlExternal = dlFmt ? String(dlFmt.url || '').indexOf('http') === 0 : false;
    var dlTitle = dlFmt ? ((dlFmt.label || String(dlFmt.type || '').toUpperCase()) + ' 내려받기') : '';

    var pageLabel = f.pageLabel || (f.type === 'bank' ? '서식함 열기' : '원본 페이지');
    var pageBtn = f.page
      ? '<a href="' + escapeHtml(f.page) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-md bg-white hover:bg-[#f8fafc] text-[#475569] border border-[#e5e7eb] text-[11px] font-bold transition">' +
        '<i class="fa-solid fa-arrow-up-right-from-square text-[9px] text-[#94a3b8]"></i>' + escapeHtml(pageLabel) + '</a>'
      : '';

    var head = isPremium
      ? '<span class="badge-cat inline-flex items-center gap-1 px-2.5 py-1 rounded text-[10px] font-semibold" style="background:#fffbeb;color:#92400e;border:1px solid #fcd34d">' +
        '<i class="fa-solid fa-gem text-[9px] text-[#ca8a04]"></i>프리미엄</span>'
      : isFree
      ? '<span class="badge-cat inline-flex items-center gap-1 px-2.5 py-1 rounded text-[10px] font-semibold" style="background:#f8fafc;color:#475569;border:1px solid #e5e7eb">' +
        '<i class="fa-solid ' + (f.type === 'pptx' ? 'fa-file-powerpoint' : 'fa-file-lines') + ' text-[9px] text-[#94a3b8]"></i>' + (f.type === 'pptx' ? 'PPTX 양식' : f.type === 'civil' ? '민간·회사' : '자유 양식') + '</span>'
      : '<span class="badge-cat inline-flex items-center gap-1 px-2.5 py-1 rounded text-[10px] font-semibold" style="background:#ffffff;color:#475569;border:1px solid #e5e7eb">' +
        '<i class="fa-solid fa-circle text-[4px] text-[#94a3b8]" aria-hidden="true"></i>' + escapeHtml(f.cat) + '</span>';

    var primary =
      (pv.kind === 'page'
        ? '<a href="' + escapeHtml(previewHref) + '" target="_blank" rel="noopener" class="card-btn card-btn-main" ' +
          'title="' + escapeHtml(pageLabel + ' 열기') + '">' +
          '<i class="fa-solid ' + previewIcon + '"></i>' + previewLabel + '</a>'
        : pv.kind !== 'none'
        ? '<button type="button" onclick="PREVIEW.open(\'' + escapeHtml(f.id) + '\')" class="card-btn card-btn-main" ' +
          'title="' + escapeHtml(pv.title || previewLabel) + '">' +
          '<i class="fa-solid ' + previewIcon + '"></i>' + previewLabel + '</button>'
        : '') +
      (dlFmt
        ? '<a href="' + escapeHtml(dlFmt.url) + '"' + (dlExternal ? ' target="_blank" rel="noopener"' : ' download="' + escapeHtml(dlFmt.filename || '') + '"') +
          ' class="card-btn card-btn-dl" data-sw-dl="' + escapeHtml(dlFmt.type || '') + '" title="' + escapeHtml(dlTitle) + '"><i class="fa-solid fa-download"></i>다운로드</a>'
        : '') +
      '<button type="button" data-card-more="1" aria-expanded="false" class="card-btn card-btn-more" title="파일 형식·공유·요청 보기">' +
        '<i class="fa-solid fa-chevron-down"></i>자세히</button>';

    var tip = seniorTip(f);
    var detail =
      '<div class="card-more hidden mt-2.5 pt-2.5 border-t border-dashed border-[#e5e7eb]">' +
        '<div class="tip-bubble" role="note">' +
          '<p class="tip-who"><span aria-hidden="true">🙋</span> 선배 경리 한 줄 팁</p>' +
          '<p class="tip-text">' + escapeHtml(tip) + '</p>' +
        '</div>' +
        '<div class="flex flex-wrap items-center gap-1.5">' + sorted.map(function (x) { return fileBtn(x, f); }).join('') + pageBtn + shareBtn(f) + '</div>' +
        (hasHwp && !hasXlsx ? '<p class="mt-1.5 text-[10.5px] text-[#64748b]">엑셀판은 아직 없어요 · 필요하면 요청해 주세요</p>' : '') +
        (hasHwp && !hasXlsx ? '<div class="mt-1">' + requestBtn(f, 'excel') + '</div>' : '') +
        (hasXlsx && !isFree && f.xlsxTier === 'rough'
          ? '<p class="mt-1.5 text-[10.5px] text-[#64748b] leading-snug"><i class="fa-solid fa-circle-info mr-1"></i>엑셀은 참고용 변환본이에요 — 서체·여백이 원본과 달라요</p>'
          : '') +
        (hasXlsx && !isFree && f.xlsxTier !== 'rough'
          ? '<p class="mt-1.5 text-[10.5px] text-[#64748b] leading-snug"><i class="fa-solid fa-circle-check text-[#0d9488] mr-1"></i>표 구조·한글 검증 통과 — 제출은 HWP·PDF 원본</p>'
          : '') +
        (isFree ? '<div class="mt-1.5">' + requestBtn(f, 'free') + '</div>' : '') +
      '</div>';

    return '<article id="form-' + escapeHtml(f.id) + '" class="card ' + (useStag ? 'card-in' : 'fade-in') + ' p-3.5 sm:p-4 flex flex-col gap-1.5 ' + (isFree ? 'card-free' : '') + '"' +
        ((isPremium || stagStyle) ? ' style="' + (isPremium ? 'border-color:#fcd34d;' : '') + stagStyle + '"' : '') + '>' +
      '<div class="flex items-center justify-between gap-2">' + head +
        '<span class="text-[10.5px] font-bold text-[#64748b] truncate max-w-[55%]" title="' + escapeHtml(f.agency) + '">' + escapeHtml(f.agency) + (f.subcat ? ' · ' + escapeHtml(f.subcat) : '') + '</span>' +
      '</div>' +
      '<h3 class="text-[15px] sm:text-[15.5px] font-bold text-[#0f172a] leading-snug clamp-2">' + escapeHtml(f.name) + '</h3>' +
      (isPremium
        ? '<p class="text-[11px] font-semibold text-[#92400e] leading-snug clamp-1"><i class="fa-solid fa-table-cells text-[#ca8a04] mr-1"></i>' + escapeHtml(f.basis || '법정 서식 아님 · 서식왕 직접 제작') + '</p>'
        : isFree
        ? '<p class="text-[11px] font-semibold text-[#334155] leading-snug clamp-1"><i class="fa-solid fa-circle-info text-[#94a3b8] mr-1"></i>' + (f.type === 'pptx' ? '파워포인트 파일 · 바로 내려받아 고쳐 쓰세요' : f.type === 'civil' ? escapeHtml(f.basis || '법정 서식 아님 · 회사·직장 관용 양식') : '법정 양식이 아닌 참고용 양식') + '</p>'
        : '<p class="text-[11px] text-[#64748b] leading-snug clamp-1" title="' + escapeHtml(f.basis) + '"><i class="fa-solid fa-scale-balanced text-[#cbd5e1] mr-1"></i>' + escapeHtml(f.basis) + '</p>') +
      (f.note ? '<p class="text-[11.5px] text-[#475569] leading-snug clamp-1">' + escapeHtml(f.note) + '</p>' : '') +
      '<div class="mt-auto pt-2 flex items-center gap-1.5">' + primary + '</div>' +
      detail +
      '</article>';
  }

  function relatedFor(q) {
    var nq = norm(q);
    for (var i = 0; i < FREE_FORM_HINTS.length; i++) {
      var h = FREE_FORM_HINTS[i];
      for (var j = 0; j < h.words.length; j++) {
        if (nq.indexOf(norm(h.words[j])) !== -1) return h;
      }
    }
    return null;
  }

  function fallbackLinks(q) {
    var lawSearch = SOURCES[0].url + encodeURIComponent(q || '');
    var list = [{ name: '법제처 별표·서식 검색', desc: '‘' + (q || '서식') + '’ 직접 검색', url: lawSearch, icon: 'fa-scale-balanced' }]
      .concat(SOURCES.slice(1, 5).map(function (s) {
        return { name: s.name, desc: s.desc, url: s.url, icon: 'fa-arrow-up-right-from-square' };
      }));
    $('fallback-links').innerHTML = list.map(function (s) {
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-3 py-2 rounded-full bg-[#f8fafc] hover:bg-white border border-[#e5e7eb] hover:border-[#f59e0b] text-[11.5px] font-semibold text-[#92400e] transition">' +
        '<i class="fa-solid ' + s.icon + ' text-[10px] text-[#d97706]"></i>' + escapeHtml(s.name) + '</a>';
    }).join('');
  }


  // 이름이 달라도 비슷한 서식 — 결과가 적을 때 위에 모아 보여 줍니다.
  function similarForms(plan, list, limit, strict) {
    var shown = {};
    list.forEach(function (f) { shown[f.id] = 1; });
    var q = plan.nqS || plan.nq;
    var scored = [];
    FORMS.forEach(function (f) {
      if (shown[f.id]) return;
      var name = norm(f.name);
      var hay = haystack(f);
      var sc = 0;
      sc += 2.2 * Math.max(cover(q, name), 0.5 * dice(q, name));
      sc += 0.7 * dice(q, hay);
      plan.syn.forEach(function (w) {
        if (name.indexOf(w) !== -1) sc += 0.7;
        else if (hay.indexOf(w) !== -1) sc += 0.3;
      });
      if (plan.isCho) { if (choseong(name).indexOf(plan.cho) !== -1) sc += 1.0; }
      var hintHit = false;
      if (plan.hint) {
        // 같은 계열 자유 양식 — 이름이 가까울 때만 크게 올립니다
        if (plan.hintWord && dice(plan.hintWord, name) >= 0.3) sc += 0.8;
        var hi = plan.hint.ids.indexOf(f.id);
        if (hi !== -1) { sc += 0.78 - hi * 0.12; hintHit = true; }
      }
      // 자유 양식 성격(견적서·계약서 등)이면 자유 양식을 조금 더 앞에
      if (f.type === 'free' || f.type === 'premium') sc += (plan.freeBias && dice(plan.hintWord || q, name) >= 0.25) ? 0.45 : 0.08;
      if (sc > (strict ? 0.62 : 0.42) && (!strict || hintHit || cover(q, name) >= 0.3)) {
        scored.push({ f: f, s: sc });
      }
    });
    scored.sort(function (a, b) { return b.s - a.s || a.f.name.localeCompare(b.f.name, 'ko'); });
    if (!scored.length && !list.length) {
      // 아무것도 못 찾았을 때도 손에 쥘 수 있는 건 보여 줍니다 (법정 서식이 아닌 자유 양식)
      var basics = ['free-quote', 'free-statement', 'free-content-cert', 'free-attorney', 'free-resignation'];
      return basics.map(function (id) { return FORMS.filter(function (f) { return f.id === id; })[0]; })
        .filter(Boolean).slice(0, limit || 6);
    }
    return scored.slice(0, limit || 6).map(function (x) { return x.f; });
  }

  function renderSimilar(q, sim, count) {
    var wrap = $('similar-wrap');
    if (!q || !sim.length) { wrap.classList.add('hidden'); return; }
    var onlyBasics = sim.every(function (f) { return f.type === 'free' || f.type === 'premium'; }) && !count;
    $('similar-title').textContent = onlyBasics
      ? '이런 기본 양식은 바로 받으실 수 있어요'
      : '‘' + q + '’ — 이런 서식은 어떠세요';
    $('similar-list').innerHTML = sim.map(function (f) {
      var fm = (f.formats || []).slice().sort(function (a, b) {
        var order = { pptx: 0, xlsx: 1, pdf: 2, hwp: 3, docx: 4 };
        return (order[a.type] == null ? 9 : order[a.type]) - (order[b.type] == null ? 9 : order[b.type]);
      });
      var first = fm[0];
      var href = first ? first.url : f.page;
      var label = first ? (first.type === 'xlsx' ? '엑셀' : first.type.toUpperCase()) : '원본 페이지';
      var dl = first && String(first.url).indexOf('http') !== 0
        ? ' download="' + escapeHtml(first.filename || '') + '"'
        : ' target="_blank" rel="noopener"';
      return '<a href="' + escapeHtml(href) + '"' + dl + ' data-sw-dl="' + escapeHtml(first && first.type || '') + '" class="flex items-center justify-between gap-2 px-3 py-2 rounded-md bg-white hover:bg-[#f8fafc] border border-[#e0e7ff] transition">' +
        '<span class="min-w-0"><span class="block text-[12px] font-bold text-[#0f172a] truncate">' + escapeHtml(f.name) + '</span>' +
        '<span class="block text-[10.5px] text-[#64748b] truncate">' + escapeHtml(f.agency) + (f.basis ? ' · ' + escapeHtml(f.basis) : '') + '</span></span>' +
        '<span class="shrink-0 inline-flex items-center gap-1 px-2 py-1 rounded-md bg-[#f0e9ff] text-[10.5px] font-semibold text-[#3730a3]"><i class="fa-solid fa-download text-[9px]"></i>' + escapeHtml(label) + '</span></a>';
    }).join('');
    wrap.classList.remove('hidden');
  }

  function render() {
    var list = filtered();
    var q = state.q.trim();
    var useStag = state.stagger !== false;
    state.stagger = true;

    $('result-grid').innerHTML = list.slice(0, 400).map(function (f, i) { return card(f, useStag ? i : -1); }).join('');
    $('visible-count').textContent = list.length.toLocaleString('ko-KR');
    $('result-title').textContent = q
      ? (list.length ? '‘' + q + '’ 검색 결과' : '‘' + q + '’ 공식 서식 없음')
      : (state.cat === '전체' ? '전체 서식' : state.cat + ' 서식');
    var anyFree = list.some(function (f) { return f.type === 'free' || f.type === 'premium'; });
    var onlyFree = anyFree && list.every(function (f) { return f.type === 'free' || f.type === 'premium'; });
    $('result-sub').textContent = q
      ? (list.length
        ? (onlyFree
          ? '서식왕이 직접 만든 참고용 양식입니다. 법정 서식이 아니므로 제출 전에 내용을 확인하세요.'
          : '소관 기관과 근거가 함께 표시됩니다. 파일은 기관 원본입니다.')
        : '이름이 조금 달라도 쓸 수 있는 서식을 모았습니다.')
      : '이름을 치면 근거 법령과 원본 파일을 함께 보여 드립니다.';

    var empty = list.length === 0;
    var plan = q ? (LAST_PLAN && LAST_PLAN.raw === q ? LAST_PLAN : queryPlan(q)) : null;
    var sim = plan ? similarForms(plan, list.slice(0, 40), 6, list.length > 0) : [];
    if (q && list.length < 6) renderSimilar(q, sim, list.length);
    else $('similar-wrap').classList.add('hidden');
    $('empty-state').classList.toggle('hidden', !empty);
    $('result-grid').classList.toggle('hidden', empty);
    // 검색어가 인터넷 즉시발급 서류(등본·가족관계·등기부·자격득실…)와 맞으면 결과 맨 위에
    var iw = $('instant-search-wrap');
    if (iw) {
      var ih = (q && window.SWINSTANT) ? window.SWINSTANT.searchHtml(q) : '';
      iw.innerHTML = ih;
      iw.classList.toggle('hidden', !ih);
    }
    // 즉시발급 전용 창을 열어 둔 채로 검색하면 창을 닫고 결과 화면으로 돌아옵니다
    if (q && window.SWINSTANT && window.SWINSTANT.isOpen) {
      try { if (window.SWINSTANT.isOpen()) window.SWINSTANT.closePanel(); } catch (e) {}
    }
    renderHint(q, list.length);
    // 혼자하기 가이드 — 검색어가 가이드 주제와 맞으면 결과 맨 위에 큰 카드로
    if (window.SEOGUIDE) {
      try { window.SEOGUIDE.mountTop(q, list.length, state.cat); } catch (e) {}
    }
    if (empty) {
      $('empty-query').textContent = q || state.cat;
      var rel = q ? relatedFor(q) : null;
      var relForms = rel ? rel.ids.map(idOf).filter(Boolean) : [];
      $('empty-desc').innerHTML = escapeHtml(rel ? rel.tip :
        (sim.length
          ? '이름이 꼭 같은 서식은 없지만, 위의 비슷한 서식으로 대부분 해결됩니다. 그래도 없으면 아래에서 한 번에 요청해 주세요.'
          : '색인에 없는 서식입니다. 아래에서 바로 요청하시면 서식왕 팀이 찾아 올려 드리고, 기관 사이트에서도 찾아보실 수 있어요.'));
      $('empty-req-label').textContent = q ? ('‘' + q + '’ 서식 추가 요청하기') : (state.cat + ' 서식 추가 요청하기');
      renderEmptyCats(q);
      if (relForms.length) {
        $('related-wrap').classList.remove('hidden');
        $('related-list').innerHTML = relForms.map(function (f) {
          var fm = (f.formats || [])[0];
          return '<a href="' + escapeHtml(fm ? fm.url : f.page) + '" target="_blank" rel="noopener" data-sw-dl="' + escapeHtml(fm ? fm.type : '') + '" class="flex items-center justify-between gap-2 px-3 py-2 rounded-md bg-[#f8fafc] hover:bg-[#fffbeb] border border-[#e5e7eb] transition">' +
            '<span class="min-w-0"><span class="block text-xs font-bold text-[#0f172a] truncate">' + escapeHtml(f.name) + '</span>' +
            '<span class="block text-[10.5px] text-[#64748b] truncate">' + escapeHtml(f.agency) + ' · ' + escapeHtml(f.basis) + '</span></span>' +
            '<i class="fa-solid fa-download text-[11px] text-[#d97706] shrink-0"></i></a>';
        }).join('');
      } else {
        $('related-wrap').classList.add('hidden');
      }
      fallbackLinks(q);
    }
  }

  // 0건 화면 — 이 검색어와 가까운 분류를 골라 보여 줍니다.
  var EMPTY_FALLBACK_CATS = ['민원·증명', '세무·사업자', '부동산·임대차', '인사·노무'];
  function renderEmptyCats(q) {
    var nq = norm(q);
    var toks = nq ? tokens(nq) : [];
    var scored = CATS.filter(function (c) { return c !== '전체'; }).map(function (c) {
      var nc = norm(c), hit = 0;
      if (nq && nc && (nc.indexOf(nq) !== -1 || (nq.length >= 2 && nq.indexOf(nc) !== -1))) hit += 5;
      toks.forEach(function (t) { if (t.length >= 2 && nc.indexOf(t) !== -1) hit += 2; });
      return { c: c, hit: hit };
    }).filter(function (x) { return x.hit > 0; })
      .sort(function (a, b) { return b.hit - a.hit; })
      .slice(0, 4).map(function (x) { return x.c; });
    var cats = scored.length ? scored : EMPTY_FALLBACK_CATS.filter(function (c) { return CATS.indexOf(c) !== -1; });
    var wrap = $('empty-cats-wrap');
    if (!cats.length) { wrap.classList.add('hidden'); return; }
    $('empty-cats').innerHTML = cats.map(function (c) {
      var t = theme(c);
      return '<button type="button" onclick="pickCat(\'' + escapeHtml(c).replace(/'/g, "\\'") + '\')" class="px-3 py-1.5 rounded-full text-[11.5px] font-semibold border transition active:scale-95" style="background:' + t.bg +
        ';color:' + t.fg + ';border-color:' + t.bd + '">' + escapeHtml(c) + '</button>';
    }).join('');
    wrap.classList.remove('hidden');
  }

  function pickCat(c) {
    state.q = '';
    state.cat = c;
    state.dept = '';
    var input = $('search-input');
    if (input) input.value = '';
    var clear = $('clear-btn');
    if (clear) clear.classList.add('hidden');
    renderTabs();
    render();
    renderDeptMode();
    window.scrollTo({ top: Math.max(0, document.querySelector('#category-tabs').getBoundingClientRect().top + window.scrollY - 130), behavior: 'smooth' });
  }
  window.pickCat = pickCat;

  // ---------- 부서별 보기 ----------
  // dept.js(tools/build_dept.py 생성)의 부서·하위 분류·서식 id 를 그대로 씁니다.
  // entries.json 에 새 서식이 들어오면 dept.js 의 rules 로 그 자리에서 분류합니다(빌드 다시 안 해도 됨).
  var DEPT = window.DOCUHUB_DEPT || null;
  var DEPT_INDEX = null;   // { 서식id: 부서key } — 이미 분류된 서식
  var DEPT_EXTRA = null;   // { 부서key: [{id, sub}] } — 규칙으로 새로 분류한 서식
  var DEPT_CACHE = {};     // { 부서key: [{name, items}] }
  var DEPT_LIMIT = 24;     // 하위 분류마다 처음 보여 줄 카드 수
  var deptShown = {};      // '부서|분류' -> 보여 줄 카드 수

  function deptNorm(s) { return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, ''); }
  function deptList() { return (DEPT && DEPT.depts) || []; }
  function deptByKey(key) {
    var list = deptList();
    for (var i = 0; i < list.length; i++) if (list[i].key === key) return list[i];
    return null;
  }

  // 이름 키워드로 부서·하위 분류 고르기 — build_dept.py 와 같은 규칙·같은 순서
  // dept.excl(부서별 제외 낱말)도 같이 봅니다 — '전보'←'안전보건' 같은 우연한 일치를 막는 장치.
  function deptExcluded(n, d) {
    var list = (DEPT && DEPT.excl && DEPT.excl[d]) || [];
    for (var i = 0; i < list.length; i++) {
      var x = deptNorm(list[i]);
      if (x && n.indexOf(x) !== -1) return true;
    }
    return false;
  }

  function deptMatchName(name) {
    var rules = (DEPT && DEPT.rules) || [];
    var n = deptNorm(name), best = {};
    for (var i = 0; i < rules.length; i++) {
      var r = rules[i];
      if (best[r.d]) continue;                 // 부서 안에서는 첫 규칙이 이깁니다
      if (deptExcluded(n, r.d)) continue;       // 제외 낱말이 있으면 이 부서는 건너뜀
      for (var j = 0; j < r.k.length; j++) {
        var k = deptNorm(r.k[j]);
        if (k && n.indexOf(k) !== -1) { best[r.d] = { s: r.s, len: k.length }; break; }
      }
    }
    var tie = (DEPT && DEPT.tie) || [], pick = null;
    Object.keys(best).forEach(function (d) {
      var b = best[d], t = tie.indexOf(d);
      if (t < 0) t = 99;
      if (!pick || b.len > pick.len || (b.len === pick.len && t < pick.t)) {
        pick = { d: d, s: b.s, len: b.len, t: t };
      }
    });
    return pick;
  }

  function deptBuildIndex() {
    if (DEPT_INDEX) return;
    DEPT_INDEX = {}; DEPT_EXTRA = {};
    deptList().forEach(function (d) {
      (d.subs || []).forEach(function (s) {
        (s.items || []).forEach(function (id) { DEPT_INDEX[id] = d.key; });
      });
    });
    if (!DEPT || !DEPT.rules) return;
    var cats = DEPT.cats || null;
    FORMS.forEach(function (f) {
      if (DEPT_INDEX[f.id]) return;
      if (cats && cats.indexOf(f.cat) === -1) return;   // 개인 민원·의료·복지 서식은 부서 업무가 아님
      var m = deptMatchName(f.name);
      if (!m) return;
      DEPT_INDEX[f.id] = m.d;
      (DEPT_EXTRA[m.d] = DEPT_EXTRA[m.d] || []).push({ id: f.id, sub: m.s });
    });
  }

  function deptSections(key) {
    if (DEPT_CACHE[key]) return DEPT_CACHE[key];
    deptBuildIndex();
    var d = deptByKey(key);
    if (!d) return [];
    var used = {}, order = [], bucket = {};
    function put(sub, f) {
      if (!bucket[sub]) { bucket[sub] = []; order.push(sub); }
      bucket[sub].push(f);
    }
    (d.subs || []).forEach(function (s) {
      if (!bucket[s.name]) { bucket[s.name] = []; order.push(s.name); }
    });
    (d.subs || []).forEach(function (s) {
      (s.items || []).forEach(function (id) {
        if (used[id]) return;
        var f = idOf(id);
        if (!f) return;
        used[id] = 1; put(s.name, f);
      });
    });
    (DEPT_EXTRA[key] || []).forEach(function (x) {
      if (used[x.id]) return;
      var f = idOf(x.id);
      if (!f) return;
      used[x.id] = 1; put(x.sub, f);
    });
    DEPT_CACHE[key] = order.map(function (n) { return { name: n, items: bucket[n] }; })
      .filter(function (s) { return s.items.length; });
    return DEPT_CACHE[key];
  }

  function deptCount(key) {
    return deptSections(key).reduce(function (a, s) { return a + s.items.length; }, 0);
  }

  function deptTotal() {
    deptBuildIndex();
    return Object.keys(DEPT_INDEX).length;
  }

  function deptChipHtml() {
    if (!DEPT || !deptList().length) return '';
    var on = !!state.dept;
    var style = on
      ? 'background:#1e293b;color:#fff;border-color:#1e293b'
      : 'background:#ffffff;color:#334155;border-color:#d1d5db';
    return '<button type="button" role="tab" aria-selected="' + on + '" data-dept-tab="1" ' +
      'class="shrink-0 px-3 sm:px-3.5 py-2 rounded text-[11.5px] sm:text-[12.5px] font-bold border transition active:scale-95" ' +
      'style="' + style + '"><i class="fa-solid fa-building mr-1" aria-hidden="true"></i>부서별 <span style="opacity:.7;font-weight:600">' + deptTotal() + '</span></button>';
  }

  function renderDeptTabs() {
    $('dept-tabs').innerHTML = deptList().map(function (d) {
      var n = deptCount(d.key), on = d.key === state.dept;
      return '<button type="button" role="tab" aria-selected="' + on + '" data-dept-key="' + escapeHtml(d.key) + '" ' +
        'class="shrink-0 inline-flex items-center gap-1 px-3 sm:px-3.5 py-2 rounded text-[11.5px] sm:text-[12.5px] font-bold border transition active:scale-95" ' +
        'style="' + (on ? 'background:#1e293b;color:#fff;border-color:#1e293b'
                      : 'background:#fff;color:#334155;border-color:#d1d5db') + '">' +
        '<span aria-hidden="true">' + swIcon(d.icon) + '</span>' + escapeHtml(d.name) +
        ' <span style="opacity:.72;font-weight:700">' + n + '</span></button>';
    }).join('');
  }

  function renderDeptBody() {
    var d = deptByKey(state.dept);
    var secs = deptSections(state.dept);
    var chips = $('dept-subchips'), body = $('dept-body');
    if (!d) { body.innerHTML = ''; chips.innerHTML = ''; return; }
    chips.innerHTML = secs.map(function (s, i) {
      return '<button type="button" data-dept-jump="dept-sec-' + i + '" ' +
        'class="shrink-0 px-2.5 py-1 rounded-full bg-[#f8fafc] border border-[#e0e7ff] text-[11px] font-semibold text-[#3730a3] active:scale-95">' +
        escapeHtml(s.name) + ' <span class="opacity-60">' + s.items.length + '</span></button>';
    }).join('');
    if (!secs.length) {
      body.innerHTML = '<p class="text-[12.5px] font-bold text-[#64748b] py-6 text-center">이 부서로 분류된 서식이 아직 없어요. 검색창에 이름을 치면 전체 서식에서 찾아 드립니다.</p>';
      return;
    }
    body.innerHTML = secs.map(function (s, i) {
      var key = state.dept + '|' + s.name;
      var limit = deptShown[key] || DEPT_LIMIT;
      var shown = s.items.slice(0, limit);
      var more = s.items.length - shown.length;
      return '<div id="dept-sec-' + i + '" class="scroll-mt-[130px]' + (i ? ' mt-6' : '') + '">' +
        '<div class="flex items-center justify-between gap-2 border-b border-[#f0e9ff] pb-1.5 mb-2.5">' +
        '<h3 class="text-[13.5px] sm:text-[15px] font-bold text-[#312e81] min-w-0 truncate">' +
        '<span class="inline-block w-1.5 h-1.5 rounded-full bg-[#4f46e5] mr-1.5 align-middle"></span>' + escapeHtml(s.name) + '</h3>' +
        '<span class="text-[11px] font-bold text-[#64748b] shrink-0">' + s.items.length + '종</span></div>' +
        '<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-3.5 lg:gap-4">' +
        shown.map(card).join('') + '</div>' +
        (more > 0 ? '<button type="button" data-dept-more="' + escapeHtml(key) + '" class="mt-2.5 w-full py-2.5 rounded-md bg-[#f8fafc] border border-[#e0e7ff] text-[12px] font-semibold text-[#3730a3] active:scale-95">' +
          more + '종 더 보기</button>' : '') +
        '</div>';
    }).join('');
  }

  function renderDeptMode() {
    var panel = $('dept-panel'), res = $('result-section');
    if (!panel || !res) return;
    var on = !!state.dept && !!DEPT;
    panel.classList.toggle('hidden', !on);
    res.classList.toggle('hidden', on);
    if (!on) return;
    renderDeptTabs();
    renderDeptBody();
  }

  function enterDept(key) {
    var list = deptList();
    if (!list.length) return;
    var target = list[0];
    for (var i = 0; i < list.length; i++) {
      if (list[i].key === key || list[i].name === key) target = list[i];
    }
    state.dept = target.key;
    state.q = '';
    state.cat = '전체';
    var input = $('search-input');
    if (input && input.value) input.value = '';
    var clear = $('clear-btn');
    if (clear) clear.classList.add('hidden');
    renderTabs();
    renderDeptMode();
    var panel = $('dept-panel');
    if (panel) window.scrollTo({ top: Math.max(0, panel.getBoundingClientRect().top + window.scrollY - 130), behavior: 'smooth' });
  }
  window.enterDept = enterDept;

  function exitDept() {
    if (!state.dept) return;
    state.dept = '';
    renderTabs();
    renderDeptMode();
  }
  window.exitDept = exitDept;

  // 부서 패널 클릭 — 부서 탭·하위 분류 바로가기·더 보기
  function bindDeptPanel() {
    var panel = $('dept-panel');
    if (!panel || panel.dataset.bound) return;
    panel.dataset.bound = '1';
    panel.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-dept-key],[data-dept-jump],[data-dept-more],[data-dept-close]') : null;
      if (!el) return;
      if (el.hasAttribute('data-dept-close')) { exitDept(); window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
      if (el.hasAttribute('data-dept-key')) { enterDept(el.getAttribute('data-dept-key')); return; }
      if (el.hasAttribute('data-dept-jump')) {
        var sec = $(el.getAttribute('data-dept-jump'));
        if (sec) {
          e.preventDefault();
          window.scrollTo({ top: Math.max(0, sec.getBoundingClientRect().top + window.scrollY - 120), behavior: 'smooth' });
        }
        return;
      }
      if (el.hasAttribute('data-dept-more')) {
        var k = el.getAttribute('data-dept-more');
        deptShown[k] = (deptShown[k] || DEPT_LIMIT) + 24;
        renderDeptBody();
      }
    });
  }

  function idOf(id) {
    for (var i = 0; i < FORMS.length; i++) if (FORMS[i].id === id) return FORMS[i];
    return null;
  }

  // 결과 아래에 붙는 보조 안내 (자유 양식 + 함께 쓸 공식 서식)
  function renderHint(q, count) {
    var wrap = $('free-hint');
    var rel = q && count ? relatedFor(q) : null;
    if (!rel) {
      wrap.classList.add('hidden');
      return;
    }
    $('free-hint-tip').textContent = rel.tip;
    var relForms = rel.ids.map(idOf).filter(Boolean);
    $('free-hint-links').innerHTML = relForms.map(function (f) {
      var fm = (f.formats || [])[0];
      var href = fm ? fm.url : f.page;
      return '<a href="' + escapeHtml(href) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-full bg-white border border-[#c7d2fe] text-[11px] font-semibold text-[#3730a3] hover:bg-[#f8fafc] transition">' +
        '<i class="fa-solid fa-file-arrow-down text-[10px] text-[#4f46e5]"></i>' + escapeHtml(f.name) + '</a>';
    }).join('');
    $('free-hint-links').classList.toggle('hidden', !relForms.length);
    wrap.classList.remove('hidden');
  }

  function renderSources() {
    $('source-list').innerHTML = SOURCES.map(function (s) {
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="flex items-center gap-2.5 px-3 py-2.5 rounded-md bg-white hover:bg-[#f8fafc] border border-[#e5e7eb] hover:border-[#e5e7eb] transition group">' +
        '<span class="w-8 h-8 rounded-md bg-[#f8fafc] border border-[#e5e7eb] flex items-center justify-center shrink-0"><i class="fa-solid fa-landmark text-[11px] text-[#d97706]"></i></span>' +
        '<span class="min-w-0"><span class="block text-xs font-bold text-[#0f172a] truncate">' + escapeHtml(s.name) + '</span>' +
        '<span class="block text-[10.5px] text-[#64748b] truncate">' + escapeHtml(s.desc) + '</span></span></a>';
    }).join('');
  }

  // ---------- 이벤트 ----------
  var timer = null;
  function setQuery(q) {
    state.q = q;
    state.dept = '';
    if (String(q).trim()) { state.cat = '전체'; renderTabs(); }
    var input = $('search-input');
    if (input.value !== q) input.value = q;
    $('clear-btn').classList.toggle('hidden', !q);
    render();
    renderDeptMode();
    if (q) window.scrollTo({ top: Math.max(0, document.querySelector('#category-tabs').getBoundingClientRect().top + window.scrollY - 130), behavior: 'smooth' });
  }
  window.setQuery = setQuery;

  function onInput() {
    var v = $('search-input').value;
    state.q = v;
    if (state.dept) { state.dept = ''; renderTabs(); renderDeptMode(); }
    if (v.trim() && state.cat !== '전체') { state.cat = '전체'; renderTabs(); }
    $('clear-btn').classList.toggle('hidden', !v);
    clearTimeout(timer);
    timer = setTimeout(function () { state.stagger = false; render(); }, 90);
  }

  window.clearSearch = function () {
    $('search-input').value = '';
    state.q = '';
    $('clear-btn').classList.add('hidden');
    render();
    $('search-input').focus();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  window.runSearchNow = function () {
    var input = $('search-input');
    var v = input.value;
    var q = v.trim();
    clearTimeout(timer);
    if (q && state.dept) { state.dept = ''; renderTabs(); renderDeptMode(); }
    if (q && state.cat !== '전체') { state.cat = '전체'; renderTabs(); }
    state.q = v;
    render();
    renderDeptMode();
    if (!q) { input.focus(); return; }
    showSearchToast(q, Number(String($('visible-count').textContent).replace(/[^0-9]/g, '')) || 0);
    input.blur();
    setTimeout(function () {
      var sec = $('result-section');
      if (!sec) return;
      var hd = document.querySelector('header');
      var cs = $('cat-strip');
      var off = (hd ? hd.offsetHeight : 56) + (cs ? cs.offsetHeight : 0) + 8;
      window.scrollTo({ top: Math.max(0, sec.getBoundingClientRect().top + window.scrollY - off), behavior: 'smooth' });
    }, 80);
  };

  window.openInfo = function () { $('info-modal').classList.remove('hidden'); document.body.style.overflow = 'hidden'; };
  window.closeInfo = function () { $('info-modal').classList.add('hidden'); document.body.style.overflow = ''; };

  // 공유받은 링크(?id=서식id)로 들어왔으면 그 서식을 화면에 펴고 잠깐 강조한다
  function readSharedLink() {
    var out = { id: '', q: '' };
    try {
      var p = new URLSearchParams(location.search);
      out.id = String(p.get('id') || '').trim();
      out.q = String(p.get('q') || '').trim();
      if (out.id && !out.q) {
        var f = idOf(out.id);
        if (f) out.q = f.name;
      }
    } catch (e) {}
    return out;
  }

  function revealSharedForm(id) {
    var el = $('form-' + id);
    if (!el) return;
    el.classList.add('is-shared');
    try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    catch (e) { el.scrollIntoView(); }
    shareToast('공유받은 서식을 열었어요.');
    setTimeout(function () { el.classList.remove('is-shared'); }, 5000);
  }

  function init() {
    var official = FORMS.filter(function (f) { return f.type !== 'free' && f.type !== 'civil' && f.type !== 'premium' && f.type !== 'pptx'; }).length;
    var free = FORMS.filter(function (f) { return f.type === 'free'; }).length;
    var premium = FORMS.filter(function (f) { return f.type === 'premium'; }).length;
    var civil = FORMS.filter(function (f) { return f.type === 'civil' || f.type === 'pptx'; }).length;
    $('stat-count').textContent = official;
    if ($('stat-total')) $('stat-total').textContent = FORMS.length.toLocaleString('ko-KR');
    if ($('hero-total')) $('hero-total').textContent = FORMS.length.toLocaleString('ko-KR');
    if (free) {
      $('stat-free').textContent = free;
      $('stat-free-wrap').classList.remove('hidden');
    }
    if (premium && $('stat-premium-wrap')) {
      $('stat-premium').textContent = premium;
      $('stat-premium-wrap').classList.remove('hidden');
    }
    if (civil) {
      $('stat-civil').textContent = civil;
      $('stat-civil-wrap').classList.remove('hidden');
    }
    $('stat-verified').textContent = VERIFIED || '-';
    $('footer-verified').textContent = VERIFIED || '-';
    $('info-verified').textContent = VERIFIED || '-';
    renderChips();
    renderSituationChips();
    renderTabs();
    renderSources();
    if (window.SEOGUIDE) {
      try { window.SEOGUIDE.init(); } catch (e) {}
    }

    // 공유 링크로 들어왔으면 그 서식명으로 검색해 목록 앞에 두고, 카드로 내려간다
    var shared = readSharedLink();
    if (shared.q) {
      state.q = shared.q;
      $('search-input').value = shared.q;
      $('clear-btn').classList.remove('hidden');
    }
    render();
    if (shared.id) setTimeout(function () { revealSharedForm(shared.id); }, 60);

    // ?guide=가이드id 바로가기 (예: ?guide=intl-license) — 혼자하기 가이드를 바로 연다
    var guideParam = '';
    try { guideParam = String(new URLSearchParams(location.search).get('guide') || '').trim(); } catch (e) {}
    if (guideParam && window.SEOGUIDE) {
      try { window.SEOGUIDE.open(guideParam, ''); } catch (e) {}
    }

    // 부서별 패널 (칩을 눌렀을 때) + ?dept=경리부 링크
    bindDeptPanel();
    renderDeptMode();
    var deptParam = '';
    try { deptParam = String(new URLSearchParams(location.search).get('dept') || '').trim(); } catch (e) {}
    if (!deptParam && location.hash === '#dept') deptParam = 'all';
    if (deptParam) enterDept(deptParam === 'all' ? '' : deptParam);

    $('search-input').addEventListener('input', onInput);
    $('search-input').addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); window.runSearchNow(); this.blur(); }
      if (e.key === 'Escape') window.clearSearch();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { closeInfo(); closeRequest(); }
    });

    // 구글 로그인(선택) — 내 요청 기록을 계정과 기기 사이에 잇는다
    if (window.PKL) {
      window.PKL.mount(document.getElementById('pklAuth'), { key: 'docuhub', toast: shareToast });
      window.PKL.onUser(function (u) { if (u) mergeReqFromCloud(); });
    }
    // 구독·결제(테스트) — 다운로드 게이트는 sw-sub.js 가 알아서 하고, 토스트만 앱 것을 물려준다
    try { if (window.SWPAY) window.SWPAY.setToast(shareToast); } catch (e) {}
    reqCountPaint();
  }

  // 카드의 '자세히' — 주 행동(미리보기·다운로드) 뒤에 숨은 형식·공유·요청을 펼친다
  function bindCardMore() {
    if (window.__cardMoreBound) return;
    window.__cardMoreBound = true;
    document.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-card-more]') : null;
      if (!el) return;
      var art = el.closest ? el.closest('.card') : null;
      if (!art) return;
      var box = art.querySelector('.card-more');
      if (!box) return;
      var open = box.classList.contains('hidden');
      box.classList.toggle('hidden', !open);
      el.setAttribute('aria-expanded', open ? 'true' : 'false');
      var ic = el.querySelector('i');
      if (ic) ic.className = 'fa-solid fa-chevron-down';
      if (open) el.classList.add('is-open');
      else el.classList.remove('is-open');
    });
  }

  // 다른 화면(agency-ui.js)이 카드·색인을 그대로 쓸 수 있게 넘긴다
  // ---------- 미리보기 창 (내려받지 않고 화면에서 먼저 보기) ----------
  // 카드의 [미리보기] 가 이 창을 엽니다. 형식별 처리:
  //   · PDF        → 브라우저 PDF 뷰어를 창 안에 iframe 으로 (모바일은 '새 창에서 열기' 안내 함께)
  //   · 우리가 만든 xlsx·docx → tools/build_previews.py 가 구운 HTML(previews/…)을 창 안에
  //   · HWP 원본   → 브라우저가 그릴 수 없어 창 안에서 안내 + 내려받기 버튼
  //   · 그 밖(원본 페이지만 있는 서식) → 지금처럼 새 창으로 원본 페이지 열기
  var FILE_LABEL = { pdf: 'PDF', hwp: '한글(HWP)', xlsx: '엑셀', docx: '워드(DOCX)', pptx: '파워포인트(PPTX)' };

  function fmtOf(f, type) {
    var a = f.formats || [];
    for (var i = 0; i < a.length; i++) if (a[i].type === type) return a[i];
    return null;
  }

  function isLocalUrl(u) { return String(u || '').indexOf('http') !== 0; }

  // 어떤 방식으로 보여 줄지 정한다 (카드 버튼과 창이 같은 규칙을 씁니다)
  function previewPlan(f) {
    var pdf = fmtOf(f, 'pdf'), xlsx = fmtOf(f, 'xlsx'), docx = fmtOf(f, 'docx'), hwp = fmtOf(f, 'hwp');
    var pptx = fmtOf(f, 'pptx');
    if (pptx && isLocalUrl(pptx.url)) {
      return { kind: 'html', fmt: pptx, label: '미리보기', icon: 'fa-file-powerpoint',
               title: '슬라이드를 화면으로 미리 보기 — 내려받으면 파워포인트에서 열립니다' };
    }
    if (pdf && pdf.url) {
      return { kind: 'pdf', fmt: pdf, label: '미리보기', icon: 'fa-file-pdf',
               title: 'PDF로 바로 보기 — 인쇄도 됩니다' };
    }
    var local = null;
    if (xlsx && isLocalUrl(xlsx.url)) local = xlsx;
    else if (docx && isLocalUrl(docx.url)) local = docx;
    if (local) {
      return { kind: 'html', fmt: local, label: '미리보기', icon: 'fa-eye',
               title: (local.label || '문서') + ' 화면에서 바로 보기' };
    }
    if (hwp || xlsx || docx) {
      return { kind: 'hwp', fmt: hwp || xlsx || docx, label: '미리보기', icon: 'fa-eye',
               title: '한글 파일이라 내려받아 봐야 합니다' };
    }
    if (f.page) {
      return { kind: 'page', url: f.page, label: '원본 보기', icon: 'fa-arrow-up-right-from-square',
               title: '원본 페이지 열기' };
    }
    return { kind: 'none' };
  }

  function previewPath(url) {
    return 'previews/' + String(url).replace(/^forms\//, '') + '.html';
  }

  // 작성 예시 — 관공서 서식은 빈 칸을 예시 값으로 채운 PDF(forms/examples/…)를 함께 둡니다.
  // 카드 행동은 지금처럼 미리보기·다운로드 둘만 두고, 이 창 안에서 '빈 서식 / 작성 예시' 로 갈아 봅니다.
  function exampleOf(f) {
    var m = window.DOCUHUB_EXAMPLES || {};
    return (f && m[f.id]) || '';
  }

  var PV = { el: null, form: null, token: 0, mode: 'blank' };

  function pvEl(id) { return PV.el ? PV.el.querySelector(id) : null; }

  function pvEnsure() {
    if (PV.el) return PV.el;
    var d = document.createElement('div');
    d.id = 'pv-modal';
    d.className = 'hidden fixed inset-0 z-[70] bg-[#0f172a]/60 modal-backdrop flex items-end sm:items-center justify-center p-0 sm:p-4';
    d.innerHTML =
      '<div class="bg-white w-full sm:max-w-[880px] rounded-t-lg sm:rounded-lg shadow-2xl border border-[#e5e7eb] flex flex-col overflow-hidden sheet-in" style="max-height:94vh">' +
        '<div class="px-4 sm:px-5 py-2.5 border-b border-[#e5e7eb] flex items-center justify-between gap-2 shrink-0 bg-[#ffffff]">' +
          '<div class="min-w-0">' +
            '<h3 id="pv-title" class="text-[13.5px] font-bold text-[#0f172a] truncate">미리보기</h3>' +
            '<p id="pv-sub" class="text-[10.5px] font-bold text-[#64748b] truncate"></p>' +
          '</div>' +
          '<button type="button" id="pv-close" class="shrink-0 w-8 h-8 rounded-full text-[#64748b] hover:bg-[#fffbeb] flex items-center justify-center" aria-label="미리보기 닫기">' +
            '<i class="fa-solid fa-xmark"></i></button>' +
        '</div>' +
        '<div id="pv-tip"><b>🙋 선배 경리 한 줄 팁</b><span id="pv-tip-text"></span></div>' +
        '<div id="pv-stage" class="relative overflow-hidden bg-[#eef2f6]" style="height:70vh;min-height:280px;flex:0 1 auto"></div>' +
        '<div id="pv-foot" class="px-4 sm:px-5 py-2.5 border-t border-[#e5e7eb] bg-[#ffffff] flex flex-wrap items-center gap-1.5 shrink-0"></div>' +
      '</div>';
    document.body.appendChild(d);
    d.addEventListener('click', function (e) { if (e.target === d) pvClose(); });
    d.querySelector('#pv-close').addEventListener('click', pvClose);
    PV.el = d;
    return d;
  }

  function pvStage() { return pvEl('#pv-stage'); }

  function pvSpin(text) {
    var s = pvStage();
    s.innerHTML =
      '<div class="absolute inset-0 flex flex-col items-center justify-center gap-2.5 text-[#64748b] text-[12px] font-bold text-center px-6">' +
        '<i class="fa-solid fa-circle-notch fa-spin text-[22px] text-[#d97706]"></i>' +
        '<span>' + escapeHtml(text || '여는 중…') + '</span></div>';
  }

  function pvFoot(f) {
    var box = pvEl('#pv-foot');
    var fmts = (f.formats || []).slice();
    var order = { pptx: 0, pdf: 1, hwp: 2, xlsx: 3, docx: 4 };
    fmts.sort(function (a, b) {
      return (order[a.type] == null ? 9 : order[a.type]) - (order[b.type] == null ? 9 : order[b.type]);
    });
    var extra = '';
    var pdf = fmtOf(f, 'pdf');
    if (pdf && pdf.url) {
      extra = '<a href="' + escapeHtml(pdf.url) + '" target="_blank" rel="noopener" ' +
        'class="inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-white border border-[#e5e7eb] text-[11.5px] font-semibold text-[#92400e]">' +
        '<i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>새 창에서 열기</a>';
    } else if (f.page) {
      extra = '<a href="' + escapeHtml(f.page) + '" target="_blank" rel="noopener" ' +
        'class="inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-white border border-[#e5e7eb] text-[11.5px] font-semibold text-[#92400e]">' +
        '<i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>' + escapeHtml(f.pageLabel || '원본 페이지') + '</a>';
    }
    var ex = exampleOf(f);
    var tab = '';
    if (ex) {
      var onEx = PV.mode === 'ex';
      var cls = 'px-2.5 py-1.5 rounded-md text-[11px] font-bold border ';
      tab = '<div class="flex items-center gap-1 mr-auto">' +
        '<button type="button" data-pvmode="blank" class="' + cls +
          (onEx ? 'bg-white border-[#e5e7eb] text-[#92400e]' : 'bg-[#1e293b] border-[#1e293b] text-white') + '">빈 서식</button>' +
        '<button type="button" data-pvmode="ex" class="' + cls +
          (onEx ? 'bg-[#1e293b] border-[#1e293b] text-white' : 'bg-white border-[#e5e7eb] text-[#92400e]') +
          '"><i class="fa-solid fa-pen-to-square text-[10px] mr-1"></i>작성 예시</button></div>';
    }
    box.innerHTML = (tab || '<span class="text-[10.5px] font-bold text-[#64748b] mr-auto">내려받기도 여기서</span>') +
      (ex ? '<a href="' + escapeHtml(ex) + '" download class="inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-white border border-[#e5e7eb] text-[11.5px] font-semibold text-[#1e293b]">' +
        '<i class="fa-solid fa-file-arrow-down text-[10px]"></i>예시 PDF</a>' : '') +
      fmts.map(function (x) { return fileBtn(x, f); }).join('') + extra;
    var tb = box.querySelectorAll('[data-pvmode]');
    for (var i = 0; i < tb.length; i++) {
      tb[i].addEventListener('click', function () {
        PV.mode = this.getAttribute('data-pvmode');
        if (PV.form) pvBody(PV.form);
      });
    }
  }

  // 예시 PDF — 우리 서버의 PDF라 창 안에 바로 그립니다(모바일은 새 창 안내 함께).
  function pvExample(f) {
    var s = pvStage();
    var url = exampleOf(f);
    if (!url) return;
    s.innerHTML =
      '<iframe src="' + escapeHtml(url) + '" title="' + escapeHtml(f.name) + ' 작성 예시 PDF"' +
      ' style="width:100%;height:100%;border:0;background:#fff;display:block"></iframe>' +
      '<div class="absolute left-0 right-0 bottom-0 px-3 py-2 bg-[#1e293b]/95 text-white text-[10.5px] leading-snug flex items-center justify-between gap-2">' +
        '<span><i class="fa-solid fa-pen-to-square mr-1"></i>예시 값(홍길동·(주)서식상회 등)으로 채운 <b>작성 예시</b>입니다. 실제 제출용이 아닙니다.</span>' +
        '<a href="' + escapeHtml(url) + '" target="_blank" rel="noopener" class="shrink-0 underline font-bold">새 창에서 열기</a>' +
      '</div>';
  }

  function pvFail(f) {
    var s = pvStage();
    var dl = fmtOf(f, 'xlsx') || fmtOf(f, 'docx');
    s.innerHTML =
      '<div class="absolute inset-0 flex flex-col items-center justify-center text-center gap-2.5 px-6">' +
        '<i class="fa-solid fa-triangle-exclamation text-[26px] text-[#60a5fa]"></i>' +
        '<p class="text-[13px] font-bold text-[#0f172a]">미리보기를 불러오지 못했어요</p>' +
        '<p class="text-[11.5px] text-[#64748b] leading-relaxed">인터넷이 끊겼거나 파일을 찾지 못했어요.<br>아래에서 원본 파일을 내려받아 열어 주세요.</p>' +
        (dl ? '<div class="mt-1">' + fileBtn(dl, f) + '</div>' : '') +
      '</div>';
  }

  // 구글 문서 뷰어 — 기관 PDF는 'attachment'(내려받기)로 내려와 브라우저 창에 바로 그려지지 않습니다.
  // 뷰어가 서버에서 받아 그려 주므로 창 안에서 볼 수 있습니다(파일 주소만 넘어가고 개인정보는 없음).
  function pdfViewerUrl(url) {
    return 'https://docs.google.com/viewer?url=' + encodeURIComponent(url) + '&embedded=true';
  }

  function pvPdf(f, fmt) {
    var s = pvStage();
    s.innerHTML =
      '<iframe src="' + escapeHtml(pdfViewerUrl(fmt.url)) + '" title="' + escapeHtml(f.name) + ' PDF 미리보기"' +
      ' style="width:100%;height:100%;border:0;background:#fff;display:block"></iframe>' +
      '<div class="absolute left-0 right-0 bottom-0 px-3 py-2 bg-[#ffffff]/95 border-t border-[#e5e7eb] text-[10.5px] text-[#64748b] leading-snug">' +
        '<i class="fa-solid fa-circle-info text-[#d97706] mr-1"></i>PDF는 구글 문서 뷰어로 보여 줍니다. 화면이 비어 있으면 아래 <b>새 창에서 열기</b>나 <b>PDF</b>를 눌러 주세요.</div>';
  }

  function pvHwp(f, plan) {
    var s = pvStage();
    var dl = plan.fmt;
    s.innerHTML =
      '<div class="absolute inset-0 flex flex-col items-center justify-center text-center gap-2 px-6">' +
        '<div class="w-12 h-12 rounded-md bg-[#059669]/12 text-[#059669] flex items-center justify-center">' +
          '<i class="fa-solid fa-file-lines text-[22px]"></i></div>' +
        '<p class="text-[13px] font-bold text-[#0f172a] mt-1">이 서식은 한글 파일이라 받아서 봐야 해요</p>' +
        '<p class="text-[11.5px] text-[#64748b] leading-relaxed">한글(HWP)은 브라우저에서 그림으로 그릴 수 없습니다.<br>파일을 내려받아 한글 뷰어·한컴오피스에서 열어 주세요.</p>' +
        (dl ? '<div class="mt-1.5">' + fileBtn(dl, f) + '</div>' : '') +
      '</div>';
  }

  function pvOpen(id, mode) {
    var f = idOf(id);
    if (!f) return;
    var plan = previewPlan(f);
    var hasEx = !!exampleOf(f);
    if (!hasEx) {
      if (plan.kind === 'page') { window.open(plan.url, '_blank', 'noopener'); return; }
      if (plan.kind === 'none') return;
    }
    PV.mode = (mode === 'ex' && hasEx) ? 'ex' : ((plan.kind === 'page' || plan.kind === 'none') ? 'ex' : 'blank');
    pvEnsure();
    PV.form = f;
    pvEl('#pv-title').textContent = f.name;
    var labels = (f.formats || []).map(function (x) { return FILE_LABEL[x.type] || String(x.type).toUpperCase(); });
    pvEl('#pv-sub').textContent = [f.agency, f.subcat, labels.join(' · ')].filter(Boolean).join(' · ');
    if (pvEl('#pv-tip-text')) pvEl('#pv-tip-text').textContent = seniorTip(f);
    PV.el.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    pvBody(f);
  }

  function pvBody(f) {
    var plan = previewPlan(f);
    PV.token += 1;
    var token = PV.token;
    pvFoot(f);
    if (PV.mode === 'ex') { pvExample(f); return; }
    if (plan.kind === 'page') { pvExample(f); return; }
    if (plan.kind === 'none') { pvExample(f); return; }

    if (plan.kind === 'pdf') { pvPdf(f, plan.fmt); return; }
    if (plan.kind === 'hwp') { pvHwp(f, plan); return; }

    pvSpin('미리보기를 여는 중…');
    var path = previewPath(plan.fmt.url);
    fetch(path, { credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.text();
    }).then(function (t) {
      if (token !== PV.token || PV.form !== f) return;   // 그 사이 다른 서식을 열었으면 버림
      var s = pvStage();
      var fr = document.createElement('iframe');
      fr.setAttribute('title', f.name + ' 미리보기');
      fr.style.cssText = 'width:100%;height:100%;border:0;background:#eef2f6;display:block';
      fr.srcdoc = t;
      s.innerHTML = '';
      s.appendChild(fr);
    }).catch(function () {
      if (token === PV.token && PV.form === f) pvFail(f);
    });
  }

  function pvClose() {
    if (!PV.el) return;
    PV.el.classList.add('hidden');
    var s = pvStage();
    if (s) s.innerHTML = '';       // iframe 안의 PDF·HTML 을 내려 메모리를 돌려준다
    PV.form = null;
    PV.token += 1;
    PV.mode = 'blank';
    document.body.style.overflow = '';
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && PV.el && !PV.el.classList.contains('hidden')) pvClose();
  });

  window.PREVIEW = { open: pvOpen, openExample: function (id) { pvOpen(id, 'ex'); }, close: pvClose, plan: previewPlan };

  window.DOCUHUB_UI = {
    forms: FORMS,
    card: card,
    esc: escapeHtml,
    idOf: idOf,
    theme: theme,
    bindCardMore: bindCardMore,
    seniorTip: seniorTip
  };

  var _init = init;
  init = function () {
    _init();
    bindCardMore();
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
