/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v80'; // v80: 구독·결제 뼈대 개편(요금제·결제수단 5종, 키 비움 — 오픈 준비 중) · v79 작성 예시 3종 추가(댐 착공계·준공계·현장배치확인표) · v78 공사 서류 6종(착공계·준공계(납품완료계)·현장대리인 신고서 직접 제작 + 댐 착공계·준공계·현장배치확인표 법령 별지) · v77 작성 예시 마지막 배치 97종(4대보험 29·관세·무역 20·법원·채권 16·특허·지식재산 14·계약·하도급 9·조달·국가계약 9) · v76 작성 예시 7차 172종(교육·문화·병원·농림) · v75 176종(보건·의료·세무·부동산) · v74 159종(교통·환경) · v73 152종 · v72 154종 · v71 140종 · v70 전량 재생성 · v69 66종
const SHELL = ['./', './index.html', './requests.html', './app.js', './requests.js', './rating.js', './guides.js', './dept.js', './agency.js', './agency-ui.js', './remake.js', './bundles/manifest.js', './pkl-auth.js', './sw-sub.js', './forms.js', './examples.js', './dojang.html', './verify.html', './vendor/qrcode.js', './manifest.webmanifest'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);
  // 외부 원본 파일(기관 HWP·PDF)과 구글 폼 전송은 항상 네트워크
  if (url.origin !== self.location.origin) return;
  // 색인·스크립트는 네트워크 우선(새 버전 바로 반영), 실패 시 캐시
  e.respondWith(
    fetch(e.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
