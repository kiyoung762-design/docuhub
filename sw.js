/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v123'; // v123: 2027-01-02 새벽 정기 확장 — 한국무역보험공사 신청서류 87 · 생활 밀착 민간·회사 6차 60 (총 19,124종) · v122: 2027-01-01 신용보증기금 M&A기본계획서 2종 id 분리(kodit-56-19-1·2, 초과용/이하용 파일 교정) · v121: 2027-01-01 새벽 정기 확장 — 신용보증기금 업무서식 88 · 한국에너지공단 검사민원양식 10 · 생활 밀착 민간·회사 5차 60 (총 18,977종) · v120: 2026-12-29 첫 진입 특수기능 소개 슬라이드 배너 — 히어로 바로 아래 4장(18,819종 공식 서식 원본→관공서별 · 혼자 해보기 가이드→가이드 목록 · 작성 예시 따라 쓰기→표준근로계약서 작성 예시 · 전자 도장·사인 만들기→dojang.html) · 4.5초 자동·스와이프/드래그·점 4개·✕ 닫기 localStorage(seosikwang_feature_banner_dismissed_v1, ?banner=1 재노출) · prefers-reduced-motion이면 자동 전환 멈춤 · PREVIEW.openExample 추가 · v119: 2026-12-29 오프닝 잔잔한 피아노 음악(opening/opening-bgm.mp3 · 10.03초 · 영상 currentTime 동기 · 건너뛰기/종료 0.3초 페이드아웃 · 좌상단 🔊 소리 토글 · 자동재생 차단 무해) · v118: 2026-12-29 새벽 정기 확장 — 한국주택금융공사 서식자료실 140 · 캠코 온비드 서식자료 63 · 생활 밀착 민간·회사 4차 60 (총 18,819종) · v117: 연출 업그레이드 — 친절한 경리 4종(① 상황별 말풍선 검색 칩 12종 — '보증금 안 줄 때' 등 사람 말로 1초 찾기, 검색 토스트 연결 · ② 혼자하기 가이드 준비물 체크박스(localStorage 저장)·진행률 바('N / N 챙겼어요')·전부 체크하면 '준비 완료! 접수 OK' 인주 도장 쾅 애니메이션 · ③ 카드 골드 엣지 강조·호버 리프트·'자세히' 파일철 펼침 모션·미리보기/가이드 모달 부드러운 등장·검색 결과 카드 짧은 스태거 · ④ '선배 경리 한 줄 팁' 말풍선(카드 자세히·미리보기 상단, 분야/서식 유형별 24종 자동 매칭) · prefers-reduced-motion 존중) · v116: 메인 화면 단순화·시원하게 개편
const SHELL = ['./', './index.html', './privacy.html', './requests.html', './app.js', './requests.js', './rating.js', './guides.js', './instant.js', './dept.js', './agency.js', './agency-ui.js', './remake.js', './bundles/manifest.js', './company.js', './vendor/jszip.min.js', './pkl-auth.js', './sw-sub.js', './forms.js', './examples.js', './dojang.html', './verify.html', './vendor/qrcode.js', './manifest.webmanifest'];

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
  // 오프닝 영상·음악(Range·media 요청)은 캐시에 넣지 않고 브라우저 기본 캐시에 맡긴다
  if (e.request.headers.get('range') || e.request.destination === 'video' || e.request.destination === 'audio') return;
  // 색인·스크립트는 네트워크 우선(새 버전 바로 반영), 실패 시 캐시
  e.respondWith(
    fetch(e.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
