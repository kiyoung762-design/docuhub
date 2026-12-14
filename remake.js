// 서식왕 — '바로 다시 만들기' (remake.js)
//
// 카드의 [바로 다시 만들기] 한 번이면, 고르는 창 없이 정해진 실무 양식 틀에 맞춰
// 새 문서 초안을 바로 만들어 화면에 펴 줍니다. (비즈폼·예스폼식 문서 구성:
// 문서번호 · 결재란 · 제목 · 격자 표 · 작성요령 · 붙임)
// 만든 문서는 화면에서 인쇄/PDF 저장, 워드(.doc)·HTML 내려받기, 새 번호로 다시 만들기.
//
// 서버·AI 호출 없이 브라우저 안에서만 만듭니다(법정 서식은 대상이 아님 — 자유/민간 양식만).
(function () {
  'use strict';

  var SEQ = 0;
  var cur = null;            // { form, html }
  var sheet = null;

  function $(id) { return document.getElementById(id); }
  function U() { return window.DOCUHUB_UI || null; }
  function esc(s) {
    var u = U();
    if (u && u.esc) return u.esc(s);
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function today() {
    var d = new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }
  function docNo() {
    SEQ += 1;
    var d = new Date();
    return 'S' + String(d.getFullYear()).slice(2) + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(SEQ);
  }
  var DEPT_BY_CAT = {
    '회사·영업': '영업부', '회사·기획비서': '기획비서실', '회사·경리': '경리부', '회사·인사': '인사부',
    '회사·총무': '총무부', '회사·관리': '관리부', '회사·건설': '건설부', '회사·자재생산': '자재생산부',
    '회사·구매': '구매부', '회사·품질관리': '품질관리부', '회사·개발': '개발부', '회사·무역': '무역부',
    '회사·경영': '경영부', '회사·기업일반': '기업일반', '회사·서비스': '서비스부'
  };
  function deptOf(f) {
    var a = String(f.agency || '');
    var m = a.match(/·\s*([^\s·]+부|[^\s·]+실|[^\s·]+팀)/);
    if (m) return m[1];
    if (a.indexOf('인사부') >= 0) return '인사부';
    if (a.indexOf('경리부') >= 0) return '경리부';
    if (a.indexOf('총무부') >= 0) return '총무부';
    if (a.indexOf('서비스부') >= 0) return '서비스부';
    if (DEPT_BY_CAT[f.cat]) return DEPT_BY_CAT[f.cat];
    return '담당부서';
  }
  function has(name, words) {
    for (var i = 0; i < words.length; i++) if (name.indexOf(words[i]) >= 0) return true;
    return false;
  }

  // ---------- 문서 조각 ----------
  function row(label, content, opt) {
    opt = opt || {};
    return '<tr>' + (label === null ? '' : '<th' + (opt.w ? ' style="width:' + opt.w + '"' : '') + '>' + lab(label) + '</th>') +
      '<td' + (opt.cls ? ' class="' + opt.cls + '"' : '') + (opt.colspan ? ' colspan="' + opt.colspan + '"' : '') + '>' + (content || '&nbsp;') + '</td></tr>';
  }
  function lab(s) { return esc(s).replace(/\n/g, '<br>'); }
  function tbl(inner) { return '<table class="d-tbl">' + inner + '</table>'; }
  function blank(n) { var s = ''; for (var i = 0; i < n; i++) s += '<td class="cl">&nbsp;</td>'; return '<tr>' + s + '</tr>'; }
  function h(t) { return '<p class="d-h">' + esc(t) + '</p>'; }
  function p(t) { return '<p class="d-p">' + esc(t) + '</p>'; }

  function signBox() {
    return '<table class="d-sign"><tr><th colspan="3">결　재</th></tr>' +
      '<tr><th>담당</th><th>부서장</th><th>대표</th></tr>' +
      '<tr><td class="box"></td><td class="box"></td><td class="box"></td></tr></table>';
  }

  function header(f, no) {
    return '<div class="d-top"><div class="d-meta">' +
      '<div>문서번호 : ' + esc(no) + '</div>' +
      '<div>작성일자 : ' + today() + '</div>' +
      '<div>작성부서 : ' + esc(deptOf(f)) + '</div>' +
      '</div>' + signBox() + '</div>';
  }

  function titleBox(title) {
    return '<div class="d-title">' + esc(title) + '</div><div class="d-rule"></div>';
  }

  function guide(f, extra) {
    var lines = (extra || []).slice();
    if (f.note) lines.push(f.note);
    lines.push('표의 빈 칸은 ○○로 두었습니다. 실제 내용으로 바꿔 쓰세요.');
    lines.push('금액·기한·권리관계가 걸린 문서는 상대방과 한 번 더 확인한 뒤 서명하세요.');
    return '<div class="d-guide"><b>작성요령</b><ul>' + lines.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
  }

  function foot() {
    return '<div class="d-foot">서식왕에서 만든 초안입니다 · 제출 전 내용을 확인하세요</div>';
  }

  // ---------- 양식별 본문 ----------
  function tQuote(f, no) {
    return header(f, no) + titleBox('견 적 서') +
      tbl(
        '<tr><th rowspan="5" style="width:74px">공<br>급<br>자</th>' + '<th style="width:92px">상　호</th><td>&nbsp;</td>' +
        '<th rowspan="5" style="width:74px">공<br>급<br>받<br>는<br>자</th><th style="width:92px">상　호</th><td>&nbsp;</td></tr>' +
        '<tr><th>사업자번호</th><td>&nbsp;</td><th>사업자번호</th><td>&nbsp;</td></tr>' +
        '<tr><th>대 표 자</th><td>&nbsp;</td><th>대 표 자</th><td>&nbsp;</td></tr>' +
        '<tr><th>주　　소</th><td>&nbsp;</td><th>주　　소</th><td>&nbsp;</td></tr>' +
        '<tr><th>연 락 처</th><td>&nbsp;</td><th>연 락 처</th><td>&nbsp;</td></tr>'
      ) +
      '<p class="d-p">아래와 같이 견적합니다.</p>' +
      tbl('<tr><th style="width:46px">연번</th><th>품　명</th><th style="width:110px">규　격</th><th style="width:56px">수량</th>' +
        '<th style="width:88px">단가</th><th style="width:100px">공급가액</th><th style="width:84px">세액</th></tr>' +
        '<tr><td class="cl">1</td><td>&nbsp;</td><td>&nbsp;</td><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td></tr>' +
        blank(7) + blank(7) + blank(7) +
        '<tr><th colspan="5">합　계</th><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td></tr>' +
        '<tr><th colspan="5">공급가액 / 부가세 / 총액</th><td class="cl" colspan="2">&nbsp;</td></tr>') +
      tbl(row('견적 유효기간', '발행일로부터 00일') + row('결제조건', '') + row('비　　고', '')) +
      '<p class="d-p" style="text-align:center;margin-top:18px">위와 같이 견적합니다.</p>' +
      '<p class="d-p" style="text-align:center;margin-top:10px">' + today() + '<br>공급자 : 　　　　　　　　　(인)</p>' +
      guide(f, ['수량×단가와 합계가 자동으로 맞는지 확인하세요.']);
  }

  function tTrade(f, no) {
    return header(f, no) + titleBox('거 래 명 세 표') +
      tbl(row('거래일자', today()) + row('거래처', '') + row('사업자번호', '') + row('대표자', '')) +
      tbl('<tr><th style="width:46px">연번</th><th>품　명</th><th style="width:110px">규　격</th><th style="width:56px">수량</th>' +
        '<th style="width:88px">단가</th><th style="width:100px">금　액</th><th style="width:88px">비　고</th></tr>' +
        '<tr><td class="cl">1</td><td>&nbsp;</td><td>&nbsp;</td><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td><td class="cl">&nbsp;</td><td>&nbsp;</td></tr>' +
        blank(7) + blank(7) + blank(7) +
        '<tr><th colspan="5">합계금액</th><td class="cl">&nbsp;</td><td>&nbsp;</td></tr>') +
      tbl(row('영수금액', '') + row('미수금액', '') + row('인수자', '　　　　　　(인)')) +
      guide(f);
  }

  function tDelegate(f, no) {
    return header(f, no) + titleBox('위 임 장') +
      tbl(row('위임인', '성명 : 　　　　　　　　(인)\n주민등록번호 : \n주소 : ') +
        row('수임인', '성명 : 　　　　　　　　(인)\n주민등록번호 : \n주소 : ') +
        row('위임사항', '&nbsp;', { cls: 'tall' }) +
        row('위임기간', today() + ' ~ 　　.　　.　　') +
        row('제출처', '')) +
      p('본인은 위 사람에게 위 사항에 관한 일체의 권한을 위임합니다.') +
      '<p class="d-p" style="text-align:center;margin-top:20px">' + today() + '</p>' +
      '<p class="d-p" style="text-align:center">위임인 : 　　　　　　　　　(인)</p>' +
      guide(f, ['위임인·수임인의 인감(또는 서명)이 있어야 접수됩니다.']);
  }

  function tConsent(f, no) {
    return header(f, no) + titleBox('동 의 서') +
      tbl(row('동의자', '성명 : 　　　　　　　　(인)\n연락처 : \n주소 : ') +
        row('대상', '') + row('동의 내용', '&nbsp;', { cls: 'tall' }) +
        row('동의 범위·기간', '') + row('동의 철회', '언제든지 서면으로 철회할 수 있습니다.')) +
      p('본인은 위 내용을 충분히 설명 듣고 이에 동의합니다.') +
      '<p class="d-p" style="text-align:center;margin-top:20px">' + today() + '</p>' +
      '<p class="d-p" style="text-align:center">동의자 : 　　　　　　　　　(인)</p>' +
      guide(f);
  }

  function tContract(f, no) {
    return header(f, no) + titleBox(f.name.replace(/\s*\(.*?\)\s*/g, '') || '계 약 서') +
      tbl(row('계약 상대방', '상호 : \n대표자 : \n사업자번호 : \n주소 : ') +
        row('계 약 명', '') + row('계약 기간', today() + ' ~ 　　.　　.　　') +
        row('계약 금액', '금 　　　　　　　원정(₩　　　　　　　)') +
        row('대금 지급', '') + row('특약 사항', '&nbsp;', { cls: 'tall' })) +
      h('조 항') +
      p('제1조 (목적) 이 계약은 위 계약명의 업무를 수행하는 데 필요한 사항을 정함을 목적으로 한다.') +
      p('제2조 (업무의 범위) 계약 상대방은 계약명에 정한 업무를 성실히 수행하고, 계약기간 안에 결과물을 제공한다.') +
      p('제3조 (대금의 지급) 발주자는 결과물 확인 후 00일 안에 대금을 지급한다.') +
      p('제4조 (계약의 해지) 당사자 일방이 계약을 위반한 때 상대방은 서면으로 계약을 해지할 수 있다.') +
      p('제5조 (분쟁의 해결) 이 계약에 정하지 않은 사항은 당사자 간 합의로 정하고, 분쟁은 관할 법원에 따른다.') +
      '<p class="d-p" style="text-align:center;margin-top:22px">' + today() + '</p>' +
      tbl('<tr><th style="width:50%">발주자</th><th>계약 상대방</th></tr>' +
        '<tr><td class="tall cl">(서명 또는 인)</td><td class="tall cl">(서명 또는 인)</td></tr>') +
      guide(f, ['조항은 발주처가 요구하는 내용에 맞춰 고쳐 쓰세요.']);
  }

  function tReport(f, no) {
    return header(f, no) + titleBox(f.name.replace(/\s*\(.*?\)\s*/g, '') || '업 무 보 고') +
      tbl(row('보고 제목', '') + row('작성자', deptOf(f) + ' 　　　　　　(인)') +
        row('보고일자', today()) + row('보고 대상', '')) +
      h('1. 개　　　요') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
      h('2. 추진 내용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      h('3. 결과 및 평가') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      h('4. 향후 계획') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
      guide(f);
  }

  function tApply(f, no) {
    return header(f, no) + titleBox(f.name.replace(/\s*\(.*?\)\s*/g, '') || '신 청 서') +
      tbl(row('신 청 인', '성명(상호) : \n연락처 : \n주소 : ') +
        row('신 청 구 분', '□ 신규　　□ 변경　　□ 취소') +
        row('신 청 내 용', '&nbsp;', { cls: 'tall2' }) +
        row('첨 부 서 류', '1. \n2. ') +
        row('확 인 사 항', '위 신청 내용이 사실임을 확인합니다.')) +
      '<p class="d-p" style="text-align:center;margin-top:18px">' + today() + '</p>' +
      '<p class="d-p" style="text-align:center">신청인 : 　　　　　　　　　(인)</p>' +
      guide(f, ['첨부서류는 접수처가 요구하는 것만 넣으면 됩니다.']);
  }

  function tNotice(f, no) {
    return header(f, no) + titleBox(f.name.replace(/\s*\(.*?\)\s*/g, '') || '안 내 문') +
      tbl(row('수　신', '') + row('발　신', deptOf(f)) + row('제　목', f.name) + row('발송일', today())) +
      p('1. 귀사의 무궁한 발전을 기원합니다.') +
      p('2. 아래와 같은 사항을 안내드리니 업무에 참고하시기 바랍니다.') +
      tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      p('3. 기타 문의 사항은 담당자에게 연락해 주시기 바랍니다.') +
      tbl(row('담 당 자', '') + row('연 락 처', '') + row('붙　　임', '')) +
      guide(f);
  }

  function tDefault(f, no) {
    return header(f, no) + titleBox(f.name.replace(/\s*\(.*?\)\s*/g, '') || '문 서') +
      tbl(row('문 서 명', f.name) + row('작성부서', deptOf(f)) + row('작성일자', today()) +
        row('근거·비고', f.basis || '법정 서식 아님 · 회사 관용 양식')) +
      h('내　　　용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      tbl(row('확 인 자', '　　　　　　(인)')) +
      guide(f);
  }

  var TEMPLATES = [
    { k: ['견적'], build: tQuote },
    { k: ['거래명세', '명세표', '거래 내역'], build: tTrade },
    { k: ['위임'], build: tDelegate },
    { k: ['동의'], build: tConsent },
    { k: ['계약', '약정', '협약'], build: tContract },
    { k: ['보고', '일지', '회의록', '결과'], build: tReport },
    { k: ['신청', '요청', '청구', '접수'], build: tApply },
    { k: ['통보', '안내', '공문', '내용증명', '독촉', '요구서'], build: tNotice }
  ];

  function pick(f) {
    var n = String(f.name || '');
    for (var i = 0; i < TEMPLATES.length; i++) if (has(n, TEMPLATES[i].k)) return TEMPLATES[i].build;
    return tDefault;
  }

  function build(f) {
    var no = docNo();
    var body = pick(f)(f, no);
    return '<div class="d-sheet">' + body + foot() + '</div>';
  }

  // ---------- 화면(시트) ----------
  var CSS = '' +
    '#remake-sheet{position:fixed;inset:0;z-index:70;display:flex;align-items:flex-end;justify-content:center;background:rgba(42,33,24,.55)}' +
    '@media(min-width:640px){#remake-sheet{align-items:center;padding:16px}}' +
    '#remake-sheet .rm-box{background:#fff;width:100%;max-width:900px;border-radius:22px 22px 0 0;border:2px solid #ffe0a8;display:flex;flex-direction:column;max-height:94vh;overflow:hidden}' +
    '@media(min-width:640px){#remake-sheet .rm-box{border-radius:22px}}' +
    '#remake-sheet .rm-top{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:12px 16px;border-bottom:1px solid #ffe9c7;background:#fffdf8;flex:none}' +
    '#remake-sheet .rm-title{font-size:13.5px;font-weight:900;color:#241c14}' +
    '#remake-sheet .rm-tools{display:flex;gap:6px;flex-wrap:wrap;padding:10px 16px;border-bottom:1px solid #f0e3ca;background:#fff;flex:none}' +
    '#remake-sheet .rm-btn{display:inline-flex;align-items:center;gap:5px;padding:8px 12px;border-radius:12px;font-size:11.5px;font-weight:900;border:2px solid #f0e3ca;background:#fff;color:#7a6448}' +
    '#remake-sheet .rm-btn.main{background:linear-gradient(180deg,#ff8a6b,#ff5f3c);color:#fff;border-color:transparent}' +
    '#remake-sheet .rm-btn:active{transform:scale(.97)}' +
    '#remake-sheet .rm-body{overflow:auto;background:#f3efe6;padding:12px;flex:1}' +
    '#remake-sheet .d-sheet{background:#fff;margin:0 auto;padding:34px 34px 26px;font-family:"Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",sans-serif;color:#111;font-size:12px;line-height:1.6;max-width:760px;box-shadow:0 6px 18px -12px #00000055}' +
    '#remake-sheet .d-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}' +
    '#remake-sheet .d-meta{font-size:11px;color:#333;line-height:1.9}' +
    '#remake-sheet .d-sign{width:186px;border-collapse:collapse;table-layout:fixed}' +
    '#remake-sheet .d-sign th,#remake-sheet .d-sign td{border:1px solid #444;text-align:center;font-size:10px;padding:3px 0;font-weight:700}' +
    '#remake-sheet .d-sign .box{height:34px}' +
    '#remake-sheet .d-title{text-align:center;font-size:20px;font-weight:800;letter-spacing:.14em;margin:22px 0 8px}' +
    '#remake-sheet .d-rule{height:2px;background:#222;margin:0 0 16px}' +
    '#remake-sheet .d-tbl{width:100%;border-collapse:collapse;margin:0 0 10px;table-layout:fixed}' +
    '#remake-sheet .d-tbl th{background:#f5f5f5;border:1px solid #444;font-weight:700;padding:5px 6px;font-size:11px;text-align:center;word-break:keep-all}' +
    '#remake-sheet .d-tbl td{border:1px solid #444;padding:5px 7px;font-size:11.5px;height:24px;vertical-align:top;word-break:keep-all}' +
    '#remake-sheet .d-tbl .tall{height:70px}' +
    '#remake-sheet .d-tbl .tall2{height:120px}' +
    '#remake-sheet .cl{text-align:center}' +
    '#remake-sheet .d-h{font-weight:800;font-size:12px;margin:12px 0 5px}' +
    '#remake-sheet .d-p{margin:4px 0;font-size:11.5px}' +
    '#remake-sheet .d-guide{border:1px solid #bbb;background:#fafafa;padding:9px 12px;margin-top:16px;font-size:10.5px;color:#333}' +
    '#remake-sheet .d-guide ul{margin:4px 0 0;padding-left:16px;list-style:disc}' +
    '#remake-sheet .d-guide li{margin:2px 0}' +
    '#remake-sheet .d-foot{margin-top:12px;font-size:10px;color:#888;text-align:center}';

  function ensureSheet() {
    if (sheet) return sheet;
    var st = document.createElement('style');
    st.id = 'remake-style';
    st.textContent = CSS;
    document.head.appendChild(st);

    sheet = document.createElement('div');
    sheet.id = 'remake-sheet';
    sheet.className = 'hidden';
    sheet.innerHTML =
      '<div class="rm-box" role="dialog" aria-modal="true" aria-label="새로 만든 문서">' +
        '<div class="rm-top"><div class="rm-title" id="rm-title">새로 만든 문서</div>' +
          '<button type="button" class="rm-btn" data-rm-close><i class="fa-solid fa-xmark"></i>닫기</button></div>' +
        '<div class="rm-tools">' +
          '<button type="button" class="rm-btn main" data-rm-print><i class="fa-solid fa-print"></i>인쇄 · PDF로 저장</button>' +
          '<button type="button" class="rm-btn" data-rm-doc><i class="fa-solid fa-file-word"></i>워드(.doc) 내려받기</button>' +
          '<button type="button" class="rm-btn" data-rm-html><i class="fa-solid fa-code"></i>HTML 내려받기</button>' +
          '<button type="button" class="rm-btn" data-rm-again><i class="fa-solid fa-rotate"></i>새 번호로 다시</button>' +
        '</div>' +
        '<div class="rm-body" id="rm-body"></div>' +
      '</div>';
    sheet.style.display = 'none';
    document.body.appendChild(sheet);

    sheet.addEventListener('click', function (e) {
      var t = e.target;
      if (t === sheet || (t.closest && t.closest('[data-rm-close]'))) { close(); return; }
      if (t.closest && t.closest('[data-rm-print]')) { printDoc(); return; }
      if (t.closest && t.closest('[data-rm-doc]')) { download('doc'); return; }
      if (t.closest && t.closest('[data-rm-html]')) { download('html'); return; }
      if (t.closest && t.closest('[data-rm-again]')) { if (cur) open(cur.form); return; }
    });
    return sheet;
  }

  function standalone() {
    return '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>' + esc(cur ? cur.form.name : '문서') + '</title>' +
      '<style>@page{size:A4;margin:16mm 14mm}body{margin:0;background:#fff}' +
      CSS.replace(/#remake-sheet /g, '') + '</style></head><body>' + (cur ? cur.html : '') + '</body></html>';
  }

  function open(f) {
    if (!f) return;
    ensureSheet();
    cur = { form: f, html: build(f) };
    $('rm-body').innerHTML = cur.html;
    $('rm-title').textContent = f.name + ' · 새 문서';
    sheet.classList.remove('hidden');
    sheet.style.display = 'flex';
    document.body.style.overflow = 'hidden';
    var body = $('rm-body');
    if (body) body.scrollTop = 0;
  }

  function close() {
    if (!sheet) return;
    sheet.classList.add('hidden');
    sheet.style.display = 'none';
    document.body.style.overflow = '';
  }

  function printDoc() {
    if (!cur) return;
    var frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;opacity:0';
    document.body.appendChild(frame);
    var d = frame.contentWindow.document;
    d.open(); d.write(standalone()); d.close();
    setTimeout(function () {
      try { frame.contentWindow.focus(); frame.contentWindow.print(); } catch (e) {}
      setTimeout(function () { if (frame.parentNode) frame.parentNode.removeChild(frame); }, 1500);
    }, 120);
  }

  function download(kind) {
    if (!cur) return;
    var html = standalone();
    var name = (cur.form.name || '문서').replace(/[\\/:*?"<>|]/g, '').trim();
    var blob = new Blob(['\ufeff' + html], { type: kind === 'doc' ? 'application/msword' : 'text/html;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name + '_초안.' + (kind === 'doc' ? 'doc' : 'html');
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  }

  // 카드의 [바로 다시 만들기] — 고르는 창 없이 곧바로 만든다(진행 표시만)
  function bind() {
    if (window.__remakeBound) return;
    window.__remakeBound = true;
    document.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-remake]') : null;
      if (!el || el.getAttribute('data-rm-busy') === '1') return;
      var id = el.getAttribute('data-remake');
      var u = U();
      var f = u && u.idOf ? u.idOf(id) : null;
      if (!f) return;
      var html = el.innerHTML;
      el.setAttribute('data-rm-busy', '1');
      el.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i>만드는 중…';
      setTimeout(function () {
        el.removeAttribute('data-rm-busy');
        el.innerHTML = html;
        open(f);
      }, 550);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && sheet && sheet.style.display !== 'none') close();
    });
  }

  window.REMAKE = {
    open: open,
    close: close,
    // 테스트·미리보기용: 문서 HTML 만 돌려준다
    htmlFor: function (id) { var u = U(); var f = u && u.idOf ? u.idOf(id) : null; return f ? build(f) : ''; }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind);
  else bind();
})();
