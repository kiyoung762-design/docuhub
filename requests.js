/* ============================================================================
 * 서식 요청 게시판 — 원하는 서식을 올리면 서식팀이 검토 후 앱에 반영합니다
 * ----------------------------------------------------------------------------
 * · Firestore 컬렉션: form_requests (이름 고정 — 후속 자동화가 이 컬렉션을 읽는다)
 *     title, desc, uid, nickname(마스킹), status(requested/reviewing/applied/rejected),
 *     createdAt, appliedAt, appliedFormId
 * · 읽기는 누구나(비로그인 포함), 쓰기는 로그인한 본인만, status 변경은 관리자(콘솔)만.
 *   실제 통제는 Firestore 보안 규칙이 하고, 이 파일은 그 규칙 안에서 동작한다.
 * · 로그인은 pkl-auth.js(PKL)를 그대로 쓴다 — 같은 Firebase 프로젝트(giyeong-apps).
 * ==========================================================================*/
(function () {
  "use strict";

  var CFG = {
    apiKey: "AIzaSyCOt6SBU_DNb_3qNi0wrFjXN8BrtZAFRdg",
    authDomain: "giyeong-apps.firebaseapp.com",
    projectId: "giyeong-apps",
    storageBucket: "giyeong-apps.firebasestorage.app",
    messagingSenderId: "519286222465",
    appId: "1:519286222465:web:b43695aaeace100498a780"
  };
  var VER = "10.12.2"; // pkl-auth.js와 같은 버전(같은 페이지에서 두 앱이 섞이면 안 된다)
  var BASE = "https://www.gstatic.com/firebasejs/" + VER + "/";
  var COL = "form_requests";
  var DAILY_LIMIT = 5;
  var PAGE_SIZE = 200;
  // 서식팀(관리자) — 이 계정으로 로그인하면 ?admin=1 에서 상태를 바꿀 수 있다.
  // 실제 통제는 보안 규칙(status 변경·삭제는 이 이메일만)이 한다.
  var ADMIN_EMAIL = "kiyoung762@gmail.com";
  // 게시판이 아직 준비 중일 때(권한 오류) 쓰는 예비 요청서 — 기존 구글 폼
  var FORM_FALLBACK = "https://docs.google.com/forms/d/e/1FAIpQLScm5oio8o4_rhwkGyfZdew3wT3fOD7hlG0ToZs30FjdKzkAaw/viewform";

  var STATUS = {
    requested: { label: "접수됨", cls: "badge-requested", icon: "fa-inbox" },
    reviewing: { label: "검토 중", cls: "badge-reviewing", icon: "fa-magnifying-glass" },
    applied:   { label: "적용 완료", cls: "badge-applied", icon: "fa-circle-check" },
    rejected:  { label: "보류", cls: "badge-rejected", icon: "fa-circle-minus" }
  };
  var KIND = { new: "새 서식", excel: "엑셀판", free: "양식 수정" };

  var state = {
    user: null,
    items: [],
    filter: "all",      // all | mine | applied
    loaded: false,
    loading: false,
    prefill: { title: "", desc: "", kind: "new", formId: "", formName: "" }
  };
  var sdkP = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function toast(msg) {
    var el = $("board-toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.classList.add("hidden"); }, 2600);
  }

  /* ── Firebase (Firestore만 — 로그인 상태는 PKL이 들고 있다) ─────────────── */
  function ensure() {
    if (sdkP) return sdkP;
    sdkP = Promise.all([
      import(BASE + "firebase-app.js"),
      import(BASE + "firebase-firestore.js")
    ]).then(function (m) {
      var appMod = m[0], dbMod = m[1];
      var app = (appMod.getApps && appMod.getApps().length) ? appMod.getApp() : appMod.initializeApp(CFG);
      return { app: app, db: dbMod.getFirestore(app), dbMod: dbMod };
    }).catch(function (e) {
      sdkP = null;
      throw e;
    });
    return sdkP;
  }

  /* ── 이름 마스킹: 김기영 → 김*영, ab → a*, 한 글자 → 김* ───────────────── */
  function maskName(u) {
    var n = "";
    try { n = (u && (u.displayName || "")) || ""; } catch (e) {}
    if (!n) {
      var mail = "";
      try { mail = (u && (u.email || "")) || ""; } catch (e) {}
      n = mail ? mail.split("@")[0] : "";
    }
    n = String(n).trim();
    if (!n) return "이용자";
    if (n.length === 1) return n + "*";
    if (n.length === 2) return n[0] + "*";
    return n[0] + "*" + n[n.length - 1];
  }

  function dayStart() {
    var d = new Date();
    d.setHours(0, 0, 0, 0);
    return d.getTime();
  }
  function createdAtMs(it) {
    var c = it && it.createdAt;
    if (!c) return 0;
    try { if (typeof c.toMillis === "function") return c.toMillis(); } catch (e) {}
    if (typeof c === "number") return c;
    try { var t = new Date(c).getTime(); return isNaN(t) ? 0 : t; } catch (e) { return 0; }
  }
  function dateText(ms) {
    if (!ms) return "";
    var d = new Date(ms), now = new Date();
    var sameYear = d.getFullYear() === now.getFullYear();
    var txt = (sameYear ? "" : d.getFullYear() + ".") + (d.getMonth() + 1) + "." + d.getDate();
    return txt;
  }
  function todayCount() {
    if (!state.user) return 0;
    var t0 = dayStart(), uid = state.user.uid, n = 0;
    state.items.forEach(function (it) {
      if (it.uid === uid && createdAtMs(it) >= t0) n += 1;
    });
    return n;
  }

  /* ── 읽기 ─────────────────────────────────────────────────────────────── */
  function refresh() {
    if (state.loading) return Promise.resolve(state.items);
    state.loading = true;
    paintList();
    return ensure().then(function (s) {
      var dbMod = s.dbMod, db = s.db;
      var q = dbMod.query(
        dbMod.collection(db, COL),
        dbMod.orderBy("createdAt", "desc"),
        dbMod.limit(PAGE_SIZE)
      );
      return dbMod.getDocs(q);
    }).then(function (snap) {
      var out = [];
      snap.forEach(function (d) {
        var v = d.data() || {};
        v.id = d.id;
        out.push(v);
      });
      state.items = out;
      state.loaded = true;
      state.loading = false;
      paintList();
      paintWrite();
      paintAdmin();
      return out;
    }).catch(function (e) {
      state.loading = false;
      state.loaded = true;
      state.items = [];
      paintList("게시판을 준비 중이에요. 잠시 뒤 새로고침해 주세요.");
      return [];
    });
  }

  /* ── 쓰기 ─────────────────────────────────────────────────────────────── */
  // 내 오늘 요청 수 — 화면 목록이 오래됐을 수 있어 제출 직전에 다시 센다
  function countMyToday(uid) {
    return ensure().then(function (s) {
      var dbMod = s.dbMod, db = s.db;
      return dbMod.getDocs(dbMod.query(
        dbMod.collection(db, COL),
        dbMod.where("uid", "==", uid),
        dbMod.limit(100)
      ));
    }).then(function (snap) {
      var t0 = dayStart(), n = 0;
      snap.forEach(function (d) {
        if (createdAtMs(d.data() || {}) >= t0) n += 1;
      });
      return n;
    }).catch(function () { return 0; });
  }

  function submit(payload) {
    var p = payload || {};
    var title = String(p.title || state.prefill.title || "").trim();
    var desc = String(p.desc || "").trim();
    var kind = p.kind || state.prefill.kind || "new";
    var formId = p.formId || state.prefill.formId || "";
    var formName = p.formName || state.prefill.formName || "";
    if (!state.user) return Promise.reject(new Error("login"));
    if (title.length < 2) return Promise.reject(new Error("title"));
    if (desc.length < 2) return Promise.reject(new Error("desc"));
    var uid = state.user.uid;
    return countMyToday(uid).then(function (n) {
      if (n >= DAILY_LIMIT) throw new Error("limit");
      return ensure();
    }).then(function (s) {
      var dbMod = s.dbMod, db = s.db;
      var doc = {
        title: title.slice(0, 80),
        desc: desc.slice(0, 500),
        uid: uid,
        nickname: maskName(state.user),
        status: "requested",
        kind: KIND[kind] ? kind : "new",
        createdAt: dbMod.serverTimestamp()
      };
      if (formId) doc.formId = String(formId).slice(0, 90);
      if (formName) doc.formName = String(formName).slice(0, 80);
      return dbMod.addDoc(dbMod.collection(db, COL), doc);
    });
  }

  /* ── 화면 ─────────────────────────────────────────────────────────────── */
  function statusOf(it) {
    var k = (it && it.status) || "requested";
    return STATUS[k] || STATUS.requested;
  }

  function badgeHtml(it) {
    var st = statusOf(it);
    return '<span class="badge ' + st.cls + '"><i class="fa-solid ' + st.icon + '"></i>' + st.label + "</span>";
  }

  function itemHtml(it) {
    var st = (it.status || "requested");
    var openHref = "";
    if (st === "applied") {
      openHref = it.appliedFormId
        ? "index.html?id=" + encodeURIComponent(it.appliedFormId)
        : "index.html?q=" + encodeURIComponent(it.title || "");
    }
    var mine = state.user && it.uid === state.user.uid;
    var kindTxt = KIND[it.kind] || "새 서식";
    return '' +
      '<article class="req-card' + (st === "applied" ? " is-applied" : "") + '">' +
        '<div class="flex items-start gap-2">' +
          badgeHtml(it) +
          (mine ? '<span class="mine-dot">내 요청</span>' : '') +
        '</div>' +
        '<h3 class="req-title">' + esc(it.title || "(제목 없음)") + '</h3>' +
        (it.desc ? '<p class="req-desc">' + esc(it.desc) + '</p>' : '') +
        '<div class="req-meta">' +
          '<span>' + esc(it.nickname || "이용자") + '</span><span class="dot">·</span>' +
          '<span>' + esc(dateText(createdAtMs(it))) + '</span><span class="dot">·</span>' +
          '<span>' + esc(kindTxt) + '</span>' +
          (st === "applied" && it.appliedAt ? '<span class="dot">·</span><span>반영 ' + esc(dateText(createdAtMs({ createdAt: it.appliedAt }))) + '</span>' : '') +
        '</div>' +
        (openHref
          ? '<a class="req-open" href="' + openHref + '"><i class="fa-solid fa-download"></i>서식 받으러 가기</a>'
          : '') +
      '</article>';
  }

  function paintList(errMsg) {
    var box = $("req-list");
    if (!box) return;
    var list = state.items.slice();
    if (state.filter === "mine") {
      list = list.filter(function (it) { return state.user && it.uid === state.user.uid; });
    } else if (state.filter === "applied") {
      list = list.filter(function (it) { return it.status === "applied"; });
    }
    var sum = $("req-summary");
    if (sum) {
      var applied = state.items.filter(function (it) { return it.status === "applied"; }).length;
      sum.textContent = state.loaded
        ? "요청 " + state.items.length + "건 · 적용 완료 " + applied + "건"
        : "불러오는 중…";
    }
    if (errMsg) {
      box.innerHTML = '<p class="req-empty">' + esc(errMsg) + '</p>';
      return;
    }    if (!state.loaded) {
      box.innerHTML = '<p class="req-empty">불러오는 중…</p>';
      return;
    }
    if (!list.length) {
      var msg = state.filter === "mine"
        ? (state.user ? "아직 올린 요청이 없어요.\n위에서 원하는 서식을 알려 주세요." : "로그인하면 내가 올린 요청만 모아 볼 수 있어요.")
        : state.filter === "applied"
          ? "아직 적용 완료된 요청이 없어요. 올려 주시면 서식팀이 하루 안에 찾아 봅니다."
          : "아직 올라온 요청이 없어요. 첫 요청을 남겨 주세요!";
      box.innerHTML = '<p class="req-empty">' + esc(msg) + "</p>";
      return;
    }
    box.innerHTML = list.map(itemHtml).join("");
  }

  /* ── 서식팀(관리자) 모드 — ?admin=1 + 관리자 계정으로 로그인했을 때만 보인다 ──
     실제 통제는 보안 규칙(상태 변경·삭제는 ADMIN_EMAIL만)이 한다. */
  function isAdmin() {
    var mail = "";
    try { mail = (state.user && (state.user.email || "")) || ""; } catch (e) {}
    return mail.toLowerCase() === ADMIN_EMAIL;
  }

  function adminRow(it) {
    var st = it.status || "requested";
    function btn(label, key) {
      var on = st === key ? ' style="background:#f59e0b;border-color:#f59e0b;color:#422006"' : '';
      return '<button type="button" data-st="' + key + '" data-id="' + esc(it.id) + '"' +
        ' style="padding:4px 8px;border-radius: 6px;border:1.5px solid #e5e7eb;background:#fff;color:#92400e;font-size:10.5px;font-weight:700"' + on + '>' + label + '</button>';
    }
    return '<div style="border:1.5px solid #e5e7eb;border-radius: 8px;padding:9px 10px;background:#ffffff">' +
      '<div style="font-size:11.5px;font-weight:700;color:#0f172a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(it.title || "(제목 없음)") + '</div>' +
      '<div style="margin-top:4px;display:flex;flex-wrap:wrap;gap:4px;align-items:center">' +
        btn("접수", "requested") + btn("검토 중", "reviewing") + btn("<i class=\"fa-solid fa-circle-check mr-1\"></i>적용", "applied") + btn("보류", "rejected") +
        '<input data-id="' + esc(it.id) + '" placeholder="서식 ID (선택)" value="' + esc(it.appliedFormId || "") + '"' +
          ' style="flex:1;min-width:110px;padding:4px 7px;border-radius: 6px;border:1.5px solid #e5e7eb;font-size:10.5px" />' +
      '</div>' +
    '</div>';
  }

  function paintAdmin() {
    var box = $("admin-box");
    if (!box) return;
    var want = /(^|[?&])admin=1(&|$)/.test(location.search);
    if (!want || !isAdmin()) { box.classList.add("hidden"); return; }
    box.classList.remove("hidden");
    var list = state.items.slice(0, 60);
    box.innerHTML =
      '<p style="font-size:11px;font-weight:700;color:#be123c">서식팀 모드 — 상태를 바로 바꿀 수 있어요</p>' +
      '<div style="margin-top:6px;display:grid;gap:5px">' + (list.length ? list.map(adminRow).join("") : '<p class="req-empty">요청이 없습니다.</p>') + '</div>';
    box.querySelectorAll("[data-st]").forEach(function (b) {
      b.addEventListener("click", function () {
        var id = b.getAttribute("data-id");
        var st = b.getAttribute("data-st");
        var inp = box.querySelector('input[data-id="' + id + '"]');
        setStatus(id, st, inp ? inp.value.trim() : "");
      });
    });
  }

  function setStatus(id, status, appliedFormId) {
    if (!isAdmin()) return Promise.resolve();
    if (!STATUS[status]) return Promise.resolve();
    return ensure().then(function (s) {
      var dbMod = s.dbMod, db = s.db;
      var patch = { status: status };
      if (status === "applied") {
        patch.appliedAt = dbMod.serverTimestamp();
        if (appliedFormId) patch.appliedFormId = String(appliedFormId).slice(0, 90);
      }
      return dbMod.updateDoc(dbMod.doc(dbMod.collection(db, COL), id), patch);
    }).then(function () {
      toast("상태를 바꿨어요");
      return refresh();
    }).catch(function (e) {
      toast("상태를 바꾸지 못했어요 — 보안 규칙을 확인해 주세요");
      try { console.warn("[form_requests:admin]", e); } catch (e2) {}
    });
  }

  function paintWrite() {
    var logged = !!state.user;
    var box = $("req-write");
    var gate = $("req-login-gate");
    if (box) box.classList.toggle("hidden", !logged);
    if (gate) gate.classList.toggle("hidden", logged);
    var who = $("req-who");
    if (who) {
      who.innerHTML = logged
        ? '<i class="fa-solid fa-user-check"></i>' + esc(maskName(state.user)) + "님으로 올라갑니다"
        : "";
    }
    var left = $("req-left");
    if (left) {
      if (!logged) { left.textContent = ""; }
      else {
        var used = todayCount();
        left.textContent = "오늘 " + used + "/" + DAILY_LIMIT + "건" + (used >= DAILY_LIMIT ? " — 내일 다시 올릴 수 있어요" : "");
        left.classList.toggle("is-full", used >= DAILY_LIMIT);
      }
    }
    var btn = $("req-submit");
    if (btn) btn.disabled = !logged || todayCount() >= DAILY_LIMIT;
  }

  function setFilter(f) {
    state.filter = f;
    document.querySelectorAll("[data-filter]").forEach(function (b) {
      b.classList.toggle("is-on", b.getAttribute("data-filter") === f);
    });
    paintList();
  }

  function applyPrefill() {
    var p = state.prefill;
    var t = $("req-title-input"), d = $("req-desc-input");
    if (t && p.title) t.value = p.title;
    if (d && p.desc) d.value = p.desc;
    if (p.formName && $("req-context")) {
      $("req-context").innerHTML = '<i class="fa-solid fa-file-lines"></i>' +
        esc(p.formName) + " — " + esc(KIND[p.kind] || "새 서식") + " 요청";
      $("req-context").classList.remove("hidden");
    }
  }

  function readParams() {
    var p = { title: "", desc: "", kind: "new", formId: "", formName: "" };
    try {
      var qs = new URLSearchParams(location.search);
      p.title = String(qs.get("title") || qs.get("q") || "").trim().slice(0, 80);
      p.desc = String(qs.get("desc") || "").trim().slice(0, 500);
      var k = String(qs.get("kind") || "").trim();
      if (KIND[k]) p.kind = k;
      p.formId = String(qs.get("formid") || "").trim();
      p.formName = String(qs.get("formname") || "").trim();
      if (!p.formName && p.title && p.kind !== "new") p.formName = p.title;
    } catch (e) {}
    state.prefill = p;
    return p;
  }

  function init() {
    readParams();
    if (location.hash === "#mine") state.filter = "mine";
    var tabs = document.querySelectorAll("[data-filter]");
    tabs.forEach(function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-filter");
        if (f === "mine" && !state.user) {
          toast("로그인하면 내 요청만 볼 수 있어요");
          var gate = $("req-login-gate");
          if (gate) gate.scrollIntoView({ behavior: "smooth", block: "center" });
          return;
        }
        setFilter(f);
      });
    });
    if (state.filter !== "all") setFilter(state.filter);

    var form = $("req-form");
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var title = ($("req-title-input").value || "").trim();
        var desc = ($("req-desc-input").value || "").trim();
        var st = $("req-form-status");
        function warn(msg, focusEl) {
          st.textContent = msg;
          st.className = "req-status req-warn";
          st.classList.remove("hidden");
          if (focusEl) focusEl.focus();
        }
        if (!state.user) { warn("로그인하면 요청을 올릴 수 있어요."); return; }
        if (title.length < 2) { warn("어떤 서식인지 한 줄만 적어 주세요.", $("req-title-input")); return; }
        if (desc.length < 2) { warn("어디에 쓰는지 한 줄만 적어 주세요.", $("req-desc-input")); return; }
        if (todayCount() >= DAILY_LIMIT) { warn("하루 " + DAILY_LIMIT + "건까지 올릴 수 있어요. 내일 다시 올려 주세요."); return; }
        var btn = $("req-submit");
        btn.disabled = true;
        btn.textContent = "올리는 중…";
        st.classList.add("hidden");
        submit({ title: title, desc: desc }).then(function () {
          toast("요청을 올렸어요 · 서식팀이 하루 안에 검토해요");
          st.innerHTML = '<i class="fa-solid fa-circle-check"></i>요청이 게시판에 올라갔어요. 적용되면 <b>적용 완료</b>로 바뀌고 서식 카드가 열립니다.';
          st.className = "req-status req-ok";
          st.classList.remove("hidden");
          $("req-title-input").value = "";
          $("req-desc-input").value = "";
          $("req-count-title").textContent = "0";
          $("req-count-desc").textContent = "0";
          state.prefill = { title: "", desc: "", kind: "new", formId: "", formName: "" };
          $("req-context").classList.add("hidden");
          btn.textContent = "요청 올리기";
          setFilter("all");
          return refresh();
        }).catch(function (err) {
          var code = (err && err.message) || "";
          if (code === "login") { warn("로그인하면 요청을 올릴 수 있어요."); }
          else if (code === "limit") { warn("하루 " + DAILY_LIMIT + "건까지 올릴 수 있어요. 내일 다시 올려 주세요."); }
          else if (code === "title") { warn("어떤 서식인지 한 줄만 적어 주세요.", $("req-title-input")); }
          else if (code === "desc") { warn("어디에 쓰는지 한 줄만 적어 주세요.", $("req-desc-input")); }
          else {
            var denied = (err && (err.code === "permission-denied" || /insufficient|permission/i.test(err.message || "")));
            if (denied) {
              st.innerHTML = '게시판에 올리지 못했어요. 지금은 <a href="' + FORM_FALLBACK + '" target="_blank" rel="noopener" style="text-decoration:underline">예비 요청서</a>로 보내 주세요.';
              st.className = "req-status req-warn";
              st.classList.remove("hidden");
            } else {
              warn("요청을 올리지 못했어요 — 잠시 뒤 다시 시도해 주세요.");
            }
            try { console.warn("[form_requests]", err); } catch (e2) {}
          }
          btn.textContent = "요청 올리기";
          paintWrite();
        });
      });
    }

    var t = $("req-title-input"), d = $("req-desc-input");
    if (t) t.addEventListener("input", function () { $("req-count-title").textContent = t.value.length; });
    if (d) d.addEventListener("input", function () { $("req-count-desc").textContent = d.value.length; });

    var rb = $("req-refresh");
    if (rb) rb.addEventListener("click", function () { refresh(); });

    applyPrefill();
    paintWrite();

    // 로그인 상태 (pkl-auth가 알려 준다)
    if (window.PKL) {
      window.PKL.onUser(function (u) {
        state.user = u || null;
        paintWrite();
        paintAdmin();
        paintList();
      });
    }
    refresh();
  }

  window.REQBOARD = {
    init: init,
    refresh: refresh,
    submit: submit,
    setStatus: setStatus,
    isAdmin: isAdmin,
    maskName: maskName,
    statusOf: statusOf,
    state: state
  };
})();
