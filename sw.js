/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v81'; // v81: 서식 1,231종 추가(법령·자치법규 별지 1,171 + 직접 제작 60) + 딥 네이비·로열 골드 리디자인 · v80 구독·결제 뼈대 · v79 작성 예시 3종 · v78 공사 서류 6종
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
