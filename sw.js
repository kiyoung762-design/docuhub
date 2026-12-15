/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v76'; // v76: 작성 예시 7차 배치 172종(교육·학교 48·문화·관광·체육 42·병원·진료 42·농림·수산·식품 40) · v75 176종(보건·의료·세무·부동산) · v74 159종(교통·환경) · v73 152종 · v72 154종 · v71 140종 · v70 전량 재생성 · v69 66종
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
