// 서식왕 — '바로 다시 만들기' (remake.js) v2
//
// 카드의 [바로 다시 만들기] 한 번이면, 고르는 창 없이 정해진 실무 양식 틀에 맞춰
// 새 문서 초안을 바로 만들어 화면에 펴 줍니다.
// 예스폼·비즈폼 유료 서식의 문서 구성을 그대로 따릅니다 —
//   회사 머리글 · 문서번호/작성일/담당자/보존연한 정보 블록 · 우측 결재란 ·
//   제목 · 격자 표(헤더행 음영 · 헤어라인) · 작성 시 유의사항 박스 · 하단 회사 정보.
//
// 다시 만들기는 서식마다 하루 3회(초안 1 + 다시 만들기 2)까지. 회차마다 구성이 다른
// 3가지 판(표준 · 기안 · 간결)으로 다시 만들어 주고, 3회를 다 쓰면 버튼이 잠깁니다.
// 횟수는 이 기기의 localStorage 에 서식별·날짜별로 남고 자정이 지나면 새로 셉니다.
//
// 서버 호출 없이 브라우저 안에서만 만듭니다(법정 서식은 대상이 아님 — 자유/민간 양식만).
(function () {
  'use strict';

  var SEQ = 0;
  var cur = null;              // { form, v, n, no, html }
  var sheet = null;
  var MAX_MAKE = 3;            // 하루 만들 수 있는 횟수(초안 1 + 다시 만들기 2)
  var QKEY = 'sk_remake_quota_v1';

  // 머리글·꼬리말에 쓰는 회사 자리 (실제 값은 사용자가 고쳐 씀 — 서식처럼 ○로 비워 둠)
  var COMPANY = {
    name: '(주) ○○',
    addr: '○○특별시 ○○구 ○○로 00, ○층 (○○동)',
    tel: 'T. 0○-0000-0000   F. 0○-0000-0000',
    ceo: '대표 ○○○',
    biz: '사업자등록번호 000-00-00000'
  };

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
  var DEPT_WORDS = [
    ['인사', '인사부'], ['총무', '총무부'], ['경리', '경리부'], ['회계', '경리부'], ['영업', '영업부'],
    ['구매', '구매부'], ['자재', '자재생산부'], ['생산', '자재생산부'], ['품질', '품질관리부'], ['개발', '개발부'],
    ['건설', '건설부'], ['관리', '관리부'], ['기획', '기획비서실'], ['비서', '기획비서실'], ['무역', '무역부'],
    ['서비스', '서비스부'], ['경영', '경영부'], ['법무', '법무팀'], ['홍보', '홍보팀'], ['노무', '인사부']
  ];
  function deptOf(f) {
    var a = [f.agency, f.subcat, f.cat].filter(Boolean).join(' · ');
    var m = a.match(/·\s*([^\s·]+부|[^\s·]+실|[^\s·]+팀)/);
    if (m) return m[1];
    if (a.indexOf('인사부') >= 0) return '인사부';
    if (a.indexOf('경리부') >= 0) return '경리부';
    if (a.indexOf('총무부') >= 0) return '총무부';
    if (a.indexOf('서비스부') >= 0) return '서비스부';
    if (DEPT_BY_CAT[f.cat]) return DEPT_BY_CAT[f.cat];
    for (var i = 0; i < DEPT_WORDS.length; i++) if (a.indexOf(DEPT_WORDS[i][0]) >= 0) return DEPT_WORDS[i][1];
    return '담당부서';
  }
  function has(name, words) {
    for (var i = 0; i < words.length; i++) if (name.indexOf(words[i]) >= 0) return true;
    return false;
  }
  function cleanName(f) { return String(f.name || '').replace(/\s*\(.*?\)\s*/g, '') || '문 서'; }
  // 보존연한 — 서식 성격에 맞춰(회계·계약 5년, 일반 3년)
  function keepOf(f) {
    var n = String(f.name || '');
    if (has(n, ['계약', '약정', '협약', '위임', '동의', '합의'])) return '5년';
    if (has(n, ['견적', '거래', '명세', '청구', '영수', '정산', '세금'])) return '5년';
    if (has(n, ['등기', '정관', '규정', '사규'])) return '준영구';
    return '3년';
  }

  // ---------- 문서 조각 ----------
  function v(x) {
    if (x == null || x === '') return '&nbsp;';
    return String(x).replace(/\r?\n/g, '<br>');
  }
  function tr(list) {
    var out = '<tr>';
    for (var i = 0; i < list.length; i++) {
      var c = list[i];
      if (typeof c === 'string') { out += '<td class="cl">' + v(c) + '</td>'; continue; }
      var tag = c.th ? 'th' : 'td', attr = '';
      if (c.span) attr += ' colspan="' + c.span + '"';
      if (c.rowspan) attr += ' rowspan="' + c.rowspan + '"';
      if (c.w) attr += ' style="width:' + c.w + '"';
      if (c.cls) attr += ' class="' + c.cls + '"';
      out += '<' + tag + attr + '>' + v(c.t) + '</' + tag + '>';
    }
    return out + '</tr>';
  }
  function tbl(inner, cls) { return '<table class="d-tbl' + (cls ? ' ' + cls : '') + '">' + inner + '</table>'; }
  function row(label, content, opt) {
    opt = opt || {};
    return '<tr>' + (label === null ? '' : '<th' + (opt.w ? ' style="width:' + opt.w + '"' : '') + '>' + esc(label).replace(/\n/g, '<br>') + '</th>') +
      '<td' + (opt.cls ? ' class="' + opt.cls + '"' : '') + (opt.span ? ' colspan="' + opt.span + '"' : '') + '>' + v(content) + '</td></tr>';
  }
  function emptyRow(n, cls) {
    var s = '';
    for (var i = 0; i < n; i++) s += '<td' + (cls ? ' class="' + cls + '"' : ' class="cl"') + '>&nbsp;</td>';
    return '<tr>' + s + '</tr>';
  }
  function h(t) { return '<p class="d-h">' + esc(t) + '</p>'; }
  function p(t) { return '<p class="d-p">' + esc(t) + '</p>'; }
  // 1. / ■ / 1) — 판마다 다른 소제목 표기
  function sec(vv, n, t) {
    var mark = vv === 2 ? '■&nbsp;' : (vv === 3 ? '○ ' : n + '. ');
    return '<p class="d-h"><span class="d-hm">' + mark + '</span>' + esc(t) + '</p>';
  }
  function signLine(t, cls) {
    return '<p class="d-p d-sig' + (cls ? ' ' + cls : '') + '">' + t + '</p>';
  }

  // ---------- 머리글 ----------
  function signBox(vv) {
    var cols = vv === 3 ? ['담당', '승인'] : ['담당', '부서장', '대표'];
    var w = vv === 3 ? 104 : 162;
    var out = '<table class="d-sign" style="width:' + w + 'px"><tr><th colspan="' + cols.length + '" class="cap">결　재</th></tr><tr>';
    for (var i = 0; i < cols.length; i++) out += '<th>' + cols[i] + '</th>';
    out += '</tr><tr>';
    for (var j = 0; j < cols.length; j++) out += '<td class="box"></td>';
    return out + '</tr></table>';
  }

  function coBlock() {
    return '<div class="d-co"><div class="d-coline">' + esc(COMPANY.name) + '</div>' +
      '<div class="d-co-sub">' + esc(COMPANY.addr) + '</div>' +
      '<div class="d-co-sub">' + esc(COMPANY.tel) + '</div></div>';
  }

  function headBlock(f, no, vv, title) {
    var side = '';
    if (vv === 2) {
      side = '<div class="d-side">' +
        '<div>문서번호 : ' + esc(no) + '</div>' +
        '<div>시행일자 : ' + esc(today()) + '</div>' +
        '<div>보존기간 : ' + esc(keepOf(f)) + '</div>' +
        '<div>담당부서 : ' + esc(deptOf(f)) + '</div></div>';
    } else if (vv === 3) {
      side = '<div class="d-side v3side">' +
        '<span>문서번호 ' + esc(no) + '</span>' +
        '<span>작성일 ' + esc(today()) + '</span>' +
        '<span>담당 ' + esc(deptOf(f)) + ' ○○○</span>' +
        '<span>보존연한 ' + esc(keepOf(f)) + '</span></div>';
    }
    var head = '<div class="d-head">' +
      (vv === 3 ? '' : coBlock()) +
      (side || '') +
      signBox(vv) + '</div>';
    return head + metaGrid(f, no, vv) + titleBox(title, vv);
  }

  function metaGrid(f, no, vv) {
    if (vv === 3) return '';
    var dept = deptOf(f), person = '○○○';
    var cells;
    if (vv === 2) {
      cells = '<tr><th>작성부서</th><td>' + esc(dept) + '</td><th>담당자</th><td>' + esc(person) + '</td>' +
        '<th>연락처</th><td>0○-0000-0000</td></tr>';
    } else {
      cells = '<tr><th style="width:58px">문서번호</th><td>' + esc(no) + '</td><th style="width:58px">작성일자</th><td>' + esc(today()) + '</td>' +
        '<th style="width:46px">담당자</th><td>' + esc(dept) + ' ' + esc(person) + '</td>' +
        '<th style="width:58px">보존연한</th><td>' + esc(keepOf(f)) + '</td></tr>';
    }
    return '<table class="d-meta">' + cells + '</table>';
  }

  function titleBox(title, vv) {
    return '<div class="d-title">' + esc(title) + '</div><div class="d-rule"></div>';
  }

  // ---------- 하단 ----------
  function noteBox(vv, f, extra) {
    var lines = (extra || []).slice();
    lines.push('표의 빈 칸은 ○○로 두었습니다. 실제 내용으로 바꿔 쓰세요.');
    lines.push('금액·기한·권리관계가 걸린 문서는 상대방과 한 번 더 확인한 뒤 서명하세요.');
    var items = lines.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('');
    if (vv === 3) {
      return '<div class="d-note n3"><b>※ 유의사항</b><ul>' + items + '</ul></div>';
    }
    return '<div class="d-note"><div class="d-note-h">작성 시 유의사항</div><ul>' + items + '</ul></div>';
  }

  function footLine(vv, f) {
    var send = vv === 2
      ? '<div class="d-send"><span>접수 : ○○부서</span><span>시행 : ' + esc(deptOf(f)) + '</span><span>처리기한 : ○○○○-○○-○○</span></div>'
      : '';
    return send + '<div class="d-foot">' + esc(COMPANY.name) + ' · ' + esc(COMPANY.addr) + ' · ' + esc(COMPANY.ceo) + ' · ' + esc(COMPANY.biz) +
      ' · <span class="d-page">1 / 1</span></div>';
  }

  // ---------- 양식별 본문 ----------
  function quoteItemTable(vv) {
    return tbl(
      tr([{ th: 1, t: '연번', w: '44px' }, { th: 1, t: '품　명' }, { th: 1, t: '규　격', w: '110px' },
      { th: 1, t: '수량', w: '52px' }, { th: 1, t: '단가', w: '86px' }, { th: 1, t: '공급가액', w: '94px' }, { th: 1, t: '세액', w: '82px' }]) +
      tr(['1', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;']) +
      emptyRow(7) + emptyRow(7) +
      tr([{ th: 1, t: '합　계', span: 5, cls: 'sumth' }, { t: '&nbsp;', cls: 'sum' }, { t: '&nbsp;', cls: 'sum' }])
    );
  }

  function tQuote(f, no, vv) {
    var partyGrid = tbl(
      tr([{ th: 1, t: '공<br>급<br>자', rowspan: 5, w: '54px' }, { th: 1, t: '상　호', w: '86px' }, { t: '&nbsp;' },
      { th: 1, t: '공<br>급<br>받<br>는<br>자', rowspan: 5, w: '54px' }, { th: 1, t: '상　호', w: '86px' }, { t: '&nbsp;' }]) +
      tr([{ th: 1, t: '사업자번호' }, { t: '&nbsp;' }, { th: 1, t: '사업자번호' }, { t: '&nbsp;' }]) +
      tr([{ th: 1, t: '대 표 자' }, { t: '&nbsp;' }, { th: 1, t: '대 표 자' }, { t: '&nbsp;' }]) +
      tr([{ th: 1, t: '주　　소' }, { t: '&nbsp;' }, { th: 1, t: '주　　소' }, { t: '&nbsp;' }]) +
      tr([{ th: 1, t: '연 락 처' }, { t: '&nbsp;' }, { th: 1, t: '연 락 처' }, { t: '&nbsp;' }])
    );

    if (vv === 2) {
      return sec(vv, 1, '견적 개요') +
        tbl(row('견 적 일 자', today(), { w: '96px' }) + row('견 적 번 호', no) +
          row('유 효 기 간', '발행일로부터 ○○일') + row('수　　신', '') + row('결 제 조 건', '')) +
        sec(vv, 2, '품목 및 금액') + quoteItemTable(vv) +
        sec(vv, 3, '공급자 정보') +
        tbl(row('상　　호', COMPANY.name, { w: '96px' }) + row('사업자번호', COMPANY.biz.replace('사업자등록번호 ', '')) +
          row('대 표 자', '○○○') + row('주　　소', COMPANY.addr) + row('연 락 처', '0○-0000-0000')) +
        p('위와 같이 견적합니다.') +
        signLine(today()) +
        signLine('공급자 : ' + esc(COMPANY.name) + '　　　　　　(인)') +
        noteBox(vv, f, ['수량×단가와 합계금액이 맞는지 먼저 확인하세요.']);
    }

    if (vv === 3) {
      return tbl(
        tr([{ th: 1, t: '공 급 자', w: '64px' }, { t: '상호 : ' + esc(COMPANY.name) + '　대표 : ○○○', span: 3 },
        { th: 1, t: '합 계 금 액', w: '86px' }, { t: '금 　　　　　　　원', cls: 'sum', span: 2 }]) +
        tr([{ th: 1, t: '공급받는자' }, { t: '상호 : 　　　　　　　　', span: 3 }, { th: 1, t: '공급가액' }, { t: '&nbsp;', cls: 'sum', span: 2 }]) +
        tr([{ th: 1, t: '견 적 일 자' }, { t: today() }, { th: 1, t: '유효기간', w: '60px' }, { t: '○○일' },
        { th: 1, t: '부 가 세' }, { t: '&nbsp;', cls: 'sum', span: 2 }])
      ) +
        quoteItemTable(vv) +
        '<p class="d-p d-tiny">· 수량 × 단가 = 공급가액, 공급가액의 10%가 부가세입니다. ( )는 부가세 포함 금액입니다.</p>' +
        signLine(today(), 'tight') +
        signLine('위와 같이 견적합니다.　공급자 : ' + esc(COMPANY.name) + '　　(인)', 'tight') +
        noteBox(vv, f, ['수량×단가와 합계금액이 맞는지 먼저 확인하세요.']);
    }

    return partyGrid + p('아래와 같이 견적합니다.') + quoteItemTable(vv) +
      tbl(row('견적 유효기간', '발행일로부터 ○○일', { w: '104px' }) + row('결제조건', '') + row('비　　고', '')) +
      signLine(today()) +
      signLine('공급자 : ' + esc(COMPANY.name) + '　　　　　　(인)') +
      noteBox(vv, f, ['수량×단가와 합계금액이 맞는지 먼저 확인하세요.']);
  }

  function tradeItemTable(vv) {
    return tbl(
      tr([{ th: 1, t: '연번', w: '44px' }, { th: 1, t: '품　명' }, { th: 1, t: '규　격', w: '110px' },
      { th: 1, t: '수량', w: '52px' }, { th: 1, t: '단가', w: '86px' }, { th: 1, t: '금　액', w: '98px' }, { th: 1, t: '비　고', w: '80px' }]) +
      tr(['1', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;', '&nbsp;']) +
      emptyRow(7) + emptyRow(7) +
      tr([{ th: 1, t: '합계금액', span: 5, cls: 'sumth' }, { t: '&nbsp;', cls: 'sum' }, { t: '&nbsp;' }])
    );
  }

  function tTrade(f, no, vv) {
    if (vv === 2) {
      return sec(vv, 1, '거래 개요') +
        tbl(row('거래일자', today(), { w: '96px' }) + row('거래처', '') + row('사업자번호', '') + row('대표자', '')) +
        sec(vv, 2, '품목 및 금액') + tradeItemTable(vv) +
        sec(vv, 3, '수금 내역') + tbl(row('영수금액', '', { w: '96px' }) + row('미수금액', '') + row('인수자', '　　　　　(인)')) +
        noteBox(vv, f);
    }
    if (vv === 3) {
      return tbl(
        tr([{ th: 1, t: '거래일자', w: '74px' }, { t: today() }, { th: 1, t: '거래처', w: '56px' }, { t: '' }]) +
        tr([{ th: 1, t: '합계금액' }, { t: '금 　　　　　　　　원', cls: 'sum', span: 3 }])
      ) + tradeItemTable(vv) +
        tbl(row('영수금액', '', { w: '74px' }) + row('미수금액', '') + row('인수자', '　　　　　(인)')) +
        noteBox(vv, f);
    }
    return tbl(row('거래일자', today(), { w: '96px' }) + row('거래처', '') + row('사업자번호', '') + row('대표자', '')) +
      tradeItemTable(vv) +
      tbl(row('영수금액', '', { w: '96px' }) + row('미수금액', '') + row('인수자', '　　　　　(인)')) +
      noteBox(vv, f);
  }

  function tDelegate(f, no, vv) {
    var person = function (label) {
      return row(label, '성명 : 　　　　　　　　　(인)\n주민등록번호 : \n주　소 : \n연락처 : ', { w: '88px', cls: 'tall' });
    };
    if (vv === 2) {
      return sec(vv, 1, '위임인') + tbl(person('위 임 인')) +
        sec(vv, 2, '수임인') + tbl(person('수 임 인')) +
        sec(vv, 3, '위임 사항') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('위임 기간', today() + ' ~ 　　　.　　.　　', { w: '88px' }) + row('제 출 처', '')) +
        p('본인은 위 사람에게 위 사항에 관한 일체의 권한을 위임합니다.') +
        signLine(today()) + signLine('위임인 : 　　　　　　　　　(인)') +
        noteBox(vv, f, ['위임인·수임인의 인감(또는 서명)이 있어야 접수됩니다.']);
    }
    if (vv === 3) {
      return tbl(row('위임인', '성명 : 　　　　　　(인)\n주민등록번호 : ', { w: '74px', cls: 'tall' }) +
        row('수임인', '성명 : 　　　　　　(인)\n주민등록번호 : ', { cls: 'tall' })) +
        tbl('<tr><th style="width:74px">위임사항</th><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('위임기간', today() + ' ~ 　　　.　　.　　', { w: '74px' }) + row('제출처', '')) +
        signLine('위와 같이 위임합니다.') + signLine(today() + '　　위임인 : 　　　　　　(인)', 'tight') +
        noteBox(vv, f, ['위임인·수임인의 인감(또는 서명)이 있어야 접수됩니다.']);
    }
    return tbl(row('위임인', '성명 : 　　　　　　　　(인)\n주민등록번호 : \n주소 : ', { w: '88px' }) +
      row('수임인', '성명 : 　　　　　　　　(인)\n주민등록번호 : \n주소 : ') +
      row('위임사항', '&nbsp;', { cls: 'tall' }) +
      row('위임기간', today() + ' ~ 　　　.　　.　　') +
      row('제출처', '')) +
      p('본인은 위 사람에게 위 사항에 관한 일체의 권한을 위임합니다.') +
      signLine(today()) + signLine('위임인 : 　　　　　　　　　(인)') +
      noteBox(vv, f, ['위임인·수임인의 인감(또는 서명)이 있어야 접수됩니다.']);
  }

  function tConsent(f, no, vv) {
    if (vv === 2) {
      return sec(vv, 1, '동의자 정보') +
        tbl(row('성　　명', '　　　　　　　　(인)', { w: '88px' }) + row('연 락 처', '') + row('주　　소', '')) +
        sec(vv, 2, '동의 내용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        sec(vv, 3, '동의 범위 및 철회') +
        tbl(row('범위·기간', '', { w: '88px' }) + row('철회 방법', '언제든지 서면으로 철회할 수 있습니다.')) +
        p('본인은 위 내용을 충분히 설명 듣고 이에 동의합니다.') +
        signLine(today()) + signLine('동의자 : 　　　　　　　　　(인)') +
        noteBox(vv, f);
    }
    if (vv === 3) {
      return tbl(row('동의자', '성명 : 　　　　　　(인)\n연락처 : ', { w: '74px', cls: 'tall' }) +
        row('대　상', '')) +
        tbl('<tr><th style="width:74px">동의 내용</th><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('동의 범위·기간', '', { w: '74px' }) + row('동의 철회', '언제든지 서면으로 철회할 수 있습니다.')) +
        signLine(today() + '　　동의자 : 　　　　　　(인)', 'tight') +
        noteBox(vv, f);
    }
    return tbl(row('동의자', '성명 : 　　　　　　　　(인)\n연락처 : \n주소 : ', { w: '88px' }) +
      row('대상', '') + row('동의 내용', '&nbsp;', { cls: 'tall' }) +
      row('동의 범위·기간', '') + row('동의 철회', '언제든지 서면으로 철회할 수 있습니다.')) +
      p('본인은 위 내용을 충분히 설명 듣고 이에 동의합니다.') +
      signLine(today()) + signLine('동의자 : 　　　　　　　　　(인)') +
      noteBox(vv, f);
  }

  var CONTRACT_ARTICLES = [
    ['제1조 (목적)', '이 계약은 위 계약명의 업무를 수행하는 데 필요한 사항을 정함을 목적으로 한다.'],
    ['제2조 (업무의 범위)', '계약 상대방은 계약명에 정한 업무를 성실히 수행하고, 계약기간 안에 결과물을 제공한다.'],
    ['제3조 (대금의 지급)', '발주자는 결과물을 확인한 뒤 ○○일 안에 대금을 지급한다.'],
    ['제4조 (계약의 해지)', '당사자 일방이 계약을 위반한 때 상대방은 서면으로 계약을 해지할 수 있다.'],
    ['제5조 (분쟁의 해결)', '이 계약에 정하지 않은 사항은 당사자 간 합의로 정하고, 분쟁은 관할 법원에 따른다.']
  ];

  function tContract(f, no, vv) {
    var parties = vv === 3
      ? tbl(row('계약 상대방', '상호 : 　　　　　　대표 : 　　　　', { w: '82px' }) + row('계 약 명', '') +
        row('계약 기간', today() + ' ~ 　　　.　　.　　') + row('계약 금액', '금 　　　　　　　원정(₩ 　　　　　)'))
      : tbl(row('계약 상대방', '상호 : \n대표자 : \n사업자번호 : \n주소 : ', { w: '88px' }) +
        row('계 약 명', '') + row('계약 기간', today() + ' ~ 　　　.　　.　　') +
        row('계약 금액', '금 　　　　　　　원정(₩ 　　　　　　　)') +
        row('대금 지급', '') + row('특약 사항', '&nbsp;', { cls: 'tall' }));
    var arts = CONTRACT_ARTICLES.map(function (a) {
      return '<p class="d-p d-art"><b>' + esc(a[0]) + '</b> ' + esc(a[1]) + '</p>';
    }).join('');
    var sign = tbl('<tr><th style="width:50%">발주자</th><th>계약 상대방</th></tr>' +
      '<tr><td class="tall cl">(서명 또는 인)</td><td class="tall cl">(서명 또는 인)</td></tr>');
    if (vv === 2) {
      return sec(vv, 1, '계약 당사자 및 조건') + parties +
        sec(vv, 2, '계약 조항') + arts +
        sec(vv, 3, '서명') + sign +
        noteBox(vv, f, ['조항은 발주처가 요구하는 내용에 맞춰 고쳐 쓰세요.']);
    }
    if (vv === 3) {
      return parties + h('계 약 조 항') + arts + signLine(today(), 'tight') + sign +
        noteBox(vv, f, ['조항은 발주처가 요구하는 내용에 맞춰 고쳐 쓰세요.']);
    }
    return parties + h('조 항') + arts + signLine(today()) + sign +
      noteBox(vv, f, ['조항은 발주처가 요구하는 내용에 맞춰 고쳐 쓰세요.']);
  }

  function tReport(f, no, vv) {
    if (vv === 2) {
      return sec(vv, 1, '보고 개요') +
        tbl(row('보고 제목', '', { w: '88px' }) + row('보고일자', today()) + row('보고 대상', '') + row('작성자', deptOf(f) + ' 　　　(인)')) +
        sec(vv, 2, '추진 경과') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        sec(vv, 3, '결과 및 평가') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        sec(vv, 4, '향후 계획 및 건의') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
        noteBox(vv, f);
    }
    if (vv === 3) {
      return tbl(row('보고 제목', '', { w: '74px' }) + row('보고일자', today()) +
        row('작성자', deptOf(f) + ' 　　　(인)')) +
        h('1) 보고 요지') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
        h('2) 추진 내용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        h('3) 결과 및 향후 계획') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        noteBox(vv, f);
    }
    return tbl(row('보고 제목', '', { w: '88px' }) + row('작성자', deptOf(f) + ' 　　　　　　(인)') +
      row('보고일자', today()) + row('보고 대상', '')) +
      h('1. 개　　　요') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
      h('2. 추진 내용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      h('3. 결과 및 평가') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      h('4. 향후 계획') + tbl('<tr><td class="tall">&nbsp;</td></tr>') +
      noteBox(vv, f);
  }

  function tApply(f, no, vv) {
    if (vv === 2) {
      return sec(vv, 1, '신청인') +
        tbl(row('성명(상호)', '　　　　　　(인)', { w: '88px' }) + row('연 락 처', '') + row('주　　소', '')) +
        sec(vv, 2, '신청 내용') +
        tbl(row('신청 구분', '□ 신규　　□ 변경　　□ 취소', { w: '88px' }) + row('신청 내용', '&nbsp;', { cls: 'tall2' })) +
        sec(vv, 3, '첨부 서류') + tbl('<tr><td>1. <br>2. <br>3. </td></tr>') +
        p('위 신청 내용이 사실임을 확인합니다.') +
        signLine(today()) + signLine('신청인 : 　　　　　　　　　(인)') +
        noteBox(vv, f, ['첨부서류는 접수처가 요구하는 것만 넣으면 됩니다.']);
    }
    if (vv === 3) {
      return tbl(row('신청인', '성명(상호) : 　　　　　　(인)\n연락처 : ', { w: '74px', cls: 'tall' }) +
        row('신청 구분', '□ 신규　□ 변경　□ 취소')) +
        tbl('<tr><th style="width:74px">신청 내용</th><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('첨부 서류', '1. \n2. ', { w: '74px' }) + row('확인 사항', '위 신청 내용이 사실임을 확인합니다.')) +
        signLine(today() + '　　신청인 : 　　　　　　(인)', 'tight') +
        noteBox(vv, f, ['첨부서류는 접수처가 요구하는 것만 넣으면 됩니다.']);
    }
    return tbl(row('신 청 인', '성명(상호) : \n연락처 : \n주소 : ', { w: '88px' }) +
      row('신 청 구 분', '□ 신규　　□ 변경　　□ 취소') +
      row('신 청 내 용', '&nbsp;', { cls: 'tall2' }) +
      row('첨 부 서 류', '1. \n2. ') +
      row('확 인 사 항', '위 신청 내용이 사실임을 확인합니다.')) +
      signLine(today()) + signLine('신청인 : 　　　　　　　　　(인)') +
      noteBox(vv, f, ['첨부서류는 접수처가 요구하는 것만 넣으면 됩니다.']);
  }

  function tNotice(f, no, vv) {
    var info1 = tbl(row('수　신', '', { w: '88px' }) + row('발　신', deptOf(f)) + row('제　목', f.name) + row('발송일', today()));
    var info2 = tbl(row('수　신', '', { w: '76px' }) + row('경　유', '') + row('제　목', f.name) + row('발송일', today()));
    var para = p('1. 귀사의 무궁한 발전을 기원합니다.') +
      p('2. 아래와 같은 사항을 안내드리니 업무에 참고하시기 바랍니다.') +
      tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      p('3. 기타 문의 사항은 담당자에게 연락해 주시기 바랍니다.');
    var contacts = tbl(row('담 당 자', '', { w: vv === 1 ? '88px' : '76px' }) + row('연 락 처', '') + row('붙　　임', ''));
    if (vv === 2) {
      return sec(vv, 1, '문서 정보') + info2 +
        sec(vv, 2, '안내 내용') + para +
        sec(vv, 3, '문의') + contacts +
        noteBox(vv, f);
    }
    if (vv === 3) {
      var big = tbl('<tr><th style="width:76px">내　용</th><td class="tall2">&nbsp;</td></tr>');
      return info2 + p('1. 귀사의 무궁한 발전을 기원합니다.') +
        p('2. 아래와 같은 사항을 안내드립니다.') + big +
        contacts + noteBox(vv, f);
    }
    return info1 + para + contacts + noteBox(vv, f);
  }

  function tDefault(f, no, vv) {
    if (vv === 2) {
      return sec(vv, 1, '문서 정보') +
        tbl(row('문 서 명', f.name, { w: '88px' }) + row('작성부서', deptOf(f)) + row('작성일자', today()) +
          row('근거·비고', f.basis || '법정 서식 아님 · 회사 관용 양식')) +
        sec(vv, 2, '내용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('확 인 자', '　　　　　　(인)', { w: '88px' })) +
        noteBox(vv, f);
    }
    if (vv === 3) {
      return tbl(row('문 서 명', f.name, { w: '74px' }) + row('작성부서', deptOf(f)) + row('작성일자', today())) +
        tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
        tbl(row('확 인 자', '　　　　　　(인)', { w: '74px' })) +
        noteBox(vv, f);
    }
    return tbl(row('문 서 명', f.name, { w: '88px' }) + row('작성부서', deptOf(f)) + row('작성일자', today()) +
      row('근거·비고', f.basis || '법정 서식 아님 · 회사 관용 양식')) +
      h('내　　　용') + tbl('<tr><td class="tall2">&nbsp;</td></tr>') +
      tbl(row('확 인 자', '　　　　　　(인)', { w: '88px' })) +
      noteBox(vv, f);
  }

  var TEMPLATES = [
    { k: ['견적'], t: '견 적 서', build: tQuote },
    { k: ['거래명세', '명세표', '거래 내역'], t: '거 래 명 세 표', build: tTrade },
    { k: ['위임'], t: '위 임 장', build: tDelegate },
    { k: ['동의'], t: '동 의 서', build: tConsent },
    { k: ['계약', '약정', '협약'], t: '', build: tContract },
    { k: ['보고', '일지', '회의록', '결과'], t: '', build: tReport },
    { k: ['신청', '요청', '청구', '접수'], t: '', build: tApply },
    { k: ['통보', '안내', '공문', '내용증명', '독촉', '요구서'], t: '', build: tNotice }
  ];

  function pick(f) {
    var n = String(f.name || '');
    for (var i = 0; i < TEMPLATES.length; i++) if (has(n, TEMPLATES[i].k)) return TEMPLATES[i];
    return { t: '', build: tDefault };
  }

  function build(f, vv, no) {
    var tpl = pick(f);
    var title = tpl.t || cleanName(f);
    var body = tpl.build(f, no, vv);
    return '<div class="d-sheet v' + vv + '">' + headBlock(f, no, vv, title) + body + footLine(vv, f) + '</div>';
  }

  // ---------- 화면(시트) ----------
  var CSS = '' +
    '#remake-sheet{position:fixed;inset:0;z-index:70;display:flex;align-items:flex-end;justify-content:center;background:rgba(15,23,42,.45)}' +
    '@media(min-width:640px){#remake-sheet{align-items:center;padding:16px}}' +
    '#remake-sheet .rm-box{background:#fff;width:100%;max-width:920px;border-radius:8px 12px 0 0;border:1px solid #e5e7eb;display:flex;flex-direction:column;max-height:94vh;overflow:hidden}' +
    '@media(min-width:640px){#remake-sheet .rm-box{border-radius:12px}}' +
    '#remake-sheet .rm-top{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:12px 16px;border-bottom:1px solid #e5e7eb;background:#fff;flex:none}' +
    '#remake-sheet .rm-title{font-size:13.5px;font-weight:700;color:#0f172a}' +
    '#remake-sheet .rm-step{display:inline-flex;align-items:center;gap:4px;margin-left:6px;padding:2px 7px;border-radius:999px;background:#eef2ff;color:#1d4ed8;font-size:10px;font-weight:800;letter-spacing:.02em}' +
    '#remake-sheet .rm-tools{display:flex;gap:6px;flex-wrap:wrap;padding:10px 16px;border-bottom:1px solid #e5e7eb;background:#fff;flex:none}' +
    '#remake-sheet .rm-btn{display:inline-flex;align-items:center;gap:5px;padding:8px 12px;border-radius:8px;font-size:11.5px;font-weight:700;border:1px solid #e5e7eb;background:#fff;color:#475569}' +
    '#remake-sheet .rm-btn.main{background:#1d4ed8;color:#fff;border-color:#1d4ed8}' +
    '#remake-sheet .rm-btn:active{transform:scale(.97)}' +
    '#remake-sheet .rm-btn[disabled]{opacity:.45;background:#f1f5f9;border-color:#e2e8f0;color:#94a3b8;cursor:default}' +
    '#remake-sheet .rm-btn[disabled]:active{transform:none}' +
    '#remake-sheet .rm-hint{padding:7px 16px;font-size:10.5px;line-height:1.55;color:#64748b;background:#fff;border-bottom:1px solid #e5e7eb;flex:none}' +
    '#remake-sheet .rm-hint b{color:#1d4ed8;font-weight:800}' +
    '#remake-sheet .rm-hint.done{background:#f8fafc}' +
    '#remake-sheet .rm-body{overflow:auto;background:#eef2f6;padding:12px;flex:1}' +
    '#remake-sheet .d-sheet{background:#fff;margin:0 auto;padding:30px 34px 22px;font-family:"Malgun Gothic","맑은 고딕","Apple SD Gothic Neo",sans-serif;color:#111827;font-size:11.5px;line-height:1.64;max-width:780px;box-shadow:0 10px 26px -18px #0f172a80}' +
    '#remake-sheet .d-sheet.v2{border:1px solid #374151;padding:22px 26px 16px}' +
    '#remake-sheet .d-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}' +
    '#remake-sheet .d-co{flex:1;min-width:0}' +
    '#remake-sheet .d-coline{font-size:15px;font-weight:800;letter-spacing:.06em;color:#0f172a;line-height:1.35}' +
    '#remake-sheet .d-co-sub{font-size:9.5px;color:#4b5563;line-height:1.65}' +
    '#remake-sheet .d-side{font-size:9.5px;color:#374151;line-height:1.85;padding-right:2px;white-space:nowrap}' +
    '#remake-sheet .d-side.v3side{display:flex;flex-wrap:wrap;gap:2px 16px;white-space:normal;padding:0 10px 0 0}' +
    '#remake-sheet .d-side.v3side span{white-space:nowrap}' +
    '#remake-sheet .d-sign{border-collapse:collapse;table-layout:fixed;flex:none}' +
    '#remake-sheet .d-sign th,#remake-sheet .d-sign td{border:1px solid #38414d;text-align:center;font-size:9px;padding:1px 0;font-weight:700;color:#111827}' +
    '#remake-sheet .d-sign th.cap{font-size:9.5px;letter-spacing:.32em;text-indent:.32em;background:#fbfcfd;padding:2px 0}' +
    '#remake-sheet .d-sign td.box{height:30px}' +
    '#remake-sheet .d-meta{width:100%;border-collapse:collapse;margin:11px 0 0;table-layout:fixed}' +
    '#remake-sheet .d-meta th{background:#f3f4f6;border:1px solid #d5dae2;font-size:9px;color:#374151;font-weight:700;padding:3px 2px;text-align:center}' +
    '#remake-sheet .d-meta td{border:1px solid #d5dae2;font-size:9.5px;padding:3px 6px;color:#111827;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
    '#remake-sheet .d-title{text-align:center;font-size:21px;font-weight:800;letter-spacing:.32em;text-indent:.32em;margin:22px 0 7px;color:#0f172a}' +
    '#remake-sheet .d-rule{height:2px;background:#1d4ed8;margin:0 0 15px}' +
    '#remake-sheet .v2 .d-title{font-size:19px;margin:15px 0 5px;letter-spacing:.3em;text-indent:.3em}' +
    '#remake-sheet .v2 .d-rule{height:1px;background:#374151;margin-bottom:11px}' +
    '#remake-sheet .v3 .d-title{text-align:left;font-size:16px;letter-spacing:.04em;text-indent:0;margin:13px 0 4px}' +
    '#remake-sheet .v3 .d-rule{height:3px;background:none;border-top:1px solid #1f2937;border-bottom:1px solid #9ca3af;margin-bottom:12px}' +
    '#remake-sheet .v3 .d-head{border-bottom:1px solid #e5e7eb;padding-bottom:6px}' +
    '#remake-sheet .d-tbl{width:100%;border-collapse:collapse;margin:0 0 9px;table-layout:fixed}' +
    '#remake-sheet .d-tbl th{background:#f3f4f6;border:1px solid #38414d;font-weight:700;padding:4px 5px;font-size:10px;text-align:center;color:#111827;word-break:keep-all;line-height:1.45}' +
    '#remake-sheet .d-tbl td{border:1px solid #38414d;padding:4px 6px;font-size:10.5px;height:22px;vertical-align:top;word-break:keep-all;line-height:1.55}' +
    '#remake-sheet .d-tbl .tall{height:64px}' +
    '#remake-sheet .d-tbl .tall2{height:112px}' +
    '#remake-sheet .d-tbl .cl{text-align:center}' +
    '#remake-sheet .d-tbl .sum{background:#f8fafc;text-align:right;font-weight:700}' +
    '#remake-sheet .d-tbl .sumth{background:#eef1f6;text-align:center}' +
    '#remake-sheet .d-h{font-weight:800;font-size:11px;margin:13px 0 4px;color:#111827}' +
    '#remake-sheet .d-h .d-hm{color:#1d4ed8}' +
    '#remake-sheet .v2 .d-h .d-hm,#remake-sheet .v3 .d-h .d-hm{color:#374151}' +
    '#remake-sheet .d-p{margin:3px 0;font-size:10.5px;line-height:1.72}' +
    '#remake-sheet .d-p.d-art{margin:2px 0;padding-left:1px}' +
    '#remake-sheet .d-p.d-sig{text-align:center;margin-top:16px}' +
    '#remake-sheet .d-p.d-sig.tight{margin-top:8px}' +
    '#remake-sheet .d-p.d-tiny{font-size:9.5px;color:#4b5563;margin-top:4px}' +
    '#remake-sheet .d-note{margin-top:14px;border:1px solid #d5dae2;background:#fbfcfd;padding:8px 11px 9px;font-size:9.5px;color:#374151;line-height:1.68}' +
    '#remake-sheet .d-note .d-note-h{font-weight:800;color:#1f2937;font-size:9.5px;margin-bottom:2px;letter-spacing:.02em}' +
    '#remake-sheet .d-note ul{margin:1px 0 0;padding-left:11px;list-style:none}' +
    '#remake-sheet .d-note li{position:relative;margin:1px 0}' +
    '#remake-sheet .d-note li:before{content:"·";position:absolute;left:-8px;color:#6b7280}' +
    '#remake-sheet .d-note.n3{display:block;border:none;border-top:1px dashed #d5dae2;background:#fff;padding:7px 0 0;margin-top:12px}' +
    '#remake-sheet .d-note.n3 b{font-weight:700;color:#4b5563;margin-right:6px}' +
    '#remake-sheet .d-note.n3 ul{display:block;padding-left:0;margin-top:3px}' +
    '#remake-sheet .d-note.n3 li{display:block;margin:0;padding-left:9px}' +
    '#remake-sheet .d-note.n3 li:before{content:"·";position:absolute;left:0;color:#6b7280}' +
    '#remake-sheet .d-send{display:flex;justify-content:space-between;gap:8px;font-size:9px;color:#374151;border-top:1px solid #9ca3af;padding-top:5px;margin-top:13px}' +
    '#remake-sheet .d-foot{margin-top:12px;padding-top:6px;border-top:1px solid #e5e7eb;font-size:8.5px;color:#6b7280;text-align:center;letter-spacing:.01em;line-height:1.6}' +
    '#remake-sheet .v2 .d-foot{border-top:none;padding-top:2px}' +
    '#remake-sheet .d-page{color:#9ca3af}' +
    '@media screen and (max-width:560px){' +
    '#remake-sheet .rm-body{padding:8px}' +
    '#remake-sheet .d-sheet{padding:18px 13px 14px;font-size:10px}' +
    '#remake-sheet .d-title{font-size:17px;letter-spacing:.2em;text-indent:.2em;margin:16px 0 5px}' +
    '#remake-sheet .d-tbl{table-layout:auto}' +
    '#remake-sheet .d-tbl th,#remake-sheet .d-tbl td{padding:3px 3px;font-size:8.5px;height:auto;word-break:break-all}' +
    '#remake-sheet .d-tbl td{min-width:34px}' +
    '#remake-sheet .d-meta,#remake-sheet .d-meta tbody{display:block}' +
    '#remake-sheet .d-meta tr{display:grid;grid-template-columns:76px 1fr}' +
    '#remake-sheet .d-meta th{width:auto!important;font-size:8.5px;text-align:left;padding:3px 5px;border-right:1px solid #d5dae2}' +
    '#remake-sheet .d-meta td{font-size:8.5px;white-space:normal;padding:3px 5px}' +
    '#remake-sheet .d-sign{width:104px!important}' +
    '#remake-sheet .d-co-sub{font-size:8px}' +
    '#remake-sheet .d-coline{font-size:12px}' +
    '#remake-sheet .d-side{font-size:8px}' +
    '#remake-sheet .d-side.v3side{gap:1px 10px}' +
    '#remake-sheet .d-note{font-size:8.5px}' +
    '}';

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
      '<button type="button" class="rm-btn main" data-rm-docx data-sw-dl="docx"><i class="fa-solid fa-file-lines"></i>한글로 받기 (.docx)</button>' +
      '<button type="button" class="rm-btn" data-rm-print><i class="fa-solid fa-print"></i>인쇄 · PDF로 저장</button>' +
      '<button type="button" class="rm-btn" data-rm-html data-sw-dl="html"><i class="fa-solid fa-code"></i>HTML로 받기</button>' +
      '<button type="button" class="rm-btn" data-rm-again><i class="fa-solid fa-rotate"></i><span id="rm-again-label">다시 만들기</span></button>' +
      '</div>' +
      '<div class="rm-hint" id="rm-hint">.docx 파일을 한글에서 [파일 → 불러오기]로 열면 바로 고칠 수 있습니다. 한글 2010 이상 · MS워드에서 열립니다.</div>' +
      '<div class="rm-body" id="rm-body"></div>' +
      '</div>';
    sheet.style.display = 'none';
    document.body.appendChild(sheet);

    sheet.addEventListener('click', function (e) {
      var t = e.target;
      if (t === sheet || (t.closest && t.closest('[data-rm-close]'))) { close(); return; }
      if (t.closest && t.closest('[data-rm-print]')) { printDoc(); return; }
      if (t.closest && t.closest('[data-rm-docx]')) { download('docx'); return; }
      if (t.closest && t.closest('[data-rm-html]')) { download('html'); return; }
      if (t.closest && t.closest('[data-rm-again]')) { again(); return; }
    });
    return sheet;
  }

  function standalone() {
    return '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>' + esc(cur ? cur.form.name : '문서') + '</title>' +
      '<style>@page{size:A4;margin:14mm 13mm}' +
      'body{margin:0;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}' +
      CSS.replace(/#remake-sheet /g, '') +
      '.d-sheet{box-shadow:none;padding:0;max-width:none}' +
      'table,tr,td,th{page-break-inside:avoid}' +
      '.d-title{page-break-after:avoid}' +
      '</style></head><body>' + (cur ? cur.html : '') + '</body></html>';
  }

  // ---------- 하루 3회 장부(서식별) ----------
  function quotaAll() {
    try { return JSON.parse(window.localStorage.getItem(QKEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function quotaGet(id) {
    var a = quotaAll(), t = today(), r = a[id];
    if (!r || r.d !== t) return { n: 0, d: t };
    return { n: r.n | 0, d: t, no: r.no || '' };
  }
  function quotaSet(id, n, no) {
    var a = quotaAll();
    a[id] = { n: n, d: today(), no: no || '' };
    // 오래된 기록은 버린다(60일)
    try { window.localStorage.setItem(QKEY, JSON.stringify(a)); } catch (e) { }
  }

  function paint() {
    if (!cur) return;
    $('rm-body').innerHTML = cur.html;
    var t = $('rm-title');
    if (t) {
      t.innerHTML = esc(cur.form.name) + ' · 새 문서 <span class="rm-step">' + cur.n + ' / ' + MAX_MAKE + '</span>';
    }
    var btn = sheet ? sheet.querySelector('[data-rm-again]') : null;
    var lab = $('rm-again-label');
    var used = cur.n >= MAX_MAKE;
    if (lab) lab.textContent = used ? '다시 만들기 (' + MAX_MAKE + '/' + MAX_MAKE + ')' : '다시 만들기 (' + (cur.n + 1) + '/' + MAX_MAKE + ')';
    if (btn) btn.disabled = used;
    var hint = $('rm-hint');
    if (hint) {
      hint.className = used ? 'rm-hint done' : 'rm-hint';
      hint.innerHTML = used
        ? '<b>오늘은 여기까지</b> · 이 양식은 하루 ' + MAX_MAKE + '회까지 만들 수 있어요. 내일 다시 ' + MAX_MAKE + '회 만들 수 있습니다. 지금 문서는 그대로 인쇄·저장할 수 있어요.'
        : '.docx 파일을 한글에서 [파일 → 불러오기]로 열면 바로 고칠 수 있습니다. 한글 2010 이상 · MS워드에서 열립니다.';
    }
    var body = $('rm-body');
    if (body) body.scrollTop = 0;
  }

  function open(f) {
    if (!f) return;
    ensureSheet();
    var q = quotaGet(f.id);
    var n, vv, no;
    if (q.n >= MAX_MAKE) {
      // 오늘 3회를 다 썼다 — 마지막에 만든 문서를 그대로 다시 보여 준다(새로 만들지 않음)
      n = MAX_MAKE; vv = MAX_MAKE; no = q.no || docNo();
    } else {
      n = q.n + 1; vv = n; no = docNo();
      quotaSet(f.id, n, no);
    }
    cur = { form: f, v: vv, n: n, no: no, html: build(f, vv, no) };
    paint();
    sheet.classList.remove('hidden');
    sheet.style.display = 'flex';
    document.body.style.overflow = 'hidden';
  }

  function again() {
    if (!cur) return;
    var q = quotaGet(cur.form.id);
    if (q.n >= MAX_MAKE) { paint(); return; }
    open(cur.form);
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
      try { frame.contentWindow.focus(); frame.contentWindow.print(); } catch (e) { }
      setTimeout(function () { if (frame.parentNode) frame.parentNode.removeChild(frame); }, 1500);
    }, 120);
  }

  function saveFile(blob, filename) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
  }

  function download(kind) {
    if (!cur) return;
    var name = (cur.form.name || '문서').replace(/[\\/:*?"<>|]/g, '').trim();
    if (kind === 'docx') {
      saveFile(docxBlob(), name + '_초안.docx');
      return;
    }
    saveFile(new Blob(['﻿' + standalone()], { type: 'text/html;charset=utf-8' }), name + '_초안.html');
  }

  // ---------- 워드(.docx) — 브라우저에서 유효한 OOXML 직접 만들기 ----------
  // 화면에 펼친 서식(DOM)을 워드 문단·표로 옮기고, ZIP은 무압축(store)으로 직접 씁니다.
  // 외부 라이브러리를 쓰지 않으므로 오프라인·구형 브라우저에서도 똑같이 동작합니다.
  var CW = 10206;   // A4 본문 폭(twips) = 210mm − 좌우 여백 15mm
  var FONT = 'Malgun Gothic';
  var FONT_KR = '맑은 고딕';

  function px2tw(v2) { return Math.round((parseFloat(v2) || 0) * 15); }

  function xmlEsc(s) {
    return String(s == null ? '' : s)
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  var CRC_TBL = null;
  function crc32(u8) {
    if (!CRC_TBL) {
      CRC_TBL = new Uint32Array(256);
      for (var n = 0; n < 256; n++) {
        var c = n;
        for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
        CRC_TBL[n] = c >>> 0;
      }
    }
    var crc = 0xFFFFFFFF;
    for (var i = 0; i < u8.length; i++) crc = (crc >>> 8) ^ CRC_TBL[(crc ^ u8[i]) & 0xFF];
    return (crc ^ 0xFFFFFFFF) >>> 0;
  }

  // ZIP(무압축) — [Content_Types].xml 같은 작은 XML만 담으므로 store로 충분합니다.
  function zipStore(files) {
    var enc = new TextEncoder();
    var d = new Date();
    var time = ((d.getHours() & 0x1F) << 11) | ((d.getMinutes() & 0x3F) << 5) | ((d.getSeconds() / 2) & 0x1F);
    var date = (((d.getFullYear() - 1980) & 0x7F) << 9) | (((d.getMonth() + 1) & 0x0F) << 5) | (d.getDate() & 0x1F);
    var parts = [], cd = [], off = 0;
    files.forEach(function (f) {
      var name = enc.encode(f.name);
      var data = typeof f.data === 'string' ? enc.encode(f.data) : f.data;
      var crc = crc32(data);
      var lh = new Uint8Array(30 + name.length);
      var lv = new DataView(lh.buffer);
      lv.setUint32(0, 0x04034b50, true);
      lv.setUint16(4, 20, true);        // version needed
      lv.setUint16(6, 0x0800, true);    // UTF-8 파일명
      lv.setUint16(8, 0, true);         // 0 = store
      lv.setUint16(10, time, true);
      lv.setUint16(12, date, true);
      lv.setUint32(14, crc, true);
      lv.setUint32(18, data.length, true);
      lv.setUint32(22, data.length, true);
      lv.setUint16(26, name.length, true);
      lh.set(name, 30);
      parts.push(lh, data);

      var ch = new Uint8Array(46 + name.length);
      var cv = new DataView(ch.buffer);
      cv.setUint32(0, 0x02014b50, true);
      cv.setUint16(4, 20, true);
      cv.setUint16(6, 20, true);
      cv.setUint16(8, 0x0800, true);
      cv.setUint16(10, 0, true);
      cv.setUint16(12, time, true);
      cv.setUint16(14, date, true);
      cv.setUint32(16, crc, true);
      cv.setUint32(20, data.length, true);
      cv.setUint32(24, data.length, true);
      cv.setUint16(28, name.length, true);
      cv.setUint32(38, 0, true);
      cv.setUint32(42, off, true);
      ch.set(name, 46);
      cd.push(ch);
      off += lh.length + data.length;
    });
    var cdSize = 0;
    for (var i = 0; i < cd.length; i++) cdSize += cd[i].length;
    var eocd = new Uint8Array(22);
    var ev = new DataView(eocd.buffer);
    ev.setUint32(0, 0x06054b50, true);
    ev.setUint16(8, files.length, true);
    ev.setUint16(10, files.length, true);
    ev.setUint32(12, cdSize, true);
    ev.setUint32(16, off, true);
    return new Blob(parts.concat(cd, [eocd]), { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
  }

  // --- 문서 조각 → WordprocessingML ---
  function rPrXml(o) {
    o = o || {};
    return '<w:rPr><w:rFonts w:ascii="' + FONT + '" w:hAnsi="' + FONT + '" w:eastAsia="' + FONT_KR + '" w:cs="' + FONT + '"/>' +
      (o.bold ? '<w:b/><w:bCs/>' : '') +
      (o.color ? '<w:color w:val="' + o.color + '"/>' : '') +
      '<w:sz w:val="' + (o.sz || 20) + '"/><w:szCs w:val="' + (o.sz || 20) + '"/></w:rPr>';
  }
  function runsXml(parts, o) {
    o = o || {};
    var out = '';
    for (var i = 0; i < parts.length; i++) {
      var r = parts[i];
      if (r.br) { out += '<w:r><w:br/></w:r>'; continue; }
      if (!r.t) continue;
      out += '<w:r>' + rPrXml({ sz: o.sz, bold: o.bold || r.b, color: o.color }) +
        '<w:t xml:space="preserve">' + xmlEsc(r.t) + '</w:t></w:r>';
    }
    return out;
  }
  function pXml(runs, o) {
    o = o || {};
    var ppr = '';
    if (o.border) ppr += '<w:pBdr>' + o.border + '</w:pBdr>';
    if (o.shd) ppr += '<w:shd w:val="clear" w:color="auto" w:fill="' + o.shd + '"/>';
    var sp = '';
    if (o.before) sp += ' w:before="' + o.before + '"';
    if (o.after) sp += ' w:after="' + o.after + '"';
    if (o.line) sp += ' w:line="' + o.line + '" w:lineRule="auto"';
    if (sp) ppr += '<w:spacing' + sp + '/>';
    if (o.ind) ppr += '<w:ind' + o.ind + '/>';
    if (o.jc) ppr += '<w:jc w:val="' + o.jc + '"/>';
    if (o.keep) ppr += '<w:keepNext/>';
    return '<w:p>' + (ppr ? '<w:pPr>' + ppr + '</w:pPr>' : '') + runsXml(runs, o) + '</w:p>';
  }
  function tcXml(c, inner) {
    var pr = '<w:tcW w:w="' + Math.round(c.w || 100) + '" w:type="dxa"/>';
    if (c.span && c.span > 1) pr += '<w:gridSpan w:val="' + c.span + '"/>';
    if (c.vmerge === 'restart') pr += '<w:vMerge w:val="restart"/>';
    else if (c.vmerge === 'continue') pr += '<w:vMerge/>';
    if (c.borders) pr += '<w:tcBorders>' + c.borders + '</w:tcBorders>';
    if (c.shd) pr += '<w:shd w:val="clear" w:color="auto" w:fill="' + c.shd + '"/>';
    if (c.valign) pr += '<w:vAlign w:val="' + c.valign + '"/>';
    return '<w:tc><w:tcPr>' + pr + '</w:tcPr>' + (inner || '<w:p/>') + '</w:tc>';
  }
  function trXml(cells, h2) {
    var pr = (h2 && h2 > 0) ? '<w:trPr><w:trHeight w:val="' + Math.round(h2) + '" w:hRule="atLeast"/></w:trPr>' : '';
    return '<w:tr>' + pr + cells + '</w:tr>';
  }
  function tblXml(colW, rows, opt) {
    opt = opt || {};
    var total = 0, grid = '';
    for (var i = 0; i < colW.length; i++) { total += colW[i]; grid += '<w:gridCol w:w="' + Math.round(colW[i]) + '"/>'; }
    var sides = ['top', 'left', 'bottom', 'right', 'insideH', 'insideV'], b = '';
    for (var s = 0; s < sides.length; s++) {
      b += '<w:' + sides[s] + ' w:val="' + (opt.borders === 'none' ? 'none' : 'single') + '" w:sz="' + (opt.sz || 4) + '" w:space="0" w:color="' + (opt.color || '38414D') + '"/>';
    }
    return '<w:tbl><w:tblPr><w:tblW w:w="' + Math.round(total) + '" w:type="dxa"/>' +
      '<w:tblBorders>' + b + '</w:tblBorders><w:tblLayout w:type="fixed"/>' +
      '<w:tblCellMar><w:top w:w="28" w:type="dxa"/><w:left w:w="85" w:type="dxa"/><w:bottom w:w="28" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>' +
      '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>' +
      '<w:tblGrid>' + grid + '</w:tblGrid>' + rows + '</w:tbl>';
  }
  var CELL_B = '<w:top w:val="single" w:sz="4" w:space="0" w:color="38414D"/><w:left w:val="single" w:sz="4" w:space="0" w:color="38414D"/>' +
    '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="38414D"/><w:right w:val="single" w:sz="4" w:space="0" w:color="38414D"/>';

  // 인라인 텍스트(텍스트·<br>·<b>) 수집
  function collect(el, bold, out) {
    out = out || [];
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 3) {
        var t = n.nodeValue.replace(/[\r\n\t]+/g, ' ');
        if (t) out.push({ t: t, b: bold });
      } else if (n.nodeType === 1) {
        var tag = n.tagName;
        if (tag === 'BR') out.push({ br: true });
        else if (tag === 'B' || tag === 'STRONG' || tag === 'TH') collect(n, true, out);
        else collect(n, bold, out);
      }
    }
    return out;
  }

  function pFromEl(el) {
    var cls = String(el.className || '');
    var o = { sz: 20, after: 40, line: 300 };
    if (/(^|\s)d-h(\s|$)/.test(cls)) { o.bold = true; o.sz = 21; o.before = 180; o.after = 50; o.keep = true; }
    if (/(^|\s)d-art(\s|$)/.test(cls)) o.after = 30;
    if (/(^|\s)d-sig(\s|$)/.test(cls)) { o.jc = 'center'; o.before = 120; o.after = 30; }
    if (/(^|\s)d-tiny(\s|$)/.test(cls)) { o.sz = 16; o.color = '4B5563'; }
    if (/(^|\s)d-send(\s|$)/.test(cls)) { o.sz = 16; o.color = '374151'; o.before = 120; }
    var st = el.style || {};
    if (st.textAlign === 'center') o.jc = 'center';
    if (st.textAlign === 'right') o.jc = 'right';
    if (st.marginTop) o.before = px2tw(st.marginTop);
    if (st.marginBottom) o.after = px2tw(st.marginBottom);
    var runs = collect(el, false, []);
    if (!runs.length) return '<w:p/>';
    return pXml(runs, o);
  }

  function metaXml(meta) {
    var out = '';
    for (var n = meta.firstElementChild; n; n = n.nextElementSibling) {
      var runs = collect(n, false, []);
      if (runs.length) out += pXml(runs, { sz: 17, after: 10, line: 240 });
    }
    return out || '<w:p/>';
  }

  // 작성 시 유의사항 박스
  function noteXml(el) {
    var inner = '', head = '';
    for (var n = el.firstElementChild; n; n = n.nextElementSibling) {
      if (n.tagName === 'UL' || n.tagName === 'OL') {
        for (var li = n.firstElementChild; li; li = li.nextElementSibling) {
          inner += pXml([{ t: '· ' }].concat(collect(li, false, [])), { sz: 16, after: 10, ind: ' w:left="150" w:hanging="150"' });
        }
      } else {
        head += pXml(collect(n, true, []), { sz: 16, bold: true, after: 20 });
      }
    }
    return tblXml([CW], trXml(tcXml({ w: CW, borders: '<w:top w:val="single" w:sz="4" w:space="0" w:color="D5DAE2"/><w:left w:val="single" w:sz="4" w:space="0" w:color="D5DAE2"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="D5DAE2"/><w:right w:val="single" w:sz="4" w:space="0" w:color="D5DAE2"/>', shd: 'FBFCFD' }, head + (inner || '<w:p/>'))), { borders: 'none' }) +
      '<w:p><w:pPr><w:spacing w:after="40"/></w:pPr></w:p>';
  }

  // 표 하나 → w:tbl (행·열 병합과 화면에서 잰 열폭을 그대로 따릅니다)
  function htmlTableXml(tblEl) {
    var rows = [], i, k;
    for (i = 0; i < tblEl.rows.length; i++) rows.push(tblEl.rows[i]);
    var occ = {}, colCount = 0, grid = [];
    for (var r = 0; r < rows.length; r++) {
      var list = [], c = 0, cells = rows[r].cells;
      for (k = 0; k < cells.length; k++) {
        while (occ[r + ':' + c]) c++;
        var el = cells[k];
        var rs = el.rowSpan > 0 ? el.rowSpan : 1;
        var cs = el.colSpan > 0 ? el.colSpan : 1;
        var item = { el: el, r: r, c: c, cs: cs, rs: rs };
        list.push(item);
        for (var rr = r; rr < r + rs; rr++) for (var cc = c; cc < c + cs; cc++) occ[rr + ':' + cc] = item;
        c += cs;
        if (c > colCount) colCount = c;
      }
      grid.push(list);
    }
    if (!colCount) return '';
    var w = new Array(colCount), sum = 0, z;
    for (var r2 = 0; r2 < grid.length; r2++) {
      for (k = 0; k < grid[r2].length; k++) {
        var it = grid[r2][k];
        if (it.rs > 1 && it.cs === 1) continue;
        var px = 0;
        try { px = it.el.getBoundingClientRect().width; } catch (e) { px = 0; }
        if (!px) continue;
        for (z = 0; z < it.cs; z++) if (!w[it.c + z]) w[it.c + z] = px / it.cs;
      }
    }
    var known = 0, cnt = 0;
    for (z = 0; z < colCount; z++) if (w[z]) { known += w[z]; cnt++; }
    var avg = cnt ? known / cnt : 1;
    for (z = 0; z < colCount; z++) { if (!w[z]) w[z] = avg; sum += w[z]; }
    var cols = [];
    for (z = 0; z < colCount; z++) cols.push(w[z] / sum * CW);

    var rowsXml = '';
    for (var r3 = 0; r3 < grid.length; r3++) {
      var cellsXml = '', c3 = 0, guard = 0;
      while (c3 < colCount && guard++ < 200) {
        var ow = occ[r3 + ':' + c3];
        if (!ow) { c3++; continue; }
        if (ow.r === r3) {
          var spanW = 0;
          for (z = 0; z < ow.cs; z++) spanW += cols[ow.c + z];
          cellsXml += cellXml(ow, spanW);
          c3 += ow.cs;
        } else {
          var spanW2 = 0;
          for (z = 0; z < ow.cs; z++) spanW2 += cols[ow.c + z];
          cellsXml += tcXml({ w: spanW2, span: ow.cs, vmerge: 'continue' }, '<w:p/>');
          c3 += ow.cs;
        }
      }
      var h2 = 0;
      try { h2 = px2tw(rows[r3].getBoundingClientRect().height); } catch (e) { h2 = 0; }
      rowsXml += trXml(cellsXml, h2);
    }
    return tblXml(cols, rowsXml, {}) + '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>';
  }

  function cellXml(it, width) {
    var el = it.el, isTh = el.tagName === 'TH', cls = String(el.className || '');
    var shd = null;
    if (isTh) shd = 'F3F4F6';
    if (/(^|\s)sum(\s|$)/.test(cls)) shd = 'F8FAFC';
    if (/(^|\s)sumth(\s|$)/.test(cls)) shd = 'EEF1F6';
    var paras = [], block = false, n;
    for (n = el.firstElementChild; n; n = n.nextElementSibling) {
      if (n.tagName === 'P' || n.tagName === 'DIV' || n.tagName === 'UL') { block = true; break; }
    }
    if (block) {
      for (n = el.firstElementChild; n; n = n.nextElementSibling) {
        if (n.tagName === 'P' || n.tagName === 'DIV') paras.push(pFromEl(n));
      }
      if (!paras.length) paras.push('<w:p/>');
    } else {
      var o = { sz: isTh ? 17 : 19, line: 260 };
      if (isTh) { o.bold = true; o.jc = 'center'; }
      else if (/(^|\s)cl(\s|$)/.test(cls)) o.jc = 'center';
      else if (/(^|\s)sum(\s|$)/.test(cls)) { o.jc = 'right'; o.bold = true; }
      paras.push(pXml(collect(el, isTh, []), o));
    }
    return tcXml({
      w: width, span: it.cs, vmerge: it.rs > 1 ? 'restart' : null,
      valign: isTh ? 'center' : 'top', shd: shd
    }, paras.join(''));
  }

  // 머리글 — 회사 정보(왼쪽) · 문서 정보(가운데) · 결재란(오른쪽)을 한 표로 묶습니다.
  function headXml(el) {
    var co = el.querySelector('.d-co'), side = el.querySelector('.d-side'), sign = el.querySelector('.d-sign');
    var leftWidth = 6200, sideWidth = sign ? 0 : 1500;
    if (sign) {
      // 결재란 폭은 화면에서 잰 값(px→twip), 나머지를 회사/문서 정보가 나눠 씁니다.
      var sw = 2600;
      try { sw = px2tw(sign.getBoundingClientRect().width) || 2600; } catch (e) { sw = 2600; }
      if (sw < 1600) sw = 1600;
      if (sw > 3600) sw = 3600;
      sideWidth = side ? 1600 : 0;
      leftWidth = CW - sw - sideWidth;
      var colW, cells = '';
      if (!co) {
        // 간결형(3판)은 회사 머리글이 없으니 문서 정보를 왼쪽 칸이 차지한다.
        colW = [CW - sw, sw];
        cells += tcXml({ w: CW - sw, borders: 'none', valign: 'top' }, side ? sideXml(side) : '<w:p/>');
      } else {
        colW = side ? [leftWidth, sideWidth, sw] : [leftWidth, sw];
        cells += tcXml({ w: leftWidth, borders: 'none', valign: 'top' }, coXml(co));
        if (side) cells += tcXml({ w: sideWidth, borders: 'none', valign: 'top' }, sideXml(side));
      }
      cells += tcXml({ w: sw, borders: 'none', valign: 'top' }, signXml(sign, sw) + '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>');
      return tblXml(colW, trXml(cells, 0), { borders: 'none' }) + '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>';
    }
    var out = '';
    if (co) out += coXml(co);
    if (side) out += sideXml(side);
    return out;
  }

  // 결재란 — 셀 안에 들어갈 폭(width)에 맞춰 따로 만듭니다(중첩 표는 전체 폭을 쓰면 넘침).
  function signXml(el, width) {
    var rows = el.rows;
    if (!rows || !rows.length) return '';
    var head = rows[0].cells[0] ? (rows[0].cells[0].textContent || '결　재') : '결　재';
    var labels = [], i;
    if (rows[1]) for (i = 0; i < rows[1].cells.length; i++) labels.push((rows[1].cells[i].textContent || '').trim());
    if (!labels.length) labels = ['담당', '부서장', '대표'];
    var n = labels.length, per = width / n, cols = [];
    for (i = 0; i < n; i++) cols.push(per);
    var r1 = trXml(tcXml({ w: width, span: n, borders: CELL_B, valign: 'center' },
      pXml([{ t: head }], { sz: 16, bold: true, jc: 'center', after: 0 })), 0);
    var r2 = '';
    for (i = 0; i < n; i++) r2 += tcXml({ w: per, borders: CELL_B, valign: 'center' },
      pXml([{ t: labels[i] }], { sz: 14, bold: true, jc: 'center', after: 0 }));
    var r3 = '';
    for (i = 0; i < n; i++) r3 += tcXml({ w: per, borders: CELL_B }, '<w:p/>');
    return tblXml(cols, r1 + trXml(r2, 0) + trXml(r3, 500), {});
  }

  function coXml(co) {
    var nameEl = co.querySelector('.d-coline'), out = '';
    if (nameEl) out += pXml(collect(nameEl, true, []), { sz: 26, bold: true, after: 20, line: 240 });
    var subs = co.querySelectorAll('.d-co-sub');
    for (var i = 0; i < subs.length; i++) out += pXml(collect(subs[i], false, []), { sz: 15, color: '4B5563', after: 0, line: 220 });
    return out || '<w:p/>';
  }
  function sideXml(side) {
    var out = '';
    if (/(^|\s)v3side(\s|$)/.test(String(side.className || ''))) {
      var parts = [].concat(collect(side, false, []));
      return pXml(parts, { sz: 15, color: '374151', after: 20, line: 240 }) || '<w:p/>';
    }
    for (var n = side.firstElementChild; n; n = n.nextElementSibling) {
      out += pXml(collect(n, false, []), { sz: 15, color: '374151', after: 0, line: 240 });
    }
    return out || '<w:p/>';
  }

  function walkBlocks(root, out) {
    for (var n = root.firstElementChild; n; n = n.nextElementSibling) {
      var tag = n.tagName, cls = String(n.className || '');
      if (tag === 'TABLE') {
        if (/(^|\s)d-meta(\s|$)/.test(cls)) out.push(htmlTableXml(n));
        else out.push(htmlTableXml(n));
      } else if (tag === 'DIV') {
        if (/(^|\s)d-head(\s|$)/.test(cls)) out.push(headXml(n));
        else if (/(^|\s)d-rule(\s|$)/.test(cls)) out.push(ruleXml(root));
        else if (/(^|\s)d-title(\s|$)/.test(cls)) out.push(titleXml(n, root));
        else if (/(^|\s)d-note(\s|$)/.test(cls)) out.push(noteXml(n));
        else if (/(^|\s)d-send(\s|$)/.test(cls)) out.push(sendXml(n));
        else if (/(^|\s)d-foot(\s|$)/.test(cls)) out.push(pXml(collect(n, false, []), { sz: 14, color: '6B7280', jc: 'center', before: 140, border: '<w:top w:val="single" w:sz="4" w:space="1" w:color="E5E7EB"/>' }));
        else if (/(^|\s)d-meta(\s|$)/.test(cls)) out.push(metaXml(n));
        else walkBlocks(n, out);
      } else if (tag === 'P') {
        out.push(pFromEl(n));
      } else if (tag === 'UL' || tag === 'OL') {
        for (var li = n.firstElementChild; li; li = li.nextElementSibling) {
          out.push(pXml([{ t: '· ' }].concat(collect(li, false, [])), { sz: 20, after: 40, ind: ' w:left="170" w:hanging="170"' }));
        }
      } else {
        var runs = collect(n, false, []);
        if (runs.length) out.push(pXml(runs, { sz: 20, after: 40 }));
      }
    }
  }

  function variantOf(root) {
    var m = String(root.className || '').match(/(^|\s)v([123])(\s|$)/);
    return m ? Number(m[2]) : 1;
  }
  function titleXml(el, root) {
    var vv = variantOf(root);
    var sz = vv === 1 ? 40 : (vv === 2 ? 36 : 30);
    var o = { sz: sz, bold: true, after: 40, before: 120, keep: true };
    if (vv !== 3) { o.jc = 'center'; o.line = 300; }
    return pXml(collect(el, true, []), o);
  }
  function ruleXml(root) {
    var vv = variantOf(root);
    var sz = vv === 1 ? 12 : (vv === 2 ? 8 : 12);
    var color = vv === 1 ? '1D4ED8' : '374151';
    return '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="' + sz + '" w:space="1" w:color="' + color + '"/></w:pBdr><w:spacing w:after="120"/></w:pPr></w:p>';
  }
  function sendXml(el) {
    var parts = [], kids = el.children;
    for (var i = 0; i < kids.length; i++) {
      if (i) parts.push({ t: '        ' });
      parts = parts.concat(collect(kids[i], false, []));
    }
    return pXml(parts, { sz: 15, color: '374151', before: 140, border: '<w:top w:val="single" w:sz="4" w:space="1" w:color="9CA3AF"/>' });
  }

  function docXml(body, vv) {
    var pgB = vv === 2
      ? '<w:pgBorders w:offsetFrom="page"><w:top w:val="single" w:sz="8" w:space="24" w:color="374151"/><w:left w:val="single" w:sz="8" w:space="24" w:color="374151"/><w:bottom w:val="single" w:sz="8" w:space="24" w:color="374151"/><w:right w:val="single" w:sz="8" w:space="24" w:color="374151"/></w:pgBorders>'
      : '';
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' +
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' +
      '<w:body>' + body +
      '<w:sectPr>' + pgB +
      '<w:pgSz w:w="11906" w:h="16838"/>' +
      '<w:pgMar w:top="850" w:right="850" w:bottom="850" w:left="850" w:header="567" w:footer="567" w:gutter="0"/>' +
      '<w:docGrid w:linePitch="312"/></w:sectPr></w:body></w:document>';
  }

  var CT_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
    '<Default Extension="xml" ContentType="application/xml"/>' +
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>' +
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>' +
    '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>' +
    '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>' +
    '</Types>';
  var RELS_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>' +
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>' +
    '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>' +
    '</Relationships>';
  var DOC_RELS_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' +
    '</Relationships>';
  var APP_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">' +
    '<Application>서식왕</Application></Properties>';
  var STYLES_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
    '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">' +
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="' + FONT + '" w:eastAsia="' + FONT_KR + '" w:hAnsi="' + FONT + '" w:cs="' + FONT + '"/>' +
    '<w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault>' +
    '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>' +
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>' +
    '</w:styles>';

  function coreXml(title, iso) {
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
      '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" ' +
      'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" ' +
      'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">' +
      '<dc:title>' + title + '</dc:title><dc:creator>서식왕</dc:creator><cp:lastModifiedBy>서식왕</cp:lastModifiedBy>' +
      '<dcterms:created xsi:type="dcterms:W3CDTF">' + iso + '</dcterms:created>' +
      '<dcterms:modified xsi:type="dcterms:W3CDTF">' + iso + '</dcterms:modified>' +
      '</cp:coreProperties>';
  }

  function docxBlob() {
    var sheetEl = document.querySelector('#rm-body .d-sheet'), body = '', vv = 1;
    if (sheetEl) {
      vv = variantOf(sheetEl);
      var parts = [];
      walkBlocks(sheetEl, parts);
      body = parts.join('');
    } else if (cur) {
      try {
        var doc = new DOMParser().parseFromString('<div>' + cur.html + '</div>', 'text/html');
        var sh = doc.querySelector('.d-sheet');
        if (sh) { vv = variantOf(sh); var ps = []; walkBlocks(sh, ps); body = ps.join(''); }
      } catch (e) { body = ''; }
    }
    if (!body) body = '<w:p/>';
    body += '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>';
    var iso = new Date().toISOString().replace(/\.[0-9]+Z$/, 'Z');
    return zipStore([
      { name: '[Content_Types].xml', data: CT_XML },
      { name: '_rels/.rels', data: RELS_XML },
      { name: 'docProps/core.xml', data: coreXml(xmlEsc(cur ? cur.form.name : '문서'), iso) },
      { name: 'docProps/app.xml', data: APP_XML },
      { name: 'word/_rels/document.xml.rels', data: DOC_RELS_XML },
      { name: 'word/styles.xml', data: STYLES_XML },
      { name: 'word/document.xml', data: docXml(body, vv) }
    ]);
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
    // 테스트·미리보기용: 문서 HTML 만 돌려준다(판 번호를 주면 그 판으로)
    htmlFor: function (id, vv) {
      var u = U();
      var f = u && u.idOf ? u.idOf(id) : null;
      if (!f) return '';
      return build(f, vv || 1, docNo());
    },
    quota: function (id) {
      var q = quotaGet(id);
      return { used: q.n, left: Math.max(0, MAX_MAKE - q.n), next: Math.min(q.n + 1, MAX_MAKE) };
    }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind);
  else bind();
})();
