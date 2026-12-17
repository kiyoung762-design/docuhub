#!/usr/bin/env python3
"""data/instant.json → instant.js (인터넷 즉시발급 바로가기 화면 코드 + 데이터).

    python3 tools/build_instant.py

링크는 tools/probe_urls.py 로 실 HTTP 응답을 확인한 것만 싣습니다.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data/instant.json")
OUT = os.path.join(ROOT, "instant.js")

UI = r"""(function () {
  'use strict';
  var DATA = __DATA__;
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
"""


def main():
    data = json.load(open(SRC, encoding="utf-8"))
    body = UI.replace("__DATA__", json.dumps(data, ensure_ascii=False, indent=0).replace("\n", ""))
    head = ("// 서식왕 인터넷 즉시발급 바로가기 — tools/build_instant.py 가 data/instant.json 으로 만듭니다.\n"
            "// 링크는 tools/probe_urls.py 로 실 HTTP 200 응답을 확인했습니다.\n"
            "// 2026-12-18 기영님 지시: 흩어져 있던 「방문 없이 바로」 띠 + 별도 탭을 없애고, 도구 줄의\n"
            "//   「🌐 인터넷 즉시발급 (N종)」 버튼 하나 → 전용 창(8개 분류 칩 + 카드) → 카드를 누르면 공식 발급 페이지가 새 탭.\n")
    open(OUT, "w", encoding="utf-8").write(head + body)
    print(f"instant.js 생성 — {len(data)}종 · {len(set(d['cat'] for d in data))}분류")


if __name__ == "__main__":
    main()
