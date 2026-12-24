/* 서식왕 서비스 워커 — 앱 껍데기 캐시 + 설치 가능 요건 */
const CACHE = 'seosikwang-v110'; // v110: 서식 +2,082종(총 18,199) — 대한법률구조공단 법률서식 1,966종(소장·답변서·준비서면·지급명령·가압류·가처분·가사·상속·후견·회생·형사·행정심판 등 자가소송 서식) + 국민건강보험공단 서식자료실 마지막 쪽 37종 + 건강보험심사평가원 4종(행정심판·취하서) + 대법원 양식모음 15종 + 생활 밀착 민간·회사 60종(여행·요양·학교·아파트·소상공인·임대차) · 소관부처 재배정 899종 · v109: 서식 +1,422종(총 16,117) — KEEP_SUF 밖 '형식'에서 지정서·자격증·면허증·이수증·수료증·성적서·지정증·증서·답변서·소명서·이의제기서·제안서·회신서 등 실제 수요 서식 보강 + 병역법·민방위기본법·예비군법 시행규칙(병역판정검사·병역복무 변경·면제·국외여행 기간연장·민방위대 편입 신고·예비군 전출 신고·병적증명서 등) · 엑셀 1,421·미리보기 · v108: 서식 +1,459종(총 14,695) — '분야미정'·내부관리 재검토로 원자력·해양·석유·광업·우주·방송·국가유산·산업표준 등 실제 국민·사업자 서식 확장 + 엑셀 1,459·미리보기 · v107: 서식 +1,476종(총 13,236) — 법제처 별표·서식 전체 목록에서 새로 찾은 법령 별지(신청서·승인서·인증서·결과서·통보서·고지서 등) + 엑셀 1,475·미리보기 · v106: 개인정보처리방침 페이지(privacy.html) 추가 · 메뉴·푸터에 링크 · v105: 서식 +1,523종(총 11,760) — 법령 별지 신청서·등록증·허가증·통보서 등 새벽 확장 + 엑셀·미리보기 · v104: 첫 화면 히어로에 👀 오늘 방문자 수 추가 · v103: 로그인 창에 이메일·비밀번호 로그인 추가(심사용 테스트 계정 — Firebase 이메일/비밀번호 인증) · v102: 결제창 안내에 주문번호 표시 · v101: 서식왕 PRO 결제 승인 서버(Google Apps Script) 연결 — prepare→토스 결제창→confirm 승인→이용권 기록·활성 배너 · v100: 인터넷 즉시발급 4대보험·연금 링크 9종 수정(국민연금 납부확인서 → NPS 전자민원 직결, 건강보험 4종 → 서비스별 페이지, 4대보험·고용·산재 → 정부24 발급 페이지) · v99: PRO 결제 CTA 조사 '휴대폰으로' · v98: PRO 결제창이 구독 시트에 가리지 않게(z-index 9500) + requestBillingAuth → 이용권 requestPayment(카드·토스페이·삼성페이·애플페이·휴대폰) · v97: 서식왕 PRO 결제에 토스페이먼츠 테스트 키(test_ck) 연결 · v96: 인터넷 즉시발급 47→84종(정부24·홈택스·efamily·등기소·4대보험·병무·교육 등 8분류, 수수료 배지) · v95: 인터넷 즉시발급을 띠·탭 → 도구 줄 버튼 하나 + 전용 창으로 정리 · v94: 가이드 211단계 서류표 전수 검사(누락 0) · v93: 법령 별지 248종 소관부처 재배정(법제처 1,365→1,117) · v92 헤더 전체 N종 칩 · v91 가이드 필요서류/발급경로 · v90 총 10,237종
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
  // 색인·스크립트는 네트워크 우선(새 버전 바로 반영), 실패 시 캐시
  e.respondWith(
    fetch(e.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
