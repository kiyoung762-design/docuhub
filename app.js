/* 문서 허브 — 검색·렌더링 (의존성 없음) */
(function () {
  'use strict';

  var FORMS = window.DOCUHUB_FORMS || [];
  var CATS = window.DOCUHUB_CATEGORIES || ['전체'];
  var VERIFIED = window.DOCUHUB_VERIFIED || '';

  var SOURCES = [
    { name: '법제처 국가법령정보센터', desc: '법령 별지서식 원본 (HWP·PDF)', url: 'https://www.law.go.kr/LSW/lsBylSc.do?menuId=9&subMenuId=55&tabMenuId=261&tabMenuIdx=1&section=bylNm&outmax=60&pg=1&selSort=30asc&query=' },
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
    'free-quote', 'free-statement', 'free-content-cert', 'free-attorney', 'free-resignation'];

  var state = { q: '', cat: '전체' };

  var $ = function (id) { return document.getElementById(id); };

  function norm(s) {
    return String(s || '')
      .toLowerCase()
      .replace(/[\u318d\u00b7\u2027\u30fb\uff65]/g, '') // 가운뎃점류 제거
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

    // 여러 단어 검색: 모든 단어가 어딘가에 있어야 함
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
      { label: '견적서', q: '견적서' },
      { label: '입찰참가신청서', q: '입찰참가신청서' },
      { label: '표준근로계약서', q: '근로계약서' },
      { label: '사업자등록', q: '사업자등록' },
      { label: '하도급계약', q: '하도급' },
      { label: '부가가치세', q: '부가가치세' },
      { label: '위임장', q: '위임장' },
      { label: '사직서', q: '사직서' },
      { label: '은행 서식', q: '은행' }
    ];
    $('quick-chips').innerHTML = chips.map(function (c) {
      return '<button type="button" data-q="' + escapeHtml(c.q) + '" class="chip px-2.5 py-1.5 rounded-full bg-white/80 hover:bg-white border border-slate-200 hover:border-indigo-300 text-[11px] sm:text-xs font-semibold text-slate-600 hover:text-indigo-700 transition">' +
        escapeHtml(c.label) + '</button>';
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
      var active = state.cat === c;
      return '<button type="button" role="tab" aria-selected="' + active + '" data-cat="' + escapeHtml(c) + '" class="tab shrink-0 px-3 py-1.5 rounded-xl text-[11.5px] sm:text-xs font-bold transition ' +
        (active ? 'tab-active' : 'text-slate-600 hover:bg-slate-100') + '">' + escapeHtml(c) +
        ' <span class="' + (active ? 'text-indigo-100' : 'text-slate-400') + ' font-semibold">' + n + '</span></button>';
    }).join('');
    Array.prototype.forEach.call($('category-tabs').querySelectorAll('.tab'), function (b) {
      b.addEventListener('click', function () {
        state.cat = b.getAttribute('data-cat');
        renderTabs();
        render();
      });
    });
  }

  function badgeClass(cat) {
    switch (cat) {
      case '조달·국가계약': return 'bg-blue-50 text-blue-700 border-blue-200';
      case '세무·사업자': return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case '민원·증명': return 'bg-sky-50 text-sky-700 border-sky-200';
      case '인사·노무': return 'bg-violet-50 text-violet-700 border-violet-200';
      case '건설·설비·안전': return 'bg-amber-50 text-amber-700 border-amber-200';
      case '계약·하도급': return 'bg-indigo-50 text-indigo-700 border-indigo-200';
      case '은행': return 'bg-slate-100 text-slate-700 border-slate-300';
      case '자유 양식': return 'bg-orange-50 text-orange-700 border-orange-300';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  }

  var FILE_STYLE = {
    pdf: { cls: 'bg-rose-600 hover:bg-rose-700 text-white', icon: 'fa-file-pdf', label: 'PDF' },
    hwp: { cls: 'bg-emerald-600 hover:bg-emerald-700 text-white', icon: 'fa-file-lines', label: 'HWP' },
    xlsx: { cls: 'bg-teal-600 hover:bg-teal-700 text-white', icon: 'fa-file-excel', label: 'XLSX' },
    docx: { cls: 'bg-sky-600 hover:bg-sky-700 text-white', icon: 'fa-file-word', label: 'DOCX' }
  };

  function fileBtn(fmt) {
    var st = FILE_STYLE[fmt.type] || FILE_STYLE.hwp;
    var url = String(fmt.url || '');
    var isLocal = url.indexOf('http') !== 0; // 앱이 직접 만든 파일 = 같은 저장소 안
    var attrs = isLocal
      ? ' download="' + escapeHtml(fmt.filename || '') + '"'
      : ' target="_blank" rel="noopener"';
    var title = fmt.filename ? fmt.filename + ' 내려받기' : '원본 다운로드';
    return '<a href="' + escapeHtml(url) + '"' + attrs +
      ' class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg ' + st.cls + ' text-[11px] sm:text-xs font-bold shadow-sm transition" title="' + escapeHtml(title) + '">' +
      '<i class="fa-solid ' + st.icon + ' text-[10px]"></i>' + escapeHtml(fmt.label || st.label) +
      (fmt.size ? '<span class="opacity-75 font-semibold">' + kb(fmt.size) + '</span>' : '') + '</a>';
  }

  // 자유 양식 수정 요청 (메일)
  var REQUEST_MAIL = 'kiyoung762@gmail.com';

  function requestMailto(f) {
    var files = (f.formats || []).map(function (x) { return x.filename || x.url; }).join(', ');
    var body = [
      '어떤 부분을 어떻게 바꾸면 좋을지 적어 주세요.',
      '',
      '· 서식명: ' + f.name,
      '· 받은 파일: ' + files,
      '· 바꾸고 싶은 점:',
      '  - ',
      '· 새로 필요한 칸이나 항목:',
      '  - ',
      '· 참고 자료(링크나 파일 이름):',
      '  - '
    ].join('\n');
    return 'mailto:' + REQUEST_MAIL +
      '?subject=' + encodeURIComponent('[서식왕] 양식 수정 요청 - ' + f.name) +
      '&body=' + encodeURIComponent(body);
  }

  function requestBtn(f) {
    return '<a href="' + escapeHtml(requestMailto(f)) + '"' +
      ' class="w-full inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white border border-orange-300 text-orange-800 hover:bg-orange-50 text-[11px] font-bold transition"' +
      ' title="메일로 바꿀 점을 적어 보내면 다음 업데이트에 반영합니다">' +
      '<i class="fa-solid fa-pen-to-square text-[10px]"></i>이 양식 다시 만들기 요청</a>';
  }

  function card(f) {
    var isFree = f.type === 'free';
    var formats = (f.formats || []).map(fileBtn).join('');
    var pageLabel = f.pageLabel || (f.type === 'bank' ? '서식함 열기' : '원본 페이지');
    var pageBtn = f.page
      ? '<a href="' + escapeHtml(f.page) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 text-[11px] sm:text-xs font-semibold transition">' +
        '<i class="fa-solid fa-arrow-up-right-from-square text-[10px] text-slate-400"></i>' + escapeHtml(pageLabel) + '</a>'
      : '';
    var primary = formats || pageBtn;
    var head = isFree
      ? '<span class="badge-cat inline-flex items-center gap-1 px-2 py-0.5 rounded-md border border-orange-300 bg-orange-50 text-orange-700 text-[10px] font-bold">' +
        '<i class="fa-solid fa-pen-ruler text-[9px]"></i>자유 양식 · 참고용</span>'
      : '<span class="badge-cat inline-flex items-center px-2 py-0.5 rounded-md border text-[10px] font-bold ' + badgeClass(f.cat) + '">' + escapeHtml(f.cat) + '</span>';
    return '<article class="card fade-in bg-white rounded-2xl border p-3.5 sm:p-4 flex flex-col gap-2 shadow-sm ' +
        (isFree ? 'border-orange-200 card-free' : 'border-slate-200') + '">' +
      '<div class="flex items-center justify-between gap-2">' + head +
        '<span class="text-[10.5px] font-semibold text-slate-500 truncate max-w-[55%]" title="' + escapeHtml(f.agency) + '">' + escapeHtml(f.agency) + '</span>' +
      '</div>' +
      '<h3 class="text-[14.5px] sm:text-[15px] font-extrabold text-slate-900 leading-snug clamp-2">' + escapeHtml(f.name) + '</h3>' +
      (isFree
        ? '<p class="text-[11px] font-semibold text-orange-700 leading-snug"><i class="fa-solid fa-triangle-exclamation text-orange-400 mr-1"></i>법정 양식이 아닌 통용 양식으로, 내용은 직접 확인하세요</p>'
        : '<p class="text-[11px] text-slate-500 leading-snug clamp-2" title="' + escapeHtml(f.basis) + '"><i class="fa-solid fa-scale-balanced text-slate-300 mr-1"></i>' + escapeHtml(f.basis) + '</p>') +
      (f.note ? '<p class="text-[11px] text-slate-500 leading-snug clamp-2">' + escapeHtml(f.note) + '</p>' : '') +
      '<div class="mt-auto pt-2 flex flex-wrap items-center gap-1.5">' +
        (formats ? formats + pageBtn : pageBtn) +
      '</div>' +
      (isFree ? '<div class="pt-1">' + requestBtn(f) + '</div>' : '') +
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
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-50 hover:bg-white border border-slate-200 hover:border-indigo-300 text-[11.5px] font-semibold text-slate-700 transition">' +
        '<i class="fa-solid ' + s.icon + ' text-[10px] text-indigo-500"></i>' + escapeHtml(s.name) + '</a>';
    }).join('');
  }

  function render() {
    var list = filtered();
    var q = state.q.trim();

    $('result-grid').innerHTML = list.slice(0, 120).map(card).join('');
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
          return '<a href="' + escapeHtml(fm ? fm.url : f.page) + '" target="_blank" rel="noopener" class="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-50 hover:bg-indigo-50 border border-slate-200 hover:border-indigo-200 transition">' +
            '<span class="min-w-0"><span class="block text-xs font-bold text-slate-800 truncate">' + escapeHtml(f.name) + '</span>' +
            '<span class="block text-[10.5px] text-slate-500 truncate">' + escapeHtml(f.agency) + ' · ' + escapeHtml(f.basis) + '</span></span>' +
            '<i class="fa-solid fa-download text-[11px] text-indigo-500 shrink-0"></i></a>';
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
      return '<a href="' + escapeHtml(href) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white border border-indigo-200 text-[11px] font-semibold text-indigo-800 hover:bg-indigo-50 transition">' +
        '<i class="fa-solid fa-file-arrow-down text-[10px] text-indigo-500"></i>' + escapeHtml(f.name) + '</a>';
    }).join('');
    $('free-hint-links').classList.toggle('hidden', !relForms.length);
    wrap.classList.remove('hidden');
  }

  function renderSources() {
    $('source-list').innerHTML = SOURCES.map(function (s) {
      return '<a href="' + escapeHtml(s.url) + '" target="_blank" rel="noopener" class="flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-slate-50 hover:bg-white border border-slate-200 hover:border-indigo-300 transition group">' +
        '<span class="w-7 h-7 rounded-lg bg-white border border-slate-200 flex items-center justify-center shrink-0"><i class="fa-solid fa-landmark text-[11px] text-indigo-500"></i></span>' +
        '<span class="min-w-0"><span class="block text-xs font-bold text-slate-800 truncate">' + escapeHtml(s.name) + '</span>' +
        '<span class="block text-[10.5px] text-slate-500 truncate">' + escapeHtml(s.desc) + '</span></span></a>';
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
    if (q) window.scrollTo({ top: Math.max(0, document.querySelector('#category-tabs').getBoundingClientRect().top + window.scrollY - 120), behavior: 'smooth' });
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
    render();
    $('search-input').addEventListener('input', onInput);
    $('search-input').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); window.runSearchNow(); this.blur(); }
      if (e.key === 'Escape') window.clearSearch();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeInfo();
    });
    // 첫 화면: 전체 목록에서 시작
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
