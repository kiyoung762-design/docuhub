/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v116'; // v116: 메인 화면 단순화·시원하게 개편 — 히어로(타이틀·검색창 1개·인기 태그 1줄)로 압축(중복 로고·점선 배경·안내 배너·더보기 제거), 분류 탭 1줄 세그먼트, 카드 여백·둥근 모서리·버튼 정리, 통계·가이드 칩·방문자·한 줄 메모는 하단 안내 스트립으로 이동 · 혼자하기 가이드 「국제운전면허증 발급」 추가(경찰청 별지 제59·74·90호 연결, ?guide=intl-license 바로가기) · 국제면허 검색 키워드 보강 · v115: 검색 완료 토스트 — 엔터·찾기 버튼으로 검색하면 '✅ 「검색어」 검색되었습니다 (N건)' / 0건이면 '검색 결과가 없습니다' 안내(약 2.5초 페이드아웃, 딥 네이비+골드) + 결과 영역 상단으로 부드러운 스크롤·모바일 키보드 닫기 · v114: 오프닝 실사 영상(컴퓨터 앞 경리 사무원, 약 10초·9:16·2.6MB·+faststart) + 포스터 폴백·건너뛰기·세션 1회(?opening=1 다시 보기) · 오프닝 영상(Range·media) 요청은 SW 캐시를 거치지 않음 · v113: 홍보·테스트 기간 전체 무료 오픈 — sw-sub.js PROMO_FREE_OPEN=true(구독 안내·PRO 버튼·토스 결제창·잠금 시트 숨김, 전체 서식 100% 무료 개방, 결제 코드 보존) · v112: 서식 +238종(총 18,556) — 국민연금공단(NPS) 서식자료실 178종 · 한국장학재단(KOSAF)·복지로 학자금대출 서식 10종 · 생활 밀착 민간·회사 3차 50종(가전·설비·수리 AS, 이사·청소·인테리어, 식품·건강·병원 외래, 창업·지원사업 준비, 결혼·장례·돌잔치) · v111: 서식 +59종(총 18,318) — 한국소비자원 피해구제 양식 8 · 금융감독원 금융민원 서류 4 · 한국부동산원 보상 각종서식 13 · 한국부동산원·LH 임대차분쟁조정 조정서식 32 · 한국교통안전공단 항공안전 자율보고서 2 + 생활 밀착 민간·회사 2차 60종(반려동물·차량·자취·유학·경조사·프리랜서) + 대한법률구조공단 법률서식 1,966종 엑셀(xlsx) 변환 1,838종(검증 1,829·참고용 9) + 소관부처 재배정 1,670종(법제처 2,086→416) · v110: 서식 +2,082종(총 18,199) — 대한법률구조공단 법률서식 1,966종·국민건강보험공단 37·심평원 4·대법원 15·생활 밀착 민간·회사 60종 · 소관부처 899종 재배정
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
  // 오프닝 영상(Range·media 요청)은 캐시에 넣지 않고 브라우저 기본 캐시에 맡긴다
  if (e.request.headers.get('range') || e.request.destination === 'video') return;
  // 색인·스크립트는 네트워크 우선(새 버전 바로 반영), 실패 시 캐시
  e.respondWith(
    fetch(e.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
