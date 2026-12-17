/* ============================================================================
 * 서식왕 — 「🏢 내 회사 정보」 자동 채우기 (2026-12-18)
 * ----------------------------------------------------------------------------
 * ▣ 하는 일
 *   1) 헤더의 「🏢 내 회사 정보」 버튼으로 상호·사업자등록번호·대표자·주소·연락처·
 *      계좌·업태/종목을 한 번만 입력해 localStorage 에 저장한다(서버 전송 0원).
 *   2) 서식왕이 직접 만든 .xlsx / .pptx 를 내려받을 때, 브라우저 안에서 JSZip 으로
 *      파일 속 XML(xl/sharedStrings.xml · xl/worksheets/*.xml · ppt/slides/*.xml)의
 *      자리표시자((주)○○○○, ○○○-○○-○○○○○, ○○광역시 ○○구 ○○로 ○○ …)를
 *      저장된 회사 정보로 바꿔 새 파일로 내려준다.
 *      · 수식·테두리·병합·인쇄영역·슬라이드 디자인은 건드리지 않는다 —
 *        텍스트 노드(<t>, <a:t>) 안의 글자만 바꾼다.
 *      · 회사 정보가 비어 있으면 원본 그대로 내려받는다.
 *   3) 저장된 정보가 있으면 다운로드 버튼 옆에 🏢 뱃지, 헤더에 「자동 적용 중」 표시.
 *
 * ▣ 자리표시자를 함부로 바꾸지 않기 위한 규칙
 *   · 표의 ○○ 중 대부분은 회사 정보가 아니다(금액 ○,○○○,○○○ · ○○년 · ○○% · ○○kW).
 *     그래서 **회사 정보 자리로 확인된 모양만** 정확히 매칭한다.
 *   · 「○○건설(주) ○○○ 과장님」·「○○ 주식회사 ○○○ 대표님」처럼 받는 쪽(거래처)
 *     자리는 건드리지 않는다 — 님·귀하가 들어간 줄은 통째로 건너뛴다.
 *   · 「대표이사 → ○○○」·「담당 → ○○○ 이사」·「업종 → ○○업 · ○○업」처럼
 *     바로 앞 칸이 이름표인 경우만 사람 이름 자리로 인정한다(prev 라벨 방식).
 *   · 공식 원본을 엑셀로 옮긴 참고본(forms/xlsx/*)은 대상에서 뺀다 — 그쪽 ○ 는
 *     체크박스 표시라 바꾸면 서식이 망가진다.
 *
 * ▣ 파일 구조
 *   ① 저장·정규화 ② 치환 규칙(RULES) ③ XML 채우기 ④ 화면(모달) ⑤ 다운로드 가로채기
 * ==========================================================================*/
(function () {
  "use strict";

  var KEY = "sw-company-v1";
  var VERSION = "202612180430";
  var TEL_SEP = "  "; // 양식이 이름과 전화 사이에 쓰는 두 칸

  /* ════════════════════════ ① 저장 · 정규화 ════════════════════════ */

  function read() {
    try {
      var o = JSON.parse(localStorage.getItem(KEY) || "null");
      return o && typeof o === "object" ? o : null;
    } catch (e) { return null; }
  }

  function digits(s) { return String(s == null ? "" : s).replace(/[^0-9]/g, ""); }

  function fmtBiz(s) {
    var d = digits(s);
    if (d.length === 10) return d.slice(0, 3) + "-" + d.slice(3, 5) + "-" + d.slice(5);
    return String(s == null ? "" : s).trim();
  }

  function fmtTel(s) {
    var raw = String(s == null ? "" : s).trim();
    var d = digits(raw);
    if (!d) return raw;
    if (d.length === 11) return d.slice(0, 3) + "-" + d.slice(3, 7) + "-" + d.slice(7);
    if (d.length === 10) return d.slice(0, 2) === "02"
      ? d.slice(0, 2) + "-" + d.slice(2, 6) + "-" + d.slice(6)
      : d.slice(0, 3) + "-" + d.slice(3, 6) + "-" + d.slice(6);
    if (d.length === 9) return d.slice(0, 2) + "-" + d.slice(2, 5) + "-" + d.slice(5);
    if (d.length === 8) return d.slice(0, 4) + "-" + d.slice(4);
    if (d.length === 7) return d.slice(0, 3) + "-" + d.slice(3);
    return raw;
  }

  /** 저장된 원본 값을 양식에 넣을 수 있는 모양으로 다듬는다. */
  function normalize(raw) {
    var p = raw || {};
    var name = String(p.name || "").trim();
    var bare = name
      .replace(/^\(\s*주\s*\)\s*/, "")
      .replace(/^주식회사\s*/, "")
      .replace(/\s*주식회사\s*$/, "")
      .trim();
    var corp = typeof p.corp === "boolean" ? p.corp : (/^\(\s*주\s*\)/.test(name) || /^주식회사/.test(name) || /주식회사\s*$/.test(name));
    var ceo = String(p.ceo || "").trim();

    var P = {
      name: name,
      bare: bare,
      coParen: bare ? (corp ? "(주)" + bare : bare) : "",
      bizno: String(p.bizno || "").trim(),
      ceo: ceo,
      addr: String(p.addr || "").trim(),
      tel: String(p.tel || "").trim(),
      fax: String(p.fax || "").trim(),
      email: String(p.email || "").trim(),
      home: String(p.home || "").trim().replace(/^https?:\/\//i, "").replace(/^www\./i, "").replace(/\/+$/, ""),
      bank: String(p.bank || "").trim(),
      acct: String(p.acct || "").trim(),
      holder: String(p.holder || "").trim() || bare,
      uptae: String(p.uptae || "").trim(),
      jongmok: String(p.jongmok || "").trim(),
      person: String(p.person || "").trim() || ceo || bare
    };
    P.bizFmt = fmtBiz(P.bizno);
    P.telFmt = fmtTel(P.tel);
    P.faxFmt = fmtTel(P.fax) || P.telFmt;
    P.homeFmt = P.home ? "www." + P.home : "";
    return P;
  }

  function hasInfo(p) {
    if (!p) return false;
    var keys = ["name", "bizno", "ceo", "addr", "tel", "fax", "email", "acct", "uptae"];
    for (var i = 0; i < keys.length; i++) if (String(p[keys[i]] || "").trim()) return true;
    return false;
  }

  /* ════════════════════════ ② 치환 규칙 ════════════════════════
   * 각 규칙: { re, need(값이 비면 건너뜀), when(앞 칸 이름표 조건), f(P, ctx, m, g1..) }
   * f 가 null 을 돌려주면 그 자리는 그대로 둔다.
   * 순서 중요 — 이름표를 함께 쓰는 복합형(담당·제출자·업종)을 먼저 처리하고,
   * 그다음 전화·이메일 같은 낱개 패턴을 처리한다.
   */

  var TITLE = "이사|팀장|부장|실장|과장|소장|차장|전무|상무|PM|AE|PD|영업이사|수석컨설턴트";

  function prevIs(ctx, list) {
    for (var i = 0; i < list.length; i++) if (ctx.prev === list[i]) return true;
    return false;
  }

  var RULES = [
    /* ── 이름표가 붙은 복합형 ─────────────────────────────────── */
    // 제출자 (주)○○○○  ○○○ 영업이사
    {
      need: "coParen",
      re: /제출자\s*\(\s*주\s*\)\s*○{2,5}\s+○{2,4}(?=\s|$)/g,
      f: function (P) { return "제출자 " + P.coParen + TEL_SEP + P.person; }
    },
    // 담당 → ○○○   (한 칸 안에 이름표까지 함께 있는 견적서 상세형)
    {
      need: "person", re: /담당\s*○{2,4}/g,
      f: function (P) { return "담당 " + P.person; }
    },
    // 담당 → ○○○ 이사  ○○○-○○○○-○○○○   /  ○○○ 이사 (현장)
    {
      need: "person",
      when: function (ctx) { return ctx.prev === "담당"; },
      re: new RegExp("^○{3,4}(\\s+(?:" + TITLE + "))(\\s*\\([^)]{1,10}\\))?(\\s+○{3}-○{4}-○{4})?$"),
      f: function (P, ctx, m, title, extra, phone) {
        var tail = "";
        if (phone) {
          if (!P.telFmt) return null;
          tail = TEL_SEP + P.telFmt;
        }
        return P.person + title + (extra || "") + tail;
      }
    },
    // 대표이사 → ○○○ (기술사)
    {
      need: "ceo",
      when: function (ctx) { return prevIs(ctx, ["대표이사", "대표"]); },
      re: /^○{3,4}(\s*\([^)]{1,10}\))$/,
      f: function (P, ctx, m, extra) { return P.ceo + extra; }
    },
    // 대표이사 → ○○○  (이름만 따로 선 칸)
    {
      need: "ceo",
      when: function (ctx) { return prevIs(ctx, ["대표이사", "대표"]); },
      re: /^○{3,4}$/,
      f: function (P) { return P.ceo; }
    },
    // 업종 → ○○업 · ○○업
    {
      need: "uptae",
      when: function (ctx) { return ctx.prev === "업종"; },
      re: /^○{1,4}업\s*·\s*○{1,4}업$/,
      f: function (P) {
        if (!P.jongmok) return P.uptae;
        return P.uptae + " · " + P.jongmok;
      }
    },

    /* ── 대표자 ───────────────────────────────────────────────── */
    { need: "ceo", re: /대표이사\s*○{2,4}/g, f: function (P) { return "대표이사" + TEL_SEP + P.ceo; } },
    {
      need: "ceo", re: /(^|[^가-힣])대표\s*○{2,4}/g,
      f: function (P, ctx, m, lead) { return (lead || "") + "대표 " + P.ceo; }
    },

    /* ── 회사명 ───────────────────────────────────────────────── */
    { need: "coParen", re: /\(\s*주\s*\)\s*○{2,5}/g, f: function (P) { return P.coParen; } },
    { need: "coParen", re: /㈜\s*○{2,5}/g, f: function (P) { return P.coParen; } },

    /* ── 사업자등록번호 ───────────────────────────────────────── */
    {
      need: "bizFmt", re: /사업자\s*번호\s*0{3}-0{2}-0{5}/g,
      f: function (P) { return "사업자번호 " + P.bizFmt; }
    },
    { need: "bizFmt", re: /○{3}-○{2}-○{5}/g, f: function (P) { return P.bizFmt; } },

    /* ── 전화·팩스 ────────────────────────────────────────────── */
    // 숫자로 박아 둔 휴대폰 자리(010-0000-0000) — 자체 양식이 쓰는 빈칸 표기
    { need: "telFmt", re: /010-0{4}-0{4}/g, f: function (P) { return P.telFmt; } },
    {
      need: "telFmt", re: /○{3}-○{4}-○{4}/g,
      f: function (P, ctx) { return ctx.fax ? P.faxFmt : P.telFmt; }
    },
    {
      need: "telFmt", re: /○{3}-○{3}-○{4}/g,
      f: function (P, ctx) { return ctx.fax ? P.faxFmt : P.telFmt; }
    },

    /* ── 이메일·홈페이지 ──────────────────────────────────────── */
    {
      need: "email", re: /○{2,5}@○{2,6}\.(?:co\.kr|com|kr|net)/g,
      f: function (P) { return P.email; }
    },
    {
      need: "homeFmt", re: /www\.○{2,6}\.(?:co\.kr|com|kr|net)/g,
      f: function (P) { return P.homeFmt; }
    },

    /* ── 입금 계좌 ────────────────────────────────────────────── */
    {
      need: "acct",
      re: /○{2,5}은행\s*0{2,4}-0{2,4}-0{2,6}/g,
      f: function (P) { return (P.bank ? P.bank + " " : "") + P.acct; }
    },
    {
      need: "holder", re: /예금주\s*○{2,4}/g,
      f: function (P) { return "예금주 " + P.holder; }
    },

    /* ── 주소 ─────────────────────────────────────────────────── */
    { need: "addr", re: /○{2}시\s*○{2}구\s*○{2}로\s*0{2}/g, f: function (P) { return P.addr; } },
    {
      need: "addr",
      re: /○{2,}(?:광역시|특별시|도)\s*○{2,}구\s*○{2,}로\s*○{1,3}(?:\s*\([^)]{1,24}\))?/g,
      f: function (P) { return P.addr; }
    },
    {
      need: "addr",
      re: /○{2,}(?:광역시|특별시|도)\s*○{2,}로\s*○{1,3}(?:\s*\([^)]{1,24}\))?/g,
      f: function (P) { return P.addr; }
    }
  ];

  /** 건너뛸 줄 — 받는 쪽(거래처) 자리이거나 안내 문구. */
  var SKIP = /님|귀하|○○\s*부분|본 양식은|양식입니다|발주처|거래처에/;

  /* ════════════════════════ ③ XML 채우기 ════════════════════════ */

  function dec(s) {
    return s
      .replace(/&#x([0-9a-fA-F]+);/g, function (m, h) { return String.fromCodePoint(parseInt(h, 16)); })
      .replace(/&#(\d+);/g, function (m, d) { return String.fromCodePoint(parseInt(d, 10)); })
      .replace(/&lt;/g, "<").replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"').replace(/&apos;/g, "'")
      .replace(/&amp;/g, "&");
  }

  function enc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function applyRules(text, ctx) {
    var P = ctx.p, out = text, hits = 0;
    for (var i = 0; i < RULES.length; i++) {
      var r = RULES[i];
      if (r.need && !P[r.need]) continue;
      if (r.when && !r.when(ctx)) continue;
      out = out.replace(r.re, function (m, g1, g2, g3) {
        var v = r.f(P, ctx, m, g1, g2, g3);
        if (v == null) return m;
        if (v !== m) hits++;
        return v;
      });
    }
    ctx.hits = (ctx.hits || 0) + hits;
    return out;
  }

  /** xlsx·pptx 안의 글자 노드(<t>·<a:t>)만 골라 치환한다. 나머지 XML 은 손대지 않는다. */
  function fillXml(xml, kind, P) {
    var ctx = { p: P, prev: "", hits: 0, fax: false };
    var re = kind === "pptx"
      ? /(<a:t(?:\s[^>]*)?>)([^<]*)(<\/a:t>)/g
      : /(<t(?:\s[^>]*)?>)([^<]*)(<\/t>)/g;

    var out = xml.replace(re, function (m, open, body, close) {
      var raw = dec(body);
      var trimmed = raw.replace(/\s+/g, " ").trim();
      if (!trimmed) return m;

      if (SKIP.test(trimmed)) { ctx.prev = trimmed; return m; }

      ctx.fax = /팩스|AS\s*접수/.test(trimmed) || ctx.prev === "팩스" || ctx.prev === "AS 접수";

      var next = applyRules(raw, ctx);
      ctx.prev = trimmed;
      if (next === raw) return m;
      return open + enc(next) + close;
    });

    return { xml: out, hits: ctx.hits };
  }

  function targetPaths(kind, path) {
    if (kind === "xlsx") return /^xl\/sharedStrings\.xml$/.test(path) || /^xl\/worksheets\/sheet\d+\.xml$/.test(path);
    return /^ppt\/slides\/slide\d+\.xml$/.test(path);
  }

  /** JSZip 객체를 그 자리에서 고쳐 쓴다. 바뀐 글자 수를 돌려준다. */
  function fillZip(zip, kind, P) {
    var paths = [], dirs = [];
    zip.forEach(function (path, entry) {
      if (entry.dir) { dirs.push(path); return; }
      if (targetPaths(kind, path)) paths.push(path);
    });
    var hits = 0;
    var i = 0;
    function step() {
      if (i >= paths.length) {
        // 원본 zip 이 갖고 있던 폴더 항목(ppt/ · ppt/slides/ …)도 그대로 되살린다
        for (var d = 0; d < dirs.length; d++) zip.folder(dirs[d]);
        return Promise.resolve(hits);
      }
      var path = paths[i++];
      return zip.file(path).async("string").then(function (text) {
        var res = fillXml(text, kind, P);
        if (res.hits > 0) {
          zip.file(path, res.xml);
          hits += res.hits;
        }
        return step();
      });
    }
    return step();
  }

  function kindOf(url) { return /\.pptx(\?|#|$)/i.test(url) ? "pptx" : "xlsx"; }

  function mimeOf(url) {
    return kindOf(url) === "pptx"
      ? "application/vnd.openxmlformats-officedocument.presentationml.presentation"
      : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  }

  /* ════════════════════════ 화면 부품 ════════════════════════ */

  function toast(msg, ms) {
    var t = document.getElementById("sw-co-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "sw-co-toast";
      t.style.cssText = "position:fixed;left:50%;transform:translateX(-50%);bottom:96px;z-index:80;max-width:86vw;" +
        "padding:10px 16px;border-radius:10px;background:#0f172a;color:#fff;font:700 12.5px/1.4 'Noto Sans KR',system-ui,sans-serif;" +
        "box-shadow:0 12px 32px rgba(15,23,42,.3);text-align:center;opacity:0;transition:opacity .18s;pointer-events:none";
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.opacity = "1";
    clearTimeout(t._h);
    t._h = setTimeout(function () { t.style.opacity = "0"; }, ms || 2400);
  }

  /* ════════════════════════ ④ 모달 ════════════════════════ */

  var state = { raw: null, p: null, on: false, img: "", modal: null, draft: null, corpTouched: false };

  var FIELDS = [
    { g: "회사", k: "name", label: "상호(회사명)", ph: "디딤에너지", full: true, hint: "법인이면 ㈜를 붙여 쓰거나 아래 「법인」을 체크하세요" },
    { k: "corp", kind: "check", label: "법인 — 양식의 (주)○○○ 자리에 ㈜를 붙입니다", full: true },
    { k: "bizno", label: "사업자등록번호", ph: "123-45-67890", fmt: "biz" },
    { k: "ceo", label: "대표자명", ph: "김기영" },
    { k: "uptae", label: "업태", ph: "전문, 과학 및 기술 서비스업" },
    { k: "jongmok", label: "종목", ph: "환기장치·시스템에어컨 납품·시공" },

    { g: "연락처", k: "tel", label: "전화", ph: "010-0000-0000", fmt: "tel" },
    { k: "fax", label: "팩스", ph: "062-000-0000", fmt: "tel" },
    { k: "email", label: "이메일", ph: "office@company.co.kr", full: true },
    { k: "home", label: "홈페이지 (선택)", ph: "company.co.kr" },
    { k: "person", label: "담당자 이름 (선택)", ph: "비우면 대표자명" },
    { k: "addr", label: "사업장 주소", ph: "광주광역시 광산구 ○○로 00 (○○빌딩 3층)", full: true },

    { g: "입금 계좌", k: "bank", label: "은행", ph: "국민은행" },
    { k: "acct", label: "계좌번호", ph: "000-000-000000" },
    { k: "holder", label: "예금주", ph: "비우면 상호" }
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function fieldHtml(f) {
    if (f.kind === "check") {
      var on = !!state.draft[f.k];
      return '' +
        '<label class="flex items-center gap-2 select-none cursor-pointer ' + (f.full ? "sm:col-span-2" : "") + '">' +
        '<input type="checkbox" data-co-k="' + f.k + '" data-co-check="1"' + (on ? " checked" : "") +
        ' class="w-4 h-4 rounded border-[#cbd5e1] text-[#1d4ed8] focus:ring-0" style="accent-color:#1d4ed8" />' +
        '<span class="text-[11.5px] font-semibold text-[#334155]">' + esc(f.label) + "</span></label>";
    }
    return '' +
      '<label class="block ' + (f.full ? "sm:col-span-2" : "") + '">' +
      '<span class="block text-[11.5px] font-bold text-[#334155] mb-1">' + esc(f.label) + "</span>" +
      '<input type="text" data-co-k="' + f.k + '"' + (f.fmt ? ' data-co-fmt="' + f.fmt + '"' : "") +
      ' inputmode="' + (f.fmt ? "numeric" : "text") + '" autocomplete="off" spellcheck="false"' +
      ' placeholder="' + esc(f.ph || "") + '"' +
      ' value="' + esc((state.draft && state.draft[f.k]) || "") + '"' +
      ' class="w-full rounded-lg border border-[#d8dee9] bg-white px-3 py-2 text-[13px] text-[#0f172a] outline-none focus:border-[#1d4ed8] focus:ring-2 focus:ring-[#1d4ed8]/15" />' +
      (f.hint ? '<span class="block text-[10.5px] text-[#94a3b8] mt-1">' + esc(f.hint) + "</span>" : "") +
      "</label>";
  }

  function bodyHtml() {
    var groups = [], cur = null;
    FIELDS.forEach(function (f) {
      if (f.g) { cur = { title: f.g, items: [] }; groups.push(cur); }
      cur.items.push(f);
    });

    var html = groups.map(function (g) {
      return '' +
        '<div class="rounded-xl border border-[#e8edf5] bg-[#fbfcfe] p-3 sm:p-3.5">' +
        '<div class="text-[11px] font-extrabold tracking-wide text-[#b45309] mb-2">' + esc(g.title) + "</div>" +
        '<div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">' + g.items.map(fieldHtml).join("") + "</div>" +
        "</div>";
    }).join("");

    return '' +
      '<div class="flex flex-col gap-3.5">' +
      html +

      /* 사업자등록증 참고 이미지 */
      '<div class="rounded-xl border border-dashed border-[#cbd5e1] bg-[#f8fafc] p-3 sm:p-3.5" data-co-imgbox>' +
      '<div class="flex items-center justify-between gap-2">' +
      '<div class="min-w-0">' +
      '<div class="text-[11.5px] font-extrabold text-[#334155]">📄 사업자등록증 사진으로 옮겨 적기 <span class="font-semibold text-[#94a3b8]">(선택)</span></div>' +
      '<div class="text-[10.5px] text-[#94a3b8] mt-0.5">사진을 올리면 위에 띄워 두고 보면서 입력할 수 있습니다. 사진은 저장되지 않습니다.</div>' +
      "</div>" +
      '<label class="shrink-0 inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-[#cbd5e1] text-[11.5px] font-bold text-[#334155] cursor-pointer active:scale-95">' +
      '<i class="fa-solid fa-camera text-[10px]"></i>사진 올리기' +
      '<input type="file" accept="image/*" data-co-file class="hidden" />' +
      "</label>" +
      "</div>" +
      '<div class="hidden mt-2.5" data-co-imgwrap>' +
      '<div class="relative rounded-lg overflow-hidden border border-[#dbe3ee] bg-white">' +
      '<img data-co-img alt="사업자등록증" class="w-full max-h-[42vh] sm:max-h-[260px] object-contain cursor-zoom-in" />' +
      "</div>" +
      '<div class="flex items-center justify-between mt-1.5">' +
      '<span class="text-[10.5px] text-[#94a3b8]">사진을 눌러 크게 볼 수 있습니다</span>' +
      '<button type="button" data-co-imgdel class="text-[10.5px] font-bold text-[#be123c] px-1.5 py-0.5 rounded hover:bg-[#fff1f2]">사진 지우기</button>' +
      "</div>" +
      "</div>" +
      "</div>" +

      '<p class="text-[11px] text-[#64748b] leading-relaxed">' +
      "· 입력한 정보는 <b>이 기기 브라우저(localStorage)</b>에만 저장되고 어디로도 전송되지 않습니다. 서버 비용 0원." +
      "</p>" +
      "</div>";
  }

  function ensureModal() {
    if (state.modal) return state.modal;

    var el = document.createElement("div");
    el.id = "sw-co-modal";
    el.className = "hidden fixed inset-0 z-[70] flex items-end sm:items-center justify-center p-0 sm:p-4";
    el.style.background = "rgba(15,23,42,.58)";
    el.innerHTML = '' +
      '<div class="bg-white w-full sm:max-w-2xl rounded-t-2xl sm:rounded-2xl shadow-2xl border border-[#e5e7eb] flex flex-col" style="max-height:92vh">' +
      '<div class="px-5 py-3.5 border-b border-[#e5e7eb] flex items-start justify-between gap-3 shrink-0">' +
      '<div class="min-w-0">' +
      '<h3 class="text-[15px] font-extrabold text-[#0f172a] flex items-center gap-1.5"><span>🏢</span>내 회사 정보</h3>' +
      '<p class="text-[11.5px] text-[#64748b] mt-0.5 leading-snug">한 번만 넣어 두면 견적서·제안서·지명원 엑셀·PPT를 내려받을 때 회사 정보가 자동으로 채워집니다.</p>' +
      "</div>" +
      '<button type="button" data-co-close class="p-1.5 rounded-full text-[#64748b] hover:bg-[#f1f5f9] shrink-0" aria-label="닫기"><i class="fa-solid fa-xmark"></i></button>' +
      "</div>" +

      '<div class="overflow-y-auto ox-scroll px-4 sm:px-5 py-4" data-co-body>' + bodyHtml() + "</div>" +

      '<div class="px-4 sm:px-5 py-3 border-t border-[#e5e7eb] flex items-center justify-between gap-2 shrink-0 bg-white">' +
      '<button type="button" data-co-clear class="text-[11.5px] font-bold text-[#94a3b8] hover:text-[#be123c] px-2 py-2">저장된 정보 지우기</button>' +
      '<button type="button" data-co-save class="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#1d4ed8] text-white text-[13px] font-extrabold shadow-sm active:scale-95">' +
      '<i class="fa-solid fa-check text-[11px]"></i>저장하고 자동 적용' +
      "</button>" +
      "</div>" +
      "</div>";

    document.body.appendChild(el);
    state.modal = el;
    bindModal(el);
    return el;
  }

  function bindModal(el) {
    el.addEventListener("click", function (e) {
      if (e.target === el) close();
    });

    el.addEventListener("input", function (e) {
      var t = e.target;
      if (!t || !t.getAttribute) return;
      var k = t.getAttribute("data-co-k");
      if (!k) return;
      if (t.hasAttribute("data-co-check")) { state.draft[k] = !!t.checked; return; }
      state.draft[k] = t.value;
      if (k === "name" && !state.corpTouched) {
        var box = el.querySelector('[data-co-k="corp"]');
        if (box) { box.checked = autoCorp(t.value); state.draft.corp = box.checked; }
      }
    });

    el.addEventListener("change", function (e) {
      var t = e.target;
      if (!t || !t.getAttribute) return;

      if (t.hasAttribute("data-co-check")) {
        state.corpTouched = true;
        state.draft[t.getAttribute("data-co-k")] = !!t.checked;
        return;
      }

      if (t.getAttribute("data-co-fmt")) {
        var d = digits(t.value);
        if (!d) return;
        t.value = t.getAttribute("data-co-fmt") === "biz" ? fmtBiz(d) : fmtTel(d);
        state.draft[t.getAttribute("data-co-k")] = t.value;
      }

      if (t.hasAttribute("data-co-file")) {
        var file = t.files && t.files[0];
        if (!file) return;
        if (file.size > 12 * 1024 * 1024) { toast("사진이 너무 큽니다 (12MB 이하)", 2600); return; }
        var fr = new FileReader();
        fr.onload = function () {
          state.img = String(fr.result || "");
          paintImg();
        };
        fr.readAsDataURL(file);
      }
    });

    el.addEventListener("click", function (e) {
      var t = e.target;
      if (t.closest && t.closest("[data-co-close]")) { close(); return; }
      if (t.closest && t.closest("[data-co-save]")) { save(); return; }
      if (t.closest && t.closest("[data-co-clear]")) { clearAll(); return; }
      if (t.closest && t.closest("[data-co-imgdel]")) {
        state.img = "";
        var f = el.querySelector("[data-co-file]");
        if (f) f.value = "";
        paintImg();
        return;
      }
      if (t.closest && t.closest("[data-co-img]")) { zoomImg(); return; }
    });

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && state.modal && !state.modal.classList.contains("hidden")) close();
    });
  }

  function paintImg() {
    if (!state.modal) return;
    var wrap = state.modal.querySelector("[data-co-imgwrap]");
    var img = state.modal.querySelector("[data-co-img]");
    if (!wrap || !img) return;
    if (state.img) {
      img.src = state.img;
      wrap.classList.remove("hidden");
    } else {
      img.removeAttribute("src");
      wrap.classList.add("hidden");
    }
  }

  function zoomImg() {
    if (!state.img) return;
    var box = document.createElement("div");
    box.style.cssText = "position:fixed;inset:0;z-index:90;background:rgba(8,12,22,.92);display:flex;align-items:center;justify-content:center;padding:12px;overflow:auto";
    var im = document.createElement("img");
    im.src = state.img;
    im.style.cssText = "max-width:none;width:min(1400px,150%);height:auto;border-radius:8px;background:#fff";
    box.appendChild(im);
    box.addEventListener("click", function () { box.remove(); document.body.style.overflow = ""; });
    document.body.appendChild(box);
    document.body.style.overflow = "hidden";
  }

  function autoCorp(name) {
    var n = String(name || "");
    return /^\(\s*주\s*\)/.test(n) || /^주식회사/.test(n) || /주식회사\s*$/.test(n);
  }

  function open(prefill) {
    state.raw = read();
    state.draft = {};
    state.corpTouched = false;
    var src = prefill || state.raw || {};
    Object.keys(src).forEach(function (k) { state.draft[k] = src[k]; });
    if (typeof state.draft.corp !== "boolean") state.draft.corp = autoCorp(state.draft.name || "");
    ensureModal();
    var el = state.modal;
    el.querySelector("[data-co-body]").innerHTML = bodyHtml();
    paintImg();
    el.classList.remove("hidden");
    document.body.style.overflow = "hidden";
    setTimeout(function () {
      var first = el.querySelector('[data-co-k="name"]');
      if (first && !first.value) first.focus();
    }, 60);
  }

  function close() {
    if (!state.modal) return;
    state.modal.classList.add("hidden");
    document.body.style.overflow = "";
  }

  function save() {
    var out = { corp: !!state.draft.corp };
    FIELDS.forEach(function (f) {
      if (f.kind === "check") return;
      var v = String((state.draft && state.draft[f.k]) || "").trim();
      if (v) out[f.k] = v;
    });
    if (!hasInfo(normalize(out))) { toast("회사 정보를 한 칸이라도 넣어 주세요", 2400); return; }
    try {
      localStorage.setItem(KEY, JSON.stringify(out));
    } catch (e) {
      toast("저장하지 못했습니다 (브라우저 저장 공간 부족)", 3200);
      return;
    }
    refresh();
    close();
    toast("🏢 저장했습니다 — 이제 다운로드할 때 회사 정보가 채워집니다", 3000);
  }

  function clearAll() {
    try { localStorage.removeItem(KEY); } catch (e) { }
    state.draft = {};
    if (state.modal) state.modal.querySelector("[data-co-body]").innerHTML = bodyHtml();
    state.img = "";
    paintImg();
    refresh();
    toast("저장된 회사 정보를 지웠습니다. 이제 원본 그대로 내려받습니다", 3000);
  }

  function refresh() {
    state.raw = read();
    state.p = state.raw ? normalize(state.raw) : null;
    state.on = !!(state.p && hasInfo(state.p));
    var chip = document.querySelector("[data-co-chip]");
    var btn = document.getElementById("co-btn");
    if (chip) chip.textContent = state.on ? "자동 적용 중" : "내 회사 정보";
    if (btn) {
      btn.setAttribute("title", state.on
        ? "🏢 내 회사 정보 자동 적용 중 — 눌러서 수정"
        : "🏢 내 회사 정보 — 한 번 넣으면 견적서·제안서에 자동으로 채워집니다");
      btn.style.borderColor = state.on ? "#16a34a" : "";
      btn.style.background = state.on ? "rgba(22,163,74,.16)" : "";
    }
    if (state.on) {
      document.body.classList.add("sw-co-on");
      markButtons(document);
    } else {
      document.body.classList.remove("sw-co-on");
      var marks = document.querySelectorAll("[data-sw-co]");
      for (var i = 0; i < marks.length; i++) {
        var b = marks[i].querySelector(".sw-co-badge");
        if (b) b.remove();
        marks[i].removeAttribute("data-sw-co");
      }
    }
  }

  /* ════════════════════════ ⑤ 다운로드 가로채기 ════════════════════════ */

  /* 자체 제작본이 있는 폴더 — 공식 원본을 엑셀로 옮긴 forms/xlsx/ 는 일부러 뺀다. */
  var OURS_DIR = /^(?:\.\/)?forms\/(?:pptx|bulk_forms|civil|chongmu|essential|event|gaebal|geonseol|giup|gumae|gwalli|gyeongyeong|insa|jaje|kyungri|muyeok|premium|proposal|pumjil|sales|service)\//;
  var OURS_ROOT = /^(?:\.\/)?forms\/[^\/]+\.(?:xlsx|pptx)$/i;

  function isOurs(url) {
    var u = String(url || "").trim();
    if (!u) return false;
    if (/^[a-z][a-z0-9+.-]*:/i.test(u) && !/^file:/i.test(u)) return false;
    if (u.indexOf("//") === 0) return false;
    var p = u.split("#")[0].split("?")[0];
    if (!/\.(xlsx|pptx)$/i.test(p)) return false;
    return OURS_DIR.test(p) || OURS_ROOT.test(p);
  }

  var BADGE = '<span class="sw-co-badge" title="내 회사 정보 자동 적용" ' +
    'style="display:inline-block;margin-left:3px;font-size:10px;line-height:1;opacity:.9">🏢</span>';

  function markButtons(root) {
    if (!state.on) return;
    var list = (root || document).querySelectorAll("a[href]");
    for (var i = 0; i < list.length; i++) {
      var a = list[i];
      if (a.getAttribute("data-sw-co")) continue;
      if (!isOurs(a.getAttribute("href"))) continue;
      a.setAttribute("data-sw-co", "1");
      a.insertAdjacentHTML("beforeend", BADGE);
    }
  }

  var JZ = null;
  function loadJSZip() {
    if (window.JSZip) return Promise.resolve(window.JSZip);
    if (JZ) return JZ;
    JZ = new Promise(function (res, rej) {
      var s = document.createElement("script");
      s.src = "vendor/jszip.min.js?v=" + VERSION;
      s.onload = function () {
        if (window.JSZip) res(window.JSZip);
        else { JZ = null; rej(new Error("JSZip 없음")); }
      };
      s.onerror = function () { JZ = null; rej(new Error("JSZip 로드 실패")); };
      document.head.appendChild(s);
    });
    return JZ;
  }

  function baseName(url) {
    var p = String(url || "").split("#")[0].split("?")[0];
    var seg = p.split("/");
    try { return decodeURIComponent(seg[seg.length - 1] || "download"); }
    catch (e) { return seg[seg.length - 1] || "download"; }
  }

  function saveBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      URL.revokeObjectURL(url);
      a.remove();
    }, 8000);
  }

  function directDownload(url, filename) {
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { a.remove(); }, 4000);
  }

  function fillAndDownload(url, filename, P) {
    toast("🏢 내 회사 정보를 채우는 중…", 8000);
    loadJSZip().then(function (JSZip) {
      return fetch(url, { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.arrayBuffer();
      }).then(function (buf) {
        return JSZip.loadAsync(buf);
      }).then(function (zip) {
        return fillZip(zip, kindOf(url), P).then(function (hits) {
          return zip.generateAsync({
            type: "blob",
            compression: "DEFLATE",
            compressionOptions: { level: 6 },
            mimeType: mimeOf(url)
          }).then(function (blob) { return { blob: blob, hits: hits }; });
        });
      });
    }).then(function (res) {
      saveBlob(res.blob, filename);
      toast(res.hits
        ? "🏢 내 회사 정보로 " + res.hits + "곳을 채워 내려받았습니다"
        : "내려받았습니다 — 이 양식에는 회사 정보 자리가 없습니다", 2800);
    }).catch(function (err) {
      if (window.console && console.warn) console.warn("[회사정보] 자동 채우기 실패 — 원본으로 내려받습니다:", err);
      toast("회사 정보를 적용하지 못해 원본으로 내려받습니다", 2800);
      directDownload(url, filename);
    });
  }

  function bindDownload() {
    document.addEventListener("click", function (e) {
      if (!state.on) return;
      var t = e.target;
      var a = t && t.closest ? t.closest("a[href]") : null;
      if (!a) return;
      var url = a.getAttribute("href") || "";
      if (!isOurs(url)) return;
      e.preventDefault();
      e.stopPropagation();
      var name = a.getAttribute("download") || baseName(url);
      fillAndDownload(url, name, state.p);
    }, true);
  }

  /* ════════════════════════ 시작 ════════════════════════ */

  window.SWCO = {
    open: open,
    close: close,
    clear: clearAll,
    save: save,
    has: function () { return state.on; },
    profile: function () { return state.p; },
    isOurs: isOurs,
    fillXml: fillXml,   // 검증용
    fillZip: fillZip,   // 검증용
    normalize: normalize, // 검증용
    version: VERSION
  };

  function boot() {
    refresh();
    bindDownload();

    var mo = new MutationObserver(function () {
      if (mo._t) return;
      mo._t = setTimeout(function () { mo._t = null; markButtons(document); }, 180);
    });
    try { mo.observe(document.body, { childList: true, subtree: true }); } catch (e) { }

    // 혹시 헤더 버튼을 못 찾았을 때를 대비해, 나중에 생겨도 붙게
    setTimeout(refresh, 400);
    setTimeout(refresh, 1500);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
