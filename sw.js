/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v17'; // v17: 서식 508종 추가(법령 별지 287·자치법규 별지 221) → 1,505종 // v16: 가이드 34종(연말정산·실손·청약·운전면허·알뜰폰·전기차·정책자금) + ZIP 26개
const SHELL = ['./', './index.html', './app.js', './guides.js', './bundles/manifest.js', './pkl-auth.js', './forms.js', './manifest.webmanifest'];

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
