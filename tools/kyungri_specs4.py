#!/usr/bin/env python3
"""경리부 서식 4/4 — 대금청구(10종)·비품/자산(10종)·출장관리(10종).

대금청구는 청구서 → 청구 관리대장 → 미수금 명세 → 독촉 순서로, 비품/자산은
취득 대장 → 감가상각 → 실사 → 폐기 순서로 이어지게 했습니다.
"""
from kyungri_core import ACCOUNT_RANGE, DATE, MONEY, PCT, L

SUB = "대금청구"
SUB2 = "비품/자산"
SUB3 = "출장관리"


def specs():
    S = []
    add = S.append

    # ================================================== 대금청구
    add(dict(
        slug="billing-statement", name="대금 청구서", subcat=SUB, kind="xlsx",
        title="대 금 청 구 서", accounts=False,
        note="거래처에 보내는 청구서입니다. 수량과 단가로 공급가액·부가세·청구금액이 자동 계산되고, "
             "세금계산서 번호와 입금 계좌를 함께 적어 입금 확인이 빠릅니다.",
        kw=["청구서", "대금청구", "청구", "세금계산서", "입금", "거래명세"],
        sheets=[
            dict(name="청구서", title="대 금 청 구 서", subtitle="INVOICE", orient="portrait",
                 info=["청구번호", "청구일", "입금 기한", "담당자"],
                 hint="공급받는 자 : ______________________   사업자등록번호 : ______________",
                 cols=[
                     dict(h="품목", w=22, a="left"), dict(h="규격", w=12, a="left"),
                     dict(h="수량", w=8, fmt="0.0"), dict(h="단가", w=12, fmt=MONEY),
                     dict(h="공급가액", w=13, fmt=MONEY, f='=IF(D{r}="","",ROUND(C{r}*D{r},0))'),
                     dict(h="세액", w=11, fmt=MONEY, f='=IF(E{r}="","",ROUND(E{r}*0.1,0))'),
                     dict(h="합계", w=12, fmt=MONEY, f='=IF(E{r}="","",E{r}+N(F{r}))'),
                     dict(h="비고", w=10, a="left"),
                 ],
                 rows=8, rowh=24,
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="부가세 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="청구 금액", cells=[dict(col=6, f="=N(E{s0})+N(F{s1})")]),
                 ],
                 notes=["· 세금계산서와 청구번호를 맞춰 두면 입금 확인과 수금 독촉이 쉬워집니다.",
                        "· 입금 기한과 계좌를 청구서에 꼭 적으세요(아래 서명 줄 위에 계좌를 적어도 됩니다).",
                        "· 부가세는 공급가액의 10%입니다. 면세·영세 품목은 세액 칸을 비우고 비고에 적습니다."],
                 sign=["공급자 :                    (인)          입금 계좌 :"]),
        ],
    ))

    add(dict(
        slug="dunning-letter", name="수금 독촉 안내문", subcat=SUB, kind="docx",
        label="워드(DOCX)",
        note="입금이 늦어진 거래처에 보내는 독촉 안내문입니다. 미수금 내역과 입금 기한을 표로 "
             "정리해, 감정적이지 않고 사실만 전달합니다.",
        kw=["독촉", "수금", "미수금", "안내문", "입금요청", "채권"],
        blocks=[
            ("title", ("수 금 독 촉 안 내 문", "PAYMENT REMINDER")),
            ("meta", [("수신", "", "발신", ""), ("작성일", "20    .    .    .", "담당", ""),
                      ("연락처", "", "이메일", "")]),
            ("para", "귀사의 무궁한 발전을 기원합니다."),
            ("para", "아래와 같이 입금 기한이 지난 대금이 있어 안내드립니다. "
                     "내용을 확인하시고 빠른 시일 내에 입금해 주시면 감사하겠습니다."),
            ("table", {"head": ["청구일", "청구번호", "청구금액", "입금예정일", "비고"],
                       "widths": [3.0, 4.2, 4.0, 3.4, 3.6], "rows": 4}),
            ("para", "합계 금액 : ______________________ 원 (부가세 포함)"),
            ("para", "입금 기한 : 20    년    월    일까지"),
            ("para", "입금 계좌 : ______________________ (예금주 : ______________________)"),
            ("para", "기한 내 입금이 어려우시면 담당자에게 먼저 연락 주시기 바랍니다. "
                     "사정을 알려 주시면 분할 납부 등으로 조정하겠습니다."),
            ("sign", "발신인"),
            ("note", ["· 금액과 청구번호는 청구서·세금계산서와 일치해야 합니다.",
                      "· 내용증명으로 보낼 때는 청구서 사본과 거래 내역을 함께 첨부합니다.",
                      "· 독촉은 1차 안내(전화) → 2차 서면 → 내용증명 순서로 단계를 밟는 것이 좋습니다."]),
        ],
    ))

    add(dict(
        slug="ar-statement", name="미수금 명세표", subcat=SUB, kind="xlsx",
        title="미 수 금 명 세 표", accounts=False,
        note="거래처별 미수금을 청구 건별로 정리한 명세표입니다. 청구금액과 입금액으로 잔액과 "
             "경과일수가 자동 계산되어, 독촉·대손 검토의 근거가 됩니다.",
        kw=["미수금", "명세표", "미수", "청구", "잔액", "경과일"],
        sheets=[
            dict(name="미수금명세", title="미 수 금 명 세 표", subtitle="OUTSTANDING RECEIVABLES",
                 orient="landscape",
                 info=["거래처", "기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="청구번호", w=13), dict(h="청구일", w=12, fmt=DATE),
                     dict(h="청구금액", w=14, fmt=MONEY), dict(h="입금액", w=13, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY, f='=IF(C{r}="","",N(C{r})-N(D{r}))'),
                     dict(h="경과일", w=10, fmt="0", f='=IF(OR(B{r}="",E{r}=""),"",TODAY()-B{r})'),
                     dict(h="비고", w=20, a="left"),
                 ],
                 rows=15, rowh=22,
                 summary=[
                     dict(label="청구금액 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="입금액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="미수금 잔액", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="60일 초과", cells=[dict(col=4, f='=SUMIF(F{f}:F{l},">60",E{f}:E{l})')]),
                 ],
                 notes=["· 경과일은 청구일부터 오늘까지로 자동 계산됩니다.",
                        "· 60일을 넘긴 건은 따로 표시해 두고, 독촉 안내문을 보낼 때 근거로 첨부하세요.",
                        "· 거래처에 보낼 때는 다른 거래처 줄을 지우고 이 거래처 건만 남겨 보냅니다."]),
        ],
    ))

    add(dict(
        slug="billing-log", name="대금 청구 관리대장", subcat=SUB, kind="xlsx",
        title="대 금 청 구 관 리 대 장", accounts=False,
        note="청구한 건을 순서대로 모으는 대장입니다. 청구금액, 입금예정일, 입금액과 잔액이 "
             "한 줄에 보여 어떤 청구가 아직 안 들어왔는지 바로 알 수 있습니다.",
        kw=["청구", "청구대장", "대금", "입금", "잔액", "수금"],
        sheets=[
            dict(name="청구대장", title="대 금 청 구 관 리 대 장", subtitle="BILLING REGISTER",
                 orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="청구일", w=12, fmt=DATE), dict(h="청구번호", w=13),
                     dict(h="거래처", w=16, a="left"), dict(h="공급가액", w=13, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY),
                     dict(h="청구금액", w=14, fmt=MONEY, f='=IF(D{r}="","",D{r}+N(E{r}))'),
                     dict(h="세금계산서 발행일", w=15, fmt=DATE),
                     dict(h="입금예정일", w=13, fmt=DATE), dict(h="입금일", w=12, fmt=DATE),
                     dict(h="입금액", w=13, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY, f='=IF(F{r}="","",N(F{r})-N(J{r}))'),
                     dict(h="비고", w=13, a="left"),
                 ],
                 rows=20, rowh=21,
                 summary=[
                     dict(label="청구금액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="입금액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                     dict(label="미수 잔액", cells=[dict(col=10, f="=SUM(K{f}:K{l})")]),
                     dict(label="미입금 건수", cells=[dict(col=10, f='=COUNTIF(H{f}:H{l},"<>")-COUNT(I{f}:I{l})&"건"', fmt="General")]),
                 ],
                 notes=["· 청구번호는 세금계산서 발행번호와 맞춰 두면 세무·수금 대조가 한 번에 됩니다.",
                        "· 입금예정일이 지난 건은 '미수금 연령표'로 옮겨 30·60·90일 구간을 확인하세요.",
                        "· 부분 입금은 입금액만 적고 잔액을 확인합니다(여러 번이면 줄을 나눠 적습니다)."]),
        ],
    ))

    add(dict(
        slug="delivery-confirm", name="납품 확인서", subcat=SUB, kind="docx",
        label="워드(DOCX)",
        note="물건을 납품하고 받는 쪽에서 확인을 받는 서류입니다. 납품일·품목·수량을 적고 "
             "수령 확인을 받아 두면 대금 청구의 근거가 됩니다.",
        kw=["납품", "납품확인서", "인수", "검수", "납품서", "확인"],
        blocks=[
            ("title", ("납 품 확 인 서", "DELIVERY CONFIRMATION")),
            ("meta", [("납품일", "20    .    .    .", "납품처", ""),
                      ("공급자", "", "수령자", ""), ("납품 장소", "", "연락처", "")]),
            ("para", "아래 물품을 정상적으로 납품하였으며, 수령을 확인합니다."),
            ("table", {"head": ["품명", "규격", "수량", "단위", "비고"],
                       "widths": [5.4, 4.4, 2.6, 2.2, 3.6], "rows": 6}),
            ("para", "위와 같이 납품받았음을 확인합니다."),
            ("meta", [("확인일", "20    .    .    .", "인수자", "")]),
            ("sign", "수령자"),
            ("note", ["· 수량·규격이 주문과 다르면 이 서류에 적고 사진을 함께 남겨 두세요.",
                      "· 세금계산서 발행일과 납품일이 다르면 비고에 납품일을 적어 둡니다.",
                      "· 검수가 필요한 물품은 검수 결과(합격·불합격)를 함께 표시합니다."]),
        ],
    ))

    add(dict(
        slug="advance-received", name="선수금 관리대장", subcat=SUB, kind="xlsx",
        title="선 수 금 관 리 대 장", accounts=True,
        note="물건을 주기 전에 먼저 받은 돈(선수금)을 매출로 바꿔 가는 대장입니다. 입금과 상계를 "
             "적으면 남은 선수금이 자동으로 이어집니다.",
        kw=["선수금", "선수", "계약금", "상계", "매출전환", "잔액"],
        sheets=[
            dict(name="선수금", title="선 수 금 관 리 대 장", subtitle="ADVANCES FROM CUSTOMERS",
                 orient="landscape",
                 info=["거래처", "계약 건", "담당자", "확인자"],
                 pre=[dict(label="전월 이월 잔액", key="이월", col=5, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="거래처", w=18, a="left"),
                     dict(h="내용", w=28, a="left"), dict(h="선수금 입금", w=14, fmt=MONEY),
                     dict(h="매출 전환(상계)", w=15, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY,
                          f='=IF(AND(D{r}="",E{r}=""),"",'
                            '{ref:이월}+SUM($D${f}:D{r})-SUM($E${f}:E{r}))'),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=17, rowh=22,
                 summary=[
                     dict(label="입금 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="상계 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="남은 선수금", cells=[dict(col=5, f="=N({ref:이월})+N(D{s0})-N(E{s1})")]),
                 ],
                 notes=["· 선수금은 물건을 주거나 용역을 마친 만큼 매출로 바꿔야 합니다(수익 인식).",
                        "· 계약이 취소되면 선수금을 돌려주고 출금표를 함께 끊습니다.",
                        "· 부가세는 세금계산서 발행 시점에 신고하므로, 선수금과 매출 시점이 다를 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="payment-schedule", name="지급기일 관리표", subcat=SUB, kind="xlsx",
        title="지 급 기 일 관 리 표", accounts=False,
        note="이번 달에 갚아야 할 돈을 거래처·지급일별로 모으는 표입니다. 지급액 합계와 지급일이 "
             "한눈에 보여 자금이 몰리는 날을 미리 알 수 있습니다.",
        kw=["지급", "지급기일", "지급일정", "자금계획", "결제조건", "거래처"],
        sheets=[
            dict(name="지급기일", title="지 급 기 일 관 리 표", subtitle="PAYMENT SCHEDULE",
                 orient="landscape",
                 info=["지급월", "담당자", "확인자"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="결제 조건", w=12),
                     dict(h="지급액", w=14, fmt=MONEY), dict(h="지급일", w=12, fmt=DATE),
                     dict(h="지급 방법", w=12), dict(h="출금 계좌", w=16, a="left"),
                     dict(h="지급 여부", w=10), dict(h="비고", w=16, a="left"),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=4, list="계좌이체,현금,어음,카드"),
                     dict(col=6, list="완료,예정,보류")],
                 summary=[
                     dict(label="지급 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="어음 지급", cells=[dict(col=2, f='=SUMIF(E{f}:E{l},"어음",C{f}:C{l})')]),
                     dict(label="건수", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                 ],
                 notes=["· 지급일을 매월 10·25일처럼 몰아서 정하면 자금 관리가 쉽습니다.",
                        "· 어음 만기일·급여일·세금 납부일과 겹치지 않게 조정하세요.",
                        "· 지급 후에는 지급 여부를 '완료'로 바꾸고 이체 확인증을 철합니다."]),
        ],
    ))

    add(dict(
        slug="payment-request", name="대금 지급 요청서", subcat=SUB, kind="xlsx",
        title="대 금 지 급 요 청 서", accounts=False,
        note="거래처 대금을 지급해 달라고 회사 안에서 올리는 요청서입니다. 지급 내역과 계좌를 "
             "함께 적어 승인 후 바로 이체할 수 있습니다.",
        kw=["지급요청", "대금지급", "품의", "지급", "이체", "승인"],
        sheets=[
            dict(name="지급요청", title="대 금 지 급 요 청 서", subtitle="PAYMENT REQUEST",
                 orient="portrait",
                 info=["요청일", "지급 예정일", "요청 부서", "요청자"],
                 hint="지급처 : ____________________   사업자등록번호 : ______________",
                 cols=[
                     dict(h="품목·내용", w=26, a="left"), dict(h="수량", w=8, fmt="0.0"),
                     dict(h="단가", w=13, fmt=MONEY),
                     dict(h="금액", w=14, fmt=MONEY, f='=IF(C{r}="","",ROUND(B{r}*C{r},0))'),
                     dict(h="증빙", w=14), dict(h="비고", w=14, a="left"),
                 ],
                 rows=8, rowh=24,
                 dv=[dict(col=4, list="세금계산서,계산서,영수증,계약서")],
                 summary=[dict(label="지급 요청액", cells=[dict(col=3, f="=SUM(D{f}:D{l})")])],
                 notes=["· 세금계산서를 받은 뒤 지급하는 것이 원칙입니다(부가세 매입세액 공제).",
                        "· 계좌번호와 예금주를 정확히 적고, 첫 거래처는 계좌 확인을 한 번 더 하세요.",
                        "· 승인 없이 지급하면 회계 감사에서 문제가 되므로 결재란을 꼭 받습니다."],
                 sign=["요청자                    (서명)          승인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="settlement-agreement", name="대금 정산 합의서", subcat=SUB, kind="docx",
        label="워드(DOCX)",
        note="미수금을 한 번에 갚기 어려운 거래처와 분할 상환을 합의할 때 쓰는 서류입니다. "
             "금액과 일정을 서면으로 남겨 두면 나중에 분쟁이 줄어듭니다.",
        kw=["정산", "합의서", "분할상환", "미수금", "채권", "약정"],
        blocks=[
            ("title", ("대 금 정 산 합 의 서", "SETTLEMENT AGREEMENT")),
            ("meta", [("채권자", "", "채무자", ""), ("작성일", "20    .    .    .", "연락처", "")]),
            ("para", "채권자와 채무자는 아래와 같이 미지급 대금의 정산에 합의합니다."),
            ("heading", "제1조 (확인된 채무)"),
            ("para", "채무자는 채권자에게 아래 금액의 대금 지급 의무가 있음을 확인합니다."),
            ("table", {"head": ["청구일", "청구번호", "금액", "비고"],
                       "widths": [3.4, 4.6, 4.4, 4.8], "rows": 3}),
            ("para", "합계 금액 : ______________________ 원"),
            ("heading", "제2조 (분할 상환 일정)"),
            ("table", {"head": ["회차", "지급일", "지급액", "지급 방법"],
                       "widths": [2.2, 4.4, 4.6, 5.0], "rows": 5}),
            ("heading", "제3조 (지연 시)"),
            ("para", "채무자가 위 일정대로 지급하지 않을 경우, 남은 금액 전부에 대해 즉시 지급을 "
                     "청구할 수 있으며 이에 대해 채무자는 이의를 제기하지 않습니다."),
            ("sign", "채권자"),
            ("meta", [("채무자", "", "대표자", "")]),
            ("sign", "채무자"),
            ("note", ["· 합의서는 2부를 만들어 양쪽이 1부씩 보관합니다.",
                      "· 금액이 큰 경우 공증이나 지급보증을 함께 검토하세요.",
                      "· 합의 후에도 입금이 없으면 지급명령 신청 등 법적 절차를 안내해야 합니다."]),
        ],
    ))

    add(dict(
        slug="credit-application", name="외상거래 승인 신청서", subcat=SUB, kind="xlsx",
        title="외 상 거 래 승 인 신 청 서", accounts=False,
        note="새 거래처와 외상 거래를 시작하기 전에 신용을 확인하고 여신 한도를 정하는 신청서입니다. "
             "결제 조건과 담보를 함께 정해 두면 미수금 위험을 줄일 수 있습니다.",
        kw=["외상", "거래처", "신용", "여신", "승인", "한도"],
        sheets=[
            dict(name="승인신청", title="외 상 거 래 승 인 신 청 서", subtitle="CREDIT APPLICATION",
                 orient="portrait",
                 info=["신청일", "신청 부서", "신청자", "승인자"],
                 cols=[
                     dict(h="확인 항목", w=22, a="left"), dict(h="내용", w=34, a="left"),
                     dict(h="비고", w=20, a="left"),
                 ],
                 rows=12, rowh=28,
                 fixed=[["업체명"], ["사업자등록번호"], ["대표자"], ["주소"],
                        ["업종·취급 품목"], ["종업원 수"], ["거래 시작일"],
                        ["신청 여신 한도"], ["결제 조건"], ["담보·보증"],
                        ["신용조회 결과"], ["승인 여부"]],
                 rowf=[dict(o=8, c=1, v="30일 · 60일 · 현금 중 선택", a="left"),
                       dict(o=9, c=1, v="보증보험 · 담보 · 지급보증 중 선택", a="left"),
                       dict(o=11, c=1, v="승인 / 조건부 승인 / 거절", a="left")],
                 notes=["· 외상 거래 전에 사업자등록 사실 확인(국세청 홈택스)과 신용조회를 해 두세요.",
                        "· 여신 한도는 거래처 매출 규모와 회수 이력에 맞춰 정하고, 반기마다 다시 봅니다.",
                        "· 조건부 승인이면 담보·보증 조건과 적용 기간을 비고에 구체적으로 적습니다."],
                 sign=["신청자                    (서명)          승인자                    (서명)"]),
        ],
    ))

    # ================================================== 비품/자산
    add(dict(
        slug="equipment-by-dept", name="부서별 비품 보유 현황표", subcat=SUB2, kind="xlsx",
        title="부 서 별 비 품 보 유 현 황 표", accounts=False,
        note="부서마다 어떤 비품을 몇 개 보유했는지 모아 보는 표입니다. 재물조사 전에 장부상 "
             "보유 현황을 정리하거나, 부서 이동·정리 때 그대로 씁니다.",
        kw=["비품", "부서별", "보유현황", "재물조사", "자산", "관리번호"],
        sheets=[
            dict(name="부서별비품", title="부 서 별 비 품 보 유 현 황 표",
                 subtitle="EQUIPMENT BY DEPARTMENT", orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="부서", w=12, a="left"), dict(h="품목", w=18, a="left"),
                     dict(h="규격", w=14, a="left"), dict(h="보유 수량", w=10, fmt="0"),
                     dict(h="단가", w=12, fmt=MONEY),
                     dict(h="금액", w=14, fmt=MONEY, f='=IF(D{r}="","",D{r}*N(E{r}))'),
                     dict(h="관리번호", w=14), dict(h="상태", w=10),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=7, list="사용,수리,불용,대여")],
                 summary=[
                     dict(label="수량 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0")]),
                     dict(label="금액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                 ],
                 notes=["· 관리번호가 없는 비품은 이 기회에 번호를 붙여 두면 재물조사가 쉬워집니다.",
                        "· 부서 이동이 있으면 이 표를 갱신하고 비품 관리대장에도 반영합니다.",
                        "· '불용'으로 표시된 비품은 폐기·매각 처리 대장으로 넘깁니다."]),
        ],
    ))

    add(dict(
        slug="fixed-asset-dep", name="고정자산 대장(정액법)", subcat=SUB2, kind="xlsx",
        title="고 정 자 산 대 장 ( 정 액 법 )", accounts=True,
        note="취득가액·내용연수·잔존가치로 감가상각을 계산하는 고정자산 대장입니다. 상각 개월을 "
             "넣으면 상각누계와 장부가액이 자동으로 계산됩니다.",
        kw=["고정자산", "감가상각", "정액법", "내용연수", "장부가액", "자산"],
        sheets=[
            dict(name="고정자산", title="고 정 자 산 대 장 ( 정 액 법 )",
                 subtitle="FIXED ASSET REGISTER", orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="자산번호", w=11), dict(h="자산명", w=18, a="left"),
                     dict(h="취득일", w=12, fmt=DATE), dict(h="취득가액", w=14, fmt=MONEY),
                     dict(h="내용연수(년)", w=11, fmt="0"), dict(h="잔존가치", w=12, fmt=MONEY),
                     dict(h="상각방법", w=10),
                     dict(h="월 상각액", w=12, fmt=MONEY,
                          f='=IF(OR(D{r}="",E{r}=""),"",ROUND((N(D{r})-N(F{r}))/E{r}/12,0))'),
                     dict(h="상각 개월", w=10, fmt="0"),
                     dict(h="상각누계", w=13, fmt=MONEY,
                          f='=IF(OR(H{r}="",I{r}=""),"",MIN(N(H{r})*I{r},MAX(0,N(D{r})-N(F{r}))))'),
                     dict(h="장부가액", w=14, fmt=MONEY, f='=IF(D{r}="","",N(D{r})-N(J{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=16, rowh=22,
                 dv=[dict(col=6, list="정액법,정률법")],
                 summary=[
                     dict(label="취득가액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="상각누계 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                     dict(label="장부가액 계", cells=[dict(col=10, f="=SUM(K{f}:K{l})")]),
                 ],
                 notes=["· 정액법 = (취득가액 − 잔존가치) ÷ 내용연수. 월 상각액은 12로 나눈 값입니다.",
                        "· 내용연수는 법인세법 시행규칙의 자산별 기준(건물 40년, 차량 4~5년 등)을 따르세요.",
                        "· 100만원 이하 소액자산은 비용으로 바로 처리할 수 있습니다(회사 규정 확인).",
                        "· 상각 개월은 취득한 달부터 계산하되, 회사 규정에 따라 첫 달을 빼기도 합니다."]),
        ],
    ))

    add(dict(
        slug="supplies-stock", name="소모품 입출고대장", subcat=SUB2, kind="xlsx",
        title="소 모 품 입 출 고 대 장", accounts=False,
        note="품목 하나의 입고·출고와 남은 수량을 재고카드처럼 관리하는 대장입니다. 이월 수량만 "
             "적으면 입출고 때마다 재고가 자동으로 이어집니다.",
        kw=["소모품", "재고", "입출고", "재고카드", "사무용품", "비품"],
        sheets=[
            dict(name="소모품", title="소 모 품 입 출 고 대 장", subtitle="SUPPLIES STOCK CARD",
                 orient="portrait",
                 info=["품명", "규격", "관리번호", "단위"],
                 pre=[dict(label="이월 재고 수량", key="이월", col=5, v=None, fmt="0")],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="적요", w=24, a="left"),
                     dict(h="거래처·부서", w=14, a="left"), dict(h="입고", w=10, fmt="0.0"),
                     dict(h="출고", w=10, fmt="0.0"),
                     dict(h="재고", w=11, fmt="0.0",
                          f='=IF(AND(D{r}="",E{r}=""),"",'
                            '{ref:이월}+SUM($D${f}:D{r})-SUM($E${f}:E{r}))'),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=20, rowh=21,
                 summary=[
                     dict(label="입고 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.0")]),
                     dict(label="출고 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0")]),
                     dict(label="현재 재고", cells=[dict(col=5, f="=N({ref:이월})+N(D{s0})-N(E{s1})", fmt="0.0")]),
                 ],
                 notes=["· 품목마다 파일을 하나씩 만들어 쓰면 재고가 정확해집니다(품명만 바꿔 복사).",
                        "· 재고가 마이너스면 출고를 잘못 적었거나 입고 누락입니다.",
                        "· 월말에 실제 재고를 세어 이 대장의 재고와 맞추고, 차이는 사유를 적습니다."]),
        ],
    ))

    add(dict(
        slug="equipment-repair", name="비품 수리·유지보수 대장", subcat=SUB2, kind="xlsx",
        title="비 품 수 리 · 유 지 보 수 대 장", accounts=False,
        note="사무기기·비품의 고장과 수리 내역을 적는 대장입니다. 수리비 누계가 보여, 고칠지 "
             "새로 살지 판단하는 근거가 됩니다.",
        kw=["수리", "유지보수", "비품", "수선", "A/S", "보증"],
        sheets=[
            dict(name="수리", title="비 품 수 리 · 유 지 보 수 대 장", subtitle="REPAIR & MAINTENANCE",
                 orient="landscape",
                 info=["기준 기간", "작성자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="품명", w=16, a="left"),
                     dict(h="관리번호", w=12), dict(h="고장·수리 내용", w=26, a="left"),
                     dict(h="수리 업체", w=14, a="left"), dict(h="비용", w=12, fmt=MONEY),
                     dict(h="보증", w=9), dict(h="완료일", w=12, fmt=DATE),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=22,
                 dv=[dict(col=6, list="유,무")],
                 summary=[
                     dict(label="수리비 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="수리 건수", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                 ],
                 notes=["· 같은 비품을 반복해서 고치면 수리비 누계를 보고 교체를 검토하세요.",
                        "· 보증 기간 안이면 무상 수리이므로 보증 여부를 꼭 확인합니다.",
                        "· 수리비는 계정과목상 '수선비' 또는 '소모품비'로 처리합니다(금액·성격에 따라)."]),
        ],
    ))

    add(dict(
        slug="asset-disposal", name="불용품·폐기 처리 대장", subcat=SUB2, kind="xlsx",
        title="불 용 품 · 폐 기 처 리 대 장", accounts=False,
        note="더 쓰지 않는 비품·자산을 처분할 때 남기는 대장입니다. 장부가액과 처분가액의 차이를 "
             "손익으로 계산해, 자산 대장에서 빼는 근거로 씁니다.",
        kw=["불용", "폐기", "처분", "매각", "자산", "손익"],
        sheets=[
            dict(name="불용폐기", title="불 용 품 · 폐 기 처 리 대 장", subtitle="ASSET DISPOSAL",
                 orient="landscape",
                 info=["기준 연도", "작성자", "승인자"],
                 cols=[
                     dict(h="관리번호", w=12), dict(h="품명", w=16, a="left"),
                     dict(h="취득일", w=12, fmt=DATE), dict(h="취득가액", w=13, fmt=MONEY),
                     dict(h="장부가액", w=13, fmt=MONEY), dict(h="불용 사유", w=18, a="left"),
                     dict(h="처분 방법", w=11), dict(h="처분일", w=12, fmt=DATE),
                     dict(h="처분가액", w=12, fmt=MONEY),
                     dict(h="손익", w=12, fmt=MONEY, f='=IF(I{r}="","",N(I{r})-N(E{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=14, rowh=22,
                 dv=[dict(col=6, list="매각,폐기,기증,재활용")],
                 summary=[
                     dict(label="장부가액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="처분가액 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="손익 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                 ],
                 notes=["· 처분 손익 = 처분가액 − 장부가액. 마이너스면 처분손실, 플러스면 처분이익입니다.",
                        "· 자산을 처분하면 고정자산 대장에서도 빼고, 감가상각을 처분일까지 계산합니다.",
                        "· 매각한 경우 세금계산서 발행과 부가세 신고 대상인지 확인하세요(과세·면세 구분)."]),
        ],
    ))

    add(dict(
        slug="asset-count", name="자산 실사표(재물조사)", subcat=SUB2, kind="xlsx",
        title="자 산 실 사 표 ( 재 물 조 사 )", accounts=False,
        note="연말 재물조사 때 장부 수량과 실제 수량을 맞춰 보는 표입니다. 차이가 난 자산이 자동으로 "
             "표시되어 원인을 적고 정리할 수 있습니다.",
        kw=["재물조사", "실사", "자산실사", "재고조사", "차이", "비품"],
        sheets=[
            dict(name="자산실사", title="자 산 실 사 표 ( 재 물 조 사 )", subtitle="PHYSICAL INVENTORY",
                 orient="landscape",
                 info=["조사일", "조사 부서", "조사자", "확인자"],
                 cols=[
                     dict(h="관리번호", w=12), dict(h="품명", w=18, a="left"),
                     dict(h="사용부서", w=12, a="left"), dict(h="장부 수량", w=11, fmt="0"),
                     dict(h="실사 수량", w=11, fmt="0"),
                     dict(h="차이", w=9, fmt="0", f='=IF(OR(D{r}="",E{r}=""),"",E{r}-D{r})'),
                     dict(h="상태", w=10), dict(h="사유", w=20, a="left"),
                     dict(h="확인", w=8),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=6, list="정상,파손,분실,이동,불용")],
                 summary=[
                     dict(label="장부 수량 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0")]),
                     dict(label="실사 수량 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0")]),
                     dict(label="차이 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})", fmt="0")]),
                 ],
                 notes=["· 실사는 자산을 직접 보고 세며, 두 사람이 함께 확인하면 착오가 줄어듭니다.",
                        "· 차이가 난 자산은 '사유'에 이동·분실·파손을 적고, 처리 방향(대장 수정·폐기)을 정합니다.",
                        "· 조사 결과는 고정자산 대장과 비품 관리에 바로 반영합니다."]),
        ],
    ))

    add(dict(
        slug="depreciation-schedule", name="감가상각비 명세표", subcat=SUB2, kind="xlsx",
        title="감 가 상 각 비 명 세 표", accounts=True,
        note="이번 달 감가상각비를 자산별로 계산해 전표 근거로 쓰는 명세표입니다. 부서·계정별로 "
             "나눠 적으면 제조원가와 판관비 배분까지 한 번에 정리됩니다.",
        kw=["감가상각", "감가상각비", "상각", "명세표", "전표", "자산"],
        sheets=[
            dict(name="감가상각", title="감 가 상 각 비 명 세 표", subtitle="DEPRECIATION SCHEDULE",
                 orient="landscape",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="자산명", w=20, a="left"), dict(h="부서", w=12, a="left"),
                     dict(h="계정과목", w=13), dict(h="월 상각액", w=13, fmt=MONEY),
                     dict(h="당월 상각액", w=13, fmt=MONEY),
                     dict(h="상각누계", w=13, fmt=MONEY), dict(h="장부가액", w=14, fmt=MONEY),
                     dict(h="전표번호", w=12), dict(h="비고", w=12, a="left"),
                 ],
                 rows=15, rowh=22,
                 dvsheet=[dict(col=2, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="월 상각액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="당월 상각액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="상각누계 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                 ],
                 notes=["· 감가상각은 자산마다 매월 같은 금액(정액법)이므로, 월 상각액을 그대로 옮겨 적으면 됩니다.",
                        "· 부서·계정(제조원가/판관비)을 나눠 적으면 결산 때 배분이 간단합니다.",
                        "· 상각이 끝난 자산(상각누계 = 취득가 − 잔존가치)은 더 이상 계상하지 않습니다."]),
        ],
    ))

    add(dict(
        slug="office-equipment-lease", name="사무기기 임대차 관리대장", subcat=SUB2, kind="xlsx",
        title="사 무 기 기 임 대 차 관 리 대 장", accounts=False,
        note="복합기·정수기처럼 빌려 쓰는 사무기기의 계약과 월 임대료를 관리하는 대장입니다. "
             "계약 만기와 해지일을 적어 두면 자동 갱신으로 새는 돈을 막을 수 있습니다.",
        kw=["임대차", "복합기", "정수기", "렌탈", "임대료", "계약"],
        sheets=[
            dict(name="임대차", title="사 무 기 기 임 대 차 관 리 대 장", subtitle="EQUIPMENT LEASE",
                 orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="계약번호", w=14), dict(h="기기명", w=18, a="left"),
                     dict(h="임대사", w=16, a="left"), dict(h="설치일", w=12, fmt=DATE),
                     dict(h="계약기간(개월)", w=13, fmt="0"), dict(h="월 임대료", w=13, fmt=MONEY),
                     dict(h="보증금", w=12, fmt=MONEY), dict(h="해지(예정)일", w=13, fmt=DATE),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=12, rowh=23,
                 summary=[
                     dict(label="월 임대료 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="보증금 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 계약기간이 끝나면 자동으로 갱신되는 계약이 많습니다. 만기 1개월 전에 확인하세요.",
                        "· 월 임대료는 '지급수수료' 또는 '임차료'로 처리합니다(기기 성격에 따라).",
                        "· 해지 시 위약금·잔여 기간 조건을 계약서에서 확인하고 비고에 적습니다."]),
        ],
    ))

    add(dict(
        slug="vehicle-ledger", name="차량운반구 관리대장", subcat=SUB2, kind="xlsx",
        title="차 량 운 반 구 관 리 대 장", accounts=False,
        note="업무용 차량의 취득가액·보험·자동차세·운전자를 관리하는 대장입니다. 차량 관련 비용과 "
             "감가상각을 한 곳에서 볼 수 있습니다.",
        kw=["차량", "차량운반구", "자동차세", "보험", "운행", "감가상각"],
        sheets=[
            dict(name="차량", title="차 량 운 반 구 관 리 대 장", subtitle="VEHICLE REGISTER",
                 orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="차량번호", w=12), dict(h="차종", w=14, a="left"),
                     dict(h="취득일", w=12, fmt=DATE), dict(h="취득가액", w=14, fmt=MONEY),
                     dict(h="자동차세 납부월", w=13, fmt="0"), dict(h="보험 만기", w=12, fmt=DATE),
                     dict(h="운전자", w=10), dict(h="주행거리(km)", w=13, fmt="#,##0"),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=8, rowh=26,
                 summary=[
                     dict(label="취득가액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="보유 대수", cells=[dict(col=0, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                 ],
                 notes=["· 자동차세는 6월·12월에 나뉘어 고지됩니다. 납부월을 적어 두면 놓치지 않습니다.",
                        "· 보험 만기 1개월 전에 갱신 견적을 받아 두면 보험료를 줄일 수 있습니다.",
                        "· 업무용 승용차는 운행일지와 함께 비용 인정 한도(연 1,500만원)를 확인해야 합니다."]),
        ],
    ))

    add(dict(
        slug="lease-asset", name="리스 자산 관리대장", subcat=SUB2, kind="xlsx",
        title="리 스 자 산 관 리 대 장", accounts=False,
        note="리스로 들인 차량·기기의 계약과 월 리스료를 관리하는 대장입니다. 만기와 잔존가치를 "
             "적어 두면 반환·인수·재리스 결정을 미리 준비할 수 있습니다.",
        kw=["리스", "리스료", "렌탈", "만기", "잔존가치", "자산"],
        sheets=[
            dict(name="리스자산", title="리 스 자 산 관 리 대 장", subtitle="LEASED ASSET REGISTER",
                 orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="계약번호", w=14), dict(h="자산명", w=18, a="left"),
                     dict(h="리스회사", w=14, a="left"), dict(h="개시일", w=12, fmt=DATE),
                     dict(h="만기일", w=12, fmt=DATE), dict(h="리스 개월", w=10, fmt="0"),
                     dict(h="월 리스료", w=13, fmt=MONEY), dict(h="보증금", w=12, fmt=MONEY),
                     dict(h="잔존가치", w=13, fmt=MONEY),
                     dict(h="총 리스료", w=14, fmt=MONEY,
                          f='=IF(OR(F{r}="",G{r}=""),"",F{r}*G{r})'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=12, rowh=23,
                 summary=[
                     dict(label="월 리스료 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="총 리스료 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                 ],
                 notes=["· 리스는 소유권이 이전되지 않는 계약이라 자산·부채로 표시하는 방식(회계기준)이 따로 있습니다.",
                        "· 만기 때 반환·인수·재리스 중 무엇인지 계약서로 확인해 두세요.",
                        "· 월 리스료에는 보험·세금이 포함된 경우가 많아, 별도 비용과 겹치지 않게 확인합니다."]),
        ],
    ))

    # ================================================== 출장관리
    add(dict(
        slug="trip-plan", name="출장 계획서", subcat=SUB3, kind="docx",
        label="워드(DOCX)",
        note="출장을 가기 전에 목적·일정·예상 경비를 정리해 승인을 받는 계획서입니다. "
             "비용을 미리 정해 두면 정산할 때 차이가 줄어듭니다.",
        kw=["출장", "출장계획", "계획서", "출장비", "일정", "승인"],
        blocks=[
            ("title", ("출 장 계 획 서", "BUSINESS TRIP PLAN")),
            ("meta", [("출장자", "", "소속·직위", ""), ("출장 기간", "20    .    .    . ~", "출장지", ""),
                      ("동행자", "", "작성일", "20    .    .    .")]),
            ("heading", "1. 출장 목적"),
            ("lines", 3),
            ("heading", "2. 일정"),
            ("table", {"head": ["일자", "시간", "방문처", "용무", "이동수단"],
                       "widths": [2.8, 2.4, 4.6, 5.0, 2.8], "rows": 4}),
            ("heading", "3. 예상 경비"),
            ("table", {"head": ["구분", "내역", "금액", "비고"],
                       "widths": [3.0, 8.0, 3.8, 4.0], "rows": 5}),
            ("para", "예상 경비 합계 : ______________________ 원"),
            ("heading", "4. 기대 효과·후속 계획"),
            ("lines", 2),
            ("sign", "신청인"),
            ("note", ["· 해외 출장은 여권·비자·환율·현지 연락처를 함께 적습니다.",
                      "· 교통·숙박 예약 내역을 붙이면 승인과 정산이 빨라집니다.",
                      "· 출장 후에는 계획서와 실제 비용을 비교해 정산서를 냅니다."]),
        ],
    ))

    add(dict(
        slug="trip-itinerary", name="출장 일정표", subcat=SUB3, kind="xlsx",
        title="출 장 일 정 표", accounts=False,
        note="출장 기간의 방문 일정을 시간 순서로 정리한 표입니다. 방문처·담당자·이동수단을 함께 "
             "적어 현지에서 바로 확인할 수 있습니다.",
        kw=["출장", "일정표", "출장일정", "방문", "이동", "일정"],
        sheets=[
            dict(name="일정표", title="출 장 일 정 표", subtitle="BUSINESS TRIP ITINERARY",
                 orient="landscape",
                 info=["출장자", "출장지", "출장 기간", "동행자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="시간", w=10),
                     dict(h="방문처", w=20, a="left"), dict(h="담당자", w=12),
                     dict(h="용무", w=22, a="left"), dict(h="이동수단", w=11),
                     dict(h="소요시간", w=10), dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=23,
                 dv=[dict(col=5, list="항공,KTX,버스,렌터카,택시,도보")],
                 summary=[dict(label="방문 건수", cells=[dict(col=2, f="=COUNTA(C{f}:C{l})", fmt="0")])],
                 notes=["· 시간은 24시간제(09:30, 14:00)로 적으면 순서가 헷갈리지 않습니다.",
                        "· 이동 시간을 넉넉히 잡아 두세요. 현지 교통 상황은 예상과 다를 때가 많습니다.",
                        "· 방문처 담당자 연락처는 비고에 적거나 따로 연락처 목록을 만들어 챙기세요."]),
        ],
    ))

    add(dict(
        slug="trip-order", name="출장 명령서", subcat=SUB3, kind="docx",
        label="워드(DOCX)",
        note="회사가 직원에게 출장을 명하는 공식 문서입니다. 출장 기간·장소·용무를 명시해 "
             "여비 지급과 근태 처리의 근거로 삼습니다.",
        kw=["출장명령", "출장", "명령서", "여비", "발령", "근태"],
        blocks=[
            ("title", ("출 장 명 령 서", "BUSINESS TRIP ORDER")),
            ("meta", [("문서번호", "", "발령일", "20    .    .    ."),
                      ("수신", "", "발신", "")]),
            ("para_b", "다음과 같이 출장을 명합니다."),
            ("meta", [("성명", "", "소속·직위", ""), ("출장 기간", "20    .    .    . ~ 20    .    .    .", "출장지", ""),
                      ("출장 구분", "국내 · 해외", "동행자", "")]),
            ("heading", "출장 용무"),
            ("lines", 3),
            ("heading", "여비 지급"),
            ("para", "· 여비는 회사 여비 규정에 따라 지급합니다.  · 가지급금 : ______________________ 원"),
            ("para", "· 정산은 출장 종료 후 7일 이내에 출장비 정산서로 합니다."),
            ("sign", "발령권자"),
            ("note", ["· 출장 명령서는 근태·여비 지급의 근거 서류로 보관합니다.",
                      "· 해외 출장은 여권 사본과 항공권을 함께 첨부합니다."]),
        ],
    ))

    add(dict(
        slug="trip-advance", name="출장비 가지급·정산 대장", subcat=SUB3, kind="xlsx",
        title="출 장 비 가 지 급 · 정 산 대 장", accounts=False,
        note="여러 건의 출장을 한 표에서 관리하는 대장입니다. 가지급액과 정산액의 차이를 계산해 "
             "돌려받을 돈(반납)과 더 줄 돈(추가지급)을 바로 알 수 있습니다.",
        kw=["출장비", "가지급", "정산", "출장", "반납", "여비"],
        sheets=[
            dict(name="출장정산", title="출 장 비 가 지 급 · 정 산 대 장",
                 subtitle="TRIP ADVANCE & SETTLEMENT", orient="landscape",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="지급일", w=12, fmt=DATE), dict(h="출장자", w=12),
                     dict(h="출장 기간", w=18), dict(h="출장지", w=14, a="left"),
                     dict(h="가지급액", w=13, fmt=MONEY), dict(h="정산액", w=13, fmt=MONEY),
                     dict(h="차액", w=12, fmt=MONEY, f='=IF(F{r}="","",N(F{r})-N(E{r}))'),
                     dict(h="처리", w=11,
                          f='=IF(F{r}="","",IF(G{r}>0,"추가 지급",IF(G{r}<0,"반납","정산 완료")))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=22,
                 summary=[
                     dict(label="가지급 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="정산 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="차액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="미정산 건", cells=[dict(col=5, f='=COUNTA(B{f}:B{l})-COUNT(F{f}:F{l})&"건"', fmt="General")]),
                 ],
                 notes=["· 가지급금은 출장 전에 지급하고, 정산 후 남은 돈은 바로 반납받아 장부에 반영합니다.",
                        "· 정산이 늦으면 가지급금이 계속 남아 결산 때 문제가 됩니다(7일 내 정산이 일반적).",
                        "· 차액이 플러스면 회사가 더 줄 돈, 마이너스면 직원이 반납할 돈입니다."]),
        ],
    ))

    add(dict(
        slug="trip-settlement", name="출장 경비 정산서(증빙 상세)", subcat=SUB3, kind="xlsx",
        title="출 장 경 비 정 산 서 ( 증 빙 상 세 )", accounts=True,
        note="출장에서 쓴 경비를 증빙번호까지 붙여 정산하는 서식입니다. 교통·숙박·식비를 구분해 "
             "적으면 여비교통비·복리후생비로 나눠 전표를 끊기 쉽습니다.",
        kw=["출장비", "정산서", "출장정산", "증빙", "여비교통비", "경비"],
        sheets=[
            dict(name="정산서", title="출 장 경 비 정 산 서", subtitle="TRIP EXPENSE SETTLEMENT",
                 orient="landscape",
                 info=["출장자", "출장 기간", "출장지", "출장 목적"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="구분", w=11),
                     dict(h="사용 내역", w=24, a="left"), dict(h="거래처", w=14, a="left"),
                     dict(h="증빙번호", w=12), dict(h="금액", w=13, fmt=MONEY),
                     dict(h="사업 목적", w=16, a="left"), dict(h="비고", w=12, a="left"),
                 ],
                 rows=15, rowh=22,
                 dv=[dict(col=1, list="교통비,숙박비,식비,일비,회의비,기타")],
                 summary=[
                     dict(label="지출 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="교통비", cells=[dict(col=5, f='=SUMIF(B{f}:B{l},"교통비",F{f}:F{l})')]),
                     dict(label="숙박비", cells=[dict(col=5, f='=SUMIF(B{f}:B{l},"숙박비",F{f}:F{l})')]),
                     dict(label="식비·일비", cells=[dict(col=5, f='=SUMIF(B{f}:B{l},"식비",F{f}:F{l})'
                                                     '+SUMIF(B{f}:B{l},"일비",F{f}:F{l})')]),
                     dict(label="가지급금 (직접 입력)", cells=[dict(col=5, v=None, fmt=MONEY)]),
                     dict(label="정산액 (지출−가지급)", cells=[dict(col=5, f="=N(F{s0})-N(F{s4})")]),
                     dict(label="판정", fill=None,
                          cells=[dict(col=5, f='=IF(F{s5}>0,"추가 지급",IF(F{s5}<0,"반납","정산 완료"))')]),
                 ],
                 notes=["· 영수증이 없는 지출은 회사 규정상 일비 기준으로만 인정하는 경우가 많습니다.",
                        "· 식비는 복리후생비, 교통·숙박은 여비교통비로 처리하는 것이 일반적입니다.",
                        "· 출장 목적을 적어 두면 접대비·회의비와 구분해 비용 인정을 받기 쉽습니다."],
                 sign=["출장자                    (서명)          확인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="trip-report-overseas", name="해외 출장 보고서", subcat=SUB3, kind="docx",
        label="워드(DOCX)",
        note="해외 출장을 다녀온 뒤 결과를 보고하는 서식입니다. 외화 비용은 환율과 함께 적어 "
             "원화 환산 금액을 남깁니다.",
        kw=["해외출장", "출장보고", "보고서", "환율", "외화", "출장"],
        blocks=[
            ("title", ("해 외 출 장 보 고 서", "OVERSEAS BUSINESS TRIP REPORT")),
            ("meta", [("출장자", "", "소속·직위", ""), ("출장 기간", "20    .    .    . ~", "방문 국가·도시", ""),
                      ("출장 목적", "", "동행자", "")]),
            ("heading", "1. 출장 개요"),
            ("lines", 3),
            ("heading", "2. 주요 활동과 결과"),
            ("table", {"head": ["일자", "방문처·기관", "협의 내용", "결과·결정 사항"],
                       "widths": [2.6, 4.2, 5.4, 5.4], "rows": 4}),
            ("heading", "3. 비용 내역 (외화·원화)"),
            ("table", {"head": ["구분", "통화", "외화 금액", "환율", "원화 금액"],
                       "widths": [3.4, 2.0, 3.4, 2.6, 3.6], "rows": 5}),
            ("heading", "4. 후속 조치"),
            ("lines", 3),
            ("sign", "보고자"),
            ("note", ["· 환율은 결제일 또는 출장일 기준 환율을 적고, 적용 기준을 비고에 남깁니다.",
                      "· 샘플·카탈로그 등 받은 물품은 목록을 만들어 함께 제출합니다.",
                      "· 후속 조치는 담당자와 기한을 정해 두어야 실행됩니다."]),
        ],
    ))

    add(dict(
        slug="trip-booking", name="출장 예약 관리표", subcat=SUB3, kind="xlsx",
        title="출 장 예 약 관 리 표", accounts=False,
        note="출장 교통·숙박 예약 내역을 한 표에 모은 표입니다. 예약번호와 취소 기한을 적어 두면 "
             "일정이 바뀔 때 위약금 없이 처리할 수 있습니다.",
        kw=["출장", "예약", "항공", "숙박", "취소", "예약번호"],
        sheets=[
            dict(name="예약", title="출 장 예 약 관 리 표", subtitle="TRAVEL BOOKING LIST",
                 orient="landscape",
                 info=["출장 기간", "출장자", "작성자", "확인자"],
                 cols=[
                     dict(h="예약일", w=12, fmt=DATE), dict(h="출장자", w=12),
                     dict(h="구간·숙소", w=24, a="left"), dict(h="교통·숙박", w=11),
                     dict(h="예약처", w=14, a="left"), dict(h="예약번호", w=15),
                     dict(h="결제금액", w=13, fmt=MONEY), dict(h="취소 기한", w=12, fmt=DATE),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=12, rowh=22,
                 dv=[dict(col=3, list="항공,KTX,버스,호텔,렌터카")],
                 summary=[
                     dict(label="결제금액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="예약 건수", cells=[dict(col=1, f="=COUNTA(B{f}:B{l})", fmt="0")]),
                 ],
                 notes=["· 취소 기한이 지나면 환불이 안 되는 요금이 많으니, 기한을 달력에 표시해 두세요.",
                        "· 예약번호와 결제 내역은 정산서 증빙으로도 쓰입니다.",
                        "· 일정이 바뀌면 바로 예약처에 연락하고 이 표를 갱신합니다."]),
        ],
    ))

    add(dict(
        slug="travel-allowance", name="여비 지급 기준표", subcat=SUB3, kind="xlsx",
        title="여 비 지 급 기 준 표", accounts=False,
        note="직급·지역별로 숙박비 상한과 일비·식비 기준을 정리한 내부 기준표입니다. 같은 출장에 "
             "사람마다 다른 비용을 청구하는 일을 막아 줍니다.",
        kw=["여비", "지급기준", "일비", "숙박비", "식비", "출장비"],
        sheets=[
            dict(name="여비기준", title="여 비 지 급 기 준 표", subtitle="TRAVEL ALLOWANCE POLICY",
                 orient="landscape",
                 info=["적용 연도", "제정·개정일", "작성자", "확인자"],
                 cols=[
                     dict(h="구분(직급)", w=14, a="left"), dict(h="지역", w=12),
                     dict(h="숙박비 상한(1박)", w=16, fmt=MONEY),
                     dict(h="일비(1일)", w=13, fmt=MONEY), dict(h="식비(1일)", w=13, fmt=MONEY),
                     dict(h="교통비", w=14, a="left"), dict(h="비고", w=16, a="left"),
                 ],
                 rows=8, rowh=26,
                 fixed=[["임원"], ["부장급"], ["과장급"], ["대리·사원급"],
                        ["계약직·파트"], ["해외(아시아)"], ["해외(미주·유럽)"], ["(추가 구분)"]],
                 rowf=[dict(o=i, c=1, v="국내", a="center") for i in range(5)] +
                      [dict(o=5, c=1, v="해외", a="center"), dict(o=6, c=1, v="해외", a="center"),
                       dict(o=7, c=1, v="", a="center")] +
                      [dict(o=i, c=5, v="실비(영수증)", a="left") for i in range(5)] +
                      [dict(o=5, c=5, v="실비(영수증)", a="left"), dict(o=6, c=5, v="실비(영수증)", a="left")],
                 notes=["· 기준표는 회사 규정(취업규칙·여비규정)에 근거해 정하고, 개정 이력을 남깁니다.",
                        "· 실제 사용액이 상한보다 적으면 실비로, 많으면 상한까지만 지급하는 것이 일반적입니다.",
                        "· 해외 출장은 환율 변동을 고려해 달러·유로 기준으로 정해 두기도 합니다."]),
        ],
    ))

    add(dict(
        slug="trip-cancel", name="출장 취소·변경 신청서", subcat=SUB3, kind="docx",
        label="워드(DOCX)",
        note="출장 일정이 바뀌거나 취소될 때 내는 신청서입니다. 변경 내용과 위약금 등 비용 영향을 "
             "함께 적어, 예약 취소와 정산을 한 번에 처리합니다.",
        kw=["출장취소", "출장변경", "취소", "변경신청", "위약금", "출장"],
        blocks=[
            ("title", ("출 장 취 소 · 변 경 신 청 서", "TRIP CANCELLATION / CHANGE")),
            ("meta", [("신청일", "20    .    .    .", "신청자", ""), ("소속·직위", "", "승인자", ""),
                      ("당초 출장 기간", "20    .    .    . ~", "당초 출장지", "")]),
            ("heading", "1. 신청 구분"),
            ("para", "□ 취소      □ 일정 변경      □ 목적지 변경      □ 인원 변경"),
            ("heading", "2. 변경 내용"),
            ("table", {"head": ["구분", "당초", "변경 후", "사유"],
                       "widths": [3.0, 4.6, 4.6, 5.4], "rows": 4}),
            ("heading", "3. 비용 영향"),
            ("table", {"head": ["항목", "금액", "비고"],
                       "widths": [4.6, 4.4, 8.6], "rows": 3}),
            ("para", "위와 같이 출장을 취소(변경)하고자 신청합니다."),
            ("sign", "신청자"),
            ("note", ["· 예약 취소 수수료·위약금은 비용 영향에 적고 증빙을 첨부합니다.",
                      "· 이미 지급한 가지급금은 정산서로 정리해 반납합니다.",
                      "· 취소 사유는 간단히라도 적어 두어야 나중에 확인할 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="trip-followup", name="출장 후속조치 관리표", subcat=SUB3, kind="xlsx",
        title="출 장 후 속 조 치 관 리 표", accounts=False,
        note="출장에서 정한 일을 담당·기한과 함께 따라가는 표입니다. 출장 보고서에만 남고 실행되지 "
             "않는 일을 막기 위해, 완료 여부를 한눈에 봅니다.",
        kw=["출장", "후속조치", "실행", "담당", "기한", "관리"],
        sheets=[
            dict(name="후속조치", title="출 장 후 속 조 치 관 리 표", subtitle="POST-TRIP ACTION ITEMS",
                 orient="landscape",
                 info=["출장 기간", "출장지", "작성자", "확인자"],
                 cols=[
                     dict(h="방문처", w=18, a="left"), dict(h="후속 조치 내용", w=30, a="left"),
                     dict(h="담당", w=10), dict(h="기한", w=12, fmt=DATE),
                     dict(h="진행 상태", w=11), dict(h="완료일", w=12, fmt=DATE),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=15, rowh=24,
                 dv=[dict(col=4, list="예정,진행,완료,보류")],
                 summary=[
                     dict(label="전체 건수", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                     dict(label="완료", cells=[dict(col=4, f='=COUNTIF(E{f}:E{l},"완료")&"건"', fmt="General")]),
                     dict(label="기한 지남", cells=[dict(col=3, f='=COUNTIFS(D{f}:D{l},"<"&TODAY(),E{f}:E{l},"<>완료")&"건"', fmt="General")]),
                 ],
                 notes=["· 출장 보고서를 낼 때 이 표를 함께 내면 실행까지 이어집니다.",
                        "· 기한이 지난 항목은 담당자에게 바로 알리고, 필요하면 기한을 다시 정합니다.",
                        "· 완료일을 적어 두면 성과 보고 때 근거로 쓸 수 있습니다."]),
        ],
    ))

    return S
