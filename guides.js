/* 서식왕 — 혼자하기 가이드 + 등록면허세·비용 계산기
   데이터·화면·계산기를 이 파일 하나에 담습니다. (app.js 는 mountTop 만 호출)
   모든 수치·기한은 2026-12-14 국가법령정보센터 원문과 공식 안내(인터넷등기소 양식·4대보험 정보연계센터·국세청)로 확인했습니다.
   수치 출처: 지방세법 제28조·제151조 / 등기사항증명서 등 수수료규칙 제5조의3·제5조의5 / 상법 제182조·제183조·제317조·제635조
             부가가치세법 제8조 / 근로기준법 제17조·제114조 */
(function () {
  'use strict';

  var FORMS = window.DOCUHUB_FORMS || [];

  /* ============================================================
     1. 가이드 데이터
     ============================================================ */
  var GUIDES = [
    /* ---------------------------------------------------------- */
    {
      id: 'corp-move',
      emoji: '🏢',
      title: '법인 본점 이전',
      tagline: '사무실을 옮겼다면 — 정관 확인 → 결의 → 등록면허세 → 등기 → 사업자등록 정정',
      keywords: ['본점이전', '본점', '사무소이전', '주소이전', '이전등기', '관내이전', '관외이전', '회사주소', '법인주소', '본점 이전'],
      facts: [
        { k: '등기 기한', v: '실제 이전일부터 2주' },
        { k: '세금', v: '112,500원(+지방교육세 22,500원)' },
        { k: '수수료', v: '전자 2,000~20,000원' },
        { k: '난이도', v: '보통 · 하루면 끝' }
      ],
      intro: '본점 이전은 “같은 등기소 관할 안”인지 “다른 관할”인지에 따라 준비물과 세금이 갈립니다. 관내는 이사회 결의(또는 대표이사 결정)만으로 되고, 관외는 정관을 고치는 주주총회 특별결의가 필요합니다.',
      prepTitle: '준비물 — 이 것부터 챙기세요',
      prepNote: '정관에 본점을 어디까지 적어 두었는지가 첫 갈림길입니다. 정관에 “서울특별시”처럼 시·도까지만 적혀 있고 같은 시 안에서 옮기면 정관 변경 없이 이사회 결의만 하면 됩니다. 지번·층·호수까지 적혀 있거나 다른 시·군·구로 옮기면 정관 변경(주주총회)입니다.',
      prep: [
        {
          method: '공통 (먼저 확인)',
          icon: 'fa-folder-open',
          items: [
            { n: '법인등기사항증명서', d: '인터넷등기소에서 1,400원에 발급. 상호·본점·임원·자본금 확인용' },
            { n: '정관 사본', d: '본점 조항 확인. 제출용은 “원본대조필” 도장 + 법인인감 날인 + 간인' },
            { n: '주주명부', d: '주주총회를 열 때 필요. 서식왕 「주주명부(지분율 자동계산)」 사용' },
            { n: '새 사무실 임대차계약서', d: '본점 주소·사용권원 확인용' }
          ]
        },
        {
          method: '관내 이전 (같은 등기소 관할 · 정관 범위 안)',
          icon: 'fa-house',
          items: [
            { n: '이사회 의사록 또는 본점이전 결정서', d: '새 주소와 이전일을 확정. 이사 1~2인 소규모 회사는 대표이사 결정서로 갈음' },
            { n: '등록면허세·지방교육세 납부 영수필확인서', d: '위택스에서 신고·납부 후 출력 (합계 135,000원)' },
            { n: '본점이전 등기 신청서', d: '서식왕 「주식회사 본점이전 등기 신청서(같은 등기관할)」 — 예규 양식 66의1' }
          ]
        },
        {
          method: '관외 이전 (다른 등기소 관할 · 정관 변경)',
          icon: 'fa-truck-fast',
          items: [
            { n: '주주총회 의사록 (공증)', d: '정관 변경 특별결의 — 출석주주 의결권 3분의 2 이상 + 발행주식 총수 3분의 1 이상' },
            { n: '이사회 의사록 (공증)', d: '구체적인 새 주소·이전일 결정. 소규모 회사는 공증이 면제되는 경우가 있으니 등기 전 등기소에 확인' },
            { n: '변경 전·후 정관', d: '변경된 본점 조항이 반영된 정관' },
            { n: '등록면허세·지방교육세 납부 영수필확인서', d: '새 본점 소재지 시·군·구에 신고·납부' },
            { n: '본점이전 등기 신청서(타관할)', d: '서식왕 「주식회사 본점이전 등기 신청서(다른 등기관할)」 — 예규 양식 66의2' }
          ]
        },
        {
          method: '방문(서면) 신청일 때만',
          icon: 'fa-building-columns',
          items: [
            { n: '법인인감 도장', d: '신청서에 날인 — 등기소에 신고한 인감' },
            { n: '법인인감증명서', d: '말소되지 않은 유효한 것. 서면 신청 시 첨부' },
            { n: '대표자 신분증', d: '등기소 창구 제출' },
            { n: '위임장 + 대리인 신분증', d: '대표자가 아닌 사람이 가는 경우 (법인인감 날인)' }
          ]
        },
        {
          method: '전자신청(인터넷등기소)일 때만',
          icon: 'fa-laptop',
          items: [
            { n: '법인 전자증명서', d: '인감증명서를 갈음. 발급수수료는 면제(수수료규칙 제5조의8)' },
            { n: '대표자 공동인증서·금융인증서', d: '신청 권한 확인용' },
            { n: '첨부서면 전자파일', d: '의사록·정관·영수필확인서를 PDF로 올림. 종이 원본은 보관' }
          ]
        }
      ],
      steps: [
        {
          t: '정관의 본점 조항 확인',
          what: '정관에 본점을 “시·도”까지만 적었는지, 상세주소까지 적었는지 봅니다. 같은 시·군·구 안 이전이면 정관 변경 없이 진행할 수 있습니다.',
          where: { name: '내 정관 · 법인등기사항증명서', url: 'https://www.iros.go.kr' },
          deadline: '이전 전',
          cost: '0원',
          forms: [],
          tip: '정관에 상세주소가 적혀 있으면 같은 건물 다른 층으로 옮겨도 정관 변경이 필요합니다. 앞으로를 위해 “본점은 ○○시에 둔다”로 고쳐 두면 다음 이전이 쉬워집니다.'
        },
        {
          t: '주주총회 특별결의로 정관 변경 (관외일 때)',
          what: '출석주주 의결권의 3분의 2 이상, 발행주식 총수의 3분의 1 이상 찬성으로 정관을 고칩니다. 의사록에는 경과요령과 결과를 적고 의장·출석이사가 기명날인합니다.',
          where: { name: '회사 내부 (총회)', url: '' },
          deadline: '이전 전',
          cost: '공증료 별도',
          forms: ['civil-shareholders-meeting-notice', 'civil-shareholders-meeting-minutes'],
          tip: '등기소에 내는 의사록은 공증인의 인증을 받아야 합니다(소규모 회사 예외는 등기소 확인).'
        },
        {
          t: '이사회 결의(또는 대표이사 결정)로 새 주소·이전일 확정',
          what: '관내 이전이면 여기서 끝입니다. 이사회 의사록이나 본점이전 결정서에 새 주소와 이전 연월일을 적습니다.',
          where: { name: '회사 내부', url: '' },
          deadline: '이전 전',
          cost: '0원',
          forms: ['civil-board-minutes'],
          tip: '이사 1~2인 소규모 회사는 이사회가 없으므로 존재하지 않는 이사회 의사록을 만들지 말고 대표이사 결정서를 씁니다.'
        },
        {
          t: '등록면허세·지방교육세 신고·납부',
          what: '등기 신청 전에 새 본점 소재지 시·군·구에 신고·납부하고 영수필확인서를 받습니다. 본점 이전은 정액 112,500원 + 지방교육세 20%(22,500원)입니다.',
          where: { name: '위택스', url: 'https://www.wetax.go.kr' },
          deadline: '등기 신청 전',
          cost: '135,000원 (대도시로 전입하면 자본금의 1.2%×3배 기준)',
          forms: ['law-18191309', 'law-18502531'],
          tip: '대도시 밖에서 과밀억제권역으로 전입하면 “법인 설립”으로 보아 자본금의 0.4%×3배(최저 337,500원)가 됩니다. 중과 제외 업종이면 달라지니 납부 전 시·군·구 세무과에 확인하세요.'
        },
        {
          t: '본점이전 등기 신청 (이전일부터 2주)',
          what: '인터넷등기소 전자신청 또는 등기소 방문. 관할이 바뀌어도 종전·새 관할 등기소 중 한 곳에 한 번만 냅니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '실제 이전일부터 2주일 내 (상법 제182조①)',
          cost: '전자 2,000원(관내) / 20,000원(관외) · 서면 7,000원 / 35,000원',
          forms: ['adm-2957615', 'adm-2957617'],
          tip: '기한을 넘기면 500만원 이하 과태료(상법 제635조①1호). 합명·합자·유한·유한책임회사와 사단·재단법인은 각각 다른 양식을 씁니다.'
        },
        {
          t: '등기 완료 확인',
          what: '등기사항증명서를 떼어 새 본점이 제대로 올라갔는지 확인합니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '처리 후 바로',
          cost: '1,400원 (인터넷 발급)',
          forms: []
        },
        {
          t: '사업자등록 정정 신고',
          what: '등록사항이 바뀌면 지체 없이 신고합니다. 홈택스 “신청·제출 → 사업자등록 정정” 또는 세무서.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '변경 후 지체 없이 (부가가치세법 제8조⑧)',
          cost: '0원',
          forms: ['biz-fix'],
          tip: '법인명의 임대차계약서 사본과 새 주소가 반영된 법인등기사항증명서를 함께 올리면 한 번에 끝납니다.'
        },
        {
          t: '함께 바꿀 것 점검',
          what: '법인인감카드·전자증명서, 4대보험 사업장 정보, 은행·카드사·거래처 주소, 각종 인허가(해당 시)를 새 주소로 바꿉니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '전입 후 2주 안에 몰아서',
          cost: '0원',
          forms: []
        }
      ],
      calc: 'corp',
      sources: [
        { t: '지방세법 제28조(세율) — 법인 등기 세율·대도시 3배 중과', u: 'https://www.law.go.kr/법령/지방세법/제28조' },
        { t: '지방세법 제151조 — 지방교육세(등록면허세의 20%)', u: 'https://www.law.go.kr/법령/지방세법/제151조' },
        { t: '상법 제182조 — 본점 이전 등기 2주', u: 'https://www.law.go.kr/법령/상법/제182조' },
        { t: '상법 제635조 — 등기 해태 500만원 이하 과태료', u: 'https://www.law.go.kr/법령/상법/제635조' },
        { t: '등기사항증명서 등 수수료규칙 제5조의3·제5조의5 — 등기신청수수료', u: 'https://www.law.go.kr/법령/등기사항증명서등수수료규칙' },
        { t: '부가가치세법 제8조⑧ — 등록사항 변경 신고', u: 'https://www.law.go.kr/법령/부가가치세법/제8조' }
      ]
    },

    /* ---------------------------------------------------------- */
    {
      id: 'ceo-change',
      emoji: '🖊️',
      title: '대표이사 변경',
      tagline: '선임 결의 → 사임서·취임승낙서 → 변경등기 2주 → 인감·사업자등록 정리',
      keywords: ['대표이사', '대표이사변경', '대표변경', '임원변경', '이사변경', '감사변경', '대표이사 변경'],
      facts: [
        { k: '등기 기한', v: '취임일부터 2주' },
        { k: '세금', v: '40,200원(+지방교육세 8,040원)' },
        { k: '수수료', v: '전자 2,000원' },
        { k: '난이도', v: '쉬움' }
      ],
      intro: '대표이사가 바뀌면 2주 안에 변경등기를 해야 합니다. 임원 변경은 금액과 상관없는 정액 세금(건당 40,200원)이라 자본금이 커도 부담이 적습니다.',
      prepTitle: '준비물 — 등기소에 낼 서류',
      prepNote: '등기예규 양식 제72-1호(대표이사 변경)에 적힌 첨부서면이 기준입니다. 사임서·취임승낙서에는 본인 인감을 날인하고 인감증명서(3개월 이내)를 붙입니다.',
      prep: [
        {
          method: '공통',
          icon: 'fa-file-signature',
          items: [
            { n: '주주총회 의사록 또는 이사회 의사록 (공증)', d: '선임·해임 결의. 정관이 정한 기관에서 결의' },
            { n: '사임서 + 인감증명서', d: '물러나는 대표이사 본인 인감 날인. 인감증명서는 본인서명사실확인서로 갈음 가능' },
            { n: '취임승낙서 + 인감증명서', d: '새 대표이사 본인 인감 날인 + 증명서' },
            { n: '주민등록등(초)본', d: '새로 선임한 임원의 주소·주민번호 확인' },
            { n: '인감신고서', d: '취임하는 대표이사의 법인인감 신고' },
            { n: '정관', d: '임원 수·임기 등이 걸린 경우에만' },
            { n: '등록면허세·수수료 영수필확인서', d: '합계 48,240원 + 수수료' }
          ]
        },
        {
          method: '방문(서면)일 때만',
          icon: 'fa-building-columns',
          items: [
            { n: '법인인감 도장', d: '신청서 날인' },
            { n: '법인인감증명서', d: '서면 신청 시 첨부' },
            { n: '신분증', d: '대표자 또는 대리인' },
            { n: '위임장', d: '대리인이 신청할 때 (법인인감 날인)' }
          ]
        },
        {
          method: '전자신청일 때만',
          icon: 'fa-laptop',
          items: [
            { n: '법인 전자증명서', d: '인감증명서를 갈음 (발급수수료 면제)' },
            { n: '대표자 공동인증서', d: '신청 권한 확인' },
            { n: '전자본인서명확인서 발급증', d: '새 대표이사 인감증명서 대신 쓸 수 있음' }
          ]
        }
      ],
      steps: [
        {
          t: '선임·해임 결의',
          what: '정관이 정한 기관(주주총회 또는 이사회)에서 새 대표이사를 선임하고, 물러나는 사람은 사임서를 냅니다. 의사록을 작성합니다.',
          where: { name: '회사 내부', url: '' },
          deadline: '취임 전',
          cost: '공증료 별도',
          forms: ['civil-shareholders-meeting-minutes', 'civil-board-minutes'],
          tip: '등기소에 내는 의사록은 공증이 필요합니다.'
        },
        {
          t: '사임서·취임승낙서와 인감증명서 준비',
          what: '두 서류 모두 본인 인감을 날인하고, 인감증명서(발급 3개월 이내)를 붙입니다.',
          where: { name: '정부24 · 주민센터', url: 'https://www.gov.kr' },
          deadline: '등기 신청 전',
          cost: '인감증명서 1통 1,600원',
          forms: ['civil-director-acceptance'],
          tip: '사임서는 법정 서식이 없어 회사 양식으로 씁니다. 서식왕 「임원 취임승낙서」를 사임서 형태로 고쳐 써도 됩니다.'
        },
        {
          t: '등록면허세·지방교육세 납부',
          what: '임원 변경은 “그 밖의 등기”로 건당 40,200원, 지방교육세 8,040원입니다. 대도시 3배 중과는 적용되지 않습니다.',
          where: { name: '위택스', url: 'https://www.wetax.go.kr' },
          deadline: '등기 신청 전',
          cost: '48,240원',
          forms: ['law-18191309'],
          tip: '지방세법 제28조④ — 3배 중과는 임원·상호·목적 변경 같은 “그 밖의 등기”에 적용하지 않습니다.'
        },
        {
          t: '변경등기 신청 (취임일부터 2주)',
          what: '인터넷등기소 전자신청 또는 등기소 방문. 신청서에 퇴임·취임 인적사항과 연월일을 적습니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '취임일부터 2주일 내 (상법 제183조·제317조④)',
          cost: '전자 2,000원 · 서면 7,000원',
          forms: ['adm-2957629'],
          tip: '기한을 넘기면 500만원 이하 과태료.'
        },
        {
          t: '등기사항증명서로 확인',
          what: '새 대표이사가 등기부에 올라갔는지 확인합니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '처리 후',
          cost: '1,400원',
          forms: []
        },
        {
          t: '사업자등록 정정 신고',
          what: '법인 대표자가 바뀌면 사업자등록도 정정합니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '변경 후 지체 없이',
          cost: '0원',
          forms: ['biz-fix'],
          tip: '법인등기사항증명서와 새 대표자 신분증을 준비합니다.'
        },
        {
          t: '인감·4대보험·금융 정리',
          what: '법인인감카드·전자증명서 재발급, 4대보험 사업장 대표자 정보 변경, 은행·카드사·공인인증 변경을 처리합니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '등기 직후',
          cost: '0원',
          forms: []
        }
      ],
      calc: 'corp',
      sources: [
        { t: '상법 제183조 — 변경등기 2주', u: 'https://www.law.go.kr/법령/상법/제183조' },
        { t: '상법 제317조④ — 주식회사에 제181~183조 준용', u: 'https://www.law.go.kr/법령/상법/제317조' },
        { t: '지방세법 제28조 제1항 제6호 바목 — 그 밖의 등기 40,200원', u: 'https://www.law.go.kr/법령/지방세법/제28조' },
        { t: '지방세법 제28조 제4항 — 그 밖의 등기는 중과 제외', u: 'https://www.law.go.kr/법령/지방세법/제28조' },
        { t: '등기사항증명서 등 수수료규칙 제5조의3②·제5조의5⑥ — 7,000원 / 전자 2,000원', u: 'https://www.law.go.kr/법령/등기사항증명서등수수료규칙' }
      ]
    },

    /* ---------------------------------------------------------- */
    {
      id: 'corp-found',
      emoji: '🌱',
      title: '법인 설립',
      tagline: '정관 → 발기인 총회·주식인수 → 자본금 납입 → 설립등기 → 사업자등록 → 4대보험',
      keywords: ['법인설립', '법인 설립', '주식회사', '설립등기', '정관', '법인만들기', '회사설립', '법인 설립'],
      facts: [
        { k: '등기 기한', v: '절차 끝난 날부터 2주' },
        { k: '세금', v: '자본금×0.4% (최저 112,500원)' },
        { k: '수수료', v: '전자 20,000원' },
        { k: '난이도', v: '보통' }
      ],
      intro: '자본금 1억원이면 등록면허세 40만원 + 지방교육세 8만원입니다. 서울 등 과밀억제권역에서 설립하면 세 배가 되니, 본점을 어디에 둘지가 세금을 크게 가릅니다.',
      prepTitle: '준비물 — 설립등기 첨부서면',
      prepNote: '등기예규 양식 제65-1호(발기설립)의 첨부서면이 기준입니다. 자본금 10억원 미만 소규모 발기설립은 정관·의사록 공증과 은행의 납입금보관증명서가 간소화됩니다(잔고증명서로 대체).',
      prep: [
        {
          method: '공통 (정관·주식)',
          icon: 'fa-scroll',
          items: [
            { n: '정관', d: '서식왕 「주식회사 기본정관」 등 6종 중 골라 수정. 자본금 10억 이상이면 공증 필요' },
            { n: '주식인수증', d: '발기인이 인수한 주식 수를 증명' },
            { n: '주식발행사항동의서', d: '주식 종류·수, 액면 초과 발행 시 그 수와 금액' },
            { n: '발기인 총회 의사록', d: '임원 선임·설립 경과. 자본금 10억 이상이면 공증' },
            { n: '주금납입보관증명서 또는 잔고증명서', d: '은행 발급. 소규모 발기설립은 잔고증명서로 대체 가능' },
            { n: '주주명부', d: '서식왕 「주주명부(지분율 자동계산)」' }
          ]
        },
        {
          method: '공통 (임원·신원)',
          icon: 'fa-id-card',
          items: [
            { n: '취임승낙서 + 인감증명서', d: '이사·감사·대표이사 전원' },
            { n: '주민등록표등(초)본', d: '임원의 주소·주민번호 확인' },
            { n: '인감신고서', d: '대표이사 법인인감 신고' },
            { n: '이사회 의사록', d: '대표이사 선정·본점 상세주소 결정 시 (자본금 10억 미만은 공증 면제)' }
          ]
        },
        {
          method: '세금·수수료',
          icon: 'fa-receipt',
          items: [
            { n: '등록면허세·지방교육세 영수필확인서', d: '자본금×0.4% + 20% (최저 112,500 + 22,500원)' },
            { n: '등기신청수수료 영수필확인서', d: '전자 20,000원 · 서면 35,000원' }
          ]
        },
        {
          method: '방문(서면)일 때만',
          icon: 'fa-building-columns',
          items: [
            { n: '법인인감 도장 + 신분증', d: '신청서 날인·창구 확인' },
            { n: '위임장', d: '대리인이 신청할 때' }
          ]
        },
        {
          method: '전자신청일 때만',
          icon: 'fa-laptop',
          items: [
            { n: '공동인증서', d: '설립등기 전자신청용 (법인 전자증명서는 등기 완료 후 발급)' },
            { n: '첨부서면 전자파일', d: '정관·의사록·증명서를 PDF로' }
          ]
        }
      ],
      steps: [
        {
          t: '상호·목적·자본금 정하고 상호 확인',
          what: '같은 등기소 관할에 같은 상호가 있는지 인터넷등기소에서 확인합니다. 먼저 잡아 두려면 상호가등기를 할 수 있습니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '설립 전',
          cost: '조회 무료 · 상호가등기 40,200원+',
          forms: ['adm-2957463']
        },
        {
          t: '정관 작성',
          what: '기본정관을 받아 상호·목적·본점·자본금·주식 수·임원을 채웁니다. 발기인이 정관을 작성해 인증을 받습니다(소규모 발기설립은 공증 면제).',
          where: { name: '온라인법인설립시스템 기본정관', url: 'https://www.startbiz.go.kr' },
          deadline: '설립 전',
          cost: '0원 (공증 시 별도)',
          forms: ['startbiz-jusik', 'startbiz-uhan', 'startbiz-habmyeong', 'startbiz-habja', 'startbiz-uhanch', 'civil-articles-of-incorporation'],
          tip: '회사 형태(주식·유한·합명·합자·유한책임)에 따라 기본정관이 다릅니다. 처음이면 주식회사가 가장 무난합니다.'
        },
        {
          t: '주식 인수와 발기인 총회',
          what: '발기인이 주식을 인수하고(주식인수증), 임원을 선임하는 발기인 총회를 엽니다.',
          where: { name: '회사 내부', url: '' },
          deadline: '설립 전',
          cost: '0원',
          forms: ['civil-share-acceptance', 'civil-promoters-meeting-minutes', 'civil-director-acceptance']
        },
        {
          t: '자본금 납입',
          what: '발기인이 자본금을 은행 계좌(설립 예정 법인 명의 또는 발기인 명의)에 납입하고 증명서를 받습니다.',
          where: { name: '은행', url: '' },
          deadline: '등기 전',
          cost: '잔고증명서 수수료 은행별',
          forms: [],
          tip: '법인 설립 전에는 법인 명의 계좌가 없으므로, 은행에 “법인 설립 자금”이라고 밝히고 잔고증명서를 받는 방식이 일반적입니다.'
        },
        {
          t: '설립등기 신청 (절차 끝난 날부터 2주)',
          what: '인터넷등기소 전자신청 또는 등기소 방문. 등록면허세를 먼저 납부하고 영수필확인서를 첨부합니다.',
          where: { name: '인터넷등기소', url: 'https://www.iros.go.kr' },
          deadline: '발기설립은 조사·보고 종료일부터, 모집설립은 창립총회 종결일부터 2주일 내 (상법 제317조①)',
          cost: '자본금×0.4% + 지방교육세 20% + 수수료 20,000원(전자)',
          forms: ['adm-2957611', 'adm-2957613'],
          tip: '과밀억제권역에서 설립하면 등록면허세가 3배(자본금의 1.2%)입니다. 산업단지나 중과 제외 업종은 다릅니다.'
        },
        {
          t: '법인설립신고 및 사업자등록',
          what: '설립등기가 끝나면 법인설립신고와 사업자등록을 함께 신청합니다. 홈택스 또는 세무서.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '사업 개시일부터 20일 이내 (개시 전에도 신청 가능 · 부가가치세법 제8조①)',
          cost: '0원',
          forms: ['law-18410845', 'biz-reg'],
          tip: '법인명의 임대차계약서 사본, 주주(출자자)명세서, 법인등기사항증명서, 정관을 준비합니다.'
        },
        {
          t: '4대보험 사업장 성립신고',
          what: '직원을 두면 사업장 성립신고를 합니다. 고용·산재는 14일, 건강보험은 14일, 국민연금은 다음 달 15일까지입니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '고용·산재 14일 / 건강보험 14일 / 국민연금 다음 달 15일',
          cost: '보험료는 매월 부과',
          forms: ['law-18275193', 'four-insure-in']
        },
        {
          t: '법인 통장·인감카드 만들기',
          what: '법인 통장, 법인카드, 법인인감카드(전자증명서)를 만들고 비밀번호를 안전하게 보관합니다.',
          where: { name: '거래 은행 · 인터넷등기소', url: '' },
          deadline: '설립 직후',
          cost: '은행별',
          forms: ['civil-corporate-seal-report']
        }
      ],
      calc: 'corp',
      sources: [
        { t: '상법 제317조① — 설립등기 2주', u: 'https://www.law.go.kr/법령/상법/제317조' },
        { t: '지방세법 제28조 제1항 제6호 가목 — 설립 1천분의 4, 최저 112,500원', u: 'https://www.law.go.kr/법령/지방세법/제28조' },
        { t: '지방세법 제28조 제2항 — 과밀억제권역 3배', u: 'https://www.law.go.kr/법령/지방세법/제28조' },
        { t: '부가가치세법 제8조① — 사업 개시일부터 20일', u: 'https://www.law.go.kr/법령/부가가치세법/제8조' },
        { t: '4대사회보험 정보연계센터 — 사업장 성립신고 기한·서류', u: 'https://www.4insure.or.kr/pbiz/feii/joinTrgtIntroView.do' },
        { t: '국세청 — 사업자등록 신청 제출서류', u: 'https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=7778&mi=2444' }
      ]
    },

    /* ---------------------------------------------------------- */
    {
      id: 'sole-prop',
      emoji: '🧾',
      title: '개인사업자 신규 등록',
      tagline: '업종·상호 정하기 → 임대차계약서 → 사업자등록(20일 내) → 인허가 → 사업자등록증',
      keywords: ['사업자등록', '개인사업자', '사업자등록증', '개업', '창업', '사업자 신규', '개인사업자등록'],
      facts: [
        { k: '신고 기한', v: '사업 개시일부터 20일' },
        { k: '비용', v: '0원' },
        { k: '발급', v: '신청 후 2일 이내' },
        { k: '난이도', v: '매우 쉬움' }
      ],
      intro: '가게를 열거나 프리랜서로 일을 시작하면 사업 개시일부터 20일 안에 사업자등록을 합니다. 개시 전에 미리 해도 됩니다. 홈택스에서 10분이면 끝나고 비용은 없습니다.',
      prepTitle: '준비물 — 세무서·홈택스에 낼 것',
      prepNote: '국세청이 안내하는 개인사업자 제출서류입니다. 사업장을 임차했다면 임대차계약서 사본이 핵심입니다.',
      prep: [
        {
          method: '공통',
          icon: 'fa-id-card',
          items: [
            { n: '사업자등록신청서', d: '서식왕 「사업자등록 신청서」 — 부가세법 시행규칙 별지 4호' },
            { n: '본인 신분증', d: '대리인이 가면 위임장 + 대리인 신분증' },
            { n: '임대차계약서 사본', d: '사업장을 임차한 경우 (전대면 전대차계약서 + 전대동의서)' },
            { n: '인허가증 사본', d: '식당·미용실·학원·공인중개사·식품제조·운수업 등' },
            { n: '동업계약서', d: '공동사업자인 경우' },
            { n: '자금출처 명세서', d: '금지금 도소매·연료판매·재생용 재료 판매·과세유흥장소' }
          ]
        },
        {
          method: '홈택스로 낼 때만',
          icon: 'fa-laptop',
          items: [
            { n: '공동인증서(또는 간편인증)', d: '본인 인증' },
            { n: '서류 스캔·사진', d: '임대차계약서·인허가증을 파일로 올림' },
            { n: '연락처', d: '휴대전화·사업장·자택 전화 중 1개 필수' }
          ]
        },
        {
          method: '세무서 방문일 때',
          icon: 'fa-building-columns',
          items: [
            { n: '신청서 + 서류 원본', d: '민원봉사실 접수' },
            { n: '도장 또는 서명', d: '신청서에 자필 서명' }
          ]
        }
      ],
      steps: [
        {
          t: '업종·상호·사업장 정하기',
          what: '업태·업종(예: 음식점업/한식)과 상호, 사업장 주소를 정합니다. 인허가가 필요한 업종인지 먼저 확인합니다.',
          where: { name: '국세청 업종코드 · 정부24', url: 'https://www.gov.kr' },
          deadline: '개업 전',
          cost: '0원',
          forms: []
        },
        {
          t: '사업장 임대차계약서 확보',
          what: '사업장을 임차했다면 계약서 사본을 준비합니다. 상가건물이면 확정일자도 함께 받아 두면 좋습니다.',
          where: { name: '임대인 · 주민센터', url: '' },
          deadline: '개업 전',
          cost: '확정일자 수수료 소액',
          forms: []
        },
        {
          t: '사업자등록 신청 (20일 내)',
          what: '홈택스 “신청·제출 → 사업자등록 신청” 또는 가까운 세무서. 일반과세/간이과세를 고릅니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '사업 개시일부터 20일 이내 (개시 전 신청 가능 · 부가가치세법 제8조①)',
          cost: '0원',
          forms: ['biz-reg'],
          tip: '세금계산서를 발급해야 하거나 매출 1억400만원을 넘을 것 같으면 일반과세자가 맞습니다.'
        },
        {
          t: '사업자등록증 받기',
          what: '신청일로부터 2일 이내에 발급됩니다. 사업장 시설 확인이 필요하면 5일까지 연장될 수 있습니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '신청 후 2일',
          cost: '0원',
          forms: []
        },
        {
          t: '인허가 신고 (해당 업종)',
          what: '식당이면 영업신고, 미용실이면 미용업 신고처럼 업종별 인허가를 관할 구청에 냅니다.',
          where: { name: '정부24 · 관할 구청', url: 'https://www.gov.kr' },
          deadline: '영업 전',
          cost: '업종별',
          forms: []
        },
        {
          t: '직원을 두면 4대보험 신고',
          what: '직원을 고용하면 사업장 성립신고와 근로자 취득신고를 합니다. 다음 가이드(근로계약~4대보험)를 따라 하세요.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '성립 14일 / 취득 다음 달 15일(건강보험 14일)',
          cost: '보험료 매월',
          forms: ['law-18275193', 'four-insure-in'],
          tip: '직원 없이 혼자 하는 사업장도 사업주 본인은 건강보험 직장가입자가 됩니다. 공단에서 안내문이 옵니다.'
        }
      ],
      calc: 'none',
      sources: [
        { t: '부가가치세법 제8조① — 사업 개시일부터 20일', u: 'https://www.law.go.kr/법령/부가가치세법/제8조' },
        { t: '소득세법 제168조 — 사업자등록', u: 'https://www.law.go.kr/법령/소득세법/제168조' },
        { t: '국세청 — 사업자등록 신청 제출서류·발급 기한', u: 'https://www.nts.go.kr/nts/cm/cntnts/cntntsView.do?cntntsId=7778&mi=2444' },
        { t: '정부24 — 사업자등록신청(개인·법인) 안내', u: 'https://www.gov.kr/portal/service/serviceInfo/PTR000050466' }
      ]
    },

    /* ---------------------------------------------------------- */
    {
      id: 'biz-fix',
      emoji: '🔧',
      title: '사업자등록 정정',
      tagline: '상호·대표자·주소·업종이 바뀌면 → 정정신고서 → 홈택스 → 사업자등록증 재발급',
      keywords: ['사업자등록정정', '정정신고', '사업자등록 변경', '사업자 주소변경', '상호변경', '업종변경', '사업자등록 정정'],
      facts: [
        { k: '신고 기한', v: '변경 후 지체 없이' },
        { k: '비용', v: '0원' },
        { k: '창구', v: '홈택스 · 세무서' },
        { k: '난이도', v: '매우 쉬움' }
      ],
      intro: '사업자등록 내용이 바뀌면 지체 없이 정정 신고를 합니다. 홈택스에서 서류를 올리면 되고, 정정된 사업자등록증을 바로 출력할 수 있습니다.',
      prepTitle: '준비물',
      prepNote: '무엇이 바뀌었는지에 따라 붙이는 증빙이 달라집니다. 아래에서 해당하는 것만 챙기세요.',
      prep: [
        {
          method: '공통',
          icon: 'fa-file-lines',
          items: [
            { n: '사업자등록 정정신고서', d: '서식왕 「사업자등록 정정신고서」 — 부가세법 시행규칙 별지 11호' },
            { n: '사업자등록증', d: '기존 등록증' },
            { n: '신분증', d: '대표자 (대리인은 위임장 + 신분증)' }
          ]
        },
        {
          method: '바뀐 항목별 증빙',
          icon: 'fa-paperclip',
          items: [
            { n: '주소·사업장 변경', d: '새 임대차계약서 사본 (법인이면 법인등기사항증명서)' },
            { n: '대표자 변경', d: '법인등기사항증명서, 새 대표자 신분증' },
            { n: '상호 변경', d: '법인이면 등기사항증명서, 개인이면 상호 중복 확인' },
            { n: '업종 추가·변경', d: '인허가증 사본(해당 업종)' }
          ]
        },
        {
          method: '홈택스로 낼 때',
          icon: 'fa-laptop',
          items: [
            { n: '공동인증서', d: '본인 인증' },
            { n: '증빙 스캔본', d: 'PDF·사진 업로드' }
          ]
        }
      ],
      steps: [
        {
          t: '바뀐 항목 확인',
          what: '상호·대표자·주소·업종·사업장 중 무엇이 바뀌었는지 정리합니다. 법인 주소 이전이면 등기가 먼저입니다.',
          where: { name: '내 사업자등록증', url: '' },
          deadline: '변경 즉시',
          cost: '0원',
          forms: []
        },
        {
          t: '정정신고서 작성',
          what: '바뀐 칸만 채웁니다. 변경 전·후 내용을 함께 적습니다.',
          where: { name: '서식왕', url: '' },
          deadline: '변경 후 지체 없이',
          cost: '0원',
          forms: ['biz-fix']
        },
        {
          t: '홈택스 또는 세무서에 신고',
          what: '홈택스 “신청·제출 → 사업자등록 정정”에서 전송합니다. 전송은 근무시간(09:00~18:00)에 가능합니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '변경 후 지체 없이 (부가가치세법 제8조⑧)',
          cost: '0원',
          forms: [],
          tip: '접수 후 처리 완료 전에는 다시 전송할 수 없습니다. 처리 결과는 “민원신청 처리결과 조회”에서 확인합니다.'
        },
        {
          t: '정정된 사업자등록증 출력',
          what: '처리 완료 후 사업자등록증을 다시 출력해 보관합니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '처리 완료 후',
          cost: '0원',
          forms: []
        },
        {
          t: '함께 바꿀 곳 정리',
          what: '4대보험 사업장 정보, 은행·카드사 가맹점 정보, 인허가(영업신고), 거래처에 바뀐 내용을 알립니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '정정 직후',
          cost: '0원',
          forms: []
        }
      ],
      calc: 'none',
      sources: [
        { t: '부가가치세법 제8조⑧ — 등록사항 변경 시 지체 없이 신고', u: 'https://www.law.go.kr/법령/부가가치세법/제8조' },
        { t: '정부24 — 사업자등록 신청·정정 안내', u: 'https://www.gov.kr/portal/service/serviceInfo/PTR000050466' }
      ]
    },

    /* ---------------------------------------------------------- */
    {
      id: 'hire',
      emoji: '👥',
      title: '근로계약서 작성 ~ 4대보험 신고',
      tagline: '근로조건 확정 → 표준근로계약서 서면 교부 → 4대보험 취득신고 → 급여명세서',
      keywords: ['근로계약서', '근로계약', '직원채용', '알바', '아르바이트', '4대보험', '취득신고', '입사', '근로계약서 작성'],
      facts: [
        { k: '교부 의무', v: '서면으로 즉시' },
        { k: '4대보험', v: '다음 달 15일 (건강 14일)' },
        { k: '비용', v: '보험료 매월' },
        { k: '난이도', v: '쉬움' }
      ],
      intro: '직원을 뽑으면 근로계약서를 서면으로 주고(근로기준법 제17조), 4대보험 취득신고를 합니다. 신고 기한이 보험마다 달라 가장 짧은 건강보험 14일에 맞춰 한 번에 내는 것이 안전합니다.',
      prepTitle: '준비물',
      prepNote: '근로계약서 2부(회사·근로자 각 1부)와 4대보험 신고 정보를 미리 준비하면 하루에 끝납니다.',
      prep: [
        {
          method: '근로계약',
          icon: 'fa-handshake',
          items: [
            { n: '표준근로계약서 2부', d: '서식왕 「표준근로계약서(2025년 개정)」 — 고용노동부 배포' },
            { n: '근로자 신분증 사본', d: '성명·주민번호 확인' },
            { n: '급여 계좌 사본', d: '임금 지급 계좌' },
            { n: '회사 도장(법인인감)', d: '계약서 날인' }
          ]
        },
        {
          method: '4대보험 취득신고',
          icon: 'fa-shield-heart',
          items: [
            { n: '사업자등록증', d: '사업장 확인' },
            { n: '사업장 공동인증서', d: '4대보험 정보연계센터·EDI 로그인' },
            { n: '근로자 주민등록등본', d: '피부양자가 있으면 함께 제출' },
            { n: '보수월액(월 급여)', d: '국민연금·건강보험 보험료 기준' }
          ]
        },
        {
          method: '사업장 첫 직원이면 추가',
          icon: 'fa-store',
          items: [
            { n: '4대보험 사업장 성립신고', d: '고용·산재 14일, 건강보험 14일, 국민연금 다음 달 15일' },
            { n: '사업장 정보', d: '업종·사업장 주소·대표자' }
          ]
        }
      ],
      steps: [
        {
          t: '근로조건 확정',
          what: '임금(구성항목·계산·지급방법), 소정근로시간, 휴일, 연차 유급휴가를 정합니다. 이 넷은 반드시 서면에 적어야 합니다.',
          where: { name: '회사 내부', url: '' },
          deadline: '채용 전',
          cost: '0원',
          forms: []
        },
        {
          t: '표준근로계약서 작성·교부',
          what: '표준근로계약서를 채워 근로자에게 1부를 서면(전자문서 포함)으로 줍니다. 구두 계약만으로는 의무 위반입니다.',
          where: { name: '고용노동부 표준서식', url: 'https://www.moel.go.kr' },
          deadline: '계약 체결 즉시',
          cost: '0원',
          forms: ['labor-contract'],
          tip: '근로기준법 제17조② 위반은 500만원 이하 벌금(제114조①1호). 수습기간·근로시간·휴게시간을 빠뜨리지 마세요.'
        },
        {
          t: '4대보험 취득신고',
          what: '4대보험 정보연계센터에서 공통 서식으로 한 번에 신고합니다. 국민연금·고용·산재는 다음 달 15일, 건강보험은 취득일부터 14일입니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '건강보험 14일 / 국민연금·고용·산재 다음 달 15일',
          cost: '보험료 매월 부과',
          forms: ['four-insure-in', 'law-18479129'],
          tip: '사업장이 아직 성립 전이면 성립신고를 먼저 합니다. 6개월 이상 늦게 신고하면 근로계약서·급여대장 같은 입증서류가 필요합니다.'
        },
        {
          t: '취업규칙 정비 (상시 10명 이상)',
          what: '상시 10명 이상이면 취업규칙을 만들고 고용노동부에 신고합니다. 그 미만도 있으면 근로조건을 문서로 정해 두세요.',
          where: { name: '고용노동부', url: 'https://www.moel.go.kr' },
          deadline: '10명 이상이 되는 즉시',
          cost: '0원',
          forms: ['work-rules-standard']
        },
        {
          t: '급여 지급과 명세서 교부',
          what: '임금대장을 쓰고, 임금을 줄 때 구성항목·계산방법·공제내역을 적은 임금명세서를 서면으로 줍니다.',
          where: { name: '회사 내부', url: '' },
          deadline: '매월 임금 지급 시',
          cost: '0원',
          forms: ['civil-payroll-statement'],
          tip: '근로기준법 제48조② — 임금명세서 교부도 의무입니다.'
        },
        {
          t: '원천징수·신고',
          what: '매월 급여에서 소득세·지방소득세를 원천징수하고, 다음 달 10일까지 원천징수이행상황신고를 합니다.',
          where: { name: '홈택스', url: 'https://www.hometax.go.kr' },
          deadline: '지급한 달의 다음 달 10일',
          cost: '0원',
          forms: ['withholding-report', 'law-18161427']
        },
        {
          t: '퇴사할 때 상실신고',
          what: '직원이 그만두면 4대보험 자격상실 신고를 합니다. 이직확인서도 함께 낼 수 있습니다.',
          where: { name: '4대보험 정보연계센터', url: 'https://www.4insure.or.kr' },
          deadline: '상실일이 속한 달의 다음 달 15일 (건강보험 14일)',
          cost: '0원',
          forms: ['four-insure-out']
        }
      ],
      calc: 'none',
      sources: [
        { t: '근로기준법 제17조 — 근로조건 명시·서면 교부', u: 'https://www.law.go.kr/법령/근로기준법/제17조' },
        { t: '근로기준법 제114조 — 500만원 이하 벌금', u: 'https://www.law.go.kr/법령/근로기준법/제114조' },
        { t: '근로기준법 제48조 — 임금대장·임금명세서', u: 'https://www.law.go.kr/법령/근로기준법/제48조' },
        { t: '4대사회보험 정보연계센터 — 취득신고 기한·서류', u: 'https://www.4insure.or.kr/pbiz/feii/joinTrgtIntroView.do' },
        { t: '국민연금공단 — 취득·상실 신고 기한(다음 달 15일)', u: 'https://www.nps.or.kr/pnsinfo/ntpsklg/getOHAF0016M0.do' }
      ]
    }
  ];

  /* ============================================================
     1-b. 방문처 안내 · 서식 한 번에 받기(ZIP)
     ============================================================ */
  /* 단계마다 '어디로 가나요' — mode: visit(직접 방문) / online(방문 불필요) / internal(회사·집) / bank(은행) */
  var VISITS = {
    'corp-move': [
      { mode: 'internal', place: '내 정관 · 법인등기사항증명서', note: '등기사항증명서는 인터넷등기소에서 1,400원에 발급 — 방문하지 않아도 됩니다.' },
      { mode: 'internal', place: '회사 안 (주주총회)', note: '방문할 곳 없음. 의사록은 공증인이 있는 공증사무소에서 인증을 받습니다.' },
      { mode: 'internal', place: '회사 안 (이사회·대표이사 결정)', note: '방문할 곳 없음.' },
      { mode: 'online', place: '위택스 (지자체 세무과는 문의할 때만)', note: '방문 불필요 — 위택스에서 전자신고·납부하고 영수필확인서를 출력합니다.' },
      { mode: 'visit', place: '관할 등기소 (법원 등기국)', lookup: { n: '관할 등기소 찾기', u: 'https://data.iros.go.kr/rp/ro/openRgsOfficeInfrm.do' }, note: '법인 본점 소재지를 관할하는 등기소에 냅니다. 전자신청하면 방문 불필요 — 인터넷등기소에서. 서면으로 낼 때만 관할 등기소로 가세요.' },
      { mode: 'online', place: '인터넷등기소', note: '방문 불필요 — 인터넷등기소에서 열람·발급.' },
      { mode: 'online', place: '홈택스', lookup: { n: '관할 세무서 찾기', u: 'https://www.nts.go.kr/nts/taxSrch/taxSrchPage.do' }, note: '방문 불필요 — 홈택스에서 정정신고. 창구로 내려면 사업장 관할 세무서.' },
      { mode: 'online', place: '4대보험 정보연계센터 · 금융사', note: '방문 불필요 — 4대보험 정보연계센터와 각 은행·카드사 앱에서 주소를 바꿉니다.' }
    ],
    'ceo-change': [
      { mode: 'internal', place: '회사 안 (주주총회·이사회)', note: '방문할 곳 없음. 의사록 인증은 공증사무소.' },
      { mode: 'visit', place: '주민센터 (인감증명서)', note: '인감증명서는 주민센터 창구에서 발급합니다. 본인서명사실확인서로 갈음하면 정부24에서 온라인 발급도 됩니다.' },
      { mode: 'online', place: '위택스', note: '방문 불필요 — 위택스 전자납부.' },
      { mode: 'visit', place: '관할 등기소 (법원 등기국)', lookup: { n: '관할 등기소 찾기', u: 'https://data.iros.go.kr/rp/ro/openRgsOfficeInfrm.do' }, note: '전자신청하면 방문 불필요 — 인터넷등기소에서. 서면 신청은 관할 등기소로.' },
      { mode: 'online', place: '인터넷등기소', note: '방문 불필요.' },
      { mode: 'online', place: '홈택스', lookup: { n: '관할 세무서 찾기', u: 'https://www.nts.go.kr/nts/taxSrch/taxSrchPage.do' }, note: '방문 불필요 — 홈택스.' },
      { mode: 'visit', place: '거래 은행 (법인인감카드)', lookup: { n: '4대보험 정보연계센터', u: 'https://www.4insure.or.kr' }, note: '법인인감카드는 거래 은행에 가서 만들어야 합니다. 4대보험 신고는 정보연계센터에서 온라인.' }
    ],
    'corp-found': [
      { mode: 'online', place: '인터넷등기소', note: '방문 불필요 — 상호 중복 확인은 인터넷등기소에서.' },
      { mode: 'online', place: '온라인법인설립시스템', note: '방문 불필요 — 기본정관을 내려받아 작성.' },
      { mode: 'internal', place: '회사 안 (발기인 총회)', note: '방문할 곳 없음.' },
      { mode: 'bank', place: '거래 은행', note: '자본금을 넣고 잔액증명서를 받아야 해서 은행 창구에 한 번 갑니다(은행별 수수료).' },
      { mode: 'visit', place: '관할 등기소 (법원 등기국)', lookup: { n: '관할 등기소 찾기', u: 'https://data.iros.go.kr/rp/ro/openRgsOfficeInfrm.do' }, note: '본점 소재지 관할 등기소. 전자신청하면 방문 불필요.' },
      { mode: 'online', place: '홈택스 (또는 관할 세무서)', lookup: { n: '관할 세무서 찾기', u: 'https://www.nts.go.kr/nts/taxSrch/taxSrchPage.do' }, note: '방문 불필요 — 홈택스에서 법인설립신고·사업자등록. 창구 접수는 본점 관할 세무서.' },
      { mode: 'online', place: '4대보험 정보연계센터', lookup: { n: '근로복지공단 지사 찾기', u: 'https://www.comwel.or.kr' }, note: '방문 불필요 — 정보연계센터에서 한 번에 신고. 지사 상담이 필요하면 근로복지공단 지사로.' },
      { mode: 'bank', place: '거래 은행', note: '법인 통장·법인인감카드는 은행 창구에서.' }
    ],
    'sole-prop': [
      { mode: 'online', place: '정부24 · 국세청 업종코드', note: '방문 불필요 — 온라인에서 확인.' },
      { mode: 'visit', place: '임대인 · 주민센터(확정일자)', note: '계약서 원본과 신분증을 들고 주민센터에 가면 확정일자를 받습니다(600원).' },
      { mode: 'visit', place: '관할 세무서 (민원봉사실)', lookup: { n: '관할 세무서 찾기', u: 'https://www.nts.go.kr/nts/taxSrch/taxSrchPage.do' }, note: '방문 불필요 — 홈택스에서 신청. 창구로 내려면 사업장 관할 세무서 민원봉사실.' },
      { mode: 'online', place: '홈택스', note: '방문 불필요 — 등록증은 홈택스에서 출력.' },
      { mode: 'visit', place: '관할 구청·시청 (인허가)', lookup: { n: '정부24', u: 'https://www.gov.kr' }, note: '업종에 따라 구청·시청 위생과 등에 가야 합니다. 정부24에서 온라인 신청이 되는 인허가도 있습니다.' },
      { mode: 'online', place: '4대보험 정보연계센터', note: '방문 불필요 — 직원을 두면 정보연계센터에서 성립·취득 신고.' }
    ],
    'biz-fix': [
      { mode: 'internal', place: '내 사업자등록증', note: '방문할 곳 없음.' },
      { mode: 'internal', place: '서식왕 (정정신고서)', note: '방문할 곳 없음 — 서식왕에서 양식을 받아 작성.' },
      { mode: 'online', place: '홈택스 (또는 관할 세무서)', lookup: { n: '관할 세무서 찾기', u: 'https://www.nts.go.kr/nts/taxSrch/taxSrchPage.do' }, note: '방문 불필요 — 홈택스. 창구 접수는 사업장 관할 세무서.' },
      { mode: 'online', place: '홈택스', note: '방문 불필요.' },
      { mode: 'online', place: '4대보험 정보연계센터 · 금융사', note: '방문 불필요 — 온라인으로 정리.' }
    ],
    'hire': [
      { mode: 'internal', place: '회사 안', note: '방문할 곳 없음.' },
      { mode: 'internal', place: '회사 안 (고용노동부 표준서식 내려받기)', note: '방문할 곳 없음 — 표준서식은 고용노동부 누리집에서 내려받습니다.' },
      { mode: 'online', place: '4대보험 정보연계센터', lookup: { n: '근로복지공단 지사 찾기', u: 'https://www.comwel.or.kr' }, note: '방문 불필요 — 정보연계센터에서 한 번에 취득신고. 국민연금·건강보험 지사 상담은 각 공단 누리집에서 위치 확인.' },
      { mode: 'online', place: '고용노동부 (취업규칙 신고)', note: '방문 불필요 — 고용노동부 민원마당에서 온라인 신고. 관할 지청에 내도 됩니다.' },
      { mode: 'internal', place: '회사 안', note: '방문할 곳 없음.' },
      { mode: 'online', place: '홈택스', note: '방문 불필요 — 원천징수이행상황신고는 홈택스.' },
      { mode: 'online', place: '4대보험 정보연계센터', note: '방문 불필요 — 상실신고도 정보연계센터에서.' }
    ]
  };

  var MODE_LABEL = {
    visit: { t: '방문', cls: 'bg-[#fff1cf] text-[#8a5a00] border-[#ffd37a]', icon: 'fa-location-dot' },
    bank: { t: '은행 방문', cls: 'bg-[#eef4ff] text-[#1b4f9c] border-[#cfe0fb]', icon: 'fa-building-columns' },
    online: { t: '방문 불필요', cls: 'bg-[#e9f7f3] text-[#0b7a6e] border-[#a9e8dc]', icon: 'fa-laptop' },
    internal: { t: '회사·집에서', cls: 'bg-[#f4f1ea] text-[#6b5a45] border-[#e6ddcb]', icon: 'fa-house' }
  };

  function whereHtml(w, v) {
    if (!v) {
      if (!w || (!w.name && !w.url)) return '';
      return w.url
        ? '<a href="' + esc(w.url) + '" target="_blank" rel="noopener" class="inline-flex items-center gap-1 text-[11px] font-extrabold text-[#1b5fd0] underline-offset-2 hover:underline"><i class="fa-solid fa-arrow-up-right-from-square text-[9px]"></i>' + esc(w.name) + '</a>'
        : '<span class="text-[11px] font-bold text-[#8a7860]">' + esc(w.name) + '</span>';
    }
    var m = MODE_LABEL[v.mode] || MODE_LABEL.internal;
    var link = '';
    if (w && w.url) link += '<a href="' + esc(w.url) + '" target="_blank" rel="noopener" class="text-[10.5px] font-extrabold text-[#1b5fd0] underline-offset-2 hover:underline">' + esc(w.name || '바로가기') + '</a>';
    if (v.lookup) link += (link ? ' <span class="text-[#c0ac8a]">·</span> ' : '') + '<a href="' + esc(v.lookup.u) + '" target="_blank" rel="noopener" class="text-[10.5px] font-extrabold text-[#1b5fd0] underline-offset-2 hover:underline"><i class="fa-solid fa-magnifying-glass-location text-[9px]"></i> ' + esc(v.lookup.n) + '</a>';
    return '<div class="mt-1.5 rounded-xl border border-[#e8e2d5] bg-[#fbf9f4] px-2.5 py-1.5">' +
      '<span class="inline-flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[9.5px] font-black ' + m.cls + '"><i class="fa-solid ' + m.icon + ' text-[8.5px]"></i>' + m.t + '</span>' +
      '<span class="ml-1.5 text-[11px] font-extrabold text-[#3f3327]">' + esc(v.place) + '</span>' +
      (link ? '<div class="mt-0.5 leading-snug">' + link + '</div>' : '') +
      (v.note ? '<div class="mt-0.5 text-[10px] text-[#7a6448] leading-snug">' + esc(v.note) + '</div>' : '') +
      '</div>';
  }

  /* 가이드에서 실제로 가야 하는 곳 (방문·은행만) */
  function visitPlaces(g) {
    var out = [], seen = {};
    (VISITS[g.id] || []).forEach(function (v) {
      if (v.mode !== 'visit' && v.mode !== 'bank') return;
      var key = v.place + '|' + (v.lookup ? v.lookup.u : '');
      if (seen[key]) return;
      seen[key] = 1;
      out.push(v);
    });
    return out;
  }

  function bundleOf(g) { return (window.SEO_BUNDLES || {})[g.id] || null; }
  function mb(n) { return (n / 1048576).toFixed(1) + 'MB'; }

  function bundleButton(g, big) {
    var b = bundleOf(g);
    if (!b) return '';
    return '<a href="' + esc(b.file) + '" download class="inline-flex items-center gap-1.5 ' + (big ? 'w-full justify-center px-4 py-3' : 'px-3.5 py-2.5') + ' rounded-full bg-[#241c14] text-white ' + (big ? 'text-[13px]' : 'text-[12px]') + ' font-black active:scale-95 shadow-sm">' +
      '<i class="fa-solid fa-box-archive text-[11px]"></i>서식 한 번에 받기 (한글+PDF)</a>';
  }

  function bundleBox(g) {
    var b = bundleOf(g);
    if (!b) return '';
    var list = b.names.map(function (n) {
      return '<li class="flex items-start gap-1 text-[10.5px] text-[#5a4a35] leading-snug"><i class="fa-solid fa-file-lines text-[8.5px] text-[#d0a860] mt-1"></i><span class="min-w-0 break-all">' + esc(n.split('/').pop()) + '</span></li>';
    }).join('');
    return '<div class="mt-3 rounded-[20px] border-2 border-[#ffd37a] bg-[#fffdf6] p-3.5">' +
      '<p class="text-[13px] font-black text-[#241c14] flex items-center gap-1.5"><i class="fa-solid fa-box-archive text-[#e59b00]"></i>서식 한 번에 받기</p>' +
      '<p class="mt-1 text-[11px] text-[#7a6448] leading-snug">한글(HWP)·PDF <b class="text-[#241c14]">' + b.files + '개</b> · ' + mb(b.bytes) + ' · 출처 목록 동봉</p>' +
      '<div class="mt-2">' + bundleButton(g, true) + '</div>' +
      '<details class="mt-2"><summary class="text-[10.5px] font-extrabold text-[#8a5a00] cursor-pointer select-none">무엇이 들어 있나요?</summary><ul class="mt-1.5 space-y-0.5">' + list + '</ul></details>' +
      '<p class="mt-1.5 text-[10px] text-[#a6926f] leading-snug">공공 서식(법령·행정규칙 별지, 고용노동부, 온라인법인설립시스템)과 서식왕이 직접 만든 양식만 묶었습니다. PDF가 없는 서식은 목록에 그렇게 적었습니다.</p>' +
      '</div>';
  }

  function visitBox(g) {
    var places = visitPlaces(g);
    if (!places.length) return '';
    var rows = places.map(function (v) {
      var m = MODE_LABEL[v.mode] || MODE_LABEL.visit;
      return '<li class="flex items-start gap-1.5 py-1 border-b border-[#f1ece1] last:border-0">' +
        '<span class="shrink-0 mt-0.5 inline-flex items-center gap-0.5 rounded-full border px-1.5 py-0.5 text-[9px] font-black ' + m.cls + '">' + m.t + '</span>' +
        '<span class="min-w-0"><span class="block text-[11.5px] font-extrabold text-[#241c14] leading-snug">' + esc(v.place) + '</span>' +
        (v.lookup ? '<a href="' + esc(v.lookup.u) + '" target="_blank" rel="noopener" class="text-[10.5px] font-bold text-[#1b5fd0] underline-offset-2 hover:underline"><i class="fa-solid fa-magnifying-glass-location text-[8.5px]"></i> ' + esc(v.lookup.n) + '</a>' : '') +
        '</span></li>';
    }).join('');
    return '<div class="mt-3 rounded-[20px] border-2 border-[#e8e2d5] bg-[#fbf9f4] p-3.5">' +
      '<p class="text-[13px] font-black text-[#241c14] flex items-center gap-1.5"><i class="fa-solid fa-location-dot text-[#b3401c]"></i>가야 하는 곳</p>' +
      '<p class="mt-0.5 text-[10.5px] text-[#7a6448] leading-snug">지역에 따라 기관이 달라서, 주소를 적는 대신 <b>관할 찾기</b> 링크를 달았습니다.</p>' +
      '<ul class="mt-1.5">' + rows + '</ul></div>';
  }

  /* ============================================================
     2. 유틸
     ============================================================ */
  var $ = function (id) { return document.getElementById(id); };
  var won = function (n) { return Math.round(n).toLocaleString('ko-KR') + '원'; };
  var floor10 = function (n) { return Math.floor(n / 10) * 10; };
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function norm(s) {
    return String(s || '').toLowerCase().replace(/[\s\-_·.,()\[\]\/]/g, '');
  }
  function formById(id) {
    for (var i = 0; i < FORMS.length; i++) if (FORMS[i].id === id) return FORMS[i];
    return null;
  }

  /* 검색어 → 가이드 매칭 (긴 키워드 우선) */
  function matchGuide(q) {
    var nq = norm(q);
    if (!nq || nq.length < 2) return null;
    var best = null, bestLen = 0;
    GUIDES.forEach(function (g) {
      (g.keywords || []).forEach(function (k) {
        var nk = norm(k);
        if (nk.length < 2) return;
        if (nq.indexOf(nk) !== -1 && nk.length > bestLen) { best = g; bestLen = nk.length; }
      });
    });
    return best;
  }

  /* ============================================================
     3. 가이드 카드 (검색 결과 맨 위)
     ============================================================ */
  function guideCard(g, compact) {
    var steps = g.steps.slice(0, 3).map(function (s, i) {
      return '<li class="flex gap-2 items-start"><span class="shrink-0 w-5 h-5 rounded-lg bg-white/80 text-[#8a5a00] border border-[#ffd37a] text-[10.5px] font-black flex items-center justify-center mt-0.5">' + (i + 1) + '</span>' +
        '<span class="text-[12px] sm:text-[12.5px] text-[#4a3a25] leading-snug font-semibold">' + esc(s.t) + '</span></li>';
    }).join('');
    var facts = (g.facts || []).map(function (f) {
      return '<span class="inline-flex items-center gap-1 rounded-full bg-white/85 border border-[#ffd37a] px-2.5 py-1 text-[10.5px] font-extrabold text-[#7a4d00]">' +
        '<b class="text-[10px] text-[#b8791a] font-black">' + esc(f.k) + '</b>' + esc(f.v) + '</span>';
    }).join('');
    return '<div class="fade-in relative rounded-[24px] border-2 border-[#ffc94d] overflow-hidden" style="background:linear-gradient(180deg,#fff7e2 0%,#fffdf6 62%,#ffffff 100%)">' +
      '<div class="absolute inset-0 dotty pointer-events-none opacity-40" aria-hidden="true"></div>' +
      '<div class="relative p-4 sm:p-5">' +
        '<div class="flex items-start gap-3">' +
          '<div class="shrink-0 w-11 h-11 sm:w-12 sm:h-12 rounded-2xl bg-[#fff1cf] border-2 border-[#ffd37a] flex items-center justify-center text-xl">' + g.emoji + '</div>' +
          '<div class="min-w-0 flex-1">' +
            '<span class="inline-flex items-center gap-1 text-[10.5px] font-black text-[#b3401c]"><i class="fa-solid fa-route text-[10px]"></i> 혼자하기 가이드</span>' +
            '<h3 class="text-[17px] sm:text-[19px] font-black text-[#241c14] leading-tight mt-0.5">' + esc(g.title) + '</h3>' +
            '<p class="mt-1 text-[11.5px] sm:text-[12.5px] text-[#6b5a45] leading-snug">' + esc(g.tagline) + '</p>' +
          '</div>' +
        '</div>' +
        '<div class="mt-2.5 flex flex-wrap gap-1.5">' + facts + '</div>' +
        (compact ? '' : '<ol class="mt-3 space-y-1.5">' + steps + '</ol>' +
          '<p class="mt-2 text-[11px] text-[#8a7860] font-semibold">… 전체 ' + g.steps.length + '단계 · 준비물 ' + prepCount(g) + '개</p>') +
        '<div class="mt-3 flex flex-wrap gap-1.5">' +
          '<button type="button" data-guide-open="' + g.id + '" class="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full btn-coral text-[12.5px] font-black active:scale-95">' +
            '<i class="fa-solid fa-list-check text-[11px]"></i>단계별로 보기</button>' +
          '<button type="button" data-guide-prep="' + g.id + '" class="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-full bg-white border-2 border-[#ffe0a8] text-[#8a5a00] text-[12px] font-extrabold active:scale-95">' +
            '<i class="fa-solid fa-bag-shopping text-[11px]"></i>준비물만 보기</button>' +
          (g.calc === 'corp' ? '<button type="button" data-guide-calc="' + g.id + '" class="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-full bg-white border-2 border-[#ffd37a] text-[#7a4d00] text-[12px] font-extrabold active:scale-95">' +
            '<i class="fa-solid fa-calculator text-[11px]"></i>비용 계산기</button>' : '') +
          (bundleOf(g) ? bundleButton(g, false) : '') +
        '</div>' +
      '</div></div>';
  }
  function prepCount(g) {
    var n = 0;
    (g.prep || []).forEach(function (p) { n += p.items.length; });
    return n;
  }

  var topEl = null;
  function mountTop(q, count, cat) {
    if (!topEl) return;
    var g = (cat && cat !== '전체') ? null : matchGuide(q);
    if (!g) { topEl.innerHTML = ''; topEl.classList.add('hidden'); return; }
    topEl.innerHTML = guideCard(g, false);
    topEl.classList.remove('hidden');
    if (window.SEO_LAST_GUIDE !== g.id) {
      window.SEO_LAST_GUIDE = g.id;
    }
  }

  /* ============================================================
     4. 가이드 시트(모달)
     ============================================================ */
  function prepSection(g) {
    return (g.prep || []).map(function (p) {
      var rows = p.items.map(function (it) {
        return '<li class="flex gap-2 items-start py-1.5 border-b border-[#f6ecd8] last:border-0">' +
          '<i class="fa-solid fa-check text-[10px] text-[#12b8a6] mt-1.5 shrink-0"></i>' +
          '<span class="min-w-0"><span class="block text-[12.5px] font-black text-[#241c14] leading-snug">' + esc(it.n) + '</span>' +
          '<span class="block text-[11px] text-[#7a6448] leading-snug">' + esc(it.d) + '</span></span></li>';
      }).join('');
      return '<div class="rounded-2xl border-2 border-[#f2e3c8] bg-white p-3 mb-2">' +
        '<p class="text-[11.5px] font-black text-[#8a5a00] flex items-center gap-1.5"><i class="fa-solid ' + esc(p.icon || 'fa-list') + ' text-[10px] text-[#d0a860]"></i>' + esc(p.method) + '</p>' +
        '<ul class="mt-1">' + rows + '</ul></div>';
    }).join('');
  }

  function stepSection(g) {
    return g.steps.map(function (s, i) {
      var forms = (s.forms || []).map(function (id) {
        var f = formById(id);
        if (!f) return '';
        return '<button type="button" data-guide-form="' + esc(id) + '" class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-[#fff8ea] hover:bg-[#fff1cf] border-2 border-[#ffe0a8] text-[11px] font-extrabold text-[#7a5a1c] active:scale-95">' +
          '<i class="fa-solid fa-file-arrow-down text-[10px] text-[#e59b00]"></i>' + esc(f.name) + '</button>';
      }).join('');
      var where = whereHtml(s.where, (VISITS[g.id] || [])[i]);
      return '<div class="relative pl-9 pb-4 last:pb-1">' +
        '<span class="absolute left-0 top-0 w-6 h-6 rounded-full bg-[#ffb200] text-white text-[11px] font-black flex items-center justify-center">' + (i + 1) + '</span>' +
        (i < g.steps.length - 1 ? '<span class="absolute left-[11px] top-7 bottom-1 w-0.5 bg-[#ffe4b0]"></span>' : '') +
        '<p class="text-[13px] sm:text-[13.5px] font-black text-[#241c14] leading-snug">' + esc(s.t) + '</p>' +
        '<p class="mt-1 text-[11.5px] sm:text-[12px] text-[#5a4a35] leading-relaxed">' + esc(s.what) + '</p>' +
        '<div class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1">' +
          (s.deadline ? '<span class="inline-flex items-center gap-1 text-[10.5px] font-extrabold text-[#b3401c]"><i class="fa-solid fa-clock text-[9px]"></i>' + esc(s.deadline) + '</span>' : '') +
          (s.cost ? '<span class="inline-flex items-center gap-1 text-[10.5px] font-extrabold text-[#0b7a6e]"><i class="fa-solid fa-won-sign text-[9px]"></i>' + esc(s.cost) + '</span>' : '') +
        '</div>' +
        where +
        (s.tip ? '<p class="mt-1.5 rounded-xl bg-[#fff8ea] border border-[#ffe9c7] px-2.5 py-1.5 text-[10.5px] text-[#7a5a1c] leading-relaxed"><i class="fa-solid fa-lightbulb text-[#e59b00] mr-1"></i>' + esc(s.tip) + '</p>' : '') +
        (forms ? '<div class="mt-2 flex flex-wrap gap-1.5">' + forms + '</div>' : '') +
        '</div>';
    }).join('');
  }

  /* ---------- 계산기 ---------- */
  var CALC_TYPES = [
    { v: 'found', t: '영리법인 설립', needCap: true, daedo: true },
    { v: 'inc', t: '자본금 증자', needCap: true, daedo: true },
    { v: 'move-in', t: '본점 이전 · 같은 등기관할', needCap: false, daedo: false },
    { v: 'move-out', t: '본점 이전 · 다른 등기관할', needCap: true, daedo: true },
    { v: 'officer', t: '임원 변경(대표이사·이사·감사)', needCap: false, daedo: false },
    { v: 'branch', t: '지점·분사무소 설치', needCap: false, daedo: true }
  ];

  function calcHtml(g) {
    var opts = CALC_TYPES.map(function (t) {
      return '<option value="' + t.v + '">' + esc(t.t) + '</option>';
    }).join('');
    return '<div id="guide-calc" class="rounded-2xl border-2 border-[#ffd37a] bg-[#fffdf6] p-3.5">' +
      '<p class="text-[12.5px] font-black text-[#241c14] flex items-center gap-1.5"><i class="fa-solid fa-calculator text-[#e59b00]"></i>등록면허세·비용 계산기</p>' +
      '<p class="mt-0.5 text-[10.5px] text-[#8a7860] leading-snug">지방세법 제28조·제151조, 등기사항증명서 등 수수료규칙 기준. 참고용이니 납부 전 위택스에서 확인하세요.</p>' +
      '<div class="mt-2.5 space-y-2">' +
        '<label class="block"><span class="block text-[10.5px] font-black text-[#5a4a35] mb-1">등기 종류</span>' +
        '<select id="calc-type" class="w-full rounded-xl border-2 border-[#f0e3ca] focus:border-[#ffb200] outline-none px-3 py-2 text-[12.5px] font-bold text-[#241c14] bg-white">' + opts + '</select></label>' +
        '<label id="calc-cap-wrap" class="block"><span class="block text-[10.5px] font-black text-[#5a4a35] mb-1">자본금 (설립·증자 금액)</span>' +
        '<div class="flex items-center gap-1.5">' +
          '<input id="calc-cap" type="number" inputmode="numeric" min="0" step="1000000" value="100000000" class="flex-1 min-w-0 rounded-xl border-2 border-[#f0e3ca] focus:border-[#ffb200] outline-none px-3 py-2 text-[13px] font-bold text-[#241c14] bg-white" />' +
          '<span class="text-[11px] font-bold text-[#8a7860] shrink-0">원</span>' +
        '</div>' +
        '<div class="mt-1 flex flex-wrap gap-1" id="calc-quick">' +
          [10000000, 50000000, 100000000, 300000000].map(function (v) {
            return '<button type="button" data-cap="' + v + '" class="px-2 py-1 rounded-full bg-white border border-[#ffe0a8] text-[10.5px] font-extrabold text-[#7a5a1c]">' + (v / 100000000 >= 1 ? (v / 100000000) + '억' : (v / 10000000) + '천만') + '</button>';
          }).join('') +
        '</div></label>' +
        '<label id="calc-daedo-wrap" class="flex items-start gap-2 rounded-xl bg-white border-2 border-[#f0e3ca] px-3 py-2">' +
          '<input id="calc-daedo" type="checkbox" class="mt-0.5 w-4 h-4 accent-[#ffb200]" />' +
          '<span class="min-w-0"><span class="block text-[11.5px] font-black text-[#241c14]">수도권 과밀억제권역(대도시)</span>' +
          '<span class="block text-[10px] text-[#8a7860] leading-snug">서울 전역, 인천·경기 일부. 설립·증자·전입은 3배</span></span></label>' +
        '<div class="flex items-center gap-2">' +
          '<span class="text-[10.5px] font-black text-[#5a4a35]">신청 방법</span>' +
          '<label class="inline-flex items-center gap-1 text-[11px] font-bold text-[#5a4a35]"><input type="radio" name="calc-fee" value="e" checked class="w-3.5 h-3.5 accent-[#ffb200]" />전자(인터넷등기소)</label>' +
          '<label class="inline-flex items-center gap-1 text-[11px] font-bold text-[#5a4a35]"><input type="radio" name="calc-fee" value="p" class="w-3.5 h-3.5 accent-[#ffb200]" />방문(서면)</label>' +
        '</div>' +
      '</div>' +
      '<div id="calc-out" class="mt-3"></div>' +
    '</div>';
  }

  function runCalc() {
    var sel = $('calc-type'); if (!sel) return;
    var type = sel.value;
    var cap = Number(($('calc-cap') || {}).value || 0);
    if (!isFinite(cap) || cap < 0) cap = 0;
    var daedo = !!($('calc-daedo') && $('calc-daedo').checked);
    var feeMode = (document.querySelector('input[name="calc-fee"]:checked') || {}).value || 'e';

    var rows = [];
    var tax = 0, note = '';
    if (type === 'found' || type === 'inc') {
      tax = Math.max(Math.round(cap * 0.004), 112500);
      rows.push({ k: type === 'found' ? '등록면허세 (자본금×0.4%)' : '등록면허세 (증가액×0.4%)', v: tax, src: '지방세법 제28조①6호 가목' });
      if (cap * 0.004 < 112500) note = '계산액이 최저세액보다 적어 최저 112,500원을 적용했습니다.';
      if (daedo) {
        tax = tax * 3;
        rows[0].v = tax;
        rows[0].k += ' × 3배(과밀억제권역)';
        note = (note ? note + ' ' : '') + '과밀억제권역 3배 중과 — 중과 제외 업종·산업단지는 다릅니다.';
      }
    } else if (type === 'move-in') {
      tax = 112500;
      rows.push({ k: '등록면허세 (본점 이전·정액)', v: tax, src: '지방세법 제28조①6호 라목' });
    } else if (type === 'move-out') {
      if (daedo) {
        tax = Math.max(Math.round(cap * 0.004), 112500) * 3;
        rows.push({ k: '등록면허세 (대도시 전입 = 설립으로 보아 자본금×0.4%×3)', v: tax, src: '지방세법 제28조②2호' });
        note = '대도시 밖에서 과밀억제권역으로 전입하면 설립과 같은 세율의 3배를 적용합니다.';
      } else {
        tax = 112500;
        rows.push({ k: '등록면허세 (본점 이전·정액)', v: tax, src: '지방세법 제28조①6호 라목' });
      }
    } else if (type === 'officer') {
      tax = 40200;
      rows.push({ k: '등록면허세 (그 밖의 등기·정액)', v: tax, src: '지방세법 제28조①6호 바목' });
      note = '임원·상호·목적 변경에는 3배 중과가 없습니다(같은 조 제4항).';
    } else if (type === 'branch') {
      tax = daedo ? 120600 : 40200;
      rows.push({ k: '등록면허세 (지점·분사무소 설치)' + (daedo ? ' × 3배' : ''), v: tax, src: '지방세법 제28조①6호 마목·②' });
    }
    var edu = floor10(tax * 0.2);
    rows.push({ k: '지방교육세 (등록면허세의 20%)', v: edu, src: '지방세법 제151조①2호' });

    // 등기신청수수료: 제5조의3①(설립·관외 이전) 35,000 / ②(그 밖) 7,000, 전자 제5조의5⑤·⑥
    var big = (type === 'found' || type === 'inc' || type === 'move-out');
    var fee = feeMode === 'e' ? (big ? 20000 : 2000) : (big ? 35000 : 7000);
    rows.push({ k: '등기신청수수료 ' + (feeMode === 'e' ? '(전자신청)' : '(서면)'), v: fee, src: feeMode === 'e' ? '수수료규칙 제5조의5⑤·⑥' : '수수료규칙 제5조의3①·②' });
    var total = tax + edu + fee;

    var out = '<div class="rounded-xl bg-white border-2 border-[#ffe0a8] overflow-hidden">' +
      '<table class="w-full text-[11.5px]"><tbody>' + rows.map(function (r) {
        return '<tr class="border-b border-[#f8efdd] last:border-0">' +
          '<td class="px-2.5 py-2 align-top"><span class="block font-black text-[#241c14] leading-snug">' + esc(r.k) + '</span>' +
          '<span class="block text-[9.5px] text-[#a6926f] leading-snug mt-0.5">' + esc(r.src) + '</span></td>' +
          '<td class="px-2.5 py-2 text-right font-black text-[#241c14] whitespace-nowrap">' + won(r.v) + '</td></tr>';
      }).join('') +
      '<tr class="bg-[#fff7e2]"><td class="px-2.5 py-2.5 font-black text-[#7a4d00]">합계</td>' +
      '<td class="px-2.5 py-2.5 text-right font-black text-[#b3401c] text-[14px] whitespace-nowrap">' + won(total) + '</td></tr>' +
      '</tbody></table></div>' +
      '<p class="mt-1.5 text-[10.5px] text-[#b3401c] font-bold leading-snug"><i class="fa-solid fa-circle-exclamation mr-1"></i>참고용 — 정확한 금액은 위택스에서 확인하세요.</p>' +
      (note ? '<p class="mt-1 text-[10.5px] text-[#7a6448] leading-snug">· ' + esc(note) + '</p>' : '') +
      '<p class="mt-1 text-[10px] text-[#a6926f] leading-snug">· 10원 미만 단수는 버립니다. 감면(지방세특례제한법·조세특례제한법)과 지자체 조례 가감, 법무사 보수는 넣지 않았습니다.</p>';
    $('calc-out').innerHTML = out;

    var tw = CALC_TYPES.filter(function (t) { return t.v === type; })[0] || {};
    if ($('calc-cap-wrap')) $('calc-cap-wrap').style.display = (tw.needCap || (type === 'move-out' && daedo)) ? '' : 'none';
    if ($('calc-daedo-wrap')) $('calc-daedo-wrap').style.display = (tw.daedo || type === 'move-out') ? '' : 'none';
  }

  /* ---------- 시트 열기 ---------- */
  var lastFocus = null;
  function openSheet(g, mode) {
    var modal = $('guide-modal');
    if (!modal) return;
    lastFocus = document.activeElement;
    var html = '<div class="bg-white w-full sm:max-w-2xl rounded-t-[26px] sm:rounded-[26px] shadow-2xl border-2 border-[#ffd37a] max-h-[92vh] flex flex-col overflow-hidden">' +
      '<div class="px-4 sm:px-5 py-3.5 border-b border-[#ffe9c7] flex items-start justify-between gap-2 shrink-0 bg-[#fffdf8]">' +
        '<div class="min-w-0">' +
          '<span class="inline-flex items-center gap-1 text-[10px] font-black text-[#b3401c]"><i class="fa-solid fa-route text-[9px]"></i> 혼자하기 가이드</span>' +
          '<h3 class="text-[16px] sm:text-[18px] font-black text-[#241c14] leading-tight flex items-center gap-1.5"><span>' + g.emoji + '</span>' + esc(g.title) + '</h3>' +
        '</div>' +
        '<button type="button" data-guide-close="1" class="shrink-0 p-1.5 rounded-full text-[#a6926f] hover:text-[#5a4a35] hover:bg-[#fff3d9]" aria-label="닫기"><i class="fa-solid fa-xmark"></i></button>' +
      '</div>' +
      '<div class="p-4 sm:p-5 overflow-y-auto">' +
        '<p class="text-[12.5px] text-[#5a4a35] leading-relaxed">' + esc(g.intro) + '</p>' +
        '<div class="mt-2 flex flex-wrap gap-1.5">' + (g.facts || []).map(function (f) {
          return '<span class="inline-flex items-center gap-1 rounded-full bg-[#fff7e2] border border-[#ffd37a] px-2.5 py-1 text-[10.5px] font-extrabold text-[#7a4d00]"><b class="text-[10px] text-[#b8791a]">' + esc(f.k) + '</b>' + esc(f.v) + '</span>';
        }).join('') + '</div>' +

        '<div id="guide-prep" class="mt-4 rounded-[20px] border-2 border-[#a9e8dc] bg-[#f2fbf8] p-3.5">' +
          '<p class="text-[13px] font-black text-[#0b7a6e] flex items-center gap-1.5"><i class="fa-solid fa-bag-shopping"></i>' + esc(g.prepTitle || '준비물') + '</p>' +
          (g.prepNote ? '<p class="mt-1 text-[11px] text-[#3f6159] leading-relaxed">' + esc(g.prepNote) + '</p>' : '') +
          '<div class="mt-2.5">' + prepSection(g) + '</div>' +
        '</div>' +

        bundleBox(g) +
        visitBox(g) +

        '<div class="mt-4">' +
          '<p class="text-[13px] font-black text-[#241c14] flex items-center gap-1.5"><i class="fa-solid fa-list-ol text-[#e59b00]"></i>이 순서대로 하세요</p>' +
          '<div class="mt-2.5">' + stepSection(g) + '</div>' +
        '</div>' +

        (g.calc === 'corp' ? '<div class="mt-4">' + calcHtml(g) + '</div>' : '') +

        '<div class="mt-4 rounded-2xl border-2 border-[#f2e3c8] bg-[#fffdf8] p-3">' +
          '<p class="text-[11px] font-black text-[#5a4a35] flex items-center gap-1.5"><i class="fa-solid fa-scale-balanced text-[#d0a860]"></i>근거와 출처</p>' +
          '<ul class="mt-1 space-y-0.5">' + (g.sources || []).map(function (s) {
            return '<li><a href="' + esc(s.u) + '" target="_blank" rel="noopener" class="text-[10.5px] text-[#1b5fd0] font-bold underline-offset-2 hover:underline">' + esc(s.t) + '</a></li>';
          }).join('') + '</ul>' +
          '<p class="mt-2 text-[10px] text-[#a6926f] leading-snug">서식왕은 제출 대행을 하지 않습니다. 기관 안내는 바뀔 수 있으니 제출 전 최신 안내를 확인하세요. 이 가이드는 2026-12-14 법령 원문 기준입니다.</p>' +
        '</div>' +
      '</div>' +
      '<div class="px-4 sm:px-5 py-3 border-t border-[#ffe9c7] bg-[#fffdf8] shrink-0 flex gap-2">' +
        '<button type="button" data-guide-close="1" class="flex-1 py-2.5 rounded-full btn-gold text-xs font-black">확인</button>' +
      '</div></div>';
    modal.querySelector('[data-guide-body]').innerHTML = html;
    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    if (mode === 'prep') {
      setTimeout(function () {
        var el = modal.querySelector('#guide-prep') || modal.querySelector('[data-guide-body]');
        try { el.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) {}
      }, 30);
    } else if (mode === 'calc') {
      setTimeout(function () {
        var el = $('guide-calc');
        if (el) { try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) {} }
      }, 30);
    }
    if ($('calc-type')) { $('calc-type').addEventListener('change', runCalc); }
    if ($('calc-cap')) { $('calc-cap').addEventListener('input', runCalc); }
    if ($('calc-daedo')) { $('calc-daedo').addEventListener('change', runCalc); }
    Array.prototype.forEach.call(modal.querySelectorAll('input[name="calc-fee"]'), function (r) { r.addEventListener('change', runCalc); });
    Array.prototype.forEach.call(modal.querySelectorAll('[data-cap]'), function (b) {
      b.addEventListener('click', function () {
        if ($('calc-cap')) { $('calc-cap').value = b.getAttribute('data-cap'); runCalc(); }
      });
    });
    if (g.calc === 'corp') runCalc();
  }

  function closeSheet() {
    var modal = $('guide-modal');
    if (!modal) return;
    modal.classList.add('hidden');
    document.body.style.overflow = '';
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
  }

  function openGuide(id, mode) {
    var g = GUIDES.filter(function (x) { return x.id === id; })[0];
    if (!g) return;
    openSheet(g, mode || '');
    if (mode === 'calc') {
      setTimeout(function () { var c = $('calc-type'); if (c) c.focus(); }, 60);
    }
  }

  /* 서식 id → 검색 결과의 그 카드로 이동 */
  function gotoForm(id) {
    var f = formById(id);
    if (!f) return;
    closeSheet();
    if (typeof window.setQuery === 'function') {
      window.setQuery(f.name);
    } else {
      var inp = $('search-input');
      if (inp) { inp.value = f.name; inp.dispatchEvent(new Event('input')); }
    }
    setTimeout(function () {
      var el = $('form-' + id) || document.getElementById('form-' + id);
      if (!el) return;
      el.classList.add('is-shared');
      try { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { el.scrollIntoView(); }
      setTimeout(function () { el.classList.remove('is-shared'); }, 5000);
    }, 180);
  }

  /* 가이드 목록 (헤더 메뉴) */
  function openList() {
    var modal = $('guide-modal');
    if (!modal) return;
    lastFocus = document.activeElement;
    var rows = GUIDES.map(function (g) {
      return '<button type="button" data-guide-open="' + g.id + '" class="w-full text-left flex items-start gap-2.5 rounded-2xl border-2 border-[#f2e3c8] hover:border-[#ffd37a] hover:bg-[#fffdf6] p-3 transition active:scale-[.99]">' +
        '<span class="shrink-0 w-9 h-9 rounded-xl bg-[#fff1cf] border border-[#ffd37a] flex items-center justify-center text-base">' + g.emoji + '</span>' +
        '<span class="min-w-0 flex-1"><span class="block text-[12.5px] font-black text-[#241c14]">' + esc(g.title) + '</span>' +
        '<span class="block text-[10.5px] text-[#8a7860] leading-snug mt-0.5">' + esc(g.tagline) + '</span>' +
        '<span class="mt-1 inline-flex flex-wrap gap-1">' + (g.facts || []).slice(0, 2).map(function (f) {
          return '<span class="rounded-full bg-[#fff7e2] border border-[#ffe0a8] px-2 py-0.5 text-[9.5px] font-extrabold text-[#7a4d00]">' + esc(f.k) + ' ' + esc(f.v) + '</span>';
        }).join('') + '</span></span>' +
        '<i class="fa-solid fa-chevron-right text-[10px] text-[#c0ac8a] mt-2 shrink-0"></i></button>';
    }).join('');
    var html = '<div class="bg-white w-full sm:max-w-xl rounded-t-[26px] sm:rounded-[26px] shadow-2xl border-2 border-[#ffe0a8] max-h-[90vh] flex flex-col overflow-hidden">' +
      '<div class="px-4 sm:px-5 py-3.5 border-b border-[#ffe9c7] flex items-center justify-between shrink-0 bg-[#fffdf8]">' +
        '<h3 class="text-[14px] font-black text-[#241c14] flex items-center gap-1.5"><i class="fa-solid fa-route text-[#b8791a] text-xs"></i>혼자하기 가이드</h3>' +
        '<button type="button" data-guide-close="1" class="p-1.5 rounded-full text-[#a6926f] hover:text-[#5a4a35] hover:bg-[#fff3d9]" aria-label="닫기"><i class="fa-solid fa-xmark"></i></button>' +
      '</div>' +
      '<div class="p-4 sm:p-5 overflow-y-auto">' +
        '<p class="text-[11.5px] text-[#6b5a45] leading-relaxed">법인 본점 이전부터 직원 4대보험 신고까지 — <strong class="text-[#241c14]">준비물 → 순서 → 비용</strong>을 한 장에 정리했습니다. 단계마다 필요한 서식은 서식왕 색인으로 바로 연결됩니다.</p>' +
        '<div class="mt-3 space-y-2">' + rows + '</div>' +
        '<p class="mt-3 text-[10px] text-[#a6926f] leading-snug">2026-12-14 법령 원문(지방세법·상법·부가가치세법·근로기준법)과 인터넷등기소 양식·4대보험 정보연계센터·국세청 안내를 기준으로 만들었습니다. 참고용이며 제출 전 최신 안내를 확인하세요.</p>' +
      '</div></div>';
    modal.querySelector('[data-guide-body]').innerHTML = html;
    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
  }

  /* 검색창 아래 가이드 칩 */
  function renderChips() {
    var el = $('guide-chips');
    if (!el) return;
    el.innerHTML = GUIDES.map(function (g) {
      return '<button type="button" data-guide-open="' + g.id + '" class="shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 rounded-full bg-white border-2 border-[#ffe0a8] hover:border-[#ffb200] hover:bg-[#fff8ea] text-[11px] font-extrabold text-[#7a5a1c] transition active:scale-95">' +
        '<span>' + g.emoji + '</span>' + esc(g.title) + '</button>';
    }).join('');
  }

  /* ============================================================
     5. 이벤트 연결 / 초기화
     ============================================================ */
  function onClick(e) {
    var t = e.target;
    var el = t.closest ? t.closest('[data-guide-open],[data-guide-prep],[data-guide-calc],[data-guide-close],[data-guide-form],[data-guide-list]') : null;
    if (!el) return;
    if (el.hasAttribute('data-guide-close')) { e.preventDefault(); closeSheet(); return; }
    if (el.hasAttribute('data-guide-list')) { e.preventDefault(); openList(); return; }
    if (el.hasAttribute('data-guide-open')) { e.preventDefault(); openGuide(el.getAttribute('data-guide-open'), ''); return; }
    if (el.hasAttribute('data-guide-prep')) { e.preventDefault(); openGuide(el.getAttribute('data-guide-prep'), 'prep'); return; }
    if (el.hasAttribute('data-guide-calc')) { e.preventDefault(); openGuide(el.getAttribute('data-guide-calc'), 'calc'); return; }
    if (el.hasAttribute('data-guide-form')) { e.preventDefault(); gotoForm(el.getAttribute('data-guide-form')); return; }
  }

  function init() {
    topEl = $('guide-hero');
    renderChips();
    if (!window.__seoGuideBound) {
      document.addEventListener('click', onClick, false);
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
          var m = $('guide-modal');
          if (m && !m.classList.contains('hidden')) closeSheet();
        }
      });
      window.__seoGuideBound = true;
    }
  }

  window.SEOGUIDE = {
    init: init,
    mountTop: mountTop,
    open: openGuide,
    list: openList,
    close: closeSheet,
    data: GUIDES
  };
})();
