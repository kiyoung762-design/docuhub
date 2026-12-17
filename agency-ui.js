// 서식왕 — 관공서별 보기 + 분류 진입(주제별·부서별·관공서별) 탭
//
// agency.js(tools/build_agency.py 생성)의 묶음·하위 분류·서식 id 를 그대로 씁니다.
// 색인에 새 서식이 들어오면 grules(기관 이름)·srules(분류 규칙)로 그 자리에서
// 분류하므로 agency.js 를 다시 만들지 않아도 화면에 나타납니다.
// app.js 안의 카드 그리기(card)·색인(FORMS)은 window.DOCUHUB_UI 로 받아 씁니다.
(function () {
  var A = window.DOCUHUB_AGENCY || null;
  if (!A) return;

  var state = { group: '' };
  var INDEX = null;      // { 서식id: 묶음key }
  var EXTRA = null;      // { 묶음key: [{id, sub}] } — 규칙으로 새로 분류한 서식
  var CACHE = {};        // { 묶음key: [{name, items}] }
  var SHOWN = {};        // '묶음|분류' -> 보여 줄 카드 수
  var LIMIT = 24;
  var view = 'topic';    // topic | dept | agency

  function U() { return window.DOCUHUB_UI || null; }
  function esc(s) {
    var u = U();
    if (u && u.esc) return u.esc(s);
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function forms() { var u = U(); return (u && u.forms) || []; }
  function cardOf(f) { var u = U(); return u && u.card ? u.card(f) : ''; }
  function $(id) { return document.getElementById(id); }
  function norm(s) { return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, ''); }

  function groups() { return A.groups || []; }
  function groupByKey(key) {
    var g = groups();
    for (var i = 0; i < g.length; i++) if (g[i].key === key) return g[i];
    return null;
  }

  // 기관 이름 → 묶음 (build_agency.py 와 같은 순서: 기관 이름 콕 집은 규칙 → 지자체 → 받는 곳)
  var LOCAL_RE = null;
  try { LOCAL_RE = new RegExp(A.localRe || '(특별시|광역시|특별자치시|특별자치도|도|시|군|구)$'); } catch (e) {}

  function groupOf(agency) {
    agency = String(agency || '');
    if (!agency) return A.fallback;
    var rs = A.grules || [];
    for (var i = 0; i < rs.length; i++) {
      var r = rs[i];
      if (r.all || r.local) continue;
      if (r.a) for (var j = 0; j < r.a.length; j++) if (r.a[j] && agency.indexOf(r.a[j]) !== -1) return r.g;
    }
    if (LOCAL_RE && (agency === '지방자치단체' || LOCAL_RE.test(agency))) {
      for (var k = 0; k < rs.length; k++) if (rs[k].local) return rs[k].g;
    }
    return A.fallback;
  }

  function lastSub(groupKey) {
    var g = groupByKey(groupKey);
    if (!g || !g.subs || !g.subs.length) return '';
    return g.subs[g.subs.length - 1].name;
  }

  function subOf(groupKey, f) {
    var agency = String(f.agency || ''), name = String(f.name || ''), cat = String(f.cat || '');
    var rs = A.srules || [];
    for (var i = 0; i < rs.length; i++) {
      var r = rs[i];
      if (r.g !== groupKey) continue;
      if (r.e && r.e.indexOf(agency) === -1) continue;
      if (r.a) {
        var hit = false;
        for (var j = 0; j < r.a.length; j++) if (r.a[j] && agency.indexOf(r.a[j]) !== -1) { hit = true; break; }
        if (!hit) continue;
      }
      if (r.c && r.c.indexOf(cat) === -1) continue;
      if (r.k) {
        var hit2 = false;
        for (var m = 0; m < r.k.length; m++) if (r.k[m] && name.indexOf(r.k[m]) !== -1) { hit2 = true; break; }
        if (!hit2) continue;
      }
      return r.s;
    }
    return lastSub(groupKey);
  }

  function buildIndex() {
    if (INDEX) return;
    INDEX = {}; EXTRA = {};
    groups().forEach(function (g) {
      (g.subs || []).forEach(function (s) {
        (s.items || []).forEach(function (id) { INDEX[id] = g.key; });
      });
    });
    forms().forEach(function (f) {
      if (!f || !f.id || INDEX[f.id]) return;
      var gk = groupOf(f.agency);
      if (!gk) return;
      var sub = subOf(gk, f);
      var g = groupByKey(gk);
      if (g && sub && !(g.subs || []).some(function (s) { return s.name === sub; })) {
        g.subs.push({ name: sub, count: 0, items: [] });
        CACHE = {};
      }
      INDEX[f.id] = gk;
      (EXTRA[gk] = EXTRA[gk] || []).push({ id: f.id, sub: sub });
    });
  }

  function idOf(id) { var u = U(); return u && u.idOf ? u.idOf(id) : null; }

  function sections(key) {
    if (CACHE[key]) return CACHE[key];
    buildIndex();
    var g = groupByKey(key);
    if (!g) return [];
    var used = {}, order = [], bucket = {};
    function put(sub, f) {
      if (!bucket[sub]) { bucket[sub] = []; order.push(sub); }
      bucket[sub].push(f);
    }
    (g.subs || []).forEach(function (s) { if (!bucket[s.name]) { bucket[s.name] = []; order.push(s.name); } });
    (g.subs || []).forEach(function (s) {
      (s.items || []).forEach(function (id) {
        if (used[id]) return;
        var f = idOf(id);
        if (!f) return;
        used[id] = 1; put(s.name, f);
      });
    });
    (EXTRA[key] || []).forEach(function (x) {
      if (used[x.id]) return;
      var f = idOf(x.id);
      if (!f) return;
      used[x.id] = 1; put(x.sub, f);
    });
    CACHE[key] = order.map(function (n) { return { name: n, items: bucket[n] }; })
      .filter(function (s) { return s.items.length; });
    return CACHE[key];
  }

  function countOf(key) {
    return sections(key).reduce(function (a, s) { return a + s.items.length; }, 0);
  }
  function total() {
    buildIndex();
    return Object.keys(INDEX).length;
  }

  // ---------- 그리기 ----------
  function renderTabs() {
    var el = $('agency-tabs');
    if (!el) return;
    el.innerHTML = groups().map(function (g) {
      var on = g.key === state.group;
      return '<button type="button" role="tab" aria-selected="' + on + '" data-agency-key="' + esc(g.key) + '" ' +
        'class="shrink-0 inline-flex items-center gap-1 px-3 py-2 rounded text-[11.5px] sm:text-[12.5px] font-bold border transition active:scale-95" ' +
        'style="' + (on ? 'background:#1e293b;color:#fff;border-color:#1e293b'
          : 'background:#fff;color:#334155;border-color:#d1d5db') + '">' +
        '<span aria-hidden="true">' + (window.SW_ICON ? SW_ICON(g.icon) : '') + '</span>' + esc(g.name) +
        ' <span style="opacity:.72;font-weight:700">' + countOf(g.key) + '</span></button>';
    }).join('');
  }

  function renderBody() {
    var g = groupByKey(state.group);
    var secs = sections(state.group);
    var chips = $('agency-subchips'), body = $('agency-body'), desc = $('agency-desc');
    if (!g || !body) return;
    if (desc) desc.textContent = g.desc || '';
    var head = '<div class="flex items-center gap-1.5 mb-2.5">' +
      '<span class="text-[12px] font-bold text-[#0f172a]">' + (window.SW_ICON ? SW_ICON(g.icon) : '') + ' ' + esc(g.name) + '</span>' +
      '<span class="text-[11px] font-bold text-[#94a3b8]">' + secs.reduce(function (a, s) { return a + s.items.length; }, 0) + '종</span></div>';
    if (!secs.length) {
      body.innerHTML = head + '<p class="text-[12.5px] font-bold text-[#64748b] py-6 text-center">이 기관으로 분류된 서식이 아직 없어요. 검색창에 이름을 치면 전체 서식에서 찾아 드립니다.</p>';
      if (chips) chips.innerHTML = '';
      return;
    }
    if (chips) {
      chips.innerHTML = secs.map(function (s, i) {
        return '<button type="button" data-agency-jump="agency-sec-' + i + '" ' +
          'class="shrink-0 px-2.5 py-1 rounded-full bg-[#f0fdfa] border border-[#99f6e4] text-[11px] font-semibold text-[#115e59] active:scale-95">' +
          esc(s.name) + ' <span class="opacity-60">' + s.items.length + '</span></button>';
      }).join('');
    }
    body.innerHTML = head + secs.map(function (s, i) {
      var key = state.group + '|' + s.name;
      var limit = SHOWN[key] || LIMIT;
      var shown = s.items.slice(0, limit);
      var more = s.items.length - shown.length;
      return '<div id="agency-sec-' + i + '" class="scroll-mt-[140px]' + (i ? ' mt-5' : '') + '">' +
        '<div class="flex items-center justify-between gap-2 border-b border-[#f0fdfa] pb-1.5 mb-2.5">' +
        '<h3 class="text-[13px] sm:text-[14.5px] font-bold text-[#134e4a] min-w-0 truncate">' +
        '<span class="inline-block w-1.5 h-1.5 rounded-full bg-[#0d9488] mr-1.5 align-middle"></span>' + esc(s.name) + '</h3>' +
        '<span class="text-[11px] font-bold text-[#94a3b8] shrink-0">' + s.items.length + '종</span></div>' +
        '<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-3.5 lg:gap-4">' +
        shown.map(cardOf).join('') + '</div>' +
        (more > 0 ? '<button type="button" data-agency-more="' + esc(key) + '" class="mt-2.5 w-full py-2.5 rounded-md bg-[#f0fdfa] border border-[#99f6e4] text-[12px] font-semibold text-[#115e59] active:scale-95">' +
          more + '종 더 보기</button>' : '') +
        '</div>';
    }).join('');
  }

  function render() {
    var panel = $('agency-panel'), res = $('result-section');
    if (!panel) return;
    var on = !!state.group && view === 'agency';
    panel.classList.toggle('hidden', !on);
    if (res) res.classList.toggle('hidden', on);
    if (!on) return;
    renderTabs();
    renderBody();
  }

  // ---------- 분류 진입 탭 (주제별·부서별·관공서별) ----------
  function paintViewTabs() {
    var box = $('view-tabs');
    if (!box) return;
    Array.prototype.forEach.call(box.querySelectorAll('[data-view]'), function (b) {
      var on = b.getAttribute('data-view') === view;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.style.cssText = on
        ? 'background:#1e293b;color:#ffffff;border-color:#1e293b'
        : 'background:#fff;color:#334155;border-color:#d1d5db';
    });
  }

  function showCats(on) {
    var el = $('category-tabs');
    if (el) el.classList.toggle('hidden', !on);
    var sec = $('cat-strip');
    if (sec) sec.classList.toggle('pb-2', on);
  }

  function setView(next, key) {
    view = next;
    paintViewTabs();
    showCats(next === 'topic');
    if (next === 'instant') {
      if (window.exitDept) window.exitDept();
      state.group = '';
      var r1 = $('result-section'); if (r1) r1.classList.add('hidden');
      var d1 = $('dept-panel'); if (d1) d1.classList.add('hidden');
      var a1 = $('agency-panel'); if (a1) a1.classList.add('hidden');
      if (window.SWINSTANT) window.SWINSTANT.showPanel(true);
      return;
    }
    if (window.SWINSTANT) window.SWINSTANT.showPanel(false);
    if (next === 'agency') {
      if (window.exitDept) window.exitDept();
      openGroup(key || state.group || (groups()[0] && groups()[0].key) || '');
    } else {
      if (state.group) { state.group = ''; render(); }
      if (next === 'dept') {
        if (window.enterDept) window.enterDept(state.group || '');
      } else {
        if (window.exitDept) window.exitDept();
        var res = $('result-section');
        if (res) res.classList.remove('hidden');
        var panel = $('dept-panel');
        if (panel) panel.classList.add('hidden');
      }
    }
  }

  function openGroup(key) {
    var g = groupByKey(key);
    var list = groups();
    if (!g) g = list[0];
    if (!g) return;
    state.group = g.key;
    view = 'agency';
    paintViewTabs();
    showCats(false);
    render();
    var panel = $('agency-panel');
    if (panel) {
      try { window.scrollTo({ top: Math.max(0, panel.getBoundingClientRect().top + window.scrollY - 120), behavior: 'smooth' }); }
      catch (save) { window.scrollTo(0, Math.max(0, panel.getBoundingClientRect().top + window.scrollY - 120)); }
    }
  }
  window.openAgencyGroup = openGroup;
  window.__swSetView = function (v) { setView(v); if (v === 'topic') window.scrollTo({ top: 0, behavior: 'smooth' }); };

  function closeAgency() {
    if (!state.group) return;
    state.group = '';
    render();
    if (view === 'agency') setView('topic');
  }
  window.closeAgency = closeAgency;

  // ---------- 이벤트 ----------
  function bind() {
    var panel = $('agency-panel');
    if (panel && !panel.dataset.bound) {
      panel.dataset.bound = '1';
      panel.addEventListener('click', function (e) {
        var el = e.target.closest ? e.target.closest('[data-agency-key],[data-agency-jump],[data-agency-more],[data-agency-close]') : null;
        if (!el) return;
        if (el.hasAttribute('data-agency-close')) { view = 'topic'; closeAgency(); window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
        if (el.hasAttribute('data-agency-key')) { openGroup(el.getAttribute('data-agency-key')); return; }
        if (el.hasAttribute('data-agency-jump')) {
          var sec = $(el.getAttribute('data-agency-jump'));
          if (sec) window.scrollTo({ top: Math.max(0, sec.getBoundingClientRect().top + window.scrollY - 130), behavior: 'smooth' });
          return;
        }
        if (el.hasAttribute('data-agency-more')) {
          var k = el.getAttribute('data-agency-more');
          SHOWN[k] = (SHOWN[k] || LIMIT) + 24;
          renderBody();
        }
      });
    }

    var vt = $('view-tabs');
    if (vt && !vt.dataset.bound) {
      vt.dataset.bound = '1';
      vt.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('[data-view]') : null;
        if (!b) return;
        var want = b.getAttribute('data-view');
        if (want === 'dept') { if (state.group) { state.group = ''; render(); } setView('dept'); return; }
        if (want === 'agency') { if (view !== 'agency') showCats(false); setView('agency'); return; }
        if (want === 'instant') { setView('instant'); return; }
        setView('topic');
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    }

    // 다른 진입(검색·분류 칩·부서 탭)을 누르면 관공서별 화면은 접는다
    document.addEventListener('click', function (e) {
      if (!state.group) return;
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('#agency-panel') || t.closest('#view-tabs') || t.closest('[data-agency-open]')) return;
      if (t.closest('[data-cat]') || t.closest('[data-dept-tab]') || t.closest('[data-dept-key]') || t.closest('[data-dept-close]') || t.closest('#search-input')) {
        state.group = '';
        render();
        view = 'topic';
        paintViewTabs();
        showCats(true);
      }
    });

    var input = $('search-input');
    if (input && !input.dataset.agencyBound) {
      input.dataset.agencyBound = '1';
      input.addEventListener('input', function () {
        if (!state.group) return;
        state.group = '';
        render();
        view = 'topic';
        paintViewTabs();
        showCats(true);
      });
    }

    // 부서 패널을 닫으면 주제별로 돌아온다
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('[data-dept-close]')) {
        view = 'topic';
        paintViewTabs();
        showCats(true);
      }
    });
  }

  function deepLink() {
    var key = '';
    try { key = String(new URLSearchParams(location.search).get('agency') || '').trim(); } catch (e) {}
    if (!key && location.hash === '#agency') key = 'all';
    if (!key) return;
    var g = groupByKey(key);
    if (!g) {
      var list = groups();
      for (var i = 0; i < list.length; i++) if (list[i].name === key) g = list[i];
    }
    setView('agency', g ? g.key : '');
  }

  function init() {
    bind();
    paintViewTabs();
    showCats(view === 'topic');
    if (!window.__agencyBound) window.__agencyBound = true;
    deepLink();
  }

  window.DOCUHUB_AGENCY_UI = {
    init: init,
    open: openGroup,
    close: closeAgency,
    total: total,
    view: function () { return view; }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
