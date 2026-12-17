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

UI = r"""
(function () {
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

  function card(d, wide) {
    return '<a href="' + esc(d.url) + '" target="_blank" rel="noopener" data-instant="' + esc(d.id) + '" ' +
      'class="group flex items-start gap-2.5 rounded-lg border border-[#e5e7eb] bg-white hover:border-[#1e293b] hover:shadow-[0_2px_10px_rgba(15,23,42,.07)] px-3 py-2.5 transition ' +
      (wide ? '' : 'shrink-0 w-[250px] sm:w-auto') + '">' +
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

  // 첫 화면 띠 — 많이 찾는 것부터
  var TOP = ['net-jumin-deungbon', 'net-jumin-chobon', 'net-gajok', 'net-deunggi', 'net-saeopja',
             'net-geonbo-jagyeok', 'net-napse', 'net-geonchukdaejang'];
  function stripHtml() {
    var list = TOP.map(function (id) { return BY_ID[id]; }).filter(Boolean);
    return '<div class="flex gap-2 overflow-x-auto no-scrollbar pb-1 sm:grid sm:grid-cols-2 lg:grid-cols-4 sm:gap-2.5 sm:overflow-visible">' +
      list.map(function (d) { return card(d); }).join('') + '</div>';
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
        '<p class="text-[12.5px] sm:text-[13px] font-bold text-[#0f172a]"><i class="fa-solid fa-globe text-[#1d4ed8] mr-1.5"></i>🌐 인터넷 즉시발급 — 방문 없이 바로</p>' +
        '<button type="button" onclick="SWINSTANT.openPanel()" class="shrink-0 text-[10.5px] font-bold text-[#1d4ed8] hover:underline">전체 ' + DATA.length + '종</button>' +
      '</div>' +
      '<p class="mt-0.5 text-[11px] text-[#64748b] leading-snug">정부24·홈택스·인터넷등기소 같은 공식 사이트에서 바로 발급받는 서류입니다. 누르면 발급 페이지가 새 창으로 열립니다.</p>' +
      '<div class="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-1.5">' +
        hits.map(function (x) { return card(x.d, true); }).join('') + '</div></div>';
  }

  function panelHtml(cat) {
    var list = DATA.filter(function (d) { return !cat || d.cat === cat; });
    var groups = {};
    list.forEach(function (d) { (groups[d.cat] = groups[d.cat] || []).push(d); });
    var chips = '<button type="button" data-instant-cat="" class="px-2.5 py-1 rounded-full text-[11px] font-bold border ' +
      (!cat ? 'bg-[#1e293b] text-white border-[#1e293b]' : 'bg-white text-[#334155] border-[#d1d5db]') + '">전체 ' + DATA.length + '</button>';
    CATS.forEach(function (c) {
      var n = DATA.filter(function (d) { return d.cat === c; }).length;
      chips += '<button type="button" data-instant-cat="' + esc(c) + '" class="px-2.5 py-1 rounded-full text-[11px] font-bold border ' +
        (cat === c ? 'bg-[#1e293b] text-white border-[#1e293b]' : 'bg-white text-[#334155] border-[#d1d5db]') + '">' + esc(c) + ' ' + n + '</button>';
    });
    var body = Object.keys(groups).map(function (c) {
      return '<div class="mt-4 first:mt-3">' +
        '<p class="text-[11px] font-bold text-[#94a3b8] tracking-wide">' + esc(c) + ' · ' + groups[c].length + '종</p>' +
        '<div class="mt-1.5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">' +
        groups[c].map(function (d) { return card(d, true); }).join('') + '</div></div>';
    }).join('');
    return '<div class="flex gap-1.5 overflow-x-auto no-scrollbar py-0.5">' + chips + '</div>' +
      body +
      '<p class="mt-4 rounded-md bg-[#f8fafc] border border-[#e5e7eb] px-3 py-2 text-[10.5px] sm:text-[11px] text-[#64748b] leading-relaxed">' +
      '<i class="fa-solid fa-circle-info mr-1"></i>모든 링크는 공식 기관 페이지이며, 확인 시점에 정상 응답(HTTP 200)을 확인했습니다. ' +
      '발급에는 공동인증서·간편인증 등 본인확인이 필요하고, 서비스 시간은 기관마다 다릅니다.</p>';
  }

  function mountStrip() {
    var el = document.getElementById('instant-strip-body');
    if (!el) return;
    el.innerHTML = stripHtml();
    var cnt = document.getElementById('instant-strip-count');
    if (cnt) cnt.textContent = DATA.length;
  }

  var curCat = '';
  function mountPanel(cat) {
    if (typeof cat === 'string') curCat = cat;
    var el = document.getElementById('instant-body');
    if (!el) return;
    el.innerHTML = panelHtml(curCat);
    var cnt = document.getElementById('instant-count');
    if (cnt) cnt.textContent = DATA.length;
  }

  function showPanel(on) {
    var panel = document.getElementById('instant-panel');
    var strip = document.getElementById('instant-strip');
    var res = document.getElementById('result-section');
    if (!panel) return;
    panel.classList.toggle('hidden', !on);
    if (strip) strip.classList.toggle('hidden', on);
    if (res) res.classList.toggle('hidden', on);
    if (on) mountPanel();
  }

  function openPanel() {
    if (window.__swSetView) { window.__swSetView('instant'); return; }
    showPanel(true);
    var panel = document.getElementById('instant-panel');
    if (panel) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target.closest('[data-instant-cat],[data-instant-close],[data-instant-open]') : null;
    if (!t) return;
    if (t.hasAttribute('data-instant-close')) { if (window.__swSetView) window.__swSetView('topic'); else showPanel(false); return; }
    if (t.hasAttribute('data-instant-open')) { openPanel(); return; }
    if (t.hasAttribute('data-instant-cat')) { mountPanel(t.getAttribute('data-instant-cat')); }
  });

  mountStrip();
  window.SWINSTANT = { data: DATA, cats: CATS, card: card, stripHtml: stripHtml,
    searchHtml: searchHtml, panelHtml: panelHtml, mountStrip: mountStrip, mountPanel: mountPanel,
    openPanel: openPanel, showPanel: showPanel };
})();
"""


def main():
    data = json.load(open(SRC, encoding="utf-8"))
    body = UI.replace("__DATA__", json.dumps(data, ensure_ascii=False, indent=0).replace("\n", ""))
    head = ("// 서식왕 인터넷 즉시발급 바로가기 — tools/build_instant.py 가 data/instant.json 으로 만듭니다.\n"
            "// 링크는 tools/probe_urls.py 로 실 HTTP 200 응답을 확인했습니다.\n")
    open(OUT, "w", encoding="utf-8").write(head + body)
    print(f"instant.js 생성 — {len(data)}종 · {len(set(d['cat'] for d in data))}분류")


if __name__ == "__main__":
    main()
