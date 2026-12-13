/* 서식왕 — 검색·렌더링 (의존성 없음) */
(function () {
  'use strict';

  var FORMS = window.DOCUHUB_FORMS || [];
  var CATS = window.DOCUHUB_CATEGORIES || ['전체'];
  var VERIFIED = window.DOCUHUB_VERIFIED || '';

  // 요청 보내기 엔드포인트 (회원가입 없는 폼 백엔드). 주소 교체는 이 한 곳만 고치면 됩니다.
  // 요청은 구글 폼으로 전송 (submitRequest 안의 FORM_ID 참고)

  // 카테고리별 색 (칩·배지·카드 테두리에 함께 사용)
  var THEME = {
    '전체':            { fg: '#7a4d00', bg: '#fff1cf', bd: '#ffd37a', solid: '#ffb200' },
    '부동산·임대차':    { fg: '#0b7a6e', bg: '#e8faf6', bd: '#a9e8dc', solid: '#12b8a6' },
    '세무·사업자':      { fg: '#0a7f4f', bg: '#e9fbf2', bd: '#a6ecc8', solid: '#12b981' },
    '인사·노무':        { fg: '#5b3ecf', bg: '#f2edff', bd: '#cfc1ff', solid: '#7c5cff' },
    '4대보험':          { fg: '#1b5fd0', bg: '#ecf3ff', bd: '#bcd6ff', solid: '#2f80ff' },
    '복지·사회서비스':  { fg: '#7e22ce', bg: '#faf5ff', bd: '#e9d5ff', solid: '#a855f7' },
    '보건·의료':        { fg: '#be185d', bg: '#fff1f6', bd: '#fbcfe8', solid: '#ec4899' },
    '교육·학교':        { fg: '#0369a1', bg: '#eff9ff', bd: '#bae6fd', solid: '#0ea5e9' },
    '환경·에너지':      { fg: '#15803d', bg: '#f0fdf4', bd: '#bbf7d0', solid: '#22c55e' },
    '농림·수산·식품':   { fg: '#4d7c0f', bg: '#f7fee7', bd: '#d9f99d', solid: '#84cc16' },
    '교통·자동차·물류': { fg: '#57534e', bg: '#fafaf9', bd: '#e7e5e4', solid: '#78716c' },
    '관세·무역':        { fg: '#92400e', bg: '#fffbeb', bd: '#fde68a', solid: '#b45309' },
    '특허·지식재산':    { fg: '#4338ca', bg: '#eef2ff', bd: '#c7d2fe', solid: '#6366f1' },
    '문화·관광·체육':   { fg: '#9f1239', bg: '#fff1f2', bd: '#fecdd3', solid: '#be123c' },
    '건설·설비·안전':   { fg: '#b35100', bg: '#fff2e4', bd: '#ffd0a1', solid: '#f97316' },
    '계약·하도급':      { fg: '#3b39b8', bg: '#eeedff', bd: '#c6c4fb', solid: '#4f46e5' },
    '조달·국가계약':    { fg: '#1d4ed8', bg: '#ebf1ff', bd: '#b9cbff', solid: '#2563eb' },
    '법원·채권':        { fg: '#b3134a', bg: '#ffeef3', bd: '#ffc2d3', solid: '#e11d48' },
    '민원·증명':        { fg: '#0b6b86', bg: '#e9f8fd', bd: '#aee2f2', solid: '#0891b2' },
    '금융·은행':        { fg: '#44536b', bg: '#f1f4f9', bd: '#cfd8e6', solid: '#64748b' },
    '자유 양식':        { fg: '#b3401c', bg: '#fff0ea', bd: '#ffc0ad', solid: '#ff6b4a' }
  };
  function theme(cat) { return THEME[cat] || THEME['전체']; }

  var SOURCES = [
    { name: '법제처 국가법령정보센터', desc: '법령 별지서식 원본 (HWP·PDF)', url: 'https://www.law.go.kr/LSW/lsBylSc.do?menuId=9&subMenuId=55&tabMenuId=261&tabMenuIdx=1&section=bylNm&outmax=60&pg=1&selSort=30asc&query=' },
    { name: '대법원 전자민원센터', desc: '법원 양식모음 (소장·지급명령 등)', url: 'https://www.scourt.go.kr/nm/minwon/doc/ProDocList.work' },
    { name: '고용노동부', desc: '표준근로계약서·표준취업규칙', url: 'https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=20250300356' },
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
    { words: ['견적서', '견적', '명세서', '거래명세표', '청구서'], ids: ['goods-contract', 'tax-invoice', 'service-contract'],
      tip: '견적서·거래명세표는 법정 양식이 없어 서식왕이 참고용 자유 양식을 만들어 두었습니다. 발주처가 정산 근거를 요구하면 아래 공식 계약서·세금계산서 서식을 함께 쓰세요.' },
    { words: ['내용증명', '차용증', '사직서', '재직증명서', '위임장', '사업계획서', '경력증명서'], ids: ['seal-delegate', 'labor-contract'],
      tip: '법정 양식이 없는 문서는 위의 자유 양식 카드에서 내려받아 쓰세요. 제출처가 정한 서식이 있으면 그쪽을 먼저 확인하는 것이 안전합니다.' },
    { words: ['근로계약', '알바', '아르바이트', '직원 채용'], ids: ['labor-contract', 'four-insure-in', 'work-rules-standard'],
      tip: '근로계약은 고용노동부가 배포하는 표준근로계약서를 쓰면 근로기준법 제17조의 필수 기재사항이 빠지지 않아요.' }
  ];

  // 첫 화면·기본 목록에서 먼저 보여 줄 서식 (실무에서 자주 찾는 순)
  var POPULAR = ['bid-apply', 'labor-contract', 'biz-reg', 'seal-delegate', 'subcontract-notice',
    'tax-invoice', 'four-insure-in', 'goods-contract', 'bid-reg-cert', 'work-rules-standard',
    'ftc-construction', 'fixed-date-house', 'vat-return', 'passport',
    'law-17973315', 'law-18161515', 'law-18044671', 'court-1670304988643-143628-hwp',
    'free-quote', 'free-statement', 'free-content-cert', 'free-attorney', 'free-resignation'];

  var state = { q: '', cat: '전체' };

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
    var toks = tokens(q);
    return pool
      .map(function (f) { return { f: f, s: scoreForm(f, toks, q) }; })
      .filter(function (x) { return x.s >= 0; })
      .sort(function (a, b) { return b.s - a.s || a.f.name.localeCompare(b.f.name, 'ko'); })
      .map(function (x) { return x.f; });
  }

  // ---------- 렌더 ----------
  function renderChips() {
    var chips = [
      { label: '임대차 신고', q: '임대차', color: '#12b8a6' },
      { label: '퇴직금', q: '퇴직', color: '#7c5cff' },
      { label: '지급명령', q: '지급명령', color: '#e11d48' },
      { label: '표준근로계약서', q: '근로계약서', color: '#5b3ecf' },
      { label: '사업자등록', q: '사업자등록', color: '#12b981' },
      { label: '부가가치세', q: '부가가치세', color: '#0a7f4f' },
      { label: '4대보험', q: '4대보험', color: '#2f80ff' },
      { label: '하도급', q: '하도급', color: '#4f46e5' },
      { label: '장애인 등록', q: '장애인 등록', color: '#a855f7' },
      { label: '예방접종증명', q: '예방접종', color: '#ec4899' },
      { label: '검정고시', q: '검정고시', color: '#0ea5e9' },
      { label: '상표출원', q: '상표등록출원', color: '#6366f1' },
      { label: '견적서', q: '견적서', color: '#ff6b4a' }
    ];
    $('quick-chips').innerHTML = chips.map(function (c) {
      return '<button type="button" data-q="' + escapeHtml(c.q) + '" class="chip px-3 py-1.5 rounded-full text-[11.5px] sm:text-xs font-extrabold">' +
        '<span style="color:' + c.color + '">#</span> ' + escapeHtml(c.label) + '</button>';
    }).join('');
    Array.prototype.forEach.call($('quick-chips').querySelectorAll('.chip'), function (b) {
      b.addEventListener('click', function () { setQuery(b.getAttribute('data-q')); });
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
        ? 'background:' + t.solid + ';color:#fff;border-color:' + t.solid + ';box-shadow:0 8px 18px -12px ' + t.solid
        : 'background:' + t.bg + ';color:' + t.fg + ';border-color:' + t.bd;
      return '<button type="button" role="tab" aria-selected="' + active + '" data-cat="' + escapeHtml(c) + '" ' +
        'class="shrink-0 px-3 sm:px-3.5 py-2 rounded-full text-[11.5px] sm:text-[12.5px] font-extrabold border-2 transition active:scale-95" ' +
        'style="' + style + '">' + escapeHtml(c) +
        ' <span style="opacity:.72;font-weight:800">' + n + '</span></button>';
    }).join('');
    Array.prototype.forEach.call($('category-tabs').querySelectorAll('.tab, [data-cat]'), function (b) {
      b.addEventListener('click', function () {
        state.cat = b.getAttribute('data-cat');
        renderTabs();
        render();
      });
    });
  }

  var FILE_STYLE = {
    pdf: { cls: 'btn-coral', icon: 'fa-file-pdf', label: 'PDF 바로 보기' },
    hwp: { cls: '', icon: 'fa-file-lines', label: 'HWP 편집', bg: '#12b981' },
    xlsx: { cls: '', icon: 'fa-file-excel', label: '엑셀', bg: '#ffb200', fg: '#4a3200' },
    docx: { cls: '', icon: 'fa-file-word', label: 'DOCX', bg: '#2f80ff' }
  };

  function fileBtn(fmt) {
    var st = FILE_STYLE[fmt.type] || FILE_STYLE.hwp;
    var url = String(fmt.url || '');
    var isLocal = url.indexOf('http') !== 0;
    var attrs = isLocal
      ? ' download="' + escapeHtml(fmt.filename || '') + '"'
      : ' target="_blank" rel="noopener"';
    var title = (fmt.filename ? fmt.filename + ' 내려받기' : '원본 내려받기');
    if (fmt.type === 'xlsx') title = (fmt.label && fmt.label.indexOf('참고') >= 0
      ? '엑셀 참고본 내려받기 — 서체·여백이 원본과 다릅니다. 제출은 HWP·PDF 원본'
      : '엑셀 편집본 내려받기 — 표 구조를 그대로 옮겼습니다. 제출은 HWP·PDF 원본');
    var style = st.cls ? '' : 'background:' + st.bg + ';color:' + (st.fg || '#fff') + ';';
    return '<a href="' + escapeHtml(url) + '"' + attrs + ' style="' + style + '"' +
      ' class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl ' + st.cls + ' text-[11.5px] sm:text-xs font-extrabold shadow-sm transition active:scale-95" title="' + escapeHtml(title) + '">' +
      '<i class="fa-solid ' + st.icon + ' text-[10px]"></i>' + escapeHtml(fmt.label || st.label) +
      (fmt.size ? '<span style="opacity:.72" class="font-bold">' + kb(fmt.size) + '</span>' : '') + '</a>';
  }

  // ---------- 수정·엑셀판 요청 시트 (앱 안에서 바로 보냅니다) ----------
  var REQ = { open: false, form: null, kind: 'free' };

  function requestKindLabel(kind) {
    return kind === 'excel' ? '엑셀판 요청' : '양식 수정 요청';
  }

  function openRequest(id, kind) {
    var f = idOf(id);
    if (!f) return;
    REQ.open = true;
    REQ.form = f;
    REQ.kind = kind || (f.type === 'free' ? 'free' : 'excel');
    $('req-title').textContent = requestKindLabel(REQ.kind);
    $('req-name').value = f.name;
    $('req-basis').textContent = f.basis || '';
    $('req-body').value = '';
    $('req-status').classList.add('hidden');
    $('req-submit').disabled = false;
    $('req-submit').textContent = '보내기';
    $('request-modal').classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    setTimeout(function () { $('req-body').focus(); }, 60);
  }
  window.openRequest = openRequest;

  function closeRequest() {
    REQ.open = false;
    $('request-modal').classList.add('hidden');
    document.body.style.overflow = '';
  }
  window.closeRequest = closeRequest;

  function submitRequest() {
    var f = REQ.form;
    var body = $('req-body').value.trim();
    var status = $('req-status');
    if (!f) return;
    if (body.length < 2) {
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
    addField('entry.1394172312', '[' + requestKindLabel(REQ.kind) + '] ' + f.name);
    addField('entry.1532672843', body);
    document.body.appendChild(gform);
    gform.submit();
    setTimeout(function () {
      try { document.body.removeChild(gform); document.body.removeChild(ifr); } catch (e) {}
      status.innerHTML = '<i class="fa-solid fa-circle-check mr-1"></i>요청이 서식왕 팀에게 전달됐어요. 반영되면 앱에서 알려 드릴게요.';
      status.className = 'req-status req-ok';
      status.classList.remove('hidden');
      $('req-body').value = '';
      $('req-submit').textContent = '보냈어요';
    }, 1200);
  }
  window.submitRequest = submitRequest;

  function requestBtn(f, kind) {
    var excel = kind === 'excel';
    var label = excel ? '엑셀판 요청' : '이 양식 다시 만들기 요청';
    var icon = excel ? 'fa-file-excel' : 'fa-pen-to-square';
    var style = excel
      ? 'background:#fff7e3;border-color:#ffd37a;color:#8a5a00'
      : 'background:#fff5ee;border-color:#ffc0ad;color:#b3401c';
    return '<button type="button" onclick="openRequest(\'' + escapeHtml(f.id) + '\', \'' + (excel ? 'excel' : 'free') + '\')"' +
      ' style="' + style + '" class="w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl border-2 text-[11px] font-extrabold transition hover:brightness-[.98] active:scale-[.99]">' +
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
    var title = clip('📄 [서식왕] ' + f.name, 90);
    var bits = [];
    if (f.type === 'free') bits.push('자유 양식 · 참고용');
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
    var title = '📄 서식왕 — 정부·은행 공식 서식, 이름만 치면 바로';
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
      'class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl bg-[#fff8ea] hover:bg-[#fff1cf] text-[#8a5a00] border-2 border-[#ffe0a8] text-[11px] font-extrabold transition active:scale-95">' +
      '<i class="fa-solid fa-share-nodes text-[10px]"></i>공유</button>';
  }

  function card(f) {
    var isFree = f.type === 'free';
    var t = theme(f.cat);
    var formats = (f.formats || []).slice().sort(function (a, b) {
      var order = { pdf: 0, hwp: 1, xlsx: 2, docx: 3 };
      return (order[a.type] == null ? 9 : order[a.type]) - (order[b.type] == null ? 9 : order[b.type]);
    }).map(fileBtn).join('');
    var pageLabel = f.pageLabel || (f.type === 'bank' ? '서식함 열기' : '원본 페이지');
    var pageBtn = f.page
      ? '<a href="' + escapeHtml(f.page) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl bg-white hover:bg-[#fff8ea] text-[#7a6448] border-2 border-[#f0e3ca] text-[11px] font-bold transition">' +
        '<i class="fa-solid fa-arrow-up-right-from-square text-[9px] text-[#c0ac8a]"></i>' + escapeHtml(pageLabel) + '</a>'
      : '';
    var hasHwp = (f.formats || []).some(function (x) { return x.type === 'hwp'; });
    var hasXlsx = (f.formats || []).some(function (x) { return x.type === 'xlsx'; });
    var head = isFree
      ? '<span class="badge-cat inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-extrabold" style="background:#fff0ea;color:#b3401c;border:1.5px solid #ffc0ad">' +
        '<i class="fa-solid fa-pen-ruler text-[9px]"></i>자유 양식 · 참고용</span>'
      : '<span class="badge-cat inline-flex items-center px-2.5 py-1 rounded-full text-[10px] font-extrabold" style="background:' + t.bg + ';color:' + t.fg + ';border:1.5px solid ' + t.bd + '">' +
        escapeHtml(f.cat) + '</span>';
    return '<article id="form-' + escapeHtml(f.id) + '" class="card fade-in p-3.5 sm:p-4 flex flex-col gap-2 ' + (isFree ? 'card-free' : '') + '"' +
        (isFree ? '' : ' style="border-color:' + t.bd + '"') + '>' +
      '<div class="flex items-center justify-between gap-2">' + head +
        '<span class="text-[10.5px] font-bold text-[#a6926f] truncate max-w-[55%]" title="' + escapeHtml(f.agency) + '">' + escapeHtml(f.agency) + '</span>' +
      '</div>' +
      '<h3 class="text-[15px] sm:text-[15.5px] font-black text-[#241c14] leading-snug clamp-2">' + escapeHtml(f.name) + '</h3>' +
      (isFree
        ? '<p class="text-[11px] font-bold text-[#b3401c] leading-snug"><i class="fa-solid fa-triangle-exclamation text-[#ff9c7a] mr-1"></i>법정 양식이 아닌 통용 양식으로, 내용은 직접 확인하세요</p>'
        : '<p class="text-[11px] text-[#8a7860] leading-snug clamp-2" title="' + escapeHtml(f.basis) + '"><i class="fa-solid fa-scale-balanced text-[#d8c6a4] mr-1"></i>' + escapeHtml(f.basis) + '</p>') +
      (f.note ? '<p class="text-[11.5px] text-[#6b5a45] leading-snug clamp-2">' + escapeHtml(f.note) + '</p>' : '') +
      '<div class="mt-auto pt-2 flex flex-wrap items-center gap-1.5">' + (formats + pageBtn + shareBtn(f)) + '</div>' +
      (hasHwp && !hasXlsx ? '<p class="text-[10.5px] text-[#a6926f]">엑셀판은 아직 없어요 · 필요하면 요청해 주세요</p>' : '') +
      (hasHwp && !hasXlsx ? '<div>' + requestBtn(f, 'excel') + '</div>' : '') +

      (hasXlsx && !isFree && f.xlsxTier === 'rough'
        ? '<p class="text-[10.5px] text-[#a6926f] leading-snug"><i class="fa-solid fa-circle-info mr-1"></i>참고용 변환본이에요 — 서체·여백이 원본과 달라요</p>'
        : '') +
      (hasXlsx && !isFree && f.xlsxTier !== 'rough'
        ? '<p class="text-[10.5px] text-[#a6926f] leading-snug"><i class="fa-solid fa-circle-check text-[#12b8a6] mr-1"></i>표 구조·한글 검증 통과 — 제출은 HWP·PDF 원본</p>'
        : '') +
      (isFree ? '<div class="pt-1">' + requestBtn(f, 'free') + '</div>' : '') +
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
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-3 py-2 rounded-full bg-[#fff8ea] hover:bg-white border-2 border-[#ffe0a8] hover:border-[#ffb200] text-[11.5px] font-extrabold text-[#7a5a1c] transition">' +
        '<i class="fa-solid ' + s.icon + ' text-[10px] text-[#e59b00]"></i>' + escapeHtml(s.name) + '</a>';
    }).join('');
  }

  function render() {
    var list = filtered();
    var q = state.q.trim();

    $('result-grid').innerHTML = list.slice(0, 400).map(card).join('');
    $('visible-count').textContent = list.length;
    $('result-title').textContent = q
      ? (list.length ? '‘' + q + '’ 검색 결과' : '‘' + q + '’ 공식 서식 없음')
      : (state.cat === '전체' ? '전체 서식' : state.cat + ' 서식');
    var anyFree = list.some(function (f) { return f.type === 'free'; });
    var onlyFree = anyFree && list.every(function (f) { return f.type === 'free'; });
    $('result-sub').textContent = q
      ? (list.length
        ? (onlyFree
          ? '서식왕이 직접 만든 참고용 양식입니다. 법정 서식이 아니므로 제출 전에 내용을 확인하세요.'
          : '소관 기관과 근거가 함께 표시됩니다. 파일은 기관 원본입니다.')
        : '아래 기관 사이트에서 직접 찾아보세요.')
      : '이름을 치면 근거 법령과 원본 파일을 함께 보여 드립니다.';

    var empty = list.length === 0;
    $('empty-state').classList.toggle('hidden', !empty);
    $('result-grid').classList.toggle('hidden', empty);
    renderHint(q, list.length);
    if (empty) {
      $('empty-query').textContent = q || state.cat;
      var rel = q ? relatedFor(q) : null;
      var relForms = rel ? rel.ids.map(idOf).filter(Boolean) : [];
      $('empty-desc').innerHTML = escapeHtml(rel ? rel.tip :
        '색인에 없는 서식입니다. 아래 기관 사이트에서 직접 찾아보세요.');
      if (relForms.length) {
        $('related-wrap').classList.remove('hidden');
        $('related-list').innerHTML = relForms.map(function (f) {
          var fm = (f.formats || [])[0];
          return '<a href="' + escapeHtml(fm ? fm.url : f.page) + '" target="_blank" rel="noopener" class="flex items-center justify-between gap-2 px-3 py-2 rounded-2xl bg-[#fff8ea] hover:bg-[#fff1cf] border-2 border-[#ffe0a8] transition">' +
            '<span class="min-w-0"><span class="block text-xs font-black text-[#241c14] truncate">' + escapeHtml(f.name) + '</span>' +
            '<span class="block text-[10.5px] text-[#8a7860] truncate">' + escapeHtml(f.agency) + ' · ' + escapeHtml(f.basis) + '</span></span>' +
            '<i class="fa-solid fa-download text-[11px] text-[#e59b00] shrink-0"></i></a>';
        }).join('');
      } else {
        $('related-wrap').classList.add('hidden');
      }
      fallbackLinks(q);
    }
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
      return '<a href="' + escapeHtml(href) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-full bg-white border-2 border-[#cfc1ff] text-[11px] font-extrabold text-[#4b31b8] hover:bg-[#f7f2ff] transition">' +
        '<i class="fa-solid fa-file-arrow-down text-[10px] text-[#7c5cff]"></i>' + escapeHtml(f.name) + '</a>';
    }).join('');
    $('free-hint-links').classList.toggle('hidden', !relForms.length);
    wrap.classList.remove('hidden');
  }

  function renderSources() {
    $('source-list').innerHTML = SOURCES.map(function (s) {
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="flex items-center gap-2.5 px-3 py-2.5 rounded-2xl bg-white hover:bg-[#fff8ea] border-2 border-[#f2e3c8] hover:border-[#ffd37a] transition group">' +
        '<span class="w-8 h-8 rounded-xl bg-[#fff4dd] border border-[#ffe0a8] flex items-center justify-center shrink-0"><i class="fa-solid fa-landmark text-[11px] text-[#e59b00]"></i></span>' +
        '<span class="min-w-0"><span class="block text-xs font-black text-[#241c14] truncate">' + escapeHtml(s.name) + '</span>' +
        '<span class="block text-[10.5px] text-[#8a7860] truncate">' + escapeHtml(s.desc) + '</span></span></a>';
    }).join('');
  }

  // ---------- 이벤트 ----------
  var timer = null;
  function setQuery(q) {
    state.q = q;
    if (String(q).trim()) { state.cat = '전체'; renderTabs(); }
    var input = $('search-input');
    if (input.value !== q) input.value = q;
    $('clear-btn').classList.toggle('hidden', !q);
    render();
    if (q) window.scrollTo({ top: Math.max(0, document.querySelector('#category-tabs').getBoundingClientRect().top + window.scrollY - 130), behavior: 'smooth' });
  }
  window.setQuery = setQuery;

  function onInput() {
    var v = $('search-input').value;
    state.q = v;
    if (v.trim() && state.cat !== '전체') { state.cat = '전체'; renderTabs(); }
    $('clear-btn').classList.toggle('hidden', !v);
    clearTimeout(timer);
    timer = setTimeout(render, 90);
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
    state.q = $('search-input').value;
    render();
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
    var official = FORMS.filter(function (f) { return f.type !== 'free'; }).length;
    var free = FORMS.length - official;
    $('stat-count').textContent = official;
    if (free) {
      $('stat-free').textContent = free;
      $('stat-free-wrap').classList.remove('hidden');
    }
    $('stat-verified').textContent = VERIFIED || '-';
    $('footer-verified').textContent = VERIFIED || '-';
    $('info-verified').textContent = VERIFIED || '-';
    renderChips();
    renderTabs();
    renderSources();

    // 공유 링크로 들어왔으면 그 서식명으로 검색해 목록 앞에 두고, 카드로 내려간다
    var shared = readSharedLink();
    if (shared.q) {
      state.q = shared.q;
      $('search-input').value = shared.q;
      $('clear-btn').classList.remove('hidden');
    }
    render();
    if (shared.id) setTimeout(function () { revealSharedForm(shared.id); }, 60);

    $('search-input').addEventListener('input', onInput);
    $('search-input').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); window.runSearchNow(); this.blur(); }
      if (e.key === 'Escape') window.clearSearch();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { closeInfo(); closeRequest(); }
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
