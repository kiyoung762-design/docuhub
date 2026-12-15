/* ============================================================================
 * 서식왕 구독·결제 (테스트) — 3일 무료 체험 → 월 1,000원 자동결제
 * ----------------------------------------------------------------------------
 * · 검색·미리보기는 무료. 다운로드(원본 파일·엑셀·docx)는 구독 대상.
 * · 로그인한 사용자가 첫 '체험 시작'을 누르면 users/{uid}/subscription/state 에
 *   시작 시각을 기록하고 72시간 동안 프리미엄을 해금한다.
 * · 체험이 끝나면 결제창(토스페이먼츠 자동결제·빌링) 카드 등록으로 이어진다.
 *   지금은 테스트 키·테스트 결제라 실제로 돈이 나가지 않는다.
 * · 실제 자동청구는 PG 계약 + 서버(Firebase Functions, Blaze) 이후:
 *   successUrl 로 돌아온 authKey → 빌링키 발급 API(서버, 시크릿 키) → 월 1회 청구 스케줄러.
 *   지금은 테스트로 카드 등록창 호출·성공/실패 콜백까지만 확인한다.
 *
 * ▣ 다른 앱 파일에서 부탁하는 일은 두 가지뿐
 *   1) 내려받는 버튼(앵커)에 data-sw-dl 속성 하나 — 감시는 이 파일이 알아서 한다.
 *   2) 메뉴에서 SWPAY.openAccount() — 구독·결제 내역 화면.
 * ==========================================================================*/
(function () {
  "use strict";

  /* ════════════════════════════════════════════════════════════════════
   * ▣ 설정 — 사업자 등록·PG 계약 후 바꿀 것 (README 「구독 결제 출시 체크리스트」)
   * ════════════════════════════════════════════════════════════════════ */
  var CONFIG = {
    // 토스페이먼츠 API 개별 연동 테스트 키(test_ck). 자동결제(빌링)는 결제위젯 키(test_gck)가 아니라
    // 이 개별 연동 키를 쓴다. 지금은 토스페이먼츠 문서의 공개 테스트 키라 카드 등록창이
    // NOT_SUPPORTED_METHOD 로 막힐 수 있다 → 개발자 센터(https://developers.tosspayments.com)
    // 회원가입(이메일만) 후 API 키 메뉴에서 발급받은 test_ck 로 교체하면 테스트 결제내역·웹훅까지 열린다.
    TOSS_CLIENT_KEY: "test_ck_D5FwaW9hcEUgXbkbZ1dN8RGZuvnO",
    PRICE_MONTHLY: 1000,                 // 월 구독료(원) — 그가 정한 가격
    PRODUCT_NAME: "서식왕 구독",          // PG 계약 후 상품 ID로 바꿀 것
    TRIAL_HOURS: 72,                     // 무료 체험 — 3일
    BILLING_CYCLE_DAYS: 30,              // 다음 결제일(테스트) — 실제는 Functions 스케줄러가 정한다
    TEST_MODE: true                      // PG 계약 후 false → "테스트" 문구가 사라지고 실결제 문구로 바뀜
  };

  /* ── 상태 ─────────────────────────────────────────────────────────── */
  var doc = null;            // users/{uid}/subscription/state 문서 값
  var signedIn = false;
  var pendingEl = null;      // 게이트를 통과해 기다리는 내려받기 버튼
  var banner = null;
  var toastFn = null;

  function now() { return Date.now(); }
  function trialEndsAt() {
    var t = doc && doc.trialStartedAt;
    return t ? t + CONFIG.TRIAL_HOURS * 3600 * 1000 : 0;
  }
  /* subscription: trialing / active / none — README·결제 내역 화면이 쓰는 그 값 */
  function status() {
    if (doc && doc.status === "active") return "active";
    if (doc && doc.trialStartedAt && now() < trialEndsAt()) return "trialing";
    return "none";
  }
  function allowed() {
    var s = status();
    return s === "active" || s === "trialing";
  }
  function save(patch) {
    var u = window.PKL && window.PKL.user();
    if (!u) return;
    doc = doc || {};
    for (var k in patch) if (Object.prototype.hasOwnProperty.call(patch, k)) doc[k] = patch[k];
    doc.updatedAt = now();
    try { window.PKL.put("subscription", "state", doc); } catch (e) {}
    paintBanner();
  }

  /* ── 로그인 감시 ───────────────────────────────────────────────────── */
  function init() {
    if (!window.PKL) return;
    PKL.onUser(function (u) {
      signedIn = !!u;
      if (u) {
        load().then(function () {
          paintBanner();
          // 로그인하느라 게이트에서 막혔던 내려받기가 있으면 이어서 실행
          if (pendingEl && allowed()) { var el = pendingEl; pendingEl = null; el.click(); }
        });
      } else {
        doc = null;
        paintBanner();
      }
    });
    ensureBanner();
    handleRedirect();
    setInterval(paintBanner, 30000);
  }

  function load() {
    return PKL.pull("subscription").then(function (map) {
      doc = (map && map.state) ? map.state : {};
      if (doc.trialStartedAt == null && window.localStorage) {
        // 옛 캐시가 있으면 참고용으로만 — 원칙은 Firestore 값
      }
    }).catch(function () { doc = {}; });
  }

  /* ── 내려받기 감시 (capture 단계에서 가로챈다) ──────────────────────── */
  document.addEventListener("click", function (e) {
    var el = e.target && e.target.closest ? e.target.closest("[data-sw-dl]") : null;
    if (!el) return;
    if (allowed()) return;                       // 체험 중·구독 중이면 그냥 통과
    e.preventDefault();
    e.stopPropagation();
    pendingEl = el;
    openGate();
  }, true);

  /* ── 게이트 — 다운로드를 눌렀을 때의 안내 화면 ───────────────────────── */
  function openGate() {
    var u = PKL.user();
    if (!u) {
      sheet(
        '<div class="sw-ic"><i class="fa-solid fa-gift"></i></div>' +
        '<h3>3일 무료 체험이면 전부 내려받을 수 있어요</h3>' +
        '<p>모든 서식 다운로드·엑셀이 3일간 무료, 이후 월 1,000원.</p>' +
        '<p class="sw-sub">체험은 로그인한 분께 드려요 — 구글 계정으로 5초면 충분해요.</p>' +
        '<button type="button" class="sw-btn-main" data-act="login"><svg width="14" height="14" viewBox="0 0 48 48" aria-hidden="true" style="flex:none;vertical-align:-2px"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.08 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-4.51 1.45-9.4.7-12.6-1.62H2.56C6.5 44.12 14.62 48 24 48z"/></svg> 구글로 로그인하고 체험하기</button>' +
        '<button type="button" class="sw-btn-sub" data-act="close">나중에</button>'
      );
      return;
    }
    var s = status();
    if (s === "none" && doc && doc.trialStartedAt) {
      // 체험 만료 — 결제 단계로
      sheet(
        '<div class="sw-ic"><i class="fa-solid fa-crown"></i></div>' +
        '<h3>무료 체험이 끝났어요</h3>' +
        '<p>서식왕 구독 <b>월 ' + won(CONFIG.PRICE_MONTHLY) + '</b>이면 모든 서식 다운로드·엑셀을 계속 쓸 수 있어요.</p>' +
        '<p class="sw-sub">카드를 등록하면 첫 결제는 등록 3일 뒤에 도는 구조예요. 언제든 해지 가능' +
        (CONFIG.TEST_MODE ? ' · 지금은 테스트 결제라 돈이 나가지 않아요' : '') + '.</p>' +
        '<button type="button" class="sw-btn-main" data-act="billing"><i class=\"fa-solid fa-credit-card\"></i> 카드 등록하고 계속 이용</button>' +
        '<button type="button" class="sw-btn-sub" data-act="close">나중에</button>'
      );
      return;
    }
    // 첫 체험 시작
    sheet(
      '<div class="sw-ic"><i class="fa-solid fa-gift"></i></div>' +
      '<h3>3일 무료로 모든 서식 다운로드</h3>' +
      '<p>이후 월 ' + won(CONFIG.PRICE_MONTHLY) + ' 자동결제로 계속돼요.</p>' +
      '<p class="sw-sub">지금 누르면 72시간 동안 모든 서식·엑셀이 열려요. 카드 등록은 체험 중에도, 끝나고도 할 수 있어요' +
      (CONFIG.TEST_MODE ? ' · 테스트 환경' : '') + '.</p>' +
      '<button type="button" class="sw-btn-main" data-act="trial">무료 체험 3일 시작하기</button>' +
      '<button type="button" class="sw-btn-sub" data-act="close">나중에</button>'
    );
  }

  /* ── 체험 시작 ─────────────────────────────────────────────────────── */
  function startTrial() {
    var u = PKL.user();
    if (!u) return;
    var t = now();
    save({
      subscription: "trialing",
      status: "trialing",
      trialStartedAt: t,
      trialEndsAt: t + CONFIG.TRIAL_HOURS * 3600 * 1000
    });
    showToast("무료 체험 시작! " + (CONFIG.TRIAL_HOURS / 24) + "일 동안 모든 서식이 열려 있어요");
    if (pendingEl) { var el = pendingEl; pendingEl = null; el.click(); }
  }

  /* ── 결제(테스트): 토스페이먼츠 자동결제 카드 등록창 ─────────────────── */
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

  function openBilling() {
    var u = PKL.user();
    if (!u) { openGate(); return; }
    showToast("결제창을 여는 중…");
    loadToss().then(function () {
      try {
        var tp = window.TossPayments(CONFIG.TOSS_CLIENT_KEY);
        var pay = tp.payment({ customerKey: u.uid });   // uid는 충분히 긴 무작위 값이라 customerKey 조건에 맞는다
        var base = location.origin + location.pathname;
        var p = pay.requestBillingAuth({
          method: "CARD",
          successUrl: base + "?swpay=success",
          failUrl: base + "?swpay=fail",
          customerName: u.displayName || "서식왕 회원",
          customerEmail: u.email || ""
        });
        // 성공·실패는 리다이렉트로 돌아오고, 돌아오면 handleRedirect()가 처리한다.
        // 실제 자동청구는 서버(Functions)가 authKey→빌링키 발급·매월 승인까지 맡은 뒤 연결한다.
        // 테스트 키가 자동결제 계약이 없으면 SDK가 거부한다(NOT_SUPPORTED_METHOD 등) — 사용자에게 알려 준다.
        if (p && typeof p.catch === "function") p.catch(function (err) {
          showToast("결제창이 열리지 않았어요 — " +
            ((err && (err.message || err.code)) || "키·계약 상태 확인 필요") +
            (CONFIG.TEST_MODE ? " · 테스트 키를 개발자 센터 내 키로 바꾸면 해결돼요" : ""));
        });
      } catch (err) {
        showToast("결제창을 열지 못했어요 — " + (err && err.message ? err.message : "키·계약 상태 확인 필요"));
      }
    }).catch(function () {
      showToast("토스페이먼츠 SDK를 불러오지 못했어요 — 인터넷 연결을 확인해 주세요");
    });
  }

  /* ── 리다이렉트로 돌아온 결제 결과 처리 ─────────────────────────────── */
  function handleRedirect() {
    var q = new URLSearchParams(location.search);
    var r = q.get("swpay");
    if (!r) return;
    var base = location.origin + location.pathname;
    history.replaceState(null, "", base);
    if (r === "success") {
      // 테스트: authKey로 빌링키를 발급하려면 서버(시크릿 키)가 필요하다.
      // 지금은 등록 성공만 확인하고 구독 상태를 active로 바꾼다 — 실제 청구는 Functions 이후.
      save({
        subscription: "active",
        status: "active",
        billingAuthAt: now(),
        nextPaymentAt: now() + CONFIG.BILLING_CYCLE_DAYS * 24 * 3600 * 1000
      });
      showToast("카드 등록 완료! 구독이 활성화됐어요" + (CONFIG.TEST_MODE ? " (테스트)" : ""));
    } else if (r === "fail") {
      var code = q.get("code"), msg = q.get("message");
      showToast("카드 등록이 취소됐어요" + (code ? " (" + code + ")" : "") + " — 나중에 다시 시도할 수 있어요");
      if (msg) console.warn("[서식왕 결제] 실패:", code, msg);
    }
  }

  /* ── 구독·결제 내역 화면 ───────────────────────────────────────────── */
  function openAccount() {
    var s = status();
    var u = PKL.user();
    var rows = "";
    if (!u) {
      rows = '<p class="sw-sub">로그인하면 무료 체험과 구독 상태가 여기에 표시돼요.</p>' +
        '<button type="button" class="sw-btn-main" data-act="login">구글로 로그인</button>';
    } else {
      var st;
      if (s === "trialing") {
        st = '<span class="sw-pill sw-pill-trialing">체험 중</span> 남은 시간 <b>' + leftText(trialEndsAt()) + '</b>';
      } else if (s === "active") {
        st = '<span class="sw-pill sw-pill-active">구독 중</span>' +
          (doc && doc.nextPaymentAt ? ' 다음 결제일 <b>' + ymd(doc.nextPaymentAt) + '</b>' : '') +
          (CONFIG.TEST_MODE ? ' <span class="sw-test">테스트</span>' : '');
      } else {
        st = '<span class="sw-pill sw-pill-none">미구독</span>' +
          (doc && doc.trialStartedAt ? ' 3일 무료 체험은 썼어요' : ' 아직 체험을 시작하지 않았어요');
      }
      rows =
        '<div class="sw-row">' + st + '</div>' +
        '<div class="sw-row">서식왕 구독 <b>월 ' + won(CONFIG.PRICE_MONTHLY) + '</b> · 모든 서식 다운로드·엑셀 포함</div>' +
        (s === "none"
          ? '<button type="button" class="sw-btn-main" data-act="' + (doc && doc.trialStartedAt ? "billing" : "trial") + '">' +
            (doc && doc.trialStartedAt ? "카드 등록하고 구독" : "3일 무료 체험 시작") + '</button>'
          : s === "trialing"
          ? '<button type="button" class="sw-btn-main" data-act="billing"<i class="fa-solid fa-credit-card"></i> 미리 카드 등록하기</button>' +
            '<button type="button" class="sw-btn-sub" data-act="cancel">해지 (테스트 — 상태만 변경)</button>'
          : '<button type="button" class="sw-btn-sub" data-act="cancel">해지하기</button>');
      if (s === "active" && CONFIG.TEST_MODE) {
        rows += '<p class="sw-note">테스트 환경이에요 — 실제 결제는 일어나지 않고, 해지도 상태만 바꿉니다. 실제 자동청구는 PG 계약·서버 연결 후.</p>';
      }
    }
    sheet(
      '<div class="sw-ic"><i class="fa-solid fa-credit-card"></i></div>' +
      '<h3>구독·결제 내역</h3>' +
      rows, true
    );
  }

  function cancelSub() {
    save({ subscription: "none", status: "none", canceledAt: now() });
    showToast("해지 처리했어요" + (CONFIG.TEST_MODE ? " (테스트 — 실제 빌링은 아직 없어요)" : ""));
    closeSheet();
    paintBanner();
  }

  /* ── 상단 배너 — 남은 시간·구독 상태 ────────────────────────────────── */
  function ensureBanner() {
    if (banner) return;
    var header = document.querySelector("header");
    banner = document.createElement("div");
    banner.id = "swpay-banner";
    banner.hidden = true;
    banner.style.cssText = "position:sticky;top:56px;z-index:30;display:flex;align-items:center;gap:6px;" +
      "padding:7px 12px;background:linear-gradient(90deg,#f8fafc,#fffbeb);color:#92400e;" +
      "border-bottom:1px solid #e5e7eb;font:800 11.5px/1.45 -apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;" +
      "cursor:pointer;justify-content:center;text-align:center;letter-spacing:-.2px";
    banner.addEventListener("click", openAccount);
    if (header && header.parentNode) header.parentNode.insertBefore(banner, header.nextSibling);
    else document.body.appendChild(banner);
    paintBanner();
  }

  function paintBanner() {
    if (!banner) return;
    var s = status();
    if (s === "trialing") {
      banner.innerHTML = "무료 체험 중 — <b>" + leftText(trialEndsAt()) + "</b> 남음 · 모든 서식 다운로드 열려 있어요";
      banner.hidden = false;
    } else if (s === "active") {
      banner.innerHTML = "서식왕 구독 중" + (doc && doc.nextPaymentAt ? " — 다음 결제일 " + ymd(doc.nextPaymentAt) : "") +
        (CONFIG.TEST_MODE ? " <span style='font-weight:700;opacity:.7'>(테스트)</span>" : "");
      banner.hidden = false;
    } else {
      banner.hidden = true;
    }
  }

  /* ── 작은 도우미 ───────────────────────────────────────────────────── */
  function won(n) { return n.toLocaleString("ko-KR") + "원"; }
  function ymd(ms) {
    var d = new Date(ms);
    return (d.getMonth() + 1) + "월 " + d.getDate() + "일";
  }
  function leftText(endMs) {
    var ms = Math.max(0, endMs - now());
    var h = Math.floor(ms / 3600000), m = Math.floor((ms % 3600000) / 60000);
    var d = Math.floor(h / 24);
    if (d > 0) return d + "일 " + (h % 24) + "시간";
    if (h > 0) return h + "시간 " + m + "분";
    return m + "분";
  }
  function showToast(msg) {
    if (toastFn) return toastFn(msg);
    // shareToast 같은 앱 토스트가 아직 없을 때의 비상 표시
    try {
      var t = document.createElement("div");
      t.textContent = msg;
      t.style.cssText = "position:fixed;left:50%;bottom:80px;transform:translateX(-50%);z-index:2147483000;" +
        "background:#ffffff;color:#0f172a;border:1px solid #d1d5db;padding:10px 16px;border-radius:8px;font:600 12.5px/1.4 sans-serif;box-shadow: 0 1px 2px rgba(15,23,42,.28)";
      document.body.appendChild(t);
      setTimeout(function () { t.remove(); }, 2600);
    } catch (e) {}
  }

  /* ── 시트(창) — 화사한 서식왕 톤 ───────────────────────────────────── */
  var overlay = null, closeCb = null;
  function closeSheet() {
    if (overlay && overlay.parentNode) overlay.parentNode.removeChild(overlay);
    overlay = null; closeCb = null;
    document.body.style.overflow = "";
  }
  function sheet(inner, keepBody) {
    closeSheet();
    overlay = document.createElement("div");
    overlay.style.cssText = "position:fixed;inset:0;z-index:2147483000;background:rgba(15,23,42,.42);" +
      "display:flex;align-items:flex-end;justify-content:center;backdrop-filter:blur(4px)";
    var box = document.createElement("div");
    box.style.cssText = "background:#ffffff;width:100%;max-width:400px;border-radius: 8px 12px 0 0;" +
      "border: 1px solid #e5e7eb;border-bottom:0;padding:22px 20px calc(18px + env(safe-area-inset-bottom));" +
      "box-shadow:0 -10px 34px rgba(15,23,42,.15);text-align:center";
    box.innerHTML = inner;
    overlay.appendChild(box);
    overlay.addEventListener("click", function (e) { if (e.target === overlay && !keepBody) closeSheet(); });
    document.body.appendChild(overlay);
    document.body.style.overflow = "hidden";
    closeCb = closeSheet;

    // 버튼 스타일·동작
    var st = box.querySelector("h3"); if (st) st.style.cssText = "font-size:16.5px;font-weight:700;color:#0f172a;margin:2px 0 8px;letter-spacing:-.3px";
    var ic = box.querySelector(".sw-ic"); if (ic) ic.style.cssText = "font-size:30px;line-height:1";
    Array.prototype.forEach.call(box.querySelectorAll("p"), function (p) {
      p.style.cssText = "font-size:12.5px;font-weight:700;color:#334155;line-height:1.6;margin:0 0 6px";
      if (p.className === "sw-sub" || p.className === "sw-note") p.style.cssText += ";color:#64748b;font-weight:600;font-size:11px";
      if (p.className === "sw-note") p.style.marginTop = "8px";
    });
    Array.prototype.forEach.call(box.querySelectorAll(".sw-row"), function (r) {
      r.style.cssText = "font-size:12.5px;font-weight:700;color:#334155;line-height:1.7;margin:6px 0";
    });
    Array.prototype.forEach.call(box.querySelectorAll(".sw-pill"), function (p) {
      p.style.cssText = "display:inline-block;padding:2px 9px;border-radius: 12px;font-size:10.5px;font-weight:700;margin-right:4px";
      p.className.indexOf("sw-pill-active") >= 0 && (p.style.background = "#fffbeb", p.style.color = "#92400e", p.style.border = "1px solid #fcd34d");
      p.className.indexOf("sw-pill-trialing") >= 0 && (p.style.background = "#fff1f2", p.style.color = "#be123c", p.style.border = "1px solid #fecdd3");
      p.className.indexOf("sw-pill-none") >= 0 && (p.style.background = "#f1f5f9", p.style.color = "#8a8a92", p.style.border = "1px solid #e5e7eb");
    });
    var tt = box.querySelector(".sw-test");
    if (tt) tt.style.cssText = "font-size:10px;font-weight:700;color:#92400e;background:#fffbeb;border:1px solid #e5e7eb;border-radius: 12px;padding:1px 6px";
    Array.prototype.forEach.call(box.querySelectorAll("[data-act]"), function (b, i) {
      var main = b.className === "sw-btn-main";
      b.style.cssText = "display:block;width:100%;margin:8px 0 0;padding:12px;border-radius: 8px;cursor:pointer;" +
        (main
          ? "border:0;background:linear-gradient(90deg,#2563eb,#1e3a8a);color:#fff;font-size:13.5px;font-weight:700;box-shadow:0 2px 8px rgba(29,78,216,.22)"
          : "border:1px solid #e5e7eb;background:#fff;color:#92400e;font-size:12px;font-weight:700") +
        ";letter-spacing:-.2px";
      b.addEventListener("click", function () {
        var act = b.getAttribute("data-act");
        if (act === "login") { closeSheet(); pendingEl = pendingEl || null; PKL.signIn(); return; }
        if (act === "trial") { closeSheet(); startTrial(); return; }
        if (act === "billing") { closeSheet(); openBilling(); return; }
        if (act === "cancel") { cancelSub(); return; }
        if (act === "close") { closeSheet(); return; }
      });
    });
  }

  /* ── 공개 API ─────────────────────────────────────────────────────── */
  window.SWPAY = {
    status: status,                 // 'trialing' | 'active' | 'none'
    allowed: allowed,               // 체험·구독 중인지
    openAccount: openAccount,       // 메뉴 → 구독·결제 내역
    openGate: openGate,
    startTrial: startTrial,
    openBilling: openBilling,       // 카드 등록창(테스트) 바로 열기
    CONFIG: CONFIG,                 // 사업자 등록 후 바꾸는 상수
    setToast: function (fn) { toastFn = fn; }
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
