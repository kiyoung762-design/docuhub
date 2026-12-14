#!/usr/bin/env python3
"""경리부 서식 3/4 — 입출금/전표(11종)·매입매출(11종).

전표 3종(입금·출금·대체)은 차변/대변 칸과 검산 줄을 같은 모양으로 맞춰, 전표를 끊고
전표 관리대장에 옮겨 적는 흐름이 그대로 이어지게 했습니다. 매출채권·미수금은
30/60/90일 연령으로 나눠 대손 검토 대상이 바로 보이게 했습니다.
"""
from kyungri_core import ACCOUNT_RANGE, DATE, MONEY, PCT, L

SUB = "입출금/전표"
SUB2 = "매입매출"


def _voucher(rows=6):
    return [
        dict(h="구분", w=8), dict(h="계정과목", w=15), dict(h="적요", w=26, a="left"),
        dict(h="거래처", w=15, a="left"), dict(h="증빙번호", w=12),
        dict(h="금액", w=15, fmt=MONEY),
    ]


def _voucher_summary():
    return [
        dict(label="차변 합계", cells=[dict(col=5, f='=SUMIF(A{f}:A{l},"차변",F{f}:F{l})')]),
        dict(label="대변 합계", cells=[dict(col=5, f='=SUMIF(A{f}:A{l},"대변",F{f}:F{l})')]),
        dict(label="차액 (차변−대변)", cells=[dict(col=5, f="=N(F{s0})-N(F{s1})")]),
        dict(label="확인", fill=None,
             cells=[dict(col=5, f='=IF(F{s2}=0,"대차 일치","불일치 — 금액을 확인하세요")')]),
    ]


def specs():
    S = []
    add = S.append

    # ================================================== 입출금/전표
    add(dict(
        slug="receipt-voucher", name="입금표", subcat=SUB, kind="xlsx",
        title="입 금 표", accounts=True,
        note="현금이나 통장으로 돈이 들어왔을 때 끊는 전표입니다. 차변(보통예금·현금)과 "
             "대변(외상매출금 등)을 나눠 적고, 아래에서 대차가 맞는지 바로 확인합니다.",
        kw=["입금표", "입금전표", "전표", "현금입금", "통장입금", "차변", "대변"],
        sheets=[
            dict(name="입금표", title="입 금 표", subtitle="RECEIPT VOUCHER", orient="portrait",
                 info=["전표번호", "작성일", "기안", "승인"],
                 rowf=[dict(o=0, c=0, v="차변", a="center")],
                 cols=_voucher(), rows=6, rowh=26,
                 dv=[dict(col=0, list="차변,대변")],
                 dvsheet=[dict(col=1, range=ACCOUNT_RANGE)],
                 summary=_voucher_summary(),
                 notes=["· 입금표는 차변에 '보통예금' 또는 '현금', 대변에 '외상매출금'을 적는 것이 기본입니다.",
                        "· 세금계산서·계산서 번호를 증빙번호에 적어 두면 나중에 매출과 대조하기 쉽습니다.",
                        "· 전표를 끊은 뒤 전표 관리대장에 번호·금액을 그대로 옮겨 적습니다."],
                 sign=["작성자                    (서명)          승인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="payment-voucher", name="출금표", subcat=SUB, kind="xlsx",
        title="출 금 표", accounts=True,
        note="현금·계좌이체로 돈이 나갔을 때 끊는 전표입니다. 차변(비용·외상매입금)과 "
             "대변(보통예금·현금)을 적고, 지급수단과 수령인을 함께 남깁니다.",
        kw=["출금표", "출금전표", "전표", "지출", "계좌이체", "차변", "대변"],
        sheets=[
            dict(name="출금표", title="출 금 표", subtitle="PAYMENT VOUCHER", orient="portrait",
                 info=["전표번호", "작성일", "지급수단", "수령인"],
                 rowf=[dict(o=0, c=0, v="차변", a="center")],
                 cols=_voucher(), rows=6, rowh=26,
                 dv=[dict(col=0, list="차변,대변")],
                 dvsheet=[dict(col=1, range=ACCOUNT_RANGE)],
                 summary=_voucher_summary(),
                 notes=["· 출금표는 차변에 비용(또는 외상매입금), 대변에 '보통예금·현금'을 적습니다.",
                        "· 계좌이체는 이체 확인증, 현금은 영수증(또는 지출결의서)을 붙입니다.",
                        "· 세금계산서를 받은 매입은 공급가액과 세액을 나눠 분개해야 부가세 신고가 맞습니다."],
                 sign=["작성자                    (서명)          승인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="transfer-voucher", name="대체전표", subcat=SUB, kind="xlsx",
        title="대 체 전 표", accounts=True,
        note="현금이 오가지 않고 계정끼리만 옮길 때(미지급금→외상매입금, 선급금→비용 등) "
             "끊는 전표입니다. 차변·대변 계정과 금액만 적습니다.",
        kw=["대체전표", "전표", "대체", "계정대체", "분개", "차변", "대변"],
        sheets=[
            dict(name="대체전표", title="대 체 전 표", subtitle="TRANSFER VOUCHER", orient="portrait",
                 info=["전표번호", "작성일", "대체 사유", "승인"],
                 rowf=[dict(o=0, c=0, v="차변", a="center")],
                 cols=_voucher(), rows=6, rowh=26,
                 dv=[dict(col=0, list="차변,대변")],
                 dvsheet=[dict(col=1, range=ACCOUNT_RANGE)],
                 summary=_voucher_summary(),
                 notes=["· 대표적인 예: 미지급금 → 외상매입금, 선급금 → 원재료매입, 가지급금 정산.",
                        "· 현금·예금이 움직이지 않으므로 통장 잔액과는 관계없습니다.",
                        "· 결산 정리 분개(감가상각·대손 등)도 대체전표로 끊는 경우가 많습니다."],
                 sign=["작성자                    (서명)          승인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="voucher-log", name="전표 관리대장", subcat=SUB, kind="xlsx",
        title="전 표 관 리 대 장", accounts=True,
        note="한 달에 끊은 전표를 번호 순서대로 모으는 대장입니다. 구분별 건수와 금액 합계가 "
             "자동으로 나와, 전표철과 장부를 대조할 때 그대로 씁니다.",
        kw=["전표", "전표대장", "전표관리", "전표철", "입금표", "출금표", "대체전표"],
        sheets=[
            dict(name="전표대장", title="전 표 관 리 대 장", subtitle="VOUCHER REGISTER",
                 orient="landscape",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="전표번호", w=12), dict(h="작성일", w=12, fmt=DATE),
                     dict(h="구분", w=9), dict(h="계정과목", w=14),
                     dict(h="거래처", w=15, a="left"), dict(h="적요", w=24, a="left"),
                     dict(h="금액", w=13, fmt=MONEY), dict(h="증빙번호", w=12),
                     dict(h="전기일", w=12, fmt=DATE), dict(h="결재", w=8),
                 ],
                 rows=25, rowh=21,
                 dv=[dict(col=2, list="입금,출금,대체")],
                 dvsheet=[dict(col=3, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="금액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="입금 전표", cells=[dict(col=6, f='=SUMIF(C{f}:C{l},"입금",G{f}:G{l})')]),
                     dict(label="출금 전표", cells=[dict(col=6, f='=SUMIF(C{f}:C{l},"출금",G{f}:G{l})')]),
                     dict(label="대체 전표", cells=[dict(col=6, f='=SUMIF(C{f}:C{l},"대체",G{f}:G{l})')]),
                     dict(label="전표 건수", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                 ],
                 notes=["· 전표번호는 '0105-03'(1월 5일 세 번째)처럼 일자-순번으로 매기면 찾기 쉽습니다.",
                        "· 전표를 끊은 날 바로 적어 두고, 월말에 전표철 순서와 대장 순서를 맞춰 봅니다.",
                        "· 결재가 끝나지 않은 전표는 결재 칸을 비워 두고 마감 전에 확인합니다."]),
        ],
    ))

    add(dict(
        slug="suspense-receipt", name="가수금 관리대장", subcat=SUB, kind="xlsx",
        title="가 수 금 관 리 대 장", accounts=True,
        note="임시로 받은 돈(가수금)을 정리하는 대장입니다. 입금액과 상계액을 적으면 잔액이 "
             "자동으로 이어져, 오래 남은 가수금이 바로 보입니다.",
        kw=["가수금", "임시수입", "상계", "정리", "예수금", "잔액"],
        sheets=[
            dict(name="가수금", title="가 수 금 관 리 대 장", subtitle="SUSPENSE RECEIPTS",
                 orient="landscape",
                 info=["거래처·성명", "담당자", "확인자"],
                 pre=[dict(label="전월 이월 잔액", key="이월", col=5, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="거래처·성명", w=16, a="left"),
                     dict(h="발생 내용", w=28, a="left"), dict(h="입금액", w=13, fmt=MONEY),
                     dict(h="상계(정리)액", w=14, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY,
                          f='=IF(AND(D{r}="",E{r}=""),"",'
                            '{ref:이월}+SUM($D${f}:D{r})-SUM($E${f}:E{r}))'),
                     dict(h="정리 예정일", w=13, fmt=DATE), dict(h="비고", w=16, a="left"),
                 ],
                 rows=18, rowh=22,
                 summary=[
                     dict(label="입금 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="상계 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="잔액", cells=[dict(col=5, f="=N({ref:이월})+N(D{s0})-N(E{s1})")]),
                 ],
                 notes=["· 가수금은 '무엇인지 아직 정해지지 않은 돈'입니다. 매출·대여금으로 확정되면 그 달에 정리하세요.",
                        "· 오래 남은 가수금은 대표 가지급금으로 보거나 세무조사에서 문제가 될 수 있습니다.",
                        "· 상계할 때는 어떤 계정으로 옮겼는지 비고에 꼭 적어 두세요."]),
        ],
    ))

    add(dict(
        slug="advance-payment", name="가지급금 관리대장", subcat=SUB, kind="xlsx",
        title="가 지 급 금 관 리 대 장", accounts=True,
        note="용도만 정하고 먼저 준 돈(가지급금)과 정산 내역을 적는 대장입니다. 미정산 잔액이 "
             "자동으로 남아 누가 얼마를 아직 정산하지 않았는지 바로 보입니다.",
        kw=["가지급금", "가지급", "정산", "가불금", "미정산", "잔액"],
        sheets=[
            dict(name="가지급금", title="가 지 급 금 관 리 대 장", subtitle="ADVANCE PAYMENT LEDGER",
                 orient="landscape",
                 info=["부서", "담당자", "확인자"],
                 pre=[dict(label="전월 이월 잔액", key="이월", col=6, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="지급일", w=12, fmt=DATE), dict(h="사용인", w=12),
                     dict(h="용도", w=26, a="left"), dict(h="지급액", w=13, fmt=MONEY),
                     dict(h="정산일", w=12, fmt=DATE), dict(h="정산액", w=13, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(D{r}="",F{r}=""),"",'
                            '{ref:이월}+SUM($D${f}:D{r})-SUM($F${f}:F{r}))'),
                     dict(h="미정산 사유", w=18, a="left"),
                 ],
                 rows=18, rowh=22,
                 summary=[
                     dict(label="지급 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="정산 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="미정산 잔액", cells=[dict(col=6, f="=N({ref:이월})+N(D{s0})-N(F{s1})")]),
                 ],
                 notes=["· 가지급금은 3개월 안에 정산하는 것이 원칙입니다. 정산이 늦으면 급여에서 상계하는 회사도 있습니다.",
                        "· 대표 가지급금이 남으면 인정이자·배당으로 과세될 수 있으니 연말 전에 정리하세요.",
                        "· 정산은 영수증(교통비·식비 등)을 붙여 출장비 정산서·지출결의서로 처리합니다."]),
        ],
    ))

    add(dict(
        slug="cash-handover", name="현금 출납 인수인계서", subcat=SUB, kind="docx",
        label="워드(DOCX)",
        note="경리 담당자가 바뀔 때 현금·통장·전표·인감을 넘기고 받는 확인서입니다. "
             "미결 사항을 함께 적어 두면 나중에 책임 소재가 분명해집니다.",
        kw=["인수인계", "인수인계서", "현금", "통장", "전표", "업무이전"],
        blocks=[
            ("title", ("현 금 출 납 인 수 인 계 서", "CASH HANDOVER")),
            ("meta", [("인계자", "", "인수자", ""), ("인계 일시", "20    .    .    .", "장소", ""),
                      ("소속·직위", "", "입회자", "")]),
            ("para", "아래와 같이 현금 출납 업무와 관련 서류·물품을 인수인계합니다."),
            ("heading", "1. 인수인계 내역"),
            ("table", {"head": ["구분", "내역", "수량·금액", "비고"],
                       "widths": [3.4, 8.6, 3.2, 3.2],
                       "rows": 7}),
            ("para", "※ 현금 시재는 인계·인수자가 함께 세어 확인하고, 통장 잔액은 은행 앱 화면을 함께 봅니다."),
            ("heading", "2. 미결 사항 (진행 중인 업무)"),
            ("table", {"head": ["항목", "내용", "처리 예정일", "담당"],
                       "widths": [3.4, 9.4, 3.0, 2.6],
                       "rows": 4}),
            ("heading", "3. 인계 사항 확인"),
            ("lines", 3),
            ("para", "위 서류와 물품을 정확히 인수인계하였음을 확인합니다."),
            ("sign", "인계자"),
            ("note", ["· 인계자와 인수자가 함께 서명하고 사본을 각각 보관합니다.",
                      "· 인감·도장·OTP·비밀번호는 별도 봉투에 넣어 인계하고, 수령 확인을 남깁니다.",
                      "· 미결 전표와 미수금·미지급금은 목록을 만들어 함께 넘깁니다."]),
        ],
    ))

    add(dict(
        slug="transfer-request", name="계좌 이체 신청서", subcat=SUB, kind="xlsx",
        title="계 좌 이 체 신 청 서", accounts=False,
        note="은행에 계좌 이체를 요청할 때 내는 신청서입니다. 이체할 곳과 금액을 여러 건 적고 "
             "합계를 확인할 수 있습니다.",
        kw=["계좌이체", "이체신청", "이체", "은행", "송금", "지급"],
        sheets=[
            dict(name="이체신청", title="계 좌 이 체 신 청 서", subtitle="BANK TRANSFER REQUEST",
                 orient="portrait",
                 info=["출금 계좌", "은행·지점", "예금주", "신청일"],
                 cols=[
                     dict(h="순번", w=6, fmt="0"), dict(h="받는 분 은행", w=14),
                     dict(h="계좌번호", w=20, a="left"), dict(h="예금주", w=12),
                     dict(h="이체금액", w=14, fmt=MONEY), dict(h="이체일", w=12, fmt=DATE),
                     dict(h="사유", w=18, a="left"),
                 ],
                 rows=10, rowh=22,
                 fixed=[[str(i + 1)] for i in range(10)],
                 summary=[
                     dict(label="이체 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="건수", cells=[dict(col=1, f="=COUNTA(B{f}:B{l})", fmt="0")]),
                 ],
                 notes=["· 은행에 내는 이체 신청서는 법인인감 날인과 사업자등록증 사본을 요구하는 경우가 많습니다.",
                        "· 받는 분 예금주와 계좌번호를 두 번 확인하세요. 잘못 보내면 회수 절차가 복잡합니다.",
                        "· 이체 후 이체 결과를 받아 실패 건이 없는지 확인합니다."],
                 sign=["신청인                    (서명)          확인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="bank-reconcile", name="통장·장부 대사표", subcat=SUB, kind="xlsx",
        title="통 장 · 장 부 대 사 표", accounts=False,
        note="통장 잔액과 장부 잔액이 왜 다른지 맞춰 보는 표입니다. 미기장 입금·출금을 넣으면 "
             "조정 후 차이가 0인지 자동으로 판정합니다.",
        kw=["대사", "통장대사", "잔액", "조정", "미기장", "결산"],
        sheets=[
            dict(name="대사표", title="통 장 · 장 부 대 사 표", subtitle="BANK RECONCILIATION",
                 orient="portrait",
                 info=["은행", "계좌번호", "기준일", "작성자"],
                 cols=[
                     dict(h="항목", w=34, a="left"), dict(h="금액", w=17, fmt=MONEY),
                     dict(h="비고", w=30, a="left"),
                 ],
                 rows=6, rowh=26,
                 fixed=[["은행 잔액 (통장)"], ["장부상 예금 잔액"],
                        ["차이 (은행 − 장부)"], ["미기장 입금 (+)"],
                        ["미기장 출금 (−)"], ["조정 후 차이"]],
                 rowf=[dict(o=2, c=1, f="=N(B{f})-N(B{f+1})"),
                       dict(o=5, c=1, f="=N(B{f+2})-N(B{f+3})+N(B{f+4})")],
                 summary=[dict(label="확인", fill=None,
                               cells=[dict(col=1, f='=IF(ABS(B{f+5})<1,"일치","차이 있음 — 원인 확인")')])],
                 notes=["· 차이가 나면 미결제 수표·카드 승인·자동이체·이자·수수료를 먼저 확인하세요.",
                        "· '미기장 입금'은 통장에는 들어왔는데 장부에 아직 안 적은 돈입니다.",
                        "· 매월 말에 통장과 장부 잔액을 맞추는 것이 결산의 첫 단계입니다."],
                 sign=["작성자                    (서명)          확인자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="loan-ledger", name="차입금·대여금 관리대장", subcat=SUB, kind="xlsx",
        title="차 입 금 · 대 여 금 관 리 대 장", accounts=True,
        note="은행 차입금과 회사가 빌려준 돈을 한 표에 관리합니다. 금액·금리·상환 누계를 적으면 "
             "월 이자와 남은 잔액이 자동으로 계산됩니다.",
        kw=["차입금", "대여금", "대출", "이자", "상환", "만기"],
        sheets=[
            dict(name="차입대여", title="차 입 금 · 대 여 금 관 리 대 장",
                 subtitle="LOAN LEDGER", orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="구분", w=8), dict(h="거래처·금융기관", w=18, a="left"),
                     dict(h="계약일", w=12, fmt=DATE), dict(h="만기일", w=12, fmt=DATE),
                     dict(h="금액", w=14, fmt=MONEY), dict(h="금리(연)", w=10, fmt=PCT),
                     dict(h="월 이자", w=12, fmt=MONEY,
                          f='=IF(OR(E{r}="",F{r}=""),"",ROUND(E{r}*F{r}/12,0))'),
                     dict(h="상환 누계", w=13, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY, f='=IF(E{r}="","",N(E{r})-N(H{r}))'),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=12, rowh=23,
                 dv=[dict(col=0, list="차입,대여")],
                 summary=[
                     dict(label="차입 잔액", cells=[dict(col=8, f='=SUMIF(A{f}:A{l},"차입",I{f}:I{l})')]),
                     dict(label="대여 잔액", cells=[dict(col=8, f='=SUMIF(A{f}:A{l},"대여",I{f}:I{l})')]),
                     dict(label="월 이자 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 차입금은 만기일과 금리 변동(고정·변동)을 함께 적어 두면 자금 계획에 도움이 됩니다.",
                        "· 이자는 발생주의로 매월 계상하고, 실제 납부일과 다르면 미지급이자로 잡습니다.",
                        "· 가지급금·가수금과 섞이지 않도록 '대여금'은 계약서가 있는 건만 적으세요."]),
        ],
    ))

    add(dict(
        slug="deposit-clear", name="예수금 정리대장", subcat=SUB, kind="xlsx",
        title="예 수 금 정 리 대 장", accounts=True,
        note="급여에서 뗀 원천세·4대보험료를 납부할 때까지 잠시 맡아 둔 돈(예수금)을 월별로 "
             "정리하는 대장입니다. 납부액과 차액이 자동으로 맞춰집니다.",
        kw=["예수금", "4대보험", "원천세", "납부", "정리", "공제"],
        sheets=[
            dict(name="예수금", title="예 수 금 정 리 대 장", subtitle="PAYROLL WITHHOLDING CLEARING",
                 orient="landscape",
                 info=["귀속 연도", "작성자", "확인자"],
                 cols=[
                     dict(h="귀속월", w=9), dict(h="소득세", w=11, fmt=MONEY),
                     dict(h="지방소득세", w=11, fmt=MONEY), dict(h="건강보험", w=11, fmt=MONEY),
                     dict(h="국민연금", w=11, fmt=MONEY), dict(h="고용보험", w=11, fmt=MONEY),
                     dict(h="합계", w=12, fmt=MONEY,
                          f='=IF(COUNT(B{r}:F{r})=0,"",SUM(B{r}:F{r}))'),
                     dict(h="납부일", w=12, fmt=DATE), dict(h="납부액", w=12, fmt=MONEY),
                     dict(h="차액", w=11, fmt=MONEY, f='=IF(G{r}="","",N(G{r})-N(I{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 summary=[
                     dict(label="합계 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="납부 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="차액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                 ],
                 notes=["· 급여 공제액은 예수금으로 잡아 두었다가 납부할 때 상계합니다.",
                        "· 납부하고 남은 금액은 다음 달로 이월해 다음 납부 때 함께 정리하세요.",
                        "· 4대보험은 사업장 부담분이 따로 있어, 급여 공제액과 납부 고지액이 다를 수 있습니다."]),
        ],
    ))

    # ================================================== 매입매출
    add(dict(
        slug="customer-sales-collection", name="거래처별 매출·수금 관리대장", subcat=SUB2, kind="xlsx",
        title="거 래 처 별 매 출 · 수 금 관 리 대 장", accounts=False,
        note="거래처마다 이월 미수와 이번 매출, 수금 수단별 금액, 남은 잔액을 한 줄로 보는 표입니다. "
             "현금·통장·카드·어음으로 나눠 적어 통장 대사와 어음 관리에 바로 씁니다.",
        kw=["매출수금", "거래처별", "수금", "미수", "매출관리", "어음", "잔액"],
        sheets=[
            dict(name="매출수금", title="거 래 처 별 매 출 · 수 금 관 리 대 장",
                 subtitle="SALES & COLLECTION BY CUSTOMER", orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="사업자번호", w=14),
                     dict(h="이월 미수", w=13, fmt=MONEY), dict(h="매출(공급가액)", w=14, fmt=MONEY),
                     dict(h="매출(세액)", w=12, fmt=MONEY),
                     dict(h="수금(현금)", w=12, fmt=MONEY), dict(h="수금(통장)", w=12, fmt=MONEY),
                     dict(h="수금(카드)", w=12, fmt=MONEY), dict(h="수금(어음)", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(COUNT(D{r}:I{r})=0,"",N(C{r})+N(D{r})+N(E{r})'
                            '-N(F{r})-N(G{r})-N(H{r})-N(I{r}))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=18, rowh=22,
                 summary=[
                     dict(label="이월 미수 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="매출 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})"), dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="수금 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})"), dict(col=6, f="=SUM(G{f}:G{l})"),
                                             dict(col=7, f="=SUM(H{f}:H{l})"), dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="잔액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                 ],
                 notes=["· 수금은 들어온 수단별로 나눠 적으면 통장 대사와 어음 만기 관리가 쉬워집니다.",
                        "· 어음으로 받은 돈은 '받을어음 관리대장'에 만기일·은행을 따로 적어 두세요.",
                        "· 잔액이 마이너스면 선수금이거나 수금을 잘못 적은 경우입니다."]),
        ],
    ))

    add(dict(
        slug="ar-ledger", name="매출채권 관리대장", subcat=SUB2, kind="xlsx",
        title="매 출 채 권 관 리 대 장", accounts=False,
        note="외상·어음으로 생긴 매출채권을 건별로 관리하는 대장입니다. 회수 예정일과 잔액으로 "
             "연체일수를 계산해, 오래된 채권부터 독촉할 수 있습니다.",
        kw=["매출채권", "외상매출금", "회수", "연체", "잔액", "채권"],
        sheets=[
            dict(name="매출채권", title="매 출 채 권 관 리 대 장", subtitle="ACCOUNTS RECEIVABLE",
                 orient="landscape",
                 info=["기준 기간", "담당자", "확인자"],
                 cols=[
                     dict(h="발생일", w=12, fmt=DATE), dict(h="거래처", w=16, a="left"),
                     dict(h="구분", w=9), dict(h="공급가액", w=12, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY), dict(h="합계", w=12, fmt=MONEY,
                          f='=IF(D{r}="","",D{r}+N(E{r}))'),
                     dict(h="회수예정일", w=13, fmt=DATE), dict(h="회수일", w=12, fmt=DATE),
                     dict(h="회수액", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY, f='=IF(F{r}="","",N(F{r})-N(I{r}))'),
                     dict(h="연체일수", w=10, fmt="0",
                          f='=IF(OR(G{r}="",J{r}=""),"",IF(J{r}>0,MAX(0,TODAY()-G{r}),""))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=20, rowh=21,
                 dv=[dict(col=2, list="외상,어음,카드")],
                 summary=[
                     dict(label="합계 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="회수 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="잔액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                     dict(label="90일 초과 건", cells=[dict(col=10, f='=COUNTIF(K{f}:K{l},">90")&"건"', fmt="General")]),
                 ],
                 notes=["· 연체일수는 오늘 날짜 기준으로 자동 계산됩니다(파일을 열 때마다 갱신).",
                        "· 회수액이 여러 번 나뉘면 줄을 나눠 적고, 마지막 회수일에 전체를 적습니다.",
                        "· 90일을 넘긴 채권은 대손(못 받을 돈) 검토 대상이므로 대표와 상의하세요."]),
        ],
    ))

    add(dict(
        slug="ap-ledger", name="매입채무 관리대장", subcat=SUB2, kind="xlsx",
        title="매 입 채 무 관 리 대 장", accounts=False,
        note="외상·어음으로 생긴 매입채무와 지급 일정을 건별로 관리하는 대장입니다. 지급예정일이 "
             "지난 건이 자동으로 표시되어 자금 계획을 세울 수 있습니다.",
        kw=["매입채무", "외상매입금", "지급", "지급예정", "잔액", "채무"],
        sheets=[
            dict(name="매입채무", title="매 입 채 무 관 리 대 장", subtitle="ACCOUNTS PAYABLE",
                 orient="landscape",
                 info=["기준 기간", "담당자", "확인자"],
                 cols=[
                     dict(h="발생일", w=12, fmt=DATE), dict(h="거래처", w=16, a="left"),
                     dict(h="구분", w=9), dict(h="공급가액", w=12, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY), dict(h="합계", w=12, fmt=MONEY,
                          f='=IF(D{r}="","",D{r}+N(E{r}))'),
                     dict(h="지급예정일", w=13, fmt=DATE), dict(h="지급일", w=12, fmt=DATE),
                     dict(h="지급액", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY, f='=IF(F{r}="","",N(F{r})-N(I{r}))'),
                     dict(h="지연일수", w=10, fmt="0",
                          f='=IF(OR(G{r}="",J{r}=""),"",IF(J{r}>0,MAX(0,TODAY()-G{r}),""))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=20, rowh=21,
                 dv=[dict(col=2, list="외상,어음,카드")],
                 summary=[
                     dict(label="합계 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="지급 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="잔액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                     dict(label="지급 지연 건", cells=[dict(col=10, f='=COUNTIF(K{f}:K{l},">0")&"건"', fmt="General")]),
                 ],
                 notes=["· 결제 조건(30일·60일·현금)을 거래처별로 확인해 지급예정일을 적으세요.",
                        "· 지급일이 몰리면 자금이 부족해지므로 '지급기일 관리표'와 함께 봅니다.",
                        "· 어음으로 지급한 건은 발행일·만기일을 지급어음 관리대장에 따로 적습니다."]),
        ],
    ))

    add(dict(
        slug="collection-log", name="수금 관리표", subcat=SUB2, kind="xlsx",
        title="수 금 관 리 표", accounts=False,
        note="들어온 돈을 수금일·거래처·입금 수단별로 적는 표입니다. 수단별 합계가 자동으로 "
             "나와 통장·현금·카드·어음 합계를 한 번에 확인할 수 있습니다.",
        kw=["수금", "입금", "수금표", "통장", "현금", "어음", "수납"],
        sheets=[
            dict(name="수금", title="수 금 관 리 표", subtitle="COLLECTION LOG", orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="수금일", w=12, fmt=DATE), dict(h="거래처", w=18, a="left"),
                     dict(h="수금액", w=14, fmt=MONEY), dict(h="입금 구분", w=12),
                     dict(h="입금 계좌", w=16, a="left"), dict(h="담당", w=10),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=20, rowh=21,
                 dv=[dict(col=3, list="현금,통장,카드,어음")],
                 summary=[
                     dict(label="수금 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="현금", cells=[dict(col=2, f='=SUMIF(D{f}:D{l},"현금",C{f}:C{l})')]),
                     dict(label="통장", cells=[dict(col=2, f='=SUMIF(D{f}:D{l},"통장",C{f}:C{l})')]),
                     dict(label="카드", cells=[dict(col=2, f='=SUMIF(D{f}:D{l},"카드",C{f}:C{l})')]),
                     dict(label="어음", cells=[dict(col=2, f='=SUMIF(D{f}:D{l},"어음",C{f}:C{l})')]),
                 ],
                 notes=["· 수금을 받은 사람과 입금을 확인하는 사람을 나누면 착오와 횡령을 막을 수 있습니다.",
                        "· 어음으로 받은 경우 만기일·은행을 받을어음 관리대장에 반드시 적으세요.",
                        "· 수금한 날 바로 적어 두면 월말에 미수금과 어긋나는 일이 줄어듭니다."]),
        ],
    ))

    add(dict(
        slug="credit-limit", name="여신한도 관리대장", subcat=SUB2, kind="xlsx",
        title="여 신 한 도 관 리 대 장", accounts=False,
        note="거래처별로 외상 거래 한도와 남은 한도를 관리하는 대장입니다. 한도 초과 거래처가 "
             "자동으로 표시되어 추가 외상 거래를 막을 수 있습니다.",
        kw=["여신", "한도", "외상한도", "신용", "거래처", "담보"],
        sheets=[
            dict(name="여신한도", title="여 신 한 도 관 리 대 장", subtitle="CREDIT LIMIT LEDGER",
                 orient="landscape",
                 info=["기준월", "담당자", "확인자"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="결제 조건", w=12),
                     dict(h="여신 한도", w=14, fmt=MONEY), dict(h="전월 잔액", w=13, fmt=MONEY),
                     dict(h="당월 매출", w=13, fmt=MONEY), dict(h="당월 수금", w=13, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY,
                          f='=IF(C{r}="","",N(D{r})+N(E{r})-N(F{r}))'),
                     dict(h="잔여 한도", w=14, fmt=MONEY, f='=IF(C{r}="","",N(C{r})-N(G{r}))'),
                     dict(h="상태", w=10,
                          f='=IF(C{r}="","",IF(G{r}>C{r},"한도 초과",IF(G{r}>C{r}*0.9,"주의","정상")))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=22,
                 summary=[
                     dict(label="한도 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="잔액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="한도 초과", cells=[dict(col=8, f='=COUNTIF(I{f}:I{l},"한도 초과")&"곳"', fmt="General")]),
                 ],
                 notes=["· 한도를 넘는 거래는 대표 승인 후 진행하고, 승인일을 비고에 남기세요.",
                        "· 결제 조건(30일·60일·현금)을 거래처별로 정해 두면 독촉할 때 근거가 됩니다.",
                        "· 한도의 90%를 넘으면 '주의'로 표시되니, 수금을 앞당기거나 다음 거래를 보류하세요."]),
        ],
    ))

    add(dict(
        slug="ar-aging", name="미수금 연령표", subcat=SUB2, kind="xlsx",
        title="미 수 금 연 령 표 ( 3 0 · 6 0 · 9 0 일 )", accounts=False,
        note="받지 못한 돈을 30·60·90일로 나눠 보는 표입니다. 발생일과 회수액만 적으면 경과일과 "
             "연령구간이 자동으로 계산되고, 90일 초과분은 대손 검토 대상으로 잡힙니다.",
        kw=["미수금", "연령", "30일", "60일", "90일", "대손", "채권"],
        sheets=[
            dict(name="미수금 발생내역", title="미 수 금 발 생 내 역",
                 subtitle="RECEIVABLES AGING DETAIL", orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="발생일", w=12, fmt=DATE),
                     dict(h="금액", w=14, fmt=MONEY), dict(h="회수액", w=13, fmt=MONEY),
                     dict(h="잔액", w=14, fmt=MONEY, f='=IF(B{r}="","",N(C{r})-N(D{r}))'),
                     dict(h="경과일", w=9, fmt="0", f='=IF(B{r}="","",TODAY()-B{r})'),
                     dict(h="연령구분", w=12,
                          f='=IF(E{r}="","",IF(E{r}<=0,"회수완료",IF(F{r}<=30,"30일 이내",'
                            'IF(F{r}<=60,"31~60일",IF(F{r}<=90,"61~90일","90일 초과")))))'),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=22, rowh=21,
                 summary=[
                     dict(label="잔액 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="30일 이내", cells=[dict(col=4, f='=SUMIF(G{f}:G{l},"30일 이내",E{f}:E{l})')]),
                     dict(label="31~60일", cells=[dict(col=4, f='=SUMIF(G{f}:G{l},"31~60일",E{f}:E{l})')]),
                     dict(label="61~90일", cells=[dict(col=4, f='=SUMIF(G{f}:G{l},"61~90일",E{f}:E{l})')]),
                     dict(label="90일 초과", cells=[dict(col=4, f='=SUMIF(G{f}:G{l},"90일 초과",E{f}:E{l})')]),
                     dict(label="90일 초과 건수", cells=[dict(col=4, f='=COUNTIF(G{f}:G{l},"90일 초과")&"건"', fmt="General")]),
                 ],
                 notes=["· 경과일은 발생일부터 오늘까지로 자동 계산됩니다(파일을 열 때마다 갱신).",
                        "· 90일을 넘긴 채권은 대손충당금·대손상각 검토 대상입니다.",
                        "· '거래처별 요약' 시트에서 거래처별로 30·60·90일 구간 금액을 볼 수 있습니다."]),
            dict(name="거래처별 요약", title="거 래 처 별 미 수 금 요 약", subtitle="AGING BY CUSTOMER",
                 orient="landscape",
                 info=None,
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="총 잔액", w=14, fmt=MONEY),
                     dict(h="30일 이내", w=13, fmt=MONEY), dict(h="31~60일", w=13, fmt=MONEY),
                     dict(h="61~90일", w=13, fmt=MONEY), dict(h="90일 초과", w=13, fmt=MONEY),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=12, rowh=23,
                 rowf=[dict(o=i, c=c,
                            f="=SUMIFS('미수금 발생내역'!$E$8:$E$29,'미수금 발생내역'!$A$8:$A$29,$A{r}"
                              ",'미수금 발생내역'!$G$8:$G$29,%s)" % crit, fmt=MONEY)
                       for i in range(12) for c, crit in [(1, '"<>"'), (2, '"30일 이내"'),
                                                          (3, '"31~60일"'), (4, '"61~90일"'),
                                                          (5, '"90일 초과"')]],
                 summary=[dict(label="합계", cells=[dict(col=i, f="=SUM(%s{f}:%s{l})" % (L(i), L(i)))
                                                  for i in range(1, 6)])],
                 notes=["· 거래처 이름을 적으면 아래 표에 구간별 잔액이 자동으로 모입니다.",
                        "· 총 잔액은 '미수금 발생내역'의 잔액 합계입니다(회수 완료 건 포함)."]),
        ],
    ))

    add(dict(
        slug="notes-receivable", name="받을어음 관리대장", subcat=SUB2, kind="xlsx",
        title="받 을 어 음 관 리 대 장", accounts=False,
        note="어음으로 받은 돈의 만기일·은행·할인 여부를 관리하는 대장입니다. 오늘부터 만기까지 "
             "남은 날(D-day)이 자동으로 표시되어 만기 전에 자금을 준비할 수 있습니다.",
        kw=["받을어음", "어음", "만기", "할인", "추심", "은행", "어음관리"],
        sheets=[
            dict(name="받을어음", title="받 을 어 음 관 리 대 장", subtitle="NOTES RECEIVABLE",
                 orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="어음번호", w=14), dict(h="발행인", w=16, a="left"),
                     dict(h="은행·지점", w=15, a="left"), dict(h="발행일", w=12, fmt=DATE),
                     dict(h="만기일", w=12, fmt=DATE), dict(h="액면금액", w=14, fmt=MONEY),
                     dict(h="수취일", w=12, fmt=DATE), dict(h="처리", w=10),
                     dict(h="할인료", w=11, fmt=MONEY), dict(h="결제일", w=12, fmt=DATE),
                     dict(h="D-day", w=9, fmt="0",
                          f='=IF(E{r}="","",IF(J{r}<>"","결제",E{r}-TODAY()))'),
                     dict(h="비고", w=13, a="left"),
                 ],
                 rows=15, rowh=22,
                 dv=[dict(col=7, list="보관,할인,추심,배서")],
                 summary=[
                     dict(label="액면금액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="할인료 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="만기 미도래", cells=[dict(col=5, f='=SUMIF(K{f}:K{l},">0",F{f}:F{l})')]),
                     dict(label="결제 완료", cells=[dict(col=5, f='=SUMIF(K{f}:K{l},"결제",F{f}:F{l})')]),
                 ],
                 notes=["· 만기일 3일 전에는 결제 계좌 잔액을 확인하세요(부도 방지).",
                        "· 할인은 만기 전에 현금이 필요할 때 쓰며, 할인료와 은행 한도를 함께 확인합니다.",
                        "· 어음번호와 발행은행을 정확히 적어야 분실·부도 때 바로 대응할 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="notes-payable", name="지급어음 관리대장", subcat=SUB2, kind="xlsx",
        title="지 급 어 음 관 리 대 장", accounts=False,
        note="회사가 발행한 어음의 만기와 결제 여부를 관리하는 대장입니다. 만기일이 다가오는 "
             "어음이 자동으로 표시되어 결제 자금을 미리 준비할 수 있습니다.",
        kw=["지급어음", "어음발행", "만기", "결제", "부도", "은행"],
        sheets=[
            dict(name="지급어음", title="지 급 어 음 관 리 대 장", subtitle="NOTES PAYABLE",
                 orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="어음번호", w=14), dict(h="수취인", w=16, a="left"),
                     dict(h="은행·지점", w=15, a="left"), dict(h="발행일", w=12, fmt=DATE),
                     dict(h="만기일", w=12, fmt=DATE), dict(h="금액", w=14, fmt=MONEY),
                     dict(h="결제일", w=12, fmt=DATE), dict(h="결제 여부", w=10),
                     dict(h="D-day", w=9, fmt="0",
                          f='=IF(E{r}="","",IF(G{r}<>"","결제",E{r}-TODAY()))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=22,
                 dv=[dict(col=7, list="결제,미결제,연장")],
                 summary=[
                     dict(label="금액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="미결제 금액", cells=[dict(col=5, f='=SUMIF(H{f}:H{l},"미결제",F{f}:F{l})')]),
                     dict(label="7일 내 만기", cells=[dict(col=5, f='=SUMIFS(F{f}:F{l},I{f}:I{l},">=0",I{f}:I{l},"<=7")')]),
                 ],
                 notes=["· 만기 7일 전까지 결제 계좌에 금액을 준비해 두세요. 부도는 회사 신용에 치명적입니다.",
                        "· 만기를 연장하면 원 어음과 새 어음을 함께 적고 비고에 사유를 남깁니다.",
                        "· 어음 발행 한도(은행 약정)를 넘지 않았는지 매월 확인하세요."]),
        ],
    ))

    add(dict(
        slug="returns-discounts", name="반품·에누리 관리대장", subcat=SUB2, kind="xlsx",
        title="반 품 · 에 누 리 관 리 대 장", accounts=False,
        note="물건이 돌아오거나 값을 깎아 줄 때 처리 내역을 적는 대장입니다. 수정세금계산서 발급 "
             "여부까지 함께 남겨 부가세 신고 때 매출을 정확히 줄일 수 있습니다.",
        kw=["반품", "에누리", "할인", "수정세금계산서", "매출차감", "환입"],
        sheets=[
            dict(name="반품에누리", title="반 품 · 에 누 리 관 리 대 장", subtitle="RETURNS & ALLOWANCES",
                 orient="landscape",
                 info=["귀속월", "담당자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="거래처", w=16, a="left"),
                     dict(h="구분", w=9), dict(h="품목·내용", w=22, a="left"),
                     dict(h="수량", w=8, fmt="0.0"), dict(h="공급가액", w=13, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY, f='=IF(F{r}="","",ROUND(F{r}*0.1,0))'),
                     dict(h="합계", w=12, fmt=MONEY, f='=IF(F{r}="","",F{r}+N(G{r}))'),
                     dict(h="처리 방법", w=16),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=22,
                 dv=[dict(col=8, list="수정세금계산서,매출차감,현금환불,다음 거래 상계")],
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="세액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="반품", cells=[dict(col=5, f='=SUMIF(C{f}:C{l},"반품",F{f}:F{l})')]),
                     dict(label="에누리·할인", cells=[dict(col=5, f='=SUMIF(C{f}:C{l},"에누리",F{f}:F{l})'
                                                      + '+SUMIF(C{f}:C{l},"할인",F{f}:F{l})')]),
                 ],
                 notes=["· 반품·에누리는 수정세금계산서를 발급해 매출을 줄이는 것이 원칙입니다.",
                        "· 수정세금계산서는 사유가 발생한 달의 다음 달 10일까지 발급합니다.",
                        "· 현금으로 돌려준 경우에는 출금표(전표)도 함께 끊어야 장부가 맞습니다."]),
        ],
    ))

    add(dict(
        slug="sales-daily", name="매출 일계표", subcat=SUB2, kind="xlsx",
        title="매 출 일 계 표", accounts=True,
        note="거래처별 판매를 하루 단위로 모으는 표입니다. 수량과 단가를 적으면 공급가액·부가세·"
             "합계가 자동으로 계산되어 매출장과 세금계산서 발행에 그대로 씁니다.",
        kw=["매출일계", "일계표", "매출", "판매", "부가세", "세금계산서"],
        sheets=[
            dict(name="매출일계", title="매 출 일 계 표", subtitle="DAILY SALES SHEET", orient="landscape",
                 info=["일자", "담당자", "확인자"],
                 cols=[
                     dict(h="거래처", w=16, a="left"), dict(h="품목·내용", w=22, a="left"),
                     dict(h="수량", w=9, fmt="0.0"), dict(h="단가", w=12, fmt=MONEY),
                     dict(h="공급가액", w=13, fmt=MONEY, f='=IF(D{r}="","",ROUND(C{r}*D{r},0))'),
                     dict(h="세액", w=11, fmt=MONEY, f='=IF(E{r}="","",ROUND(E{r}*0.1,0))'),
                     dict(h="합계", w=12, fmt=MONEY, f='=IF(E{r}="","",E{r}+N(F{r}))'),
                     dict(h="수금 여부", w=10), dict(h="비고", w=16, a="left"),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=7, list="수금,외상,카드,어음")],
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="세액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 단가는 부가세 별도 기준으로 적으세요(포함이면 단가에서 나눠 적습니다).",
                        "· 외상으로 적은 건은 매출채권 관리대장에 그대로 옮겨 적습니다.",
                        "· 하루 마감 뒤 이 표의 합계와 금고·통장 입금을 대조하면 누락을 막을 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="price-list", name="거래처별 단가 관리표", subcat=SUB2, kind="xlsx",
        title="거 래 처 별 단 가 관 리 표", accounts=False,
        note="거래처마다 적용하는 품목 단가와 적용 기간을 관리하는 표입니다. 단가가 바뀌면 "
             "기간을 나눠 적어, 청구할 때 어느 단가를 써야 하는지 헷갈리지 않습니다.",
        kw=["단가", "단가표", "거래처단가", "가격", "견적", "적용기간"],
        sheets=[
            dict(name="단가표", title="거 래 처 별 단 가 관 리 표", subtitle="PRICE LIST BY CUSTOMER",
                 orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="품목", w=20, a="left"),
                     dict(h="규격", w=14, a="left"), dict(h="단가", w=13, fmt=MONEY),
                     dict(h="부가세", w=9), dict(h="적용 시작일", w=13, fmt=DATE),
                     dict(h="적용 종료일", w=13, fmt=DATE), dict(h="할인율", w=9, fmt=PCT),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=4, list="별도,포함")],
                 summary=[
                     dict(label="단가 건수", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                     dict(label="평균 단가", cells=[dict(col=3, f='=IF(COUNT(D{f}:D{l})=0,"",ROUND(AVERAGE(D{f}:D{l}),0))')]),
                 ],
                 notes=["· '부가세 별도'인지 '포함'인지 꼭 표시하세요. 청구 금액이 달라집니다.",
                        "· 단가를 올릴 때는 기존 줄의 적용 종료일을 적고 새 줄을 추가합니다(이력이 남습니다).",
                        "· 단가표는 영업 담당에게 공유하고, 바뀔 때마다 기준일을 갱신하세요."]),
        ],
    ))

    return S
