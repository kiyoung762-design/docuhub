// 서식왕 — 앱 평점 부탁 (rating.js)
//
// 설치한 앱을 '날짜가 다른 두 번째'로 열었을 때, 구글 플레이 평점을 한 번만 부탁합니다.
//   · 첫 실행일·실행 횟수·방문 날짜를 localStorage 에 남겨 '두 번째 날'을 판정합니다.
//   · [구글플레이에서 평점 남기기] → market://(안드로이드 앱) 또는 play.google.com(웹 폴백)
//   · 아쉬운 점이 있으면 한 줄 의견을 서식왕 팀 구글 폼(기존 요청 창구)으로 보냅니다.
//   · 한 번 답하면 다시 띄우지 않습니다(RETRY_DAYS 로 '30일 뒤 한 번 더'로 바꿀 수 있음).
//
// 출시 전에는 PLAY_PACKAGE 가 비어 있어 팝업을 띄우지 않습니다.
// 주소에 ?rate=1 을 붙이면 동작 확인용으로 강제로 띄웁니다(일반 사용자에게는 노출되지 않음).
(function () {
  'use strict';

  // ══ 설정 한 곳 ═══════════════════════════════════════════════════
  // 플레이 스토어에 출시하면 여기에 패키지명을 넣으세요. 예: 'kr.co.seosikwang'
  // 비어 있으면 팝업을 띄우지 않습니다(출시 전 UX 보호).
  var PLAY_PACKAGE = '';
  // 한 번 답한 뒤 다시 물어볼 날 수. 0 이면 다시 묻지 않습니다.
  var RETRY_DAYS = 0;
  // [나중에]를 누른 뒤 다시 물어볼 날 수.
  var SNOOZE_DAYS = 7;
  // 설치(홈 화면에 추가·PWA) 상태에서만 띄웁니다. 웹으로 잠깐 들른 사람에게는 묻지 않습니다.
  var ONLY_INSTALLED = true;
  // ════════════════════════════════════════════════════════════════

  var KEY = 'sk_rate_v1';
  var DAY = 86400000;
  var FORM_ID = '1FAIpQLScm5oio8o4_rhwkGyfZdew3wT3fOD7hlG0ToZs30FjdKzkAaw';
  var el = null;

  function $(id) { return document.getElementById(id); }

  function today() {
    var d = new Date();
    return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate();
  }

  function read() {
    try { return JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { return {}; }
  }

  function write(s) {
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* 저장 못 해도 앱은 그대로 */ }
  }

  function installed() {
    try {
      if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) return true;
    } catch (e) { /* noop */ }
    return navigator.standalone === true;
  }

  // 한 번 열 때마다 실행 횟수·방문 날짜를 남긴다.
  function trackOpen() {
    var s = read();
    var t = today();
    s.opens = (s.opens || 0) + 1;
    if (!s.first) s.first = t;
    s.lastOpen = t;
    if (!Array.isArray(s.days)) s.days = [];
    if (s.days.indexOf(t) === -1 && s.days.length < 60) s.days.push(t);
    write(s);
    return s;
  }

  function shouldAsk(s, force) {
    if (force) return true;
    if (!PLAY_PACKAGE) return false;
    if (s.doneAt) {                                     // 한 번 답한 뒤
      if (!RETRY_DAYS) return false;
      return Date.now() - s.doneAt >= RETRY_DAYS * DAY;
    }
    if (s.snoozeAt && Date.now() - s.snoozeAt < SNOOZE_DAYS * DAY) return false;
    if (ONLY_INSTALLED && !installed()) return false;
    // 날짜가 다른 두 번째 방문인가
    return (s.days || []).length >= 2;
  }

  function marketUrl() {
    return 'market://details?id=' + PLAY_PACKAGE + '&showAllReviews=true';
  }

  function webUrl() {
    return 'https://play.google.com/store/apps/details?id=' + PLAY_PACKAGE + '&showAllReviews=true';
  }

  function mark(doneKey) {
    var s = read();
    s[doneKey] = Date.now();
    write(s);
  }

  // ── 창 ───────────────────────────────────────────────────────────
  function ensure() {
    if (el) return el;
    var d = document.createElement('div');
    d.id = 'rate-modal';
    d.className = 'hidden fixed inset-0 z-[75] bg-[#2a2118]/55 modal-backdrop flex items-end sm:items-center justify-center p-0 sm:p-4';
    d.innerHTML =
      '<div class="bg-white w-full sm:max-w-sm rounded-t-[26px] sm:rounded-[26px] border-2 border-[#ffe0a8] shadow-2xl overflow-hidden">' +
        '<div class="px-5 pt-5 pb-1">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0">' +
              '<p id="rate-kicker" class="text-[10.5px] font-extrabold text-[#e59b00]">서식왕을 두 번째로 열어 주셨네요</p>' +
              '<h3 class="text-[15px] font-black text-[#241c14] mt-0.5 leading-snug">잘 쓰고 계신가요?</h3>' +
            '</div>' +
            '<button type="button" id="rate-x" class="shrink-0 w-8 h-8 rounded-full text-[#a6926f] hover:bg-[#fff3d9] flex items-center justify-center" aria-label="닫기">' +
              '<i class="fa-solid fa-xmark"></i></button>' +
          '</div>' +
          '<div class="mt-3 rounded-2xl bg-[#fff8ea] border-2 border-[#ffe0a8] px-3.5 py-3">' +
            '<p id="rate-copy" class="text-[12px] text-[#7a5a1c] leading-relaxed">' +
              '플레이 스토어에 <b>평점 한 번</b>만 남겨 주시면, 서식왕이 더 많은 서식을 채우는 데 큰 힘이 됩니다.' +
            '</p>' +
          '</div>' +
        '</div>' +
        '<div class="px-5 pt-3 pb-2 space-y-2">' +
          '<button type="button" id="rate-store" class="w-full py-3 rounded-full btn-gold text-[13px] font-black flex items-center justify-center gap-1.5">' +
            '<i class="fa-brands fa-google-play text-[12px]"></i>구글플레이에서 평점 남기기</button>' +
          '<button type="button" id="rate-bad" class="w-full py-2.5 rounded-full bg-white border-2 border-[#f0e3ca] text-[12px] font-extrabold text-[#7a6448]">' +
            '아쉬운 점이 있어요 — 한 줄만 들려주세요</button>' +
        '</div>' +
        // 한 줄 의견 (1~3점 대신 — 아쉬운 점만 받습니다)
        '<div id="rate-fb" class="hidden px-5 pb-4">' +
          '<label for="rate-text" class="block text-[11.5px] font-black text-[#5a4a35] mb-1">어떤 점이 아쉬웠나요?</label>' +
          '<textarea id="rate-text" rows="3" placeholder="예: 서식은 좋은데 찾기가 어려워요 / 프린트하면 잘려요" ' +
            'class="w-full rounded-2xl border-2 border-[#f0e3ca] focus:border-[#ffb200] outline-none p-3 text-[12.5px] leading-relaxed text-[#241c14] placeholder:text-[#c0ac8a] resize-none"></textarea>' +
          '<button type="button" id="rate-send" class="mt-2 w-full py-2.5 rounded-full btn-coral text-[12.5px] font-black">보내기</button>' +
          '<p class="mt-1.5 text-[10.5px] text-[#a6926f] leading-relaxed">보낸 의견은 서식왕 팀 메일로 전달됩니다. 연락처는 받지 않습니다.</p>' +
        '</div>' +
        '<div class="px-5 pb-4 pt-1 flex items-center justify-between">' +
          '<button type="button" id="rate-later" class="text-[11.5px] font-bold text-[#a6926f] px-1 py-1">나중에 할게요</button>' +
          '<span id="rate-msg" class="text-[11px] font-extrabold text-[#0b7a6e]"></span>' +
        '</div>' +
      '</div>';
    document.body.appendChild(d);
    d.addEventListener('click', function (e) { if (e.target === d) later(); });
    $('rate-x').addEventListener('click', later);
    $('rate-later').addEventListener('click', later);
    $('rate-store').addEventListener('click', goStore);
    $('rate-bad').addEventListener('click', function () {
      $('rate-fb').classList.remove('hidden');
      $('rate-copy').innerHTML = '한 줄만 들려주시면 바로 고치겠습니다. <b>평점은 괜찮습니다.</b>';
      $('rate-store').classList.add('hidden');
      $('rate-bad').classList.add('hidden');
      setTimeout(function () { $('rate-text').focus(); }, 60);
    });
    $('rate-send').addEventListener('click', sendFeedback);
    el = d;
    return d;
  }

  function open(force) {
    ensure();
    el.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    if (!PLAY_PACKAGE) $('rate-store').style.display = 'none';
    if (force && !PLAY_PACKAGE) {
      // 출시 전 확인용 — 실제 링크가 없으니 안내만
      $('rate-copy').innerHTML = '아직 플레이 스토어에 출시 전이라 평점을 받을 수 없어요. ' +
        '출시하면 이 자리에서 바로 부탁드릴게요.';
    }
  }

  function close() {
    if (!el) return;
    el.classList.add('hidden');
    document.body.style.overflow = '';
  }

  function later() {
    mark('snoozeAt');
    close();
  }

  function goStore() {
    mark('doneAt');
    if (!PLAY_PACKAGE) { close(); return; }
    var ua = navigator.userAgent || '';
    if (/Android/i.test(ua)) {
      // 앱이 있으면 market:// 로 열리고, 없으면 1.2초 뒤 웹 스토어로 넘어간다.
      var t = setTimeout(function () {
        try { window.open(webUrl(), '_blank', 'noopener'); } catch (e) { location.href = webUrl(); }
      }, 1200);
      document.addEventListener('visibilitychange', function () { if (document.hidden) clearTimeout(t); }, { once: true });
      location.href = marketUrl();
    } else {
      window.open(webUrl(), '_blank', 'noopener');
    }
    $('rate-msg').textContent = '감사합니다!';
    setTimeout(close, 900);
  }

  function sendFeedback() {
    var text = ($('rate-text').value || '').trim();
    var btn = $('rate-send');
    if (text.length < 2) { $('rate-text').focus(); return; }
    btn.disabled = true;
    btn.textContent = '보내는 중…';
    var name = 'rate-hidden-frame';
    var ifr = document.createElement('iframe');
    ifr.name = name; ifr.style.display = 'none';
    document.body.appendChild(ifr);
    var gform = document.createElement('form');
    gform.method = 'POST';
    gform.action = 'https://docs.google.com/forms/d/e/' + FORM_ID + '/formResponse';
    gform.target = name;
    function addField(n, v) {
      var i = document.createElement('input');
      i.type = 'hidden'; i.name = n; i.value = v;
      gform.appendChild(i);
    }
    addField('entry.1394172312', '[앱 평점 의견] 서식왕');
    addField('entry.1532672843', text);
    document.body.appendChild(gform);
    gform.submit();
    setTimeout(function () {
      try { document.body.removeChild(gform); document.body.removeChild(ifr); } catch (e) { /* noop */ }
      mark('doneAt');
      $('rate-copy').innerHTML = '<b>고맙습니다.</b> 보내 주신 한 줄은 다음 업데이트에 반영할게요.';
      $('rate-fb').classList.add('hidden');
      $('rate-msg').textContent = '전달됐어요';
      setTimeout(close, 1400);
    }, 1100);
  }

  function start() {
    var s = trackOpen();
    var force = /[?&]rate=1\b/.test(location.search);
    if (!shouldAsk(s, force)) return;
    // 앱을 여는 순간 방해하지 않도록 조금 기다렸다가 띄운다.
    setTimeout(function () { open(force); }, force ? 400 : 2600);
  }

  window.RATE = {
    open: function () { open(true); },
    state: read,
    shouldAsk: function () { return shouldAsk(read(), false); }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
