/* ============================================================================
 * 서식왕 구독·결제 뼈대 — 「오픈 준비 중」 상태로 미리 붙여 둔 화면
 * ----------------------------------------------------------------------------
 * 2026-12-17 개편: PG(토스페이먼츠) 심사 전이라 **결제는 열지 않고**,
 *   요금제 안내(무료 vs PRO 월간·연간) + 결제수단 5종 선택 화면만 세워 둔다.
 *   · TOSS_CLIENT_KEY 가 비어 있으면 결제를 시도하지 않고
 *     "정식 결제 오픈 준비 중입니다 (결제 심사 완료 후 바로 이용 가능)" 만 보여 준다.
 *   · 키를 꽂으면 beginPayment() 가 토스페이먼츠 SDK 로 넘어간다(아래 3단계 주석).
 *   · 2026-12-18: 다온소프트 테스트 상점의 API 개별 연동 테스트 키(test_ck_...)를
 *     연결했다. 테스트 결제창만 열리고 실제 청구는 없다(라이브 키는 PG 계약 후).
 *   · 2026-12-18 (2차): 카드 등록(빌링키) 전용이던 requestBillingAuth 를 **이용권 결제**
 *     requestPayment 로 바꿨다. 이제 카드·토스페이·삼성페이·애플페이·휴대폰결제가
 *     각각의 결제수단으로 열린다(SDK v2: 간편결제 = method CARD + card.easyPay).
 *     결제창(토스 iframe, z-index 9999999)이 구독 시트에 가리지 않도록
 *     .swp-ov z-index 를 2147483000 → 9500 으로 내렸다.
 *   · 2026-12-18 (3차): 결제 승인 서버를 연결했다. 로그인한 사용자의 Firebase ID 토큰으로
 *     prepare(주문 생성 — 금액은 서버가 정함) → 토스 결제창 → confirm(토스
 *     /v1/payments/confirm 승인 + Firestore users/{uid}/subscription/state 기록) 순서다.
 *     서버는 Google Apps Script 웹 앱(CONFIG.CONFIRM_URL, 프로젝트 「서식왕 결제 승인 서버」)이고,
 *     시크릿 키는 그 서버의 스크립트 속성 TOSS_SECRET_KEY 에만 있다(이 파일에 없다).
 *   · 출시 전에는 다운로드를 막지 않는다 — PAYWALL_ENABLED = false.
 *     (12-15에 만든 3일 체험·다운로드 게이트 코드는 그대로 남겨 두고 스위치만 내렸다.)
 *   · 2026-12-28: 홍보·테스트 기간 «전체 무료 오픈» — CONFIG.PROMO_FREE_OPEN = true.
 *     PRO 버튼(헤더)·메뉴 「구독 안내」·요금제/토스 결제 시트·잠금 게이트를 모두 숨기고
 *     모든 서식(19,124종)·작성 예시·혼자하기 가이드·다운로드를 100% 무료로 연다.
 *     결제 코드는 하나도 지우지 않았으므로, 출시 때 이 한 줄만 false 로 바꾸면
 *     (그리고 PAYWALL_ENABLED 를 원하는 값으로) 원래 유료/구독 모드로 바로 돌아온다.
 *     숨길 진입점 버튼에는 HTML 에 data-swpay-entry 속성을 달아 둔다.
 *
 * ▣ 다른 앱 파일에서 부탁하는 일
 *   1) 내려받는 버튼(앵커)에 data-sw-dl 속성 — 게이트 감시는 이 파일이 한다(지금은 꺼짐).
 *   2) 진입점: 메뉴·헤더에서 SWPAY.openPlans()  (openAccount() 는 옛 이름, 같은 화면)
 * ==========================================================================*/
(function () {
  "use strict";

  /* ════════════════════════════════════════════════════════════════════
   * ▣ 설정 — 사업자 등록·PG 계약 뒤에 바꾸는 곳 (README 「구독·결제 뼈대」)
   * ════════════════════════════════════════════════════════════════════ */
  var CONFIG = {
    // 토스페이먼츠 클라이언트 키 — 2026-12-18 테스트 상점(다온소프트)의 API 개별 연동 테스트 키.
    //   test_ck_...는 테스트 결제창만 연다(실제 청구·카드 등록 없음).
    // PG 계약 후 개발자 센터(https://developers.tosspayments.com) → API 키 에서
    //   라이브 키 "live_ck_..." 를 넣으면 이 화면의 결제 버튼이 실제 결제창으로 넘어간다.
    //   자동결제(정기과금)는 결제위젯 키(gck)가 아니라 API 개별 연동 키(ck)를 쓴다.
    TOSS_CLIENT_KEY: "test_ck_c19FAb0O985cLN9Z5M5I0dKaU3eiq7IpM3",

    // 결제 승인 서버 — Google Apps Script 웹 앱 「서식왕 결제 승인 서버」(/exec).
    //   prepare 로 주문을 만들고, 결제 성공 복귀 시 confirm 으로 토스 승인·이용권 기록을 한다.
    //   (공개해도 되는 웹 앱 주소다. 시크릿 키는 이 서버의 스크립트 속성에만 있다.)
    CONFIRM_URL: "https://script.google.com/macros/s/AKfycbwlaY_dWErUG7y9uyYPMP9RTAunxlsyBAGtAwAT2g1x6WZSy7m856xPlp7tMzbEMNZv/exec",

    PRICE_MONTHLY: 2500,          // 월 구독료(원) — 수수료 떼고 2,000원 받는 선 (2026-12-18)
    PRICE_YEARLY: 25000,          // 연 구독료(원) — 월 2,500원 × 10개월(2개월 무료)
    PRODUCT_NAME: "서식왕 PRO",
    TRIAL_HOURS: 72,              // 가입 후 3일 무료 체험(출시 후 흐름)
    BILLING_CYCLE_DAYS: 30,

    // ★ 홍보·테스트 기간 «전체 무료 오픈» 스위치 (2026-12-28)
    //   true  → 구독 안내·PRO 버튼·토스 테스트 결제 버튼·잠금 모달을 모두 숨기고 전체 기능 무료 개방.
    //   false → 출시 때 원래 유료/구독 모드로 복귀(PRO 버튼·요금제 시트·토스페이먼츠 결제창이 그대로 다시 보인다).
    //   이 값 하나만 바꾸면 된다 — 아래 결제·게이트 코드는 전부 보존돼 있다.
    PROMO_FREE_OPEN: true,

    // 다운로드 게이트. PG 심사·사업자등록 전에는 절대 켜지 않는다.
    PAYWALL_ENABLED: false,
    TEST_MODE: false              // PG 계약 전에는 테스트 문구도 쓰지 않는다
  };

  /* ════════════════════════════════════════════════════════════════════
   * ▣ 요금제·결제수단 정의 (화면과 결제 함수가 같은 표를 본다)
   * ════════════════════════════════════════════════════════════════════ */
  var PLANS = {
    monthly: { id: "monthly", name: "월간", price: CONFIG.PRICE_MONTHLY, per: "월", note: "매월 자동결제" },
    yearly:  { id: "yearly",  name: "연간", price: CONFIG.PRICE_YEARLY,  per: "년", note: "2개월 무료" }
  };

  /* pay: requestPayment 에 그대로 넘기는 결제수단 파라미터(토스페이먼츠 SDK v2).
     SDK v2 의 method enum 은 CARD·VIRTUAL_ACCOUNT·MOBILE_PHONE·TRANSFER·상품권뿐이라
     간편결제(토스페이·삼성페이·애플페이)는 method "CARD" + card.easyPay 로 보낸다.
     card.flowMode "DIRECT" = 그 간편결제의 자체창을 바로 연다.
     (TOSSPAY 같은 값을 method 에 넣으면 "method 파라미터에 사용할 수 없는 enum 값" 오류가 난다.) */
  var METHODS = [
    { id: "tosspay", label: "토스페이",     sub: "토스 간편결제",    toss: "CARD",         badge: "toss",
      pay: { method: "CARD", card: { flowMode: "DIRECT", easyPay: "TOSSPAY" } } },
    { id: "card",    label: "신용·체크카드", sub: "모든 카드",       toss: "CARD",         badge: "card",
      pay: { method: "CARD" } },
    { id: "samsung", label: "삼성페이",     sub: "안드로이드",       toss: "CARD",         badge: "samsung",
      pay: { method: "CARD", card: { flowMode: "DIRECT", easyPay: "SAMSUNGPAY" } } },
    { id: "apple",   label: "애플페이",     sub: "아이폰·사파리",    toss: "CARD",         badge: "apple",
      pay: { method: "CARD", card: { flowMode: "DIRECT", easyPay: "APPLEPAY" } } },
    { id: "phone",   label: "휴대폰 결제",   sub: "통신사 요금 합산", toss: "MOBILE_PHONE", badge: "phone",
      pay: { method: "MOBILE_PHONE" } }
  ];
  var selectedPlan = "monthly";
  var selectedMethod = "tosspay";

  /* ── 상태 ─────────────────────────────────────────────────────────── */
  var doc = null;             // users/{uid}/subscription/state (출시 후 사용)
  var toastFn = null;
  var overlay = null;

  function now() { return Date.now(); }
  function won(n) { return n.toLocaleString("ko-KR") + "원"; }
  /* 받침에 맞는 조사 — "휴대폰으로", "토스페이로" */
  function ro(word) {
    var s = String(word || "");
    var c = s.charCodeAt(s.length - 1);
    if (!(c >= 0xAC00 && c <= 0xD7A3)) return "로";
    return ((c - 0xAC00) % 28 === 0) ? "로" : "으로";
  }
  function keyReady() { return !!(CONFIG.TOSS_CLIENT_KEY && CONFIG.TOSS_CLIENT_KEY.length > 10); }
  function trialEndsAt() { return doc && doc.trialStartedAt ? doc.trialStartedAt + CONFIG.TRIAL_HOURS * 3600 * 1000 : 0; }

  /* 'trialing' | 'active' | 'none' — 출시 후 게이트가 쓰는 값 */
  function status() {
    if (doc && doc.status === "active" && (!doc.expiresAt || now() < Number(doc.expiresAt))) return "active";
    if (doc && doc.trialStartedAt && now() < trialEndsAt()) return "trialing";
    return "none";
  }
  function fmtDate(ms) {
    if (!ms) return "";
    var d = new Date(Number(ms));
    if (isNaN(d.getTime())) return "";
    return d.getFullYear() + "년 " + (d.getMonth() + 1) + "월 " + d.getDate() + "일";
  }
  /* 홍보·테스트 기간 전체 무료 오픈 — 이 기간에는 유료 UI·잠금을 모두 내린다 */
  function promoFree() { return CONFIG.PROMO_FREE_OPEN === true; }

  /* 게이트가 닫혀 있으면(출시 전·홍보 기간) 누구나 통과 */
  function allowed() {
    if (promoFree() || !CONFIG.PAYWALL_ENABLED) return true;
    var s = status();
    return s === "active" || s === "trialing";
  }

  function save(patch) {
    var u = window.PKL && window.PKL.user && window.PKL.user();
    if (!u) return;
    doc = doc || {};
    for (var k in patch) if (Object.prototype.hasOwnProperty.call(patch, k)) doc[k] = patch[k];
    doc.updatedAt = now();
    try { window.PKL.put("subscription", "state", doc); } catch (e) {}
  }
  function load() {
    if (!window.PKL || !window.PKL.pull) return Promise.resolve();
    return window.PKL.pull("subscription").then(function (map) {
      doc = (map && map.state) ? map.state : {};
    }).catch(function () { doc = {}; });
  }

  /* ── 승인 서버와의 대화 ─────────────────────────────────────────────── */
  var PENDING_KEY = "swpay_pending_order_v1";
  function savePending(o) {
    try { sessionStorage.setItem(PENDING_KEY, JSON.stringify(o)); } catch (e) {}
  }
  function takePending() {
    try {
      var s = sessionStorage.getItem(PENDING_KEY);
      sessionStorage.removeItem(PENDING_KEY);
      return s ? JSON.parse(s) : null;
    } catch (e) { return null; }
  }
  function getIdToken(u) {
    if (!u || typeof u.getIdToken !== "function") {
      var e = new Error("로그인이 필요해요. 다시 로그인한 뒤 시도해 주세요.");
      e.code = "NO_USER";
      return Promise.reject(e);
    }
    return u.getIdToken().then(function (t) {
      if (!t) throw new Error("로그인 토큰을 가져오지 못했어요.");
      return t;
    });
  }
  function postServer(payload) {
    if (!CONFIG.CONFIRM_URL) {
      return Promise.resolve({ ok: false, code: "NO_SERVER", message: "결제 승인 서버 주소가 설정되지 않았어요." });
    }
    // Content-Type 을 text/plain 으로 보내면 CORS 사전요청(OPTIONS) 없이 바로 간다.
    // 서버(Apps Script)는 본문 문자열을 JSON 으로 읽는다.
    return fetch(CONFIG.CONFIRM_URL, {
      method: "POST",
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify(payload),
      redirect: "follow"
    }).then(function (resp) {
      return resp.text();
    }).then(function (text) {
      try { return JSON.parse(text); }
      catch (e) {
        var err = new Error("서버 응답을 읽지 못했어요.");
        err.code = "BAD_RESPONSE";
        throw err;
      }
    });
  }
  function prepareOrder(planId, u) {
    return getIdToken(u).then(function (idToken) {
      return postServer({ action: "prepare", plan: planId, idToken: idToken });
    }).then(function (res) {
      if (!res || !res.ok || !res.orderId) {
        var e = new Error((res && res.message) || "결제 준비에 실패했어요.");
        e.code = (res && res.code) || "PREPARE_FAILED";
        throw e;
      }
      return res;
    });
  }
  function confirmOrder(u, pay) {
    return getIdToken(u).then(function (idToken) {
      return postServer({
        action: "confirm", paymentKey: pay.paymentKey, orderId: pay.orderId,
        amount: pay.amount, idToken: idToken
      });
    });
  }
  /* 토스 결제창에서 돌아오면 Firebase 로그인 상태가 아직 복원 중일 수 있어 잠시 기다린다. */
  function waitForUser(timeoutMs) {
    return new Promise(function (resolve) {
      if (window.PKL && window.PKL.user && window.PKL.user()) return resolve(window.PKL.user());
      if (!window.PKL || !window.PKL.onUser) return resolve(null);
      var done = false, t = null;
      function finish(u) {
        if (done) return;
        done = true;
        if (t) clearTimeout(t);
        resolve(u || null);
      }
      window.PKL.onUser(function (u) { if (u) finish(u); });
      try { if (window.PKL.ready) window.PKL.ready().catch(function () {}); } catch (e) {}
      t = setTimeout(function () { finish(window.PKL.user ? window.PKL.user() : null); }, timeoutMs || 9000);
    });
  }

  /* ════════════════════════════════════════════════════════════════════
   * ▣ 화면 — 요금제 안내 + 결제수단 선택
   * ════════════════════════════════════════════════════════════════════ */
  function badge(kind) {
    if (kind === "toss")    return '<span class="swp-bd swp-bd-toss">T</span>';
    if (kind === "card")    return '<span class="swp-bd swp-bd-card"><i class="fa-solid fa-credit-card"></i></span>';
    if (kind === "samsung") return '<span class="swp-bd swp-bd-samsung">S</span>';
    if (kind === "apple")   return '<span class="swp-bd swp-bd-apple"><i class="fa-brands fa-apple"></i></span>';
    return '<span class="swp-bd swp-bd-phone"><i class="fa-solid fa-mobile-screen-button"></i></span>';
  }

  function planCard(id) {
    var p = PLANS[id];
    if (!p) return "";
    var isPro = id === "yearly" || id === "monthly";
    var price = p.id === "monthly" ? "월 " + won(CONFIG.PRICE_MONTHLY) : "연 " + won(CONFIG.PRICE_YEARLY);
    var sub = p.id === "monthly" ? "1개월 이용권" : "월 " + won(Math.round(CONFIG.PRICE_YEARLY / 12)) + "꼴 · 2개월 무료";
    return '<button type="button" class="swp-plan' + (selectedPlan === id ? " is-on" : "") + '" data-plan="' + id + '" aria-pressed="' + (selectedPlan === id ? "true" : "false") + '">' +
      '<span class="swp-plan-t">' + (isPro ? "PRO " : "") + p.name + '</span>' +
      '<span class="swp-plan-p">' + price + '</span>' +
      '<span class="swp-plan-s">' + sub + '</span>' +
      (selectedPlan === id ? '<span class="swp-plan-ck"><i class="fa-solid fa-circle-check"></i></span>' : "") +
      '</button>';
  }

  function methodRow(m) {
    var on = selectedMethod === m.id;
    return '<button type="button" class="swp-m' + (on ? " is-on" : "") + '" data-method="' + m.id + '" role="radio" aria-checked="' + (on ? "true" : "false") + '">' +
      badge(m.badge) +
      '<span class="swp-m-tx"><span class="swp-m-n">' + m.label + '</span><span class="swp-m-s">' + m.sub + '</span></span>' +
      '<span class="swp-m-dot" aria-hidden="true">' + (on ? '<i class="fa-solid fa-circle-check"></i>' : "") + '</span>' +
      '</button>';
  }

  function bodyHTML() {
    var p = PLANS[selectedPlan];
    var m = METHODS.filter(function (x) { return x.id === selectedMethod; })[0] || METHODS[0];
    var active = (status() === "active" && doc) ? doc : null;
    return '' +
      (active
        ? '<p class="swp-active"><i class="fa-solid fa-circle-check"></i><span><b>서식왕 PRO 이용 중</b>' +
            ((PLANS[active.plan] ? PLANS[active.plan].name : "") + " 이용권") +
            (active.expiresAt ? " · " + fmtDate(active.expiresAt) + "까지" : "") + '</span></p>'
        : '') +
      (testKey()
        ? '<p class="swp-ready"><i class="fa-solid fa-circle-info"></i><span><b>테스트 결제</b> 화면입니다 — 토스페이먼츠 테스트 상점이라 실제로 돈이 나가지 않아요. PG 계약·심사가 끝나면 같은 화면이 정식 결제가 됩니다.</span></p>'
        : '<p class="swp-ready"><i class="fa-solid fa-circle-info"></i><span>정식 결제 <b>오픈 준비 중</b> — PG 심사가 끝나면 이 화면에서 바로 결제할 수 있어요. 그동안 모든 서식은 지금처럼 무료입니다.</span></p>') +

      '<p class="swp-label">요금제</p>' +
      '<div class="swp-plans">' +
        '<div class="swp-plan is-free">' +
          '<span class="swp-plan-t">무료</span>' +
          '<span class="swp-plan-p">0원</span>' +
          '<span class="swp-plan-s">지금 그대로</span>' +
          '<span class="swp-plan-now">이용 중</span>' +
        '</div>' +
        planCard(selectedPlan) +
      '</div>' +

      '<div class="swp-toggle" role="group" aria-label="결제 주기">' +
        '<button type="button" data-cycle="monthly" class="' + (selectedPlan === "monthly" ? "is-on" : "") + '">월간</button>' +
        '<button type="button" data-cycle="yearly" class="' + (selectedPlan === "yearly" ? "is-on" : "") + '">연간 <b>2개월 무료</b></button>' +
      '</div>' +

      '<div class="swp-feats">' +
        '<span><i class="fa-solid fa-check"></i> 모든 서식 다운로드 무제한 (HWP·PDF)</span>' +
        '<span><i class="fa-solid fa-check"></i> 엑셀·워드 변환, 한글로 받기</span>' +
        '<span><i class="fa-solid fa-check"></i> 가입 후 3일 무료 체험 · 언제든 해지</span>' +
      '</div>' +

      '<p class="swp-label">결제수단</p>' +
      '<div class="swp-methods" role="radiogroup" aria-label="결제수단">' +
        METHODS.map(methodRow).join("") +
      '</div>' +
      '<p class="swp-note"><i class="fa-brands fa-google-play"></i> 구글플레이 결제는 앱 출시 후 안드로이드 앱에서 지원할 예정이에요.</p>' +
      '<p class="swp-note">토스페이·삼성페이·애플페이는 각각의 결제창이 바로 열려요. 삼성페이는 안드로이드, 애플페이는 아이폰·사파리에서만 됩니다.</p>' +
      '<p class="swp-note">휴대폰 결제는 통신사 요금에 합산되고, 다음 달 요금에 청구돼요.</p>' +

      '<p class="swp-status" id="swp-status" role="status" aria-live="polite" hidden></p>' +
      '<button type="button" class="swp-cta" id="swp-cta">' + m.label + ro(m.label) + ' 결제 · ' + p.name + ' 이용권 ' + won(p.price) + '</button>' +
      '<p class="swp-fine">결제는 토스페이먼츠를 통해 이뤄집니다 · 이용권은 기간 동안 모든 서식을 열어 줘요</p>';
  }

  function render() {
    if (!overlay) return;
    var body = overlay.querySelector(".swp-body");
    if (body) body.innerHTML = bodyHTML();
    bindBody();
  }

  function bindBody() {
    var body = overlay.querySelector(".swp-body");
    if (!body) return;

    Array.prototype.forEach.call(body.querySelectorAll("[data-plan]"), function (b) {
      b.addEventListener("click", function () { selectedPlan = b.getAttribute("data-plan"); render(); });
    });
    Array.prototype.forEach.call(body.querySelectorAll("[data-cycle]"), function (b) {
      b.addEventListener("click", function () { selectedPlan = b.getAttribute("data-cycle"); render(); });
    });
    Array.prototype.forEach.call(body.querySelectorAll("[data-method]"), function (b) {
      b.addEventListener("click", function () { selectedMethod = b.getAttribute("data-method"); render(); });
    });
    var cta = body.querySelector("#swp-cta");
    if (cta) cta.addEventListener("click", function () { beginPayment(selectedPlan, selectedMethod); });
  }

  function openPlans(opts) {
    if (promoFree()) return;      // 홍보·테스트 기간: 구독·결제 시트를 띄우지 않는다
    opts = opts || {};
    if (opts.cycle && PLANS[opts.cycle]) selectedPlan = opts.cycle;
    closeSheet();

    overlay = document.createElement("div");
    overlay.className = "swp-ov";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-labelledby", "swp-title");
    overlay.innerHTML =
      '<div class="swp-sheet">' +
        '<div class="swp-head">' +
          '<div class="min-w-0">' +
            '<p class="swp-eyebrow"><i class="fa-solid fa-gem"></i> 서식왕 PRO</p>' +
            '<h2 class="swp-title" id="swp-title">구독 안내</h2>' +
          '</div>' +
          '<button type="button" class="swp-x" aria-label="닫기"><i class="fa-solid fa-xmark"></i></button>' +
        '</div>' +
        '<div class="swp-body"></div>' +
      '</div>';
    document.body.appendChild(overlay);
    document.body.style.overflow = "hidden";

    overlay.addEventListener("click", function (e) { if (e.target === overlay) closeSheet(); });
    overlay.querySelector(".swp-x").addEventListener("click", closeSheet);
    document.addEventListener("keydown", onKey);
    render();
    var x = overlay.querySelector(".swp-x");
    if (x) { try { x.focus({ preventScroll: true }); } catch (e) {} }
  }

  function onKey(e) { if (e.key === "Escape") closeSheet(); }

  function closeSheet() {
    if (overlay && overlay.parentNode) overlay.parentNode.removeChild(overlay);
    overlay = null;
    document.body.style.overflow = "";
    document.removeEventListener("keydown", onKey);
  }

  function showStatus(kind, title, sub) {
    var el = overlay && overlay.querySelector("#swp-status");
    if (!el) { showToast(title); return; }
    el.className = "swp-status" + (kind === "ok" ? " is-ok" : "");
    el.hidden = false;
    el.textContent = "";
    var b = document.createElement("b"); b.textContent = title || ""; el.appendChild(b);
    if (sub) { var sp = document.createElement("span"); sp.textContent = sub; el.appendChild(sp); }
    try { el.scrollIntoView({ block: "nearest", behavior: "smooth" }); } catch (e) {}
  }

  /* ════════════════════════════════════════════════════════════════════
   * ▣ 결제 진입 — 키가 없으면 안내만, 있으면 토스페이먼츠 결제창
   *    1) loadToss() → window.TossPayments(CONFIG.TOSS_CLIENT_KEY)
   *    2) payment({ customerKey }) → requestPayment({ method, amount, orderId, orderName, successUrl, failUrl })
   *       이용권(1개월·1년) 단건 결제다. 정기과금(빌링키)이 필요해지면
   *       requestBillingAuth 로 갈아끼우면 되는데, 그때는 카드만 된다.
   *    3) successUrl 로 돌아오면 paymentKey·orderId·amount 를 받는다.
   *       서버(시크릿 키)의 결제 승인 API 를 붙이기 전까지는 pending 으로만 기록한다.
   * ════════════════════════════════════════════════════════════════════ */
  function testKey() { return /^test_(ck|gck)_/.test(CONFIG.TOSS_CLIENT_KEY || ""); }

  /* 기기가 그 결제수단을 열 수 있는지 — 카드·토스페이·휴대폰은 어디서나, 삼성페이는 안드로이드,
     애플페이는 애플 기기(사파리)에서만 열린다. 미지원 기기에서 누르면 토스 오류 대신 안내를 보여 준다. */
  function supportsMethod(id) {
    var ua = navigator.userAgent || "";
    if (id === "apple") {
      var apple = /iPhone|iPad|iPod|Macintosh/.test(ua) && !/Android/.test(ua);
      return apple && (typeof window.ApplePaySession !== "undefined" || !/Chrome|CriOS|Edg|SamsungBrowser/.test(ua));
    }
    if (id === "samsung") return /Android/.test(ua);
    return true;
  }
  function altFor(id) {
    if (id === "apple") return "아이폰·사파리에서 열리는 결제예요. 지금은 신용·체크카드나 토스페이로 결제해 주세요.";
    if (id === "samsung") return "안드로이드 폰에서 열리는 결제예요. 지금은 신용·체크카드나 토스페이로 결제해 주세요.";
    return "다른 결제수단을 골라 주세요.";
  }

  /* 토스 customerKey — 구매자 식별용. 22~255자, 영숫자와 - _ = . @ 만 쓴다. */
  function customerKeyFor(u) {
    var k = ("swpro-" + (u && u.uid ? u.uid : "guest")).replace(/[^A-Za-z0-9\-_=.@]/g, "");
    while (k.length < 22) k += "0";
    return k.slice(0, 255);
  }
  function newOrderId(planId) {
    var t = Date.now().toString(36).toUpperCase();
    var r = Math.random().toString(36).slice(2, 8).toUpperCase();
    return "SW" + String(planId).charAt(0).toUpperCase() + "-" + t + "-" + r;
  }
  function payParams(plan, method, order, base) {
    var p = {
      amount: { currency: "KRW", value: order.amount },
      orderId: order.orderId,
      orderName: order.orderName || (CONFIG.PRODUCT_NAME + " " + plan.name + " 이용권"),
      successUrl: base + "?swpay=success&plan=" + plan.id,
      failUrl: base + "?swpay=fail&plan=" + plan.id
    };
    for (var k in method.pay) if (Object.prototype.hasOwnProperty.call(method.pay, k)) p[k] = method.pay[k];
    return p;
  }

  function beginPayment(planId, methodId) {
    if (promoFree()) return;      // 홍보·테스트 기간: 토스 결제를 시작하지 않는다
    var plan = PLANS[planId] || PLANS.monthly;
    var method = METHODS.filter(function (x) { return x.id === methodId; })[0] || METHODS[0];

    if (!keyReady()) {
      showStatus(
        "warn",
        "정식 결제 오픈 준비 중입니다 (결제 심사 완료 후 바로 이용 가능)",
        "지금은 " + method.label + "를 골라도 결제가 이뤄지지 않아요. 서식은 그대로 무료로 쓰실 수 있습니다."
      );
      return;
    }

    var u = (window.PKL && window.PKL.user && window.PKL.user()) || null;
    if (!u) {
      showStatus("warn", "로그인 후 결제할 수 있어요", "구글 계정 또는 이메일로 로그인할 수 있어요.");
      if (window.PKL && window.PKL.signIn) window.PKL.signIn();
      return;
    }

    if (!supportsMethod(method.id)) {
      showStatus("warn", "이 기기에서는 " + method.label + "를 쓸 수 없어요", altFor(method.id));
      return;
    }

    showStatus("ok", "결제를 준비하는 중…", method.label + " · " + plan.name + " 이용권 " + won(plan.price));
    // 주문은 서버가 만든다 — 금액을 서버가 정하고 주문번호를 돌려준다.
    prepareOrder(plan.id, u).then(function (order) {
      savePending({ orderId: order.orderId, plan: order.plan || plan.id, amount: order.amount });
      return loadToss().then(function () {
        try {
          var tp = window.TossPayments(CONFIG.TOSS_CLIENT_KEY);
          var pay = tp.payment({ customerKey: customerKeyFor(u) });
          var req = pay.requestPayment(payParams(plan, method, order, location.origin + location.pathname));
          if (req && typeof req.catch === "function") req.catch(function (err) { payError(err); });
          // 결제창이 화면 맨 위에 뜨므로 아래 시트는 뒤에 깔린다(닫지 않는다 — 창을 닫으면 바로 다시 시도).
          setTimeout(function () {
            showStatus("ok", "결제창에서 결제를 진행해 주세요", "주문번호 " + order.orderId + " · 창을 닫으면 이 화면으로 돌아옵니다. 다시 시도할 수 있어요.");
          }, 900);
        } catch (err) {
          payError(err);
        }
      }, function () {
        showStatus("warn", "결제 모듈을 불러오지 못했어요", "인터넷 연결을 확인한 뒤 다시 시도해 주세요.");
      });
    }).catch(function (err) {
      var msg = [err && err.code, err && err.message].filter(Boolean).join(" · ");
      if (/Failed to fetch|NetworkError|Load failed/i.test(String(err && err.message))) {
        showStatus("warn", "결제 서버에 연결하지 못했어요", "인터넷 연결을 확인한 뒤 다시 시도해 주세요.");
      } else {
        showStatus("warn", "결제를 준비하지 못했어요", msg || "잠시 후 다시 시도해 주세요.");
      }
    });
  }

  function payError(err) {
    var code = (err && err.code) || "";
    var msg = (err && (err.message || err.msg)) || "";
    if (/USER_CANCEL|PAY_PROCESS_CANCELED/.test(code)) {
      showStatus("warn", "결제를 취소했어요", "다시 시도할 수 있어요.");
      return;
    }
    showStatus("warn", "결제창을 열지 못했어요", [code, msg].filter(Boolean).join(" · ") || "결제수단·키 상태를 확인해 주세요.");
  }

  function loadToss() {
    return new Promise(function (res, rej) {
      if (window.TossPayments) return res();
      var s = document.createElement("script");
      s.src = "https://js.tosspayments.com/v2/standard";
      s.onload = res;
      s.onerror = function () { rej(new Error("SDK 로드 실패")); };
      document.head.appendChild(s);
    });
  }

  /* 결제창에서 돌아왔을 때 (?swpay=success / fail) */
  function handleRedirect() {
    var q = new URLSearchParams(location.search);
    var r = q.get("swpay");
    if (!r) return;
    if (promoFree()) {
      // 홍보·테스트 기간: 결제 결과 주소가 남아 있어도 시트를 띄우지 않고 주소만 정리한다
      try { history.replaceState(null, "", location.origin + location.pathname + location.hash); } catch (e) {}
      return;
    }
    var plan = PLANS[q.get("plan")] || PLANS.monthly;
    var base = location.origin + location.pathname;
    history.replaceState(null, "", base + location.hash);

    if (r === "success") {
      var paymentKey = q.get("paymentKey") || "";
      var orderId = q.get("orderId") || "";
      var paid = Number(q.get("amount") || 0);
      var pending = takePending();
      var planId = (pending && pending.plan && PLANS[pending.plan]) ? pending.plan : plan.id;
      var expect = (pending && pending.plan === planId) ? Number(pending.amount) : ((PLANS[planId] || plan).price);

      if (paid !== expect) {
        // 금액이 주문과 다르면 승인 서버로 보내지 않는다(최종 대조는 서버가 주문 기록으로 한다).
        setTimeout(function () {
          openPlans({ cycle: planId });
          showStatus("warn", "결제 금액이 요청과 달라 승인하지 않았어요", won(paid) + " · 이용권 금액은 " + won(expect) + "입니다.");
        }, 300);
        return;
      }
      if (!paymentKey || !orderId) {
        setTimeout(function () {
          openPlans({ cycle: planId });
          showStatus("warn", "결제 정보가 도착하지 않았어요", "다시 시도해 주세요.");
        }, 300);
        return;
      }

      // 승인 서버가 토스 /v1/payments/confirm 을 호출해 이용권을 연다.
      setTimeout(function () {
        openPlans({ cycle: planId });
        showStatus("ok", "결제를 확인하는 중…", "토스페이먼츠 승인을 기다리고 있어요. 잠시만요.");
      }, 200);

      waitForUser(9000).then(function (u) {
        if (!u) {
          var e = new Error("로그인 정보가 없어요. 다시 로그인한 뒤 시도해 주세요.");
          e.code = "NO_USER";
          throw e;
        }
        return confirmOrder(u, { paymentKey: paymentKey, orderId: orderId, amount: paid });
      }).then(function (res) {
        if (!res || !res.ok) {
          var e2 = new Error((res && res.message) || "결제 승인에 실패했어요.");
          e2.code = (res && res.code) || "CONFIRM_FAILED";
          throw e2;
        }
        var sub = res.subscription || {};
        var p2 = PLANS[sub.plan] || PLANS[planId] || PLANS.monthly;
        return load().then(function () {
          openPlans({ cycle: p2.id });
          showStatus("ok", "결제가 완료됐어요",
            "서식왕 PRO " + p2.name + " 이용권" + (sub.expiresAt ? " · " + fmtDate(sub.expiresAt) + "까지" : "") + " 이용할 수 있어요.");
          showToast("서식왕 PRO " + p2.name + " 이용권이 시작됐어요");
        });
      }).catch(function (err) {
        openPlans({ cycle: planId });
        showStatus("warn", "결제 승인을 마치지 못했어요",
          [err && err.code, err && err.message].filter(Boolean).join(" · ") || "잠시 후 다시 시도해 주세요.");
      });
    } else {
      var code = q.get("code") || "";
      var msg = q.get("message") || "";
      if (msg) console.warn("[서식왕 결제] 실패:", code, msg);
      setTimeout(function () {
        openPlans({ cycle: plan.id });
        showStatus("warn", "결제를 마치지 못했어요", [code, msg].filter(Boolean).join(" · ") || "다시 시도할 수 있어요.");
      }, 300);
    }
  }

  /* ── 출시 후 켜는 다운로드 게이트 (지금은 꺼져 있음) ─────────────────── */
  document.addEventListener("click", function (e) {
    if (promoFree() || !CONFIG.PAYWALL_ENABLED) return;  // 홍보 기간·출시 전: 아무것도 막지 않는다
    var el = e.target && e.target.closest ? e.target.closest("[data-sw-dl]") : null;
    if (!el || allowed()) return;
    e.preventDefault();
    e.stopPropagation();
    openPlans();
  }, true);

  /* ── 체험 시작 (출시 후 흐름 — 게이트를 켠 뒤에 쓰인다) ──────────────── */
  function startTrial() {
    var u = window.PKL && window.PKL.user && window.PKL.user();
    if (!u) return;
    var t = now();
    save({
      subscription: "trialing", status: "trialing",
      trialStartedAt: t, trialEndsAt: t + CONFIG.TRIAL_HOURS * 3600 * 1000
    });
    showToast("무료 체험 시작! " + (CONFIG.TRIAL_HOURS / 24) + "일 동안 모든 서식이 열려 있어요");
  }

  /* ── 토스트 ─────────────────────────────────────────────────────────── */
  function showToast(msg) {
    if (toastFn) return toastFn(msg);
    try {
      var t = document.createElement("div");
      t.textContent = msg;
      t.style.cssText = "position:fixed;left:50%;bottom:80px;transform:translateX(-50%);z-index:9600;" +
        "max-width:86vw;background:#ffffff;color:#0f172a;border:1px solid #d1d5db;padding:10px 16px;border-radius:8px;" +
        "font:600 12.5px/1.4 sans-serif;box-shadow:0 2px 8px rgba(15,23,42,.18);text-align:center";
      document.body.appendChild(t);
      setTimeout(function () { t.remove(); }, 2600);
    } catch (e) {}
  }

  /* ── 스타일 (앱의 흰 바탕·네이비 포인트에 맞춤) ─────────────────────── */
  function injectCSS() {
    if (document.getElementById("swp-css")) return;
    var st = document.createElement("style");
    st.id = "swp-css";
    st.textContent = [
      ".swp-ov{position:fixed;inset:0;z-index:9500;background:rgba(15,23,42,.55);backdrop-filter:blur(2px);display:flex;align-items:flex-end;justify-content:center}",
      "@media(min-width:640px){.swp-ov{align-items:center;padding:16px}}",
      ".swp-sheet{background:#fff;width:100%;max-width:430px;max-height:90vh;display:flex;flex-direction:column;overflow:hidden;border:1px solid #e5e7eb;border-bottom:0;border-radius:12px 12px 0 0;box-shadow:0 -12px 34px rgba(15,23,42,.18)}",
      "@media(min-width:640px){.swp-sheet{border-radius:8px;border-bottom:1px solid #e5e7eb;box-shadow:0 18px 48px rgba(15,23,42,.22)}}",
      ".swp-head{display:flex;align-items:flex-start;justify-content:space-between;gap:8px;padding:15px 18px 12px;border-bottom:1px solid #e5e7eb;flex:none;background:#fff}",
      ".swp-eyebrow{margin:0;font-size:10.5px;font-weight:800;letter-spacing:.02em;color:#92400e}",
      ".swp-eyebrow i{color:#ca8a04;font-size:10px;margin-right:2px}",
      ".swp-title{margin:2px 0 0;font-size:16px;font-weight:800;letter-spacing:-.3px;color:#0f172a}",
      ".swp-x{flex:none;width:30px;height:30px;border:0;border-radius:50%;background:#f8fafc;color:#64748b;font-size:13px;cursor:pointer}",
      ".swp-x:active{transform:scale(.95)}",
      ".swp-body{overflow-y:auto;-webkit-overflow-scrolling:touch;padding:14px 18px calc(18px + env(safe-area-inset-bottom));text-align:left}",
      ".swp-active{display:flex;gap:7px;margin:0 0 12px;padding:9px 11px;border:1px solid #99f6e4;background:#f0fdfa;border-radius:6px;font-size:11.5px;font-weight:600;line-height:1.5;color:#0f766e}",
      ".swp-active i{font-size:11px;margin-top:2px;color:#0d9488}",
      ".swp-active b{display:block;font-weight:800;color:#115e59}",
      ".swp-ready{display:flex;gap:7px;margin:0 0 12px;padding:9px 11px;border:1px solid #fcd34d;background:#fffbeb;border-radius:6px;font-size:11.5px;font-weight:600;line-height:1.5;color:#92400e}",
      ".swp-ready i{font-size:11px;margin-top:2px;color:#ca8a04}",
      ".swp-ready b{font-weight:800}",
      ".swp-label{margin:14px 0 6px;font-size:11px;font-weight:800;color:#64748b;letter-spacing:.01em}",
      ".swp-plans{display:grid;grid-template-columns:1fr 1fr;gap:8px}",
      ".swp-plan{position:relative;display:flex;flex-direction:column;gap:1px;text-align:left;padding:10px 11px;border:1px solid #e5e7eb;border-radius:6px;background:#fff;font-family:inherit;cursor:pointer}",
      ".swp-plan.is-on{border-color:#1d4ed8;background:#f8fbff;box-shadow:0 0 0 2px rgba(29,78,216,.12)}",
      ".swp-plan.is-free{background:#f8fafc;cursor:default}",
      ".swp-plan-t{font-size:11px;font-weight:800;color:#334155;letter-spacing:.01em}",
      ".swp-plan.is-pro .swp-plan-t{color:#1e3a8a}",
      ".swp-plan-p{font-size:15px;font-weight:800;color:#0f172a;letter-spacing:-.3px}",
      ".swp-plan-s{font-size:10px;font-weight:600;color:#64748b;line-height:1.35}",
      ".swp-plan-now{position:absolute;right:8px;top:9px;font-size:9px;font-weight:800;color:#0f766e;background:#f0fdfa;border:1px solid #99f6e4;border-radius:10px;padding:1px 5px}",
      ".swp-plan-ck{position:absolute;right:7px;top:7px;font-size:11px;color:#1d4ed8}",
      ".swp-toggle{display:flex;gap:4px;margin-top:8px;padding:3px;background:#f8fafc;border:1px solid #e5e7eb;border-radius:6px}",
      ".swp-toggle button{flex:1;padding:7px 4px;border:0;border-radius:4px;background:transparent;font-family:inherit;font-size:11.5px;font-weight:700;color:#475569;cursor:pointer}",
      ".swp-toggle button.is-on{background:#fff;color:#0f172a;box-shadow:0 1px 2px rgba(15,23,42,.10)}",
      ".swp-toggle button b{color:#1d4ed8;font-size:9.5px;font-weight:800}",
      ".swp-feats{display:flex;flex-direction:column;gap:3px;margin-top:9px}",
      ".swp-feats span{font-size:11px;font-weight:600;color:#475569;line-height:1.45}",
      ".swp-feats i{color:#1d4ed8;font-size:9.5px;margin-right:5px}",
      ".swp-methods{display:flex;flex-direction:column;gap:6px}",
      ".swp-m{display:flex;align-items:center;gap:9px;width:100%;padding:8px 10px;border:1px solid #e5e7eb;border-radius:6px;background:#fff;font-family:inherit;text-align:left;cursor:pointer}",
      ".swp-m.is-on{border-color:#1d4ed8;background:#f8fbff;box-shadow:0 0 0 2px rgba(29,78,216,.10)}",
      ".swp-m-tx{display:flex;flex-direction:column;min-width:0;flex:1}",
      ".swp-m-n{font-size:12.5px;font-weight:700;color:#0f172a;line-height:1.3}",
      ".swp-m-s{font-size:10px;font-weight:600;color:#64748b;line-height:1.3}",
      ".swp-m-dot{flex:none;width:18px;text-align:center;font-size:12px;color:#1d4ed8}",
      ".swp-bd{flex:none;display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;font-size:12px;font-weight:800;color:#fff}",
      ".swp-bd-toss{background:#3182f6}",
      ".swp-bd-card{background:#1e3a8a}",
      ".swp-bd-samsung{background:#1428a0}",
      ".swp-bd-apple{background:#111827;font-size:14px}",
      ".swp-bd-phone{background:#475569;font-size:11px}",
      ".swp-note{margin:8px 0 0;font-size:10.5px;font-weight:600;color:#64748b;line-height:1.5}",
      ".swp-note i{font-size:10px;margin-right:4px;color:#94a3b8}",
      ".swp-status{margin:12px 0 0;padding:10px 12px;border-radius:6px;border:1px solid #fcd34d;background:#fffbeb;font-size:11.5px;font-weight:600;line-height:1.5;color:#92400e}",
      ".swp-status b{display:block;margin-bottom:2px;font-size:12px;font-weight:800;color:#7c2d12}",
      ".swp-status.is-ok{border-color:#99f6e4;background:#f0fdfa;color:#0f766e}",
      ".swp-status.is-ok b{color:#115e59}",
      ".swp-cta{display:block;width:100%;margin-top:12px;padding:13px 12px;border:0;border-radius:8px;background:#1d4ed8;color:#fff;font-family:inherit;font-size:13px;font-weight:800;letter-spacing:-.2px;cursor:pointer}",
      ".swp-cta:hover{background:#1e3a8a}",
      ".swp-cta:active{transform:scale(.99)}",
      ".swp-fine{margin:8px 0 0;font-size:10px;font-weight:600;color:#94a3b8;line-height:1.5;text-align:center}",
      "/* 홍보·테스트 기간 전체 무료 오픈 — 구독·PRO 진입점 숨김 */",
      (promoFree() ? "[data-swpay-entry]{display:none!important}" : "")
    ].join("\n");
    document.head.appendChild(st);
  }

  /* 홍보·테스트 기간에는 구독·PRO 진입점 버튼을 DOM 에서도 숨긴다(CSS 규칙이 못 닿는 경우 대비) */
  function hidePromoEntries() {
    if (!promoFree()) return;
    try {
      Array.prototype.forEach.call(document.querySelectorAll("[data-swpay-entry]"), function (el) {
        el.hidden = true;
        el.style.display = "none";
        el.setAttribute("aria-hidden", "true");
      });
    } catch (e) {}
  }

  /* ── 시작 ───────────────────────────────────────────────────────────── */
  function init() {
    injectCSS();
    hidePromoEntries();
    handleRedirect();
    if (promoFree()) return;      // 홍보 기간: 구독 상태를 읽지도, 잠금 시트를 띄우지도 않는다
    if (window.PKL && window.PKL.onUser) {
      window.PKL.onUser(function (u) {
        if (!u) { doc = null; return; }
        load().then(function () {
          if (overlay) {
            // 승인 직후에는 handleRedirect 쪽에서 상태 문구를 띄운다 — 그 문구가 없을 때만 다시 그린다.
            var el = overlay.querySelector("#swp-status");
            if (!(el && !el.hidden)) render();
          }
          if (CONFIG.PAYWALL_ENABLED && !allowed()) openPlans();
        });
      });
    }
  }

  window.SWPAY = {
    promoFree: promoFree,            // 홍보·테스트 기간 전체 무료 오픈 여부
    openPlans: openPlans,            // 진입점 — 요금제·결제수단 화면(홍보 기간에는 아무것도 띄우지 않음)
    openAccount: openPlans,          // 옛 이름(메뉴) 호환
    beginPayment: beginPayment,      // 결제 진입(키 없으면 안내)
    status: status,                  // 'trialing' | 'active' | 'none'
    allowed: allowed,
    startTrial: startTrial,
    close: closeSheet,
    CONFIG: CONFIG,
    METHODS: METHODS,
    PLANS: PLANS,
    keyReady: keyReady,
    setToast: function (fn) { toastFn = fn; }
  };

  // 스타일은 바로 넣는다 — 홍보 기간 숨김 규칙이 첫 화면에 그려지기 전에 적용되도록
  if (document.head) injectCSS();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
