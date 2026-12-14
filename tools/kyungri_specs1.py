#!/usr/bin/env python3
"""경리부 서식 1/4 — 회계장부(11종)·세무회계(11종).

표 구성은 5년차 경리가 실제로 쓰는 순서(일계 → 월계 → 시산 → 신고)를 따랐습니다.
금액 칸에는 합계·부가세(10%)·잔액 수식이 들어가고, 계정과목은 표준 계정과목 시트에서
고르거나 직접 적을 수 있습니다.
"""
from kyungri_core import ACCOUNT_RANGE, DATE, MONEY, PCT, L

SUB = "회계장부"
SUB2 = "세무회계"


def _month_cols(n, start=1):
    return [dict(col=i, f="=SUM(%s{f}:%s{l})" % (L(i), L(i)), fmt=MONEY) for i in range(start, n)]


def specs():
    S = []
    add = S.append

    # ================================================== 회계장부
    add(dict(
        slug="cash-daybook", name="현금출납일계표", subcat=SUB, kind="xlsx",
        title="현 금 출 납 일 계 표", accounts=True,
        note="현금이 오간 날의 수입·지출을 시간 순서대로 적고 전일 이월·차일 이월까지 맞추는 일계표입니다. "
             "수입·지출을 적으면 잔액이 자동으로 따라오고, 12개월 월계표로 이어집니다.",
        kw=["현금출납", "일계표", "현금출납부", "현금출납장", "시재", "일보", "금일계"],
        sheets=[
            dict(name="일계표", title="현 금 출 납 일 계 표", subtitle="DAILY CASH BOOK",
                 orient="portrait",
                 info=["귀속 연월 (      년      월)", "작성자", "확인자"],
                 pre=[dict(label="전일 이월 잔액", key="이월", col=7, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일", w=6), dict(h="적요", w=26, a="left"),
                     dict(h="거래처", w=13, a="left"), dict(h="증빙번호", w=11),
                     dict(h="계정과목", w=13), dict(h="수입", w=11, fmt=MONEY),
                     dict(h="지출", w=11, fmt=MONEY),
                     dict(h="잔액", w=12, fmt=MONEY,
                          f='=IF(AND(F{r}="",G{r}=""),"",'
                            '{ref:이월}+SUM($F${f}:F{r})-SUM($G${f}:G{r}))'),
                     dict(h="비고", w=11, a="left"),
                 ],
                 rows=31, rowh=20, dvsheet=[dict(col=4, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="금일 수입 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="금일 지출 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="차일 이월 잔액", cells=[dict(col=7, f='=IF(AND(F{s0}="",G{s1}=""),"",N({ref:이월})+N(F{s0})-N(G{s1}))')]),
                 ],
                 notes=["· 증빙(영수증·전표) 순서대로 적고, 하루 마감 때 시재와 잔액을 맞춥니다.",
                        "· 잔액이 마이너스면 가지급금·가수금으로 임시 처리한 건이 있는지 먼저 확인하세요.",
                        "· 월계표 시트에 이 달의 금일 수입·지출 계를 옮겨 적으면 연간 흐름이 이어집니다."],
                 sign=["작성자                    (서명)          확인자                    (서명)"]),
            dict(name="월계표", title="현 금 출 납 월 계 표", subtitle="MONTHLY CASH SUMMARY",
                 orient="portrait",
                 info=["귀속 연도 (      년)"],
                 pre=[dict(label="전년도 이월 잔액", key="연초", col=3, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="월", w=10), dict(h="수입 계", w=14, fmt=MONEY),
                     dict(h="지출 계", w=14, fmt=MONEY),
                     dict(h="잔액", w=15, fmt=MONEY,
                          f='=IF(AND(B{r}="",C{r}=""),"",'
                            '{ref:연초}+SUM($B${f}:B{r})-SUM($C${f}:C{r}))'),
                     dict(h="비고", w=26, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 summary=[
                     dict(label="연간 수입 계", cells=[dict(col=1, f="=SUM(B{f}:B{l})")]),
                     dict(label="연간 지출 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="연말 잔액", cells=[dict(col=3, f='=IF(AND(B{s0}="",C{s1}=""),"",N({ref:연초})+N(B{s0})-N(C{s1}))')]),
                 ],
                 notes=["· 일계표의 '금일 수입 계·지출 계'를 그 달 줄에 적으면 잔액이 자동으로 이어집니다.",
                        "· 12월 잔액은 다음 해 일계표의 '전일 이월'로 넘깁니다."]),
        ],
    ))

    add(dict(
        slug="bank-book", name="보통예금 입출금 대장", subcat=SUB, kind="xlsx",
        title="보 통 예 금 입 출 금 대 장", accounts=True,
        note="통장 하나에 대한 입출금 장부입니다. 거래처·증빙·계정과목을 함께 적어 두면 "
             "통장 대사와 부가세 신고 때 그대로 씁니다.",
        kw=["보통예금", "통장", "입출금", "예금출납", "통장정리", "계좌"],
        sheets=[
            dict(name="입출금", title="보 통 예 금 입 출 금 대 장", subtitle="BANK ACCOUNT LEDGER",
                 orient="landscape",
                 info=["은행", "계좌번호", "예금주", "조회 기간"],
                 pre=[dict(label="전월 이월 잔액", key="이월", col=7, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="거래일자", w=12, fmt=DATE), dict(h="적요", w=24, a="left"),
                     dict(h="거래처", w=14, a="left"), dict(h="증빙번호", w=11),
                     dict(h="계정과목", w=13), dict(h="입금", w=12, fmt=MONEY),
                     dict(h="출금", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(F{r}="",G{r}=""),"",'
                            '{ref:이월}+SUM($F${f}:F{r})-SUM($G${f}:G{r}))'),
                     dict(h="통장 확인", w=8),
                 ],
                 rows=30, rowh=20, dvsheet=[dict(col=4, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="입금 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="출금 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="월말 잔액", cells=[dict(col=7, f='=IF(AND(F{s0}="",G{s1}=""),"",N({ref:이월})+N(F{s0})-N(G{s1}))')]),
                 ],
                 notes=["· 통장 거래는 하루에 한 번, 통장 잔액과 이 대장의 잔액을 맞춰 두세요.",
                        "· 카드·자동이체는 승인일과 출금일이 다릅니다. 출금된 날 적고 승인일을 비고에 남깁니다.",
                        "· 미결제 전표가 있으면 잔액이 어긋나므로 '통장·장부 대사표'로 한 번 더 확인합니다."]),
        ],
    ))

    add(dict(
        slug="check-account", name="당좌예금 출납장", subcat=SUB, kind="xlsx",
        title="당 좌 예 금 출 납 장", accounts=True,
        note="수표를 발행하는 계좌의 출납장입니다. 수표번호와 결제일을 함께 적어 두면 "
             "부도·분실 때 바로 확인할 수 있습니다.",
        kw=["당좌예금", "수표", "수표발행", "출납장", "당좌"],
        sheets=[
            dict(name="출납장", title="당 좌 예 금 출 납 장", subtitle="CHECKING ACCOUNT LEDGER",
                 orient="landscape",
                 info=["은행", "계좌번호", "수표 시작번호", "조회 기간"],
                 pre=[dict(label="전월 이월 잔액", key="이월", col=6, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="발행일", w=12, fmt=DATE), dict(h="수표번호", w=12),
                     dict(h="적요", w=24, a="left"), dict(h="거래처", w=14, a="left"),
                     dict(h="입금", w=12, fmt=MONEY), dict(h="출금(수표)", w=13, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(E{r}="",F{r}=""),"",'
                            '{ref:이월}+SUM($E${f}:E{r})-SUM($F${f}:F{r}))'),
                     dict(h="결제일", w=12, fmt=DATE), dict(h="비고", w=12, a="left"),
                 ],
                 rows=25, rowh=20,
                 summary=[
                     dict(label="입금 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="출금 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="발행 수표 매수", cells=[dict(col=1, f="=COUNTA(B{f}:B{l})", fmt="0")]),
                     dict(label="잔액", cells=[dict(col=6, f='=IF(AND(E{s0}="",F{s1}=""),"",N({ref:이월})+N(E{s0})-N(F{s1}))')]),
                 ],
                 notes=["· 수표를 끊을 때마다 수표번호를 적어 두면 부도·분실 때 바로 확인됩니다.",
                        "· 선일자수표는 발행일이 아니라 실제 결제일에 통장에서 빠집니다. 결제일 칸에 적으세요.",
                        "· 수표 발행 한도와 당좌 차월 약정을 함께 확인해 두세요."]),
        ],
    ))

    add(dict(
        slug="purchase-book", name="매입장(거래처별)", subcat=SUB, kind="xlsx",
        title="매 입 장 ( 거 래 처 별 )", accounts=True,
        note="거래처 하나의 매입과 대금 지급을 한 줄씩 적는 장부입니다. 공급가액을 적으면 "
             "부가세(10%)와 합계·미지급 잔액이 자동으로 계산됩니다.",
        kw=["매입장", "매입대장", "외상매입금", "매입처", "지급", "거래처원장"],
        sheets=[
            dict(name="매입장", title="매 입 장 ( 거 래 처 별 )", subtitle="PURCHASE LEDGER",
                 orient="landscape",
                 info=["거래처", "사업자번호", "결제 조건", "담당자"],
                 pre=[dict(label="전월 이월 미지급액", key="이월", col=7, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="적요", w=22, a="left"),
                     dict(h="증빙번호", w=16),
                     dict(h="공급가액", w=12, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY, f='=IF(D{r}="","",ROUND(D{r}*0.1,0))'),
                     dict(h="합계", w=12, fmt=MONEY, f='=IF(D{r}="","",D{r}+E{r})'),
                     dict(h="지급액", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(F{r}="",G{r}=""),"",'
                            '{ref:이월}+SUM($F${f}:F{r})-SUM($G${f}:G{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=25, rowh=20,
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="세액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="매입 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="지급 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="잔액", cells=[dict(col=7, f='=IF(F{s2}="","",N({ref:이월})+N(F{s2})-N(G{s3}))')]),
                 ],
                 notes=["· 세금계산서 작성일자와 물건이 온 날이 다르면 비고에 입고일을 적어 두세요.",
                        "· 부가세 신고 때 '매입처별 세금계산서 합계표'와 이 장부를 대조합니다.",
                        "· 지급 조건(30일·60일·현금)을 정보 칸에 적어 두면 지급일을 놓치지 않습니다."]),
        ],
    ))

    add(dict(
        slug="sales-book", name="매출장(거래처별)", subcat=SUB, kind="xlsx",
        title="매 출 장 ( 거 래 처 별 )", accounts=True,
        note="거래처 하나의 매출과 수금을 한 줄씩 적는 장부입니다. 공급가액을 적으면 "
             "부가세·합계·미수 잔액이 자동으로 계산됩니다.",
        kw=["매출장", "매출대장", "외상매출금", "매출처", "수금", "거래처원장"],
        sheets=[
            dict(name="매출장", title="매 출 장 ( 거 래 처 별 )", subtitle="SALES LEDGER",
                 orient="landscape",
                 info=["거래처", "사업자번호", "결제 조건", "담당자"],
                 pre=[dict(label="전월 이월 미수액", key="이월", col=7, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="적요", w=22, a="left"),
                     dict(h="증빙번호", w=16),
                     dict(h="공급가액", w=12, fmt=MONEY),
                     dict(h="세액", w=11, fmt=MONEY, f='=IF(D{r}="","",ROUND(D{r}*0.1,0))'),
                     dict(h="합계", w=12, fmt=MONEY, f='=IF(D{r}="","",D{r}+E{r})'),
                     dict(h="수금액", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(F{r}="",G{r}=""),"",'
                            '{ref:이월}+SUM($F${f}:F{r})-SUM($G${f}:G{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=25, rowh=20,
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="세액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="매출 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="수금 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="잔액", cells=[dict(col=7, f='=IF(F{s2}="","",N({ref:이월})+N(F{s2})-N(G{s3}))')]),
                 ],
                 notes=["· 수금은 현금·통장·카드·어음 중 무엇으로 받았는지 비고에 꼭 남기세요.",
                        "· 수금일이 결제일보다 늦으면 미수금 연령표에 잡혀 독촉 대상이 됩니다."]),
        ],
    ))

    add(dict(
        slug="expense-daily", name="경비일보", subcat=SUB, kind="xlsx",
        title="경 비 일 보", accounts=True,
        note="그날 쓴 경비를 계정과목·증빙·지급수단별로 적는 일보입니다. 현금·법인카드·계좌이체 "
             "지출이 자동으로 나뉘어, 전표를 끊을 때 그대로 옮겨 적을 수 있습니다.",
        kw=["경비일보", "경비", "지출일보", "일일경비", "법인카드", "지출내역"],
        sheets=[
            dict(name="경비일보", title="경 비 일 보", subtitle="DAILY EXPENSE REPORT",
                 orient="landscape",
                 info=["일자", "부서", "작성자", "결재"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="계정과목", w=13),
                     dict(h="지출 내용", w=26, a="left"), dict(h="거래처", w=14, a="left"),
                     dict(h="증빙번호", w=12), dict(h="지급수단", w=11),
                     dict(h="금액", w=12, fmt=MONEY), dict(h="승인", w=7),
                     dict(h="비고", w=13, a="left"),
                 ],
                 rows=17, rowh=20, dvsheet=[dict(col=1, range=ACCOUNT_RANGE)],
                 dv=[dict(col=5, list="현금,법인카드,계좌이체,간편결제,현금영수증")],
                 summary=[
                     dict(label="지출 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="현금 지출", cells=[dict(col=6, f='=SUMIF(F{f}:F{l},"현금",G{f}:G{l})')]),
                     dict(label="법인카드", cells=[dict(col=6, f='=SUMIF(F{f}:F{l},"법인카드",G{f}:G{l})')]),
                     dict(label="계좌이체", cells=[dict(col=6, f='=SUMIF(F{f}:F{l},"계좌이체",G{f}:G{l})')]),
                 ],
                 notes=["· 세금계산서·카드전표·현금영수증이 없는 지출은 비용으로 인정받기 어렵습니다.",
                        "· 접대비는 참석자와 장소를 함께 적어야 한도 계산과 세무조정이 됩니다.",
                        "· 하루 마감 뒤 전표번호를 비고에 적어 두면 전표철과 맞추기 쉽습니다."]),
        ],
    ))

    add(dict(
        slug="expense-monthly", name="경비월보(계정과목별)", subcat=SUB, kind="xlsx",
        title="경 비 월 보 ( 계 정 과 목 별 )", accounts=True,
        note="한 해 경비를 계정과목 × 월로 펼친 표입니다. 달마다 금액만 적으면 월 합계와 "
             "계정별 연간 합계가 자동으로 잡혀 손익표·예산 대비에 바로 씁니다.",
        kw=["경비월보", "월보", "경비집계", "계정과목별", "월별경비", "판관비"],
        sheets=[
            dict(name="경비월보", title="경 비 월 보 ( 계 정 과 목 별 )",
                 subtitle="MONTHLY EXPENSE BY ACCOUNT", orient="landscape",
                 info=["귀속 연도", "작성 부서", "작성자"],
                 cols=[dict(h="계정과목", w=15, a="left")] +
                      [dict(h="%d월" % m, w=7, fmt=MONEY) for m in range(1, 13)] +
                      [dict(h="연간 합계", w=12, fmt=MONEY,
                            f='=IF(COUNT(B{r}:M{r})=0,"",SUM(B{r}:M{r}))')],
                 rows=18, rowh=21,
                 fixed=[["급여"], ["상여금"], ["퇴직급여"], ["복리후생비"], ["여비교통비"],
                        ["접대비"], ["통신비"], ["수도광열비"], ["전력비"], ["임차료"],
                        ["보험료"], ["세금과공과"], ["지급수수료"], ["수수료비용"],
                        ["광고선전비"], ["소모품비"], ["감가상각비"], ["기타·잡비"]],
                 summary=[dict(label="월 합계", cells=_month_cols(14))],
                 notes=["· 계정과목 이름은 '계정과목' 시트의 표준 이름을 그대로 쓰면 결산 때 편합니다.",
                        "· 접대비·차량유지비처럼 한도·불공제가 있는 계정은 월별로 눈에 띄게 관리하세요.",
                        "· 연간 합계는 월별 손익관리표의 판관비와 맞춰 봅니다."]),
        ],
    ))

    add(dict(
        slug="account-ledger", name="계정별원장", subcat=SUB, kind="xlsx",
        title="계 정 별 원 장", accounts=True,
        note="계정 하나를 골라 차변·대변·잔액을 따라가는 원장입니다. 이월만 적어 두면 "
             "거래를 넣을 때마다 잔액이 자동으로 이어집니다.",
        kw=["계정별원장", "원장", "총계정원장", "차변", "대변", "잔액"],
        sheets=[
            dict(name="계정별원장", title="계 정 별 원 장", subtitle="GENERAL LEDGER BY ACCOUNT",
                 orient="landscape",
                 info=["계정과목", "조회 기간", "작성자", "확인자"],
                 pre=[dict(label="전기(전월) 이월 잔액", key="이월", col=6, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="적요", w=26, a="left"),
                     dict(h="거래처", w=14, a="left"), dict(h="증빙번호", w=12),
                     dict(h="차변", w=12, fmt=MONEY), dict(h="대변", w=12, fmt=MONEY),
                     dict(h="잔액", w=13, fmt=MONEY,
                          f='=IF(AND(E{r}="",F{r}=""),"",'
                            '{ref:이월}+SUM($E${f}:E{r})-SUM($F${f}:F{r}))'),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=28, rowh=20,
                 summary=[
                     dict(label="차변 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="대변 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="기말 잔액", cells=[dict(col=6, f='=IF(AND(E{s0}="",F{s1}=""),"",N({ref:이월})+N(E{s0})-N(F{s1}))')]),
                 ],
                 notes=["· 계정과목을 바꿔 가며 쓰려면 파일을 복사해 계정만 바꾸는 것이 가장 간단합니다.",
                        "· 잔액이 마이너스로 보이면 차변·대변을 바꿔 적지 않았는지 확인하세요.",
                        "· 결산 때 이 원장들의 합계를 시산표로 모으면 대차가 맞는지 바로 보입니다."]),
        ],
    ))

    add(dict(
        slug="cash-count", name="현금 시재조사표", subcat=SUB, kind="xlsx",
        title="현 금 시 재 조 사 표", accounts=False,
        note="권종별 수량을 세어 장부상 현금 잔액과 맞추는 표입니다. 수량만 적으면 권종별 금액과 "
             "과부족이 자동으로 계산됩니다.",
        kw=["시재", "현금시재", "시재표", "과부족", "현금조사", "금고"],
        sheets=[
            dict(name="시재조사", title="현 금 시 재 조 사 표", subtitle="CASH COUNT SHEET",
                 orient="portrait",
                 info=["조사 일시", "부서", "조사자", "입회자"],
                 cols=[
                     dict(h="권종", w=16, a="left"), dict(h="단가", w=12, fmt=MONEY),
                     dict(h="수량", w=10, fmt="0"),
                     dict(h="금액", w=15, fmt=MONEY, f='=IF(C{r}="","",B{r}*C{r})'),
                     dict(h="비고", w=24, a="left"),
                 ],
                 rows=8, rowh=23,
                 fixed=[["5만원권", 50000], ["1만원권", 10000], ["5천원권", 5000],
                        ["1천원권", 1000], ["500원권", 500], ["100원권", 100],
                        ["50원권", 50], ["10원권", 10]],
                 summary=[
                     dict(label="시재 합계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="장부상 현금 잔액 (직접 입력)", cells=[dict(col=3, v=None, fmt=MONEY)]),
                     dict(label="차이 (시재 − 장부)", cells=[dict(col=3, f="=N(D{s0})-N(D{s1})")]),
                     dict(label="판정", cells=[dict(col=3, f='=IF(D{s2}=0,"일치","과부족 — 원인 확인")')],
                          fill=None),
                 ],
                 notes=["· 수표·상품권은 권종 칸에 따로 줄을 만들어 수량 1, 단가에 액면가를 적으세요.",
                        "· 과부족이 나면 그날 바로 원인을 찾고, 조정이 필요하면 조정 전표를 끊습니다.",
                        "· 업무 시작 전과 마감 후 두 번 세고, 두 사람이 함께 확인하면 착오가 줄어듭니다."],
                 sign=["조사자                    (서명)          입회자                    (서명)"]),
        ],
    ))

    add(dict(
        slug="journal", name="분개장(차변·대변)", subcat=SUB, kind="xlsx",
        title="분 개 장", accounts=True,
        note="차변과 대변을 나란히 적는 분개장입니다. 아래에 차변 합계·대변 합계와 차액이 "
             "자동으로 나와, 전표를 묶기 전에 대차가 맞는지 바로 확인됩니다.",
        kw=["분개장", "분개", "차변", "대변", "대차", "전표", "회계전표"],
        sheets=[
            dict(name="분개장", title="분 개 장", subtitle="GENERAL JOURNAL", orient="landscape",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="전표번호", w=12),
                     dict(h="적요", w=26, a="left"), dict(h="차변 계정과목", w=14),
                     dict(h="차변 금액", w=13, fmt=MONEY), dict(h="대변 계정과목", w=14),
                     dict(h="대변 금액", w=13, fmt=MONEY), dict(h="거래처", w=14, a="left"),
                     dict(h="증빙번호", w=12),
                 ],
                 rows=25, rowh=20,
                 dvsheet=[dict(col=3, range=ACCOUNT_RANGE), dict(col=5, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="차변 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="대변 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="차액 (차변 − 대변)",
                          cells=[dict(col=4, f="=N(E{s0})-N(G{s1})")]),
                     dict(label="확인",
                          cells=[dict(col=4, f='=IF(E{s2}=0,"대차 일치","불일치 — 금액을 확인하세요")')]),
                 ],
                 notes=["· 전표번호는 '0105-03'(1월 5일 세 번째)처럼 일자-순번으로 매기면 찾기 쉽습니다.",
                        "· 부가세가 있는 거래는 공급가액과 세액을 나눠 분개해야 신고 때 맞습니다.",
                        "· 차액이 0이 아니면 같은 금액을 양쪽에 적었는지, 차변·대변을 바꿔 적지 않았는지 봅니다."]),
        ],
    ))

    add(dict(
        slug="bank-summary", name="통장별 자금 현황표", subcat=SUB, kind="xlsx",
        title="통 장 별 자 금 현 황 표", accounts=False,
        note="회사가 가진 통장을 한 장에 모아 전일 잔액과 오늘 입출금, 잔액을 보는 표입니다. "
             "주간 자금 회의나 대표 보고에 그대로 씁니다.",
        kw=["통장", "자금현황", "계좌현황", "자금", "통장잔액", "자금관리"],
        sheets=[
            dict(name="자금현황", title="통 장 별 자 금 현 황 표", subtitle="CASH POSITION BY ACCOUNT",
                 orient="portrait",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="통장 이름", w=18, a="left"), dict(h="은행", w=12),
                     dict(h="계좌번호", w=18), dict(h="전일 잔액", w=13, fmt=MONEY),
                     dict(h="입금", w=12, fmt=MONEY), dict(h="출금", w=12, fmt=MONEY),
                     dict(h="현재 잔액", w=13, fmt=MONEY,
                          f='=IF(COUNT(D{r}:F{r})=0,"",D{r}+E{r}-F{r})'),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=9, rowh=22,
                 summary=[
                     dict(label="입금 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="출금 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="잔액 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 잔액은 은행 앱 조회값과 맞춰 적고, 어긋나면 그 자리에서 원인을 확인하세요.",
                        "· 급여일·부가세 납부일·어음 만기일이 있는 주에는 '비고'에 미리 적어 둡니다.",
                        "· 잔액이 마이너스인 통장은 마이너스 통장 한도와 함께 표시해 두면 좋습니다."]),
        ],
    ))

    # ================================================== 세무회계
    add(dict(
        slug="vat-summary", name="부가세 매출·매입 집계표", subcat=SUB2, kind="xlsx",
        title="부 가 세 매 출 · 매 입 집 계 표", accounts=False,
        note="부가세 신고서를 쓰기 전에 매출·매입을 종류별로 모으는 표입니다. 공급가액만 적으면 "
             "세액(10%)과 매출 합계·공제 매입세액·납부할 세액이 자동으로 계산됩니다.",
        kw=["부가세", "부가가치세", "매출세액", "매입세액", "신고", "과세표준", "VAT"],
        sheets=[
            dict(name="집계표", title="부 가 세 매 출 · 매 입 집 계 표",
                 subtitle="VAT SALES & PURCHASE SUMMARY", orient="landscape",
                 info=["과세기간", "사업자등록번호", "신고 구분(예정/확정)", "작성자"],
                 cols=[
                     dict(h="구분", w=28, a="left"), dict(h="공급가액", w=14, fmt=MONEY),
                     dict(h="세액", w=14, fmt=MONEY), dict(h="합계", w=14, fmt=MONEY),
                     dict(h="비고", w=26, a="left"),
                 ],
                 rows=14, rowh=21,
                 fixed=[["과세매출 · 세금계산서 발행"], ["과세매출 · 신용카드·현금영수증"],
                        ["과세매출 · 기타(정규영수증 외)"], ["영세율 매출(수출 등)"],
                        ["면세매출"], ["매출 합계"],
                        ["매입 · 세금계산서 수취"], ["매입 · 신용카드"],
                        ["매입 · 의제매입세액(음식점 등)"], ["매입 · 기타"],
                        ["매입 합계"], ["불공제 매입(접대비·비영업용 승용차)"],
                        ["공제받는 매입세액"], ["(예비)"],],
                 rowf=[
                     dict(o=0, c=2, f='=IF(B{f}="","",ROUND(B{f}*0.1,0))'),
                     dict(o=1, c=2, f='=IF(B{f+1}="","",ROUND(B{f+1}*0.1,0))'),
                     dict(o=2, c=2, f='=IF(B{f+2}="","",ROUND(B{f+2}*0.1,0))'),
                     dict(o=5, c=1, f="=SUM(B{f}:B{f+4})"),
                     dict(o=5, c=2, f="=SUM(C{f}:C{f+4})"),
                     dict(o=5, c=3, f="=B{f+5}+C{f+5}"),
                     dict(o=6, c=2, f='=IF(B{f+6}="","",ROUND(B{f+6}*0.1,0))'),
                     dict(o=7, c=2, f='=IF(B{f+7}="","",ROUND(B{f+7}*0.1,0))'),
                     dict(o=8, c=2, f='=IF(B{f+8}="","",ROUND(B{f+8}*0.1,0))'),
                     dict(o=9, c=2, f='=IF(B{f+9}="","",ROUND(B{f+9}*0.1,0))'),
                     dict(o=10, c=1, f="=SUM(B{f+6}:B{f+9})"),
                     dict(o=10, c=2, f="=SUM(C{f+6}:C{f+9})"),
                     dict(o=10, c=3, f="=B{f+10}+C{f+10}"),
                     dict(o=11, c=2, f='=IF(B{f+11}="","",ROUND(B{f+11}*0.1,0))'),
                     dict(o=12, c=1, f="=N(B{f+10})-N(B{f+11})"),
                     dict(o=12, c=2, f="=N(C{f+10})-N(C{f+11})"),
                     dict(o=12, c=3, f="=N(B{f+12})+N(C{f+12})"),
                 ],
                 summary=[
                     dict(label="매출세액", cells=[dict(col=2, f="=C{f+5}")]),
                     dict(label="공제받는 매입세액", cells=[dict(col=2, f="=C{f+12}")]),
                     dict(label="납부할 세액 (환급은 −로 표시)", cells=[dict(col=2, f="=N(C{s0})-N(C{s1})")],
                          fill=None),
                 ],
                 notes=["· 개인 일반과세자는 1기 확정 7월 25일, 2기 확정 다음 해 1월 25일까지 신고·납부합니다.",
                        "· 영세율·면세 매출은 세액이 0이므로 공급가액만 적고 세액 칸은 비워 두세요.",
                        "· 불공제 매입(접대비·비영업용 승용차)은 세액을 적어 두고 '공제받는 매입세액'에서 빼야 합니다.",
                        "· 신고 전에 세금계산서 합계표(홈택스)와 이 표의 공급가액을 대조하세요."]),
        ],
    ))

    add(dict(
        slug="vat-checklist", name="부가세 신고 준비 체크리스트", subcat=SUB2, kind="xlsx",
        title="부 가 세 신 고 준 비 체 크 리 스 트", accounts=False,
        note="신고 전에 챙길 서류와 확인 사항을 순서대로 점검하는 표입니다. 담당과 확인 상태를 "
             "적어 두면 신고철을 만들 때 빠진 것이 없습니다.",
        kw=["부가세신고", "체크리스트", "신고준비", "부가세서류", "증빙", "신고"],
        sheets=[
            dict(name="체크리스트", title="부 가 세 신 고 준 비 체 크 리 스 트",
                 subtitle="VAT RETURN CHECKLIST", orient="landscape",
                 info=["과세기간", "신고 구분", "작성자", "신고 예정일"],
                 cols=[
                     dict(h="순번", w=6, fmt="0"), dict(h="준비 서류·확인 사항", w=34, a="left"),
                     dict(h="확인할 내용", w=44, a="left"), dict(h="담당", w=10),
                     dict(h="확인", w=10), dict(h="비고", w=14, a="left"),
                 ],
                 rows=16, rowh=24,
                 fixed=[[str(i)] for i in range(1, 17)],
                 dv=[dict(col=4, list="확인,해당없음,미확인")],
                 rowf=[dict(o=0, c=1, v="매출 세금계산서 합계표", a="left"),
                       dict(o=0, c=2, v="홈택스 발급분과 건수·금액 대조", a="left"),
                       dict(o=1, c=1, v="매입 세금계산서 합계표", a="left"),
                       dict(o=1, c=2, v="수취 누락·지연 발급분 확인", a="left"),
                       dict(o=2, c=1, v="신용카드·현금영수증 매출", a="left"),
                       dict(o=2, c=2, v="카드사 정산내역과 매출 차이 확인", a="left"),
                       dict(o=3, c=1, v="사업용 신용카드 매입전표", a="left"),
                       dict(o=3, c=2, v="홈택스에 등록된 카드인지 확인", a="left"),
                       dict(o=4, c=1, v="의제매입세액 증빙(음식점·간이과세자)", a="left"),
                       dict(o=4, c=2, v="면세 농수산물·중고품 매입 증빙", a="left"),
                       dict(o=5, c=1, v="수출·영세율 증빙", a="left"),
                       dict(o=5, c=2, v="수출신고필증·외화입금증명서", a="left"),
                       dict(o=6, c=1, v="매입세액 불공제분", a="left"),
                       dict(o=6, c=2, v="접대비·비영업용 승용차·면세사업 관련", a="left"),
                       dict(o=7, c=1, v="수정세금계산서 발급·수취 내역", a="left"),
                       dict(o=7, c=2, v="사유별 발급기한 지켰는지 확인", a="left"),
                       dict(o=8, c=1, v="예정·확정 신고 구분", a="left"),
                       dict(o=8, c=2, v="개인/법인, 과세 유형 확인", a="left"),
                       dict(o=9, c=1, v="공제 못 받은 매입세액 이월", a="left"),
                       dict(o=9, c=2, v="이월세액이 있으면 신고서에 반영", a="left"),
                       dict(o=10, c=1, v="신고서 작성(홈택스 전자신고)", a="left"),
                       dict(o=10, c=2, v="매출·매입 합계가 집계표와 같은지 확인", a="left"),
                       dict(o=11, c=1, v="납부세액 이체", a="left"),
                       dict(o=11, c=2, v="가상계좌·자동이체, 납부 확인증 보관", a="left"),
                       dict(o=12, c=1, v="증빙 보관", a="left"),
                       dict(o=12, c=2, v="세금계산서·신고서 5년 보관", a="left"),
                       dict(o=13, c=1, v="환급금 확인", a="left"),
                       dict(o=13, c=2, v="환급 계좌·결정통지 확인", a="left"),
                       dict(o=14, c=1, v="세무대리인 검토(해당 시)", a="left"),
                       dict(o=14, c=2, v="신고 전 검토 요청", a="left"),
                       dict(o=15, c=1, v="추가 확인 사항", a="left"),
                       dict(o=15, c=2, v="특이 거래·질의 응답 기록", a="left")],
                 summary=[
                     dict(label="확인 완료", cells=[dict(col=4, f='=COUNTIF(E{f}:E{l},"확인")&"건"', fmt="General")]),
                     dict(label="미확인", cells=[dict(col=4, f='=COUNTIF(E{f}:E{l},"미확인")&"건"', fmt="General")]),
                 ],
                 notes=["· 부가세 신고서와 증빙은 5년간 보관해야 합니다(국세기본법).",
                        "· 신고기한을 넘기면 무신고·납부불성실 가산세가 붙으므로 납부일을 달력에 먼저 표시하세요.",
                        "· 매입 세금계산서는 홈택스 '매입세금계산서 조회'로 월별 한 번씩 대조하면 누락이 줄어듭니다."]),
        ],
    ))

    add(dict(
        slug="tax-invoice-in", name="세금계산서 수취 대장", subcat=SUB2, kind="xlsx",
        title="세 금 계 산 서 수 취 대 장", accounts=False,
        note="매입분 세금계산서를 받은 순서대로 적는 대장입니다. 작성일과 발급일을 따로 두어 "
             "매입세액 공제 시점을 놓치지 않게 했습니다.",
        kw=["세금계산서", "수취", "매입세금계산서", "계산서", "증빙", "매입"],
        sheets=[
            dict(name="수취대장", title="세 금 계 산 서 수 취 대 장",
                 subtitle="TAX INVOICE RECEIVED", orient="landscape",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="작성일자", w=12, fmt=DATE), dict(h="발급일자", w=12, fmt=DATE),
                     dict(h="거래처", w=18, a="left"), dict(h="사업자번호", w=14),
                     dict(h="공급가액", w=13, fmt=MONEY),
                     dict(h="세액", w=12, fmt=MONEY, f='=IF(E{r}="","",ROUND(E{r}*0.1,0))'),
                     dict(h="합계", w=13, fmt=MONEY, f='=IF(E{r}="","",E{r}+F{r})'),
                     dict(h="증빙 구분", w=12), dict(h="비고", w=18, a="left"),
                 ],
                 rows=22, rowh=20,
                 dv=[dict(col=7, list="전자세금계산서,종이세금계산서,계산서,영수증")],
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="세액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 작성일자와 발급일자가 다르면 매입세액 공제 시점이 달라질 수 있어 둘 다 적습니다.",
                        "· 종이세금계산서는 발급일 다음 날까지 전송해야 하므로 늦게 받은 건은 따로 표시하세요.",
                        "· 월말에 홈택스 '매입세금계산서 조회' 결과와 이 대장의 건수를 맞춰 봅니다."]),
        ],
    ))

    add(dict(
        slug="entertainment", name="접대비 관리대장", subcat=SUB2, kind="xlsx",
        title="접 대 비 관 리 대 장", accounts=True,
        note="접대비를 건별로 적는 대장입니다. 참석자·목적·증빙을 함께 남겨야 비용으로 인정받고 "
             "한도 계산도 됩니다. 법인카드·현금 지출이 자동으로 나뉩니다.",
        kw=["접대비", "접대", "거래처대접", "한도", "경조사비", "증빙"],
        sheets=[
            dict(name="접대비", title="접 대 비 관 리 대 장", subtitle="ENTERTAINMENT EXPENSE LEDGER",
                 orient="landscape",
                 info=["귀속 연도", "작성 부서", "작성자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="거래처", w=15, a="left"),
                     dict(h="참석자(소속·직위)", w=20, a="left"), dict(h="장소", w=14, a="left"),
                     dict(h="목적", w=16, a="left"), dict(h="금액", w=12, fmt=MONEY),
                     dict(h="증빙", w=13), dict(h="지급수단", w=11),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=22, rowh=22,
                 dv=[dict(col=6, list="법인카드,현금영수증,세금계산서,경조사비")],
                 summary=[
                     dict(label="접대비 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="법인카드", cells=[dict(col=5, f='=SUMIF(G{f}:G{l},"법인카드",F{f}:F{l})')]),
                     dict(label="현금영수증", cells=[dict(col=5, f='=SUMIF(G{f}:G{l},"현금영수증",F{f}:F{l})')]),
                     dict(label="경조사비", cells=[dict(col=5, f='=SUMIF(G{f}:G{l},"경조사비",F{f}:F{l})')]),
                 ],
                 notes=["· 접대비는 건당 3만원을 넘으면 법인카드·세금계산서·현금영수증 같은 적격증빙이 필요합니다.",
                        "· 참석자 이름과 소속, 접대 목적을 적어 두어야 세무조사에서 비용으로 인정받습니다.",
                        "· 한도는 매출액과 자본금에 따라 달라지므로 연말에 결산 담당자와 함께 확인하세요.",
                        "· 경조사비는 20만원까지 적격증빙 없이 인정됩니다(초과분은 증빙 필요)."]),
        ],
    ))

    add(dict(
        slug="withholding", name="원천세 관리대장", subcat=SUB2, kind="xlsx",
        title="원 천 세 관 리 대 장", accounts=True,
        note="급여·상여·사업소득에서 뗀 원천세를 월별로 정리하는 대장입니다. 지급일을 적으면 "
             "납부기한(다음 달 10일)과 지방소득세(소득세의 10%)가 자동으로 계산됩니다.",
        kw=["원천세", "원천징수", "소득세", "지방소득세", "납부", "신고"],
        sheets=[
            dict(name="원천세", title="원 천 세 관 리 대 장", subtitle="WITHHOLDING TAX LEDGER",
                 orient="landscape",
                 info=["귀속 연도", "사업자등록번호", "작성자"],
                 cols=[
                     dict(h="귀속월", w=9), dict(h="지급일", w=12, fmt=DATE),
                     dict(h="소득 구분", w=13), dict(h="인원", w=7, fmt="0"),
                     dict(h="과세소득", w=14, fmt=MONEY), dict(h="소득세", w=13, fmt=MONEY),
                     dict(h="지방소득세", w=12, fmt=MONEY,
                          f='=IF(F{r}="","",ROUND(F{r}*0.1,0))'),
                     dict(h="합계", w=13, fmt=MONEY, f='=IF(F{r}="","",F{r}+G{r})'),
                     dict(h="납부기한", w=12,
                          f='=IF(B{r}="","",DATE(YEAR(B{r}),MONTH(B{r})+1,10))'),
                     dict(h="납부일", w=12, fmt=DATE),
                 ],
                 rows=12, rowh=22,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 dv=[dict(col=2, list="급여,상여,사업소득,기타소득,이자·배당")],
                 summary=[
                     dict(label="소득세 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="지방소득세 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="합계", cells=[dict(col=7, f="=SUM(H{f}:H{l})")]),
                     dict(label="납부 완료", cells=[dict(col=4, f='=COUNT(J{f}:J{l})&"건"', fmt="General")]),
                 ],
                 notes=["· 원천세는 지급한 달의 다음 달 10일까지 신고·납부합니다(반기납부 승인 사업자는 1·7월 10일).",
                        "· 지방소득세는 소득세의 10%로, 같은 신고서에서 함께 냅니다.",
                        "· 납부 후 홈택스 납부확인서를 이 대장 뒤에 함께 철해 두세요.",
                        "· 원천세 신고를 빠뜨리면 다음 달 급여에서 이중으로 떼는 일이 생깁니다."]),
        ],
    ))

    add(dict(
        slug="card-sales", name="카드매출 집계표", subcat=SUB2, kind="xlsx",
        title="카 드 매 출 집 계 표", accounts=False,
        note="카드 매출을 승인일별로 모아 수수료와 입금액을 계산하는 표입니다. 수수료율만 적으면 "
             "수수료·입금액이 자동으로 나와 카드사 정산서와 맞춰 볼 수 있습니다.",
        kw=["카드매출", "카드수수료", "카드정산", "매출", "입금", "수수료"],
        sheets=[
            dict(name="카드매출", title="카 드 매 출 집 계 표", subtitle="CARD SALES & FEES",
                 orient="landscape",
                 info=["귀속월", "가맹점번호", "작성자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="카드사", w=12),
                     dict(h="승인건수", w=10, fmt="0"), dict(h="매출액", w=14, fmt=MONEY),
                     dict(h="수수료율", w=10, fmt=PCT),
                     dict(h="수수료", w=12, fmt=MONEY,
                          f='=IF(D{r}="","",ROUND(D{r}*E{r},0))'),
                     dict(h="입금액", w=14, fmt=MONEY, f='=IF(D{r}="","",D{r}-F{r})'),
                     dict(h="입금일", w=12, fmt=DATE), dict(h="비고", w=14, a="left"),
                 ],
                 rows=17, rowh=21,
                 summary=[
                     dict(label="매출 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="수수료 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="입금 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="평균 수수료율",
                          cells=[dict(col=4, f='=IF(N(D{s0})=0,"",N(F{s1})/D{s0})', fmt=PCT)]),
                 ],
                 notes=["· 수수료율은 카드사·가맹점 등급에 따라 다릅니다(영세·중소 가맹점 우대).",
                        "· 매출은 승인일 기준, 입금은 카드사 지급일 기준이라 월말에 금액이 어긋납니다. 이월분을 비고에 적으세요.",
                        "· 카드사 정산서와 입금액이 다르면 취소·부분취소 승인을 먼저 확인하세요."]),
        ],
    ))

    add(dict(
        slug="cash-receipt", name="현금영수증 발행 대장", subcat=SUB2, kind="xlsx",
        title="현 금 영 수 증 발 행 대 장", accounts=False,
        note="현금영수증 발행·취소 내역을 적는 대장입니다. 사업자용으로 발행하면 거래처가 "
             "매입세액 공제를 받을 수 있어, 발행 누락이 곧 불만으로 이어집니다.",
        kw=["현금영수증", "발행", "현금영수증발행", "취소", "증빙", "매출"],
        sheets=[
            dict(name="현금영수증", title="현 금 영 수 증 발 행 대 장",
                 subtitle="CASH RECEIPT LEDGER", orient="landscape",
                 info=["귀속월", "사업자등록번호", "작성자"],
                 cols=[
                     dict(h="발행일", w=12, fmt=DATE), dict(h="구분", w=11),
                     dict(h="금액", w=13, fmt=MONEY), dict(h="발급 경로", w=12),
                     dict(h="승인번호", w=18), dict(h="취소", w=7),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=17, rowh=21,
                 dv=[dict(col=1, list="소비자용,사업자용"),
                     dict(col=3, list="단말기,홈택스,앱,수기"),
                     dict(col=5, list="Y,N")],
                 summary=[
                     dict(label="발행 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="취소 합계", cells=[dict(col=2, f='=SUMIF(F{f}:F{l},"Y",C{f}:C{l})')]),
                     dict(label="실 발행액", cells=[dict(col=2, f="=N(C{s0})-N(C{s1})")]),
                 ],
                 notes=["· 사업자용 현금영수증을 발행하면 거래처가 매입세액 공제를 받을 수 있습니다.",
                        "· 발행을 빠뜨린 건은 홈택스에서 소급 발행할 수 있으니 월말에 정리하세요.",
                        "· 취소는 원 발행 건의 승인번호를 함께 적어야 나중에 대조가 됩니다."]),
        ],
    ))

    add(dict(
        slug="vat-nondeduct", name="매입세액 불공제 관리대장", subcat=SUB2, kind="xlsx",
        title="매 입 세 액 불 공 제 관 리 대 장", accounts=True,
        note="접대비·비영업용 승용차처럼 매입세액을 공제받지 못하는 거래를 모으는 대장입니다. "
             "사유별 합계가 자동으로 나와 부가세 신고 때 그대로 차감하면 됩니다.",
        kw=["불공제", "매입세액", "접대비", "승용차", "부가세", "공제"],
        sheets=[
            dict(name="불공제", title="매 입 세 액 불 공 제 관 리 대 장",
                 subtitle="NON-DEDUCTIBLE VAT LEDGER", orient="landscape",
                 info=["귀속기간", "작성자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="거래처", w=16, a="left"),
                     dict(h="증빙번호", w=14), dict(h="공급가액", w=13, fmt=MONEY),
                     dict(h="세액", w=12, fmt=MONEY), dict(h="불공제 사유", w=20),
                     dict(h="처리 계정", w=13), dict(h="비고", w=14, a="left"),
                 ],
                 rows=17, rowh=21,
                 dv=[dict(col=5, list="접대비,비영업용 승용차,면세사업 관련,사업자등록 전,기타")],
                 dvsheet=[dict(col=6, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="불공제 세액 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="접대비", cells=[dict(col=4, f='=SUMIF(F{f}:F{l},"접대비",E{f}:E{l})')]),
                     dict(label="비영업용 승용차",
                          cells=[dict(col=4, f='=SUMIF(F{f}:F{l},"비영업용 승용차",E{f}:E{l})')]),
                     dict(label="기타", cells=[dict(col=4, f='=SUMIF(F{f}:F{l},"기타",E{f}:E{l})')]),
                 ],
                 notes=["· 접대비와 비영업용 승용차 관련 매입세액은 공제되지 않습니다(부가가치세법 제39조).",
                        "· 불공제분은 부가세 신고서의 매입세액에서 빼고, 비용(또는 자산)에 함께 계상합니다.",
                        "· 업무용 승용차라도 회사 명의·업무 전용이 아니면 불공제가 될 수 있으니 차량 등록을 확인하세요."]),
        ],
    ))

    add(dict(
        slug="vat-payment", name="부가세 납부 대장", subcat=SUB2, kind="xlsx",
        title="부 가 세 납 부 대 장", accounts=False,
        note="예정·확정 신고별로 납부세액과 납부일을 기록하는 대장입니다. 가산세까지 한눈에 보여 "
             "연말에 납부 내역을 정리할 때 그대로 씁니다.",
        kw=["부가세납부", "납부", "가산세", "예정신고", "확정신고", "부가세"],
        sheets=[
            dict(name="납부대장", title="부 가 세 납 부 대 장", subtitle="VAT PAYMENT LEDGER",
                 orient="portrait",
                 info=["귀속 연도", "사업자등록번호", "작성자"],
                 cols=[
                     dict(h="과세기간", w=16), dict(h="신고 구분", w=11),
                     dict(h="신고일", w=12, fmt=DATE), dict(h="납부세액", w=14, fmt=MONEY),
                     dict(h="가산세", w=11, fmt=MONEY), dict(h="납부일", w=12, fmt=DATE),
                     dict(h="납부 방법", w=13), dict(h="비고", w=16, a="left"),
                 ],
                 rows=8, rowh=24,
                 dv=[dict(col=1, list="예정신고,확정신고,수정신고,기한후신고"),
                     dict(col=6, list="가상계좌,자동이체,카드,직접납부")],
                 summary=[
                     dict(label="납부세액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="가산세 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="총 납부액", cells=[dict(col=3, f="=N(D{s0})+N(E{s1})")]),
                 ],
                 notes=["· 신고기한을 넘기면 무신고·납부불성실 가산세가 붙습니다. 납부일을 달력에 먼저 표시하세요.",
                        "· 납부는 가상계좌·자동이체를 쓰면 확인증을 따로 받아 이 대장 뒤에 철합니다.",
                        "· 환급이 발생한 기간은 납부세액을 마이너스로 적고 비고에 '환급'이라고 남기세요."]),
        ],
    ))

    add(dict(
        slug="tax-invoice-out-check", name="세금계산서 발행 체크표", subcat=SUB2, kind="xlsx",
        title="세 금 계 산 서 발 행 체 크 표", accounts=False,
        note="월말에 청구할 건을 모아 발행 여부와 전송 결과를 확인하는 표입니다. 미발행·오류 건수가 "
             "자동으로 세어져 마감 전에 정리할 수 있습니다.",
        kw=["세금계산서발행", "발행", "전송", "미발행", "청구", "마감"],
        sheets=[
            dict(name="발행체크", title="세 금 계 산 서 발 행 체 크 표",
                 subtitle="TAX INVOICE ISSUE CHECK", orient="landscape",
                 info=["청구월", "작성자", "마감일"],
                 cols=[
                     dict(h="거래처", w=18, a="left"), dict(h="공급가액", w=14, fmt=MONEY),
                     dict(h="세액", w=13, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*0.1,0))'),
                     dict(h="발행일", w=12, fmt=DATE), dict(h="발행 여부", w=11),
                     dict(h="전송 결과", w=12), dict(h="비고", w=20, a="left"),
                 ],
                 rows=18, rowh=21,
                 dv=[dict(col=4, list="발행,미발행,보류"),
                     dict(col=5, list="정상,오류,미전송")],
                 summary=[
                     dict(label="공급가액 계", cells=[dict(col=1, f="=SUM(B{f}:B{l})")]),
                     dict(label="세액 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="미발행 건수", cells=[dict(col=4, f='=COUNTIF(E{f}:E{l},"미발행")&"건"', fmt="General")]),
                     dict(label="전송 오류 건수", cells=[dict(col=5, f='=COUNTIF(F{f}:F{l},"오류")&"건"', fmt="General")]),
                 ],
                 notes=["· 전자세금계산서는 발급일의 다음 날까지 국세청에 전송해야 합니다(지연 전송 가산세).",
                        "· 월말 마감을 걸고 미발행 건을 먼저 정리하면 다음 달 매출 누락을 막을 수 있습니다.",
                        "· 수정발급이 필요하면 '수정세금계산서 발급 관리대장'에 사유와 원 발급일을 함께 적으세요."]),
        ],
    ))

    add(dict(
        slug="tax-invoice-fix", name="수정세금계산서 발급 관리대장", subcat=SUB2, kind="xlsx",
        title="수 정 세 금 계 산 서 발 급 관 리 대 장", accounts=False,
        note="환입·에누리·계약해지·착오로 세금계산서를 다시 끊을 때 쓰는 대장입니다. 원 발급일과 "
             "사유를 함께 남겨 두면 신고 때 매출·매입 조정이 쉽습니다.",
        kw=["수정세금계산서", "수정발급", "환입", "에누리", "계약해지", "착오"],
        sheets=[
            dict(name="수정발급", title="수 정 세 금 계 산 서 발 급 관 리 대 장",
                 subtitle="CORRECTIVE TAX INVOICE LEDGER", orient="landscape",
                 info=["귀속 연도", "작성자", "확인자"],
                 cols=[
                     dict(h="작성일", w=12, fmt=DATE), dict(h="원 발급일", w=12, fmt=DATE),
                     dict(h="거래처", w=16, a="left"), dict(h="수정 사유", w=18),
                     dict(h="원 공급가액", w=13, fmt=MONEY), dict(h="수정 공급가액", w=13, fmt=MONEY),
                     dict(h="세액", w=12, fmt=MONEY,
                          f='=IF(F{r}="","",ROUND(F{r}*0.1,0))'),
                     dict(h="발급일", w=12, fmt=DATE), dict(h="비고", w=14, a="left"),
                 ],
                 rows=15, rowh=21,
                 dv=[dict(col=3, list="환입,에누리,계약해지,착오,이중발급")],
                 summary=[
                     dict(label="원 공급가액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="수정 공급가액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="세액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· 수정사유(환입·에누리·계약해지 등)는 사유가 발생한 달의 다음 달 10일까지 발급합니다.",
                        "· 원 세금계산서의 작성일자와 승인번호를 함께 적어야 홈택스에서 연결됩니다.",
                        "· 착오로 다시 발급할 때는 음수(−) 세금계산서를 끊는 방식과 취소 후 재발급 방식을 구분하세요."]),
        ],
    ))

    return S
