#!/usr/bin/env python3
"""경리부 서식 2/4 — 재무제표(10종)·급여/퇴직금(10종).

재무제표는 판관비 상세 → 월별 손익 → 시산표로 이어지고, 급여는 산출표 → 이체 명세 →
명세서 교부대장 → 원천세·퇴직연금으로 이어지도록 짰습니다.
"""
from kyungri_core import ACCOUNT_RANGE, DATE, MONEY, PCT, L

SUB = "재무제표"
SUB2 = "급여/퇴직금"


def specs():
    S = []
    add = S.append

    # ================================================== 재무제표
    add(dict(
        slug="pl-monthly", name="월별 손익관리표", subcat=SUB, kind="xlsx",
        title="월 별 손 익 관 리 표", accounts=True,
        note="매출에서 경상이익까지 12개월 흐름을 보는 표입니다. 판관비는 '판관비 상세' 시트의 "
             "월 합계를 그대로 불러와, 계정을 바꾸면 손익표가 따라 바뀝니다.",
        kw=["손익", "손익관리", "월별손익", "매출총이익", "영업이익", "경상이익", "손익표"],
        sheets=[
            dict(name="월별 손익", title="월 별 손 익 관 리 표", subtitle="MONTHLY PROFIT & LOSS",
                 orient="landscape",
                 info=["귀속 연도", "작성자", "확인자"],
                 cols=[
                     dict(h="월", w=9), dict(h="매출액", w=13, fmt=MONEY),
                     dict(h="매출원가", w=13, fmt=MONEY),
                     dict(h="매출총이익", w=13, fmt=MONEY, f='=IF(B{r}="","",B{r}-C{r})'),
                     dict(h="판관비", w=13, fmt=MONEY),
                     dict(h="영업이익", w=13, fmt=MONEY, f='=IF(B{r}="","",D{r}-N(E{r}))'),
                     dict(h="영업외수익", w=12, fmt=MONEY),
                     dict(h="영업외비용", w=12, fmt=MONEY),
                     dict(h="경상이익", w=13, fmt=MONEY, f='=IF(B{r}="","",N(F{r})+N(G{r})-N(H{r}))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 summary=[dict(label="연간 계", cells=[dict(col=i, f="=SUM(%s{f}:%s{l})" % (L(i), L(i)))
                                                      for i in range(1, 9)])],
                 notes=["· 매출원가 = 기초재고 + 매입 − 기말재고. 상품매입 계정을 그대로 쓰면 됩니다.",
                        "· 판관비 칸은 '판관비 상세' 시트의 월 합계를 불러옵니다. 직접 고치지 말고 상세 시트를 채우세요.",
                        "· 영업이익이 마이너스인 달이 이어지면 고정비(임차료·급여)부터 손보는 것이 순서입니다."]),
            dict(name="판관비 상세", title="판 관 비 상 세 ( 계 정 과 목 별 )",
                 subtitle="SG&A DETAIL", orient="landscape",
                 info=None,
                 cols=[dict(h="계정과목", w=15, a="left")] +
                      [dict(h="%d월" % m, w=8, fmt=MONEY) for m in range(1, 13)] +
                      [dict(h="합계", w=12, fmt=MONEY,
                            f='=IF(COUNT(B{r}:M{r})=0,"",SUM(B{r}:M{r}))')],
                 rows=17, rowh=21,
                 fixed=[["급여"], ["상여금"], ["퇴직급여"], ["복리후생비"], ["여비교통비"],
                        ["접대비"], ["통신비"], ["수도광열비"], ["임차료"], ["보험료"],
                        ["세금과공과"], ["지급수수료"], ["수수료비용"], ["광고선전비"],
                        ["소모품비"], ["감가상각비"], ["기타·잡비"]],
                 summary=[dict(label="판관비 계", cells=[dict(col=i, f="=SUM(%s{f}:%s{l})" % (L(i), L(i)))
                                                        for i in range(1, 14)])],
                 notes=["· 이 시트의 '판관비 계' 줄이 월별 손익의 판관비로 들어갑니다(줄 위치를 옮기면 수식이 깨집니다).",
                        "· 경비월보(계정과목별)와 같은 이름을 쓰면 두 표를 대조하기 쉽습니다."]),
        ],
        # 월별 손익의 판관비 = 판관비 상세의 '판관비 계' 줄(22행) — 아래 rowf 에서 불러옵니다
        render_order=[1, 0],
        link_sheet=[dict(target=0, col=4, source="판관비 상세", row=22, from_col=1, count=12)],
    ))

    add(dict(
        slug="cashflow-plan", name="자금수지표(월별)", subcat=SUB, kind="xlsx",
        title="자 금 수 지 표", accounts=False,
        note="한 해 동안 들어올 돈과 나갈 돈을 월별로 미리 짜 보는 표입니다. 수입 계·지출 계와 "
             "그 달의 차액, 기말 자금이 자동으로 계산됩니다.",
        kw=["자금수지", "자금계획", "수입지출", "자금관리", "월별자금", "예산"],
        sheets=[
            dict(name="자금수지", title="자 금 수 지 표 ( 월 별 )", subtitle="MONTHLY CASH FLOW PLAN",
                 orient="landscape",
                 info=["귀속 연도", "작성자", "확인자"],
                 pre=[dict(label="기초 자금", key="기초", col=1, v=None, fmt=MONEY)],
                 cols=[dict(h="항목", w=20, a="left")] +
                      [dict(h="%d월" % m, w=9, fmt=MONEY) for m in range(1, 13)] +
                      [dict(h="연간 합계", w=13, fmt=MONEY,
                            f='=IF(COUNT(B{r}:M{r})=0,"",SUM(B{r}:M{r}))')],
                 rows=12, rowh=23,
                 fixed=[["매출 수금"], ["이자·잡수입"], ["차입금"], ["기타 수입"],
                        ["매입 대금"], ["급여·상여"], ["4대보험·퇴직"], ["부가세·원천세"],
                        ["임차료·관리비"], ["카드 결제"], ["이자·상환"], ["기타 지출"]],
                 summary=[
                     dict(label="수입 계", cells=[dict(col=i, f="=SUM(%s{f}:%s{f+3})" % (L(i), L(i)),
                                                 fmt=MONEY) for i in range(1, 14)]),
                     dict(label="지출 계", cells=[dict(col=i, f="=SUM(%s{f+4}:%s{f+11})" % (L(i), L(i)),
                                                 fmt=MONEY) for i in range(1, 14)]),
                     dict(label="차액 (수입−지출)", cells=[dict(
                         col=i, f='=IF(AND(%s{s0}="",%s{s1}=""),"",N(%s{s0})-N(%s{s1}))'
                         % (L(i), L(i), L(i), L(i)), fmt=MONEY) for i in range(1, 14)]),
                     dict(label="기말 자금", cells=[
                         dict(col=i, f="=IF(%s{s2}=\"\",\"\",{ref:기초}+SUM($%s${s2}:%s{s2}))"
                              % (L(i), L(i), L(i)), fmt=MONEY) for i in range(1, 14)]),
                 ],
                 notes=["· 부가세(1·4·7·10월), 원천세(매월 10일), 어음 만기일을 지출 칸에 먼저 넣고 시작하세요.",
                        "· 차입금 상환·이자까지 넣어야 '실제로 남는 돈'이 보입니다.",
                        "· 기말 자금이 마이너스인 달은 그 전 달에 수금을 앞당기거나 지출을 미루는 계획을 세웁니다."]),
        ],
    ))

    add(dict(
        slug="closing-adjust", name="결산 정리 분개표", subcat=SUB, kind="xlsx",
        title="결 산 정 리 분 개 표", accounts=True,
        note="결산 때 꼭 해야 하는 정리 분개(감가상각·대손·선급·미지급·재고평가 등)를 항목별로 "
             "모아 두는 표입니다. 차변·대변 합계가 맞는지 자동으로 확인됩니다.",
        kw=["결산", "정리분개", "감가상각", "대손충당금", "선급비용", "미지급비용", "결산분개"],
        sheets=[
            dict(name="정리분개", title="결 산 정 리 분 개 표", subtitle="CLOSING ADJUSTING ENTRIES",
                 orient="landscape",
                 info=["결산일", "작성자", "확인자"],
                 cols=[
                     dict(h="정리 항목", w=20, a="left"), dict(h="차변 계정", w=14),
                     dict(h="차변 금액", w=13, fmt=MONEY), dict(h="대변 계정", w=14),
                     dict(h="대변 금액", w=13, fmt=MONEY),
                     dict(h="근거·산출 방법", w=30, a="left"), dict(h="비고", w=12, a="left"),
                 ],
                 rows=12, rowh=26,
                 fixed=[["감가상각비 계상"], ["대손충당금 설정"], ["대손상각(확정)"],
                        ["선급비용 인식"], ["미지급비용 계상"], ["선수수익 인식"],
                        ["재고자산 평가손실"], ["퇴직급여 전입"], ["외화환산 손익"],
                        ["법인세비용 계상"], ["예수금·부가세 정리"], ["기타 정리 사항"]],
                 dvsheet=[dict(col=1, range=ACCOUNT_RANGE), dict(col=3, range=ACCOUNT_RANGE)],
                 rowf=[dict(o=0, c=5, v="고정자산 대장의 월 상각액 합계", a="left"),
                       dict(o=1, c=5, v="외상매출금 잔액 × 대손률(회사 규정)", a="left"),
                       dict(o=2, c=5, v="회수 불가능이 확정된 채권", a="left"),
                       dict(o=3, c=5, v="다음 기간 몫으로 넘기는 비용(보험료·임차료)", a="left"),
                       dict(o=4, c=5, v="발생했지만 아직 지급하지 않은 비용", a="left"),
                       dict(o=5, c=5, v="다음 기간 몫으로 받은 수익", a="left"),
                       dict(o=6, c=5, v="장부가액이 시가보다 높을 때 차액", a="left"),
                       dict(o=7, c=5, v="퇴직급여충당부채 전입액", a="left"),
                       dict(o=8, c=5, v="외화 자산·부채를 결산일 환율로 환산", a="left"),
                       dict(o=9, c=5, v="법인세·지방소득세 추정액", a="left"),
                       dict(o=10, c=5, v="예수금·부가세예수금 잔액 정리", a="left"),
                       dict(o=11, c=5, v="그 밖의 정리 사항", a="left")],
                 summary=[
                     dict(label="차변 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="대변 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="차액 (차변−대변)", cells=[dict(col=2, f="=N(C{s0})-N(E{s1})")]),
                     dict(label="확인", fill=None,
                          cells=[dict(col=2, f='=IF(C{s2}=0,"대차 일치","불일치 — 금액을 확인하세요")')]),
                 ],
                 notes=["· 정리 분개는 결산일(12월 31일) 날짜로 끊고, 다음 해에 역분개할 항목은 비고에 표시합니다.",
                        "· 감가상각·대손·퇴직급여는 세무조정과 연결되므로 세무대리인과 금액을 맞춰 두세요.",
                        "· 정리 분개를 마친 뒤 시산표를 다시 뽑아 대차가 맞는지 확인합니다."]),
        ],
    ))

    add(dict(
        slug="cash-weekly", name="자금주보", subcat=SUB, kind="xlsx",
        title="자 금 주 보", accounts=False,
        note="주 단위로 자금이 어떻게 움직였는지 이어서 보는 표입니다. 주차별 잔액이 자동으로 "
             "이어져 월중 자금 부족을 미리 알 수 있습니다.",
        kw=["자금주보", "주보", "주간자금", "자금계획", "주차"],
        sheets=[
            dict(name="자금주보", title="자 금 주 보", subtitle="WEEKLY CASH REPORT", orient="portrait",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="주차", w=9), dict(h="기간", w=17), dict(h="전주 잔액", w=13, fmt=MONEY),
                     dict(h="수입", w=12, fmt=MONEY), dict(h="지출", w=12, fmt=MONEY),
                     dict(h="주말 잔액", w=13, fmt=MONEY, f='=IF(C{r}="","",C{r}+D{r}-E{r})'),
                     dict(h="주요 지출", w=24, a="left"), dict(h="비고", w=12, a="left"),
                 ],
                 rows=5, rowh=30,
                 fixed=[["1주"], ["2주"], ["3주"], ["4주"], ["5주"]],
                 rowf=[
                     dict(o=1, c=2, f='=IF(F{r-1}="","",F{r-1})', fmt=MONEY),
                     dict(o=2, c=2, f='=IF(F{r-1}="","",F{r-1})', fmt=MONEY),
                     dict(o=3, c=2, f='=IF(F{r-1}="","",F{r-1})', fmt=MONEY),
                     dict(o=4, c=2, f='=IF(F{r-1}="","",F{r-1})', fmt=MONEY),
                 ],
                 summary=[
                     dict(label="수입 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="지출 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="월말 잔액", cells=[dict(col=5, f="=F{l}")]),
                 ],
                 notes=["· 첫 주의 '전주 잔액'만 적으면 다음 주부터는 자동으로 이어집니다.",
                        "· 주중에 어음 만기·급여일·세금 납부일이 있으면 '주요 지출'에 먼저 적어 두세요.",
                        "· 주보는 매주 월요일 아침에 지난주 실적과 이번 주 계획을 함께 봅니다."]),
        ],
    ))

    add(dict(
        slug="cash-monthly", name="자금월보", subcat=SUB, kind="xlsx",
        title="자 금 월 보", accounts=False,
        note="월 단위 수입·지출과 월말 잔액을 12개월 이어서 보는 표입니다. 연간 자금 흐름과 "
             "자금이 가장 빠듯한 달을 한눈에 찾을 수 있습니다.",
        kw=["자금월보", "월보", "월별자금", "자금흐름", "연간자금"],
        sheets=[
            dict(name="자금월보", title="자 금 월 보", subtitle="MONTHLY CASH REPORT", orient="landscape",
                 info=["귀속 연도", "작성자", "확인자"],
                 pre=[dict(label="1월 초 자금", key="연초", col=1, v=None, fmt=MONEY)],
                 cols=[
                     dict(h="월", w=9), dict(h="전월 잔액", w=14, fmt=MONEY),
                     dict(h="수입 계", w=14, fmt=MONEY), dict(h="지출 계", w=14, fmt=MONEY),
                     dict(h="월말 잔액", w=14, fmt=MONEY, f='=IF(B{r}="","",B{r}+C{r}-D{r})'),
                     dict(h="전월 대비 증감", w=13, fmt=MONEY, f='=IF(B{r}="","",E{r}-B{r})'),
                     dict(h="비고", w=22, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 rowf=[dict(o=i, c=1, f="={ref:연초}" if i == 0 else "=E{f+%d}" % (i - 1), fmt=MONEY)
                       for i in range(12)],
                 summary=[
                     dict(label="연간 수입 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="연간 지출 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="연말 잔액", cells=[dict(col=4, f="=E{l}")]),
                 ],
                 notes=["· 월보는 자금수지표(계획)와 나란히 놓고 보면 계획과 실적 차이를 바로 알 수 있습니다.",
                        "· 월말 잔액이 가장 적은 달을 표시해 두고, 그 전에 수금·차입 계획을 세웁니다.",
                        "· 전월 잔액은 자동으로 이어지므로 1월 초 잔액만 적으면 됩니다."]),
        ],
    ))

    add(dict(
        slug="budget-actual", name="예산 대비 실적표", subcat=SUB, kind="xlsx",
        title="예 산 대 비 실 적 표", accounts=True,
        note="항목별 예산과 실제 집행액을 나란히 놓고 차이와 집행률을 보는 표입니다. 집행률이 "
             "100%를 넘는 항목이 바로 눈에 띄어 다음 분기 조정 근거가 됩니다.",
        kw=["예산", "예산대비실적", "집행률", "예산관리", "실적", "차이"],
        sheets=[
            dict(name="예산실적", title="예 산 대 비 실 적 표", subtitle="BUDGET VS ACTUAL",
                 orient="portrait",
                 info=["부서", "기간", "작성자", "확인자"],
                 cols=[
                     dict(h="항목", w=22, a="left"), dict(h="예산", w=14, fmt=MONEY),
                     dict(h="실적", w=14, fmt=MONEY),
                     dict(h="차이 (실적−예산)", w=14, fmt=MONEY, f='=IF(C{r}="","",C{r}-B{r})'),
                     dict(h="집행률", w=11, fmt=PCT, f='=IF(OR(B{r}="",B{r}=0),"",C{r}/B{r})'),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=18, rowh=22,
                 fixed=[["매출"], ["상품매입"], ["외주비"], ["급여"], ["상여·퇴직급여"],
                        ["복리후생비"], ["여비교통비"], ["접대비"], ["통신비"], ["임차료"],
                        ["보험료"], ["지급수수료"], ["광고선전비"], ["소모품비"],
                        ["세금과공과"], ["감가상각비"], ["기타"], ["(항목 추가)"]],
                 summary=[
                     dict(label="합계", cells=[dict(col=1, f="=SUM(B{f}:B{l})"),
                                             dict(col=2, f="=SUM(C{f}:C{l})"),
                                             dict(col=3, f="=N(C{s0})-N(B{s0})"),
                                             dict(col=4, f='=IF(N(B{s0})=0,"",N(C{s0})/B{s0})', fmt=PCT)]),
                 ],
                 notes=["· 예산은 연간을 12로 나눠 월별로 비교하면 이상 징후를 빨리 찾을 수 있습니다.",
                        "· 집행률이 100%를 넘은 항목은 다음 분기 예산을 조정하거나 지출을 미룹니다.",
                        "· 매출은 예산보다 실적이 많을수록 좋으므로, 비용 항목과 부호를 반대로 읽으세요."]),
        ],
    ))

    add(dict(
        slug="trial-balance", name="시산표(합계잔액시산표)", subcat=SUB, kind="xlsx",
        title="합 계 잔 액 시 산 표", accounts=True,
        note="모든 계정의 차변·대변 합계와 잔액을 한 장에 모은 시산표입니다. 아래 줄에서 차변과 "
             "대변이 맞는지 자동으로 확인해 주고, 이 표에서 재무제표를 만듭니다.",
        kw=["시산표", "합계잔액시산표", "대차", "결산", "차변", "대변", "잔액"],
        sheets=[
            dict(name="시산표", title="합 계 잔 액 시 산 표", subtitle="TRIAL BALANCE", orient="portrait",
                 info=["기간", "작성자", "확인자"],
                 cols=[
                     dict(h="계정과목", w=18, a="left"), dict(h="차변 합계", w=14, fmt=MONEY),
                     dict(h="대변 합계", w=14, fmt=MONEY),
                     dict(h="차변 잔액", w=14, fmt=MONEY, f='=IF(COUNT(B{r}:C{r})=0,"",MAX(B{r}-C{r},0))'),
                     dict(h="대변 잔액", w=14, fmt=MONEY, f='=IF(COUNT(B{r}:C{r})=0,"",MAX(C{r}-B{r},0))'),
                     dict(h="비고", w=16, a="left"),
                 ],
                 rows=25, rowh=21, dvsheet=[dict(col=0, range=ACCOUNT_RANGE)],
                 summary=[
                     dict(label="차변 합계", cells=[dict(col=1, f="=SUM(B{f}:B{l})")]),
                     dict(label="대변 합계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="차변 잔액 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="대변 잔액 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="총계 차액 (차변−대변)", cells=[dict(col=1, f="=N(B{s0})-N(C{s1})")]),
                     dict(label="확인", fill=None,
                          cells=[dict(col=1, f='=IF(B{s4}=0,"대차 일치","불일치 — 전표를 확인하세요")')]),
                 ],
                 notes=["· 차변 합계와 대변 합계는 반드시 같아야 합니다(대차평균의 원리).",
                        "· 차변 잔액 계와 대변 잔액 계의 차이는 당기순이익과 같아야 정상입니다.",
                        "· 시산표가 맞으면 재무상태표·손익계산서를 이 표에서 그대로 옮겨 만들 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="bep", name="손익분기점 분석표", subcat=SUB, kind="xlsx",
        title="손 익 분 기 점 분 석 표", accounts=False,
        note="매출·변동비·고정비만 넣으면 변동비율, 공헌이익, 손익분기점 매출, 목표이익 매출이 "
             "자동으로 나옵니다. 가격·원가를 바꿀 때 얼마나 팔아야 하는지 바로 보입니다.",
        kw=["손익분기점", "BEP", "공헌이익", "변동비", "고정비", "목표이익"],
        sheets=[
            dict(name="BEP", title="손 익 분 기 점 분 석 표", subtitle="BREAK-EVEN ANALYSIS",
                 orient="portrait",
                 info=["분석 기간", "작성자", "확인자"],
                 cols=[
                     dict(h="항목", w=20, a="left"), dict(h="금액", w=16, fmt=MONEY),
                     dict(h="산식·설명", w=44, a="left"), dict(h="비고", w=14, a="left"),
                 ],
                 rows=10, rowh=24,
                 fixed=[["매출액"], ["변동비"], ["고정비"], ["변동비율"], ["공헌이익"],
                        ["공헌이익률"], ["손익분기점 매출"], ["목표이익"], ["목표이익 매출"],
                        ["안전여유율"]],
                 rowf=[
                     dict(o=3, c=1, f='=IF(B{f}="","",B{f+1}/B{f})', fmt=PCT),
                     dict(o=4, c=1, f='=IF(B{f}="","",B{f}-B{f+1})'),
                     dict(o=5, c=1, f='=IF(B{f}="","",B{f+4}/B{f})', fmt=PCT),
                     dict(o=6, c=1, f='=IF(N(B{f+5})=0,"",B{f+2}/B{f+5})'),
                     dict(o=8, c=1, f='=IF(N(B{f+5})=0,"",(B{f+2}+B{f+7})/B{f+5})'),
                     dict(o=9, c=1, f='=IF(N(B{f+6})=0,"",(B{f}-B{f+6})/B{f})', fmt=PCT),
                     dict(o=0, c=2, v="기간 매출 (부가세 제외)", a="left"),
                     dict(o=1, c=2, v="매출에 비례해 늘어나는 비용 (재료비·판매수수료 등)", a="left"),
                     dict(o=2, c=2, v="매출과 상관없이 나가는 비용 (임차료·급여·보험료 등)", a="left"),
                     dict(o=3, c=2, v="변동비 ÷ 매출액", a="left"),
                     dict(o=4, c=2, v="매출액 − 변동비", a="left"),
                     dict(o=5, c=2, v="공헌이익 ÷ 매출액", a="left"),
                     dict(o=6, c=2, v="고정비 ÷ 공헌이익률", a="left"),
                     dict(o=7, c=2, v="목표로 하는 이익 (없으면 0)", a="left"),
                     dict(o=8, c=2, v="(고정비 + 목표이익) ÷ 공헌이익률", a="left"),
                     dict(o=9, c=2, v="(매출 − BEP 매출) ÷ 매출", a="left"),
                 ],
                 notes=["· BEP 매출보다 적게 팔면 손실, 많으면 이익입니다. 매출이 BEP에 가까울수록 위험합니다.",
                        "· 고정비를 줄이면 BEP가 낮아져 불황에 견디기 쉬워집니다.",
                        "· 부가세는 매출이 아니므로 빼고 계산하세요(공급가액 기준)."]),
        ],
    ))

    add(dict(
        slug="financial-ratio", name="재무비율 분석표", subcat=SUB, kind="xlsx",
        title="재 무 비 율 분 석 표", accounts=False,
        note="재무제표 숫자만 넣으면 유동비율·부채비율·이익률·회전율이 자동으로 계산됩니다. "
             "당기와 전기를 나란히 두어 회사가 나아지는지 바로 비교할 수 있습니다.",
        kw=["재무비율", "유동비율", "부채비율", "ROE", "ROA", "재무분석", "이익률"],
        sheets=[
            dict(name="재무비율", title="재 무 비 율 분 석 표", subtitle="FINANCIAL RATIO ANALYSIS",
                 orient="portrait",
                 info=["기준 기간", "작성자", "확인자"],
                 cols=[
                     dict(h="항목", w=22, a="left"), dict(h="당기", w=16, fmt=MONEY),
                     dict(h="전기", w=16, fmt=MONEY), dict(h="비고", w=26, a="left"),
                 ],
                 rows=21, rowh=21,
                 fixed=[["유동자산"], ["유동부채"], ["재고자산"], ["매출채권"],
                        ["부채총계"], ["자본총계"], ["자산총계"], ["매출액"],
                        ["매출총이익"], ["영업이익"], ["당기순이익"], ["― 비율 ―"],
                        ["유동비율"], ["부채비율"], ["매출총이익률"], ["영업이익률"],
                        ["순이익률"], ["ROE (자기자본이익률)"], ["ROA (총자산이익률)"],
                        ["재고자산회전율"], ["매출채권회전율"]],
                 rowf=[
                     dict(o=12, c=1, f='=IF(N(B{f+1})=0,"",B{f}/B{f+1})', fmt=PCT),
                     dict(o=12, c=2, f='=IF(N(C{f+1})=0,"",C{f}/C{f+1})', fmt=PCT),
                     dict(o=13, c=1, f='=IF(N(B{f+5})=0,"",B{f+4}/B{f+5})', fmt=PCT),
                     dict(o=13, c=2, f='=IF(N(C{f+5})=0,"",C{f+4}/C{f+5})', fmt=PCT),
                     dict(o=14, c=1, f='=IF(N(B{f+7})=0,"",B{f+8}/B{f+7})', fmt=PCT),
                     dict(o=14, c=2, f='=IF(N(C{f+7})=0,"",C{f+8}/C{f+7})', fmt=PCT),
                     dict(o=15, c=1, f='=IF(N(B{f+7})=0,"",B{f+9}/B{f+7})', fmt=PCT),
                     dict(o=15, c=2, f='=IF(N(C{f+7})=0,"",C{f+9}/C{f+7})', fmt=PCT),
                     dict(o=16, c=1, f='=IF(N(B{f+7})=0,"",B{f+10}/B{f+7})', fmt=PCT),
                     dict(o=16, c=2, f='=IF(N(C{f+7})=0,"",C{f+10}/C{f+7})', fmt=PCT),
                     dict(o=17, c=1, f='=IF(N(B{f+5})=0,"",B{f+10}/B{f+5})', fmt=PCT),
                     dict(o=17, c=2, f='=IF(N(C{f+5})=0,"",C{f+10}/C{f+5})', fmt=PCT),
                     dict(o=18, c=1, f='=IF(N(B{f+6})=0,"",B{f+10}/B{f+6})', fmt=PCT),
                     dict(o=18, c=2, f='=IF(N(C{f+6})=0,"",C{f+10}/C{f+6})', fmt=PCT),
                     dict(o=19, c=1, f='=IF(N(B{f+2})=0,"",B{f+7}/B{f+2})', fmt="0.0회"),
                     dict(o=19, c=2, f='=IF(N(C{f+2})=0,"",C{f+7}/C{f+2})', fmt="0.0회"),
                     dict(o=20, c=1, f='=IF(N(B{f+3})=0,"",B{f+7}/B{f+3})', fmt="0.0회"),
                     dict(o=20, c=2, f='=IF(N(C{f+3})=0,"",C{f+7}/C{f+3})', fmt="0.0회"),
                     dict(o=12, c=3, v="100% 아래면 단기 지급능력이 빠듯", a="left"),
                     dict(o=13, c=3, v="200% 이하가 안정적", a="left"),
                     dict(o=14, c=3, v="매출에서 남는 이익 비율", a="left"),
                     dict(o=15, c=3, v="본업으로 번 이익 비율", a="left"),
                     dict(o=16, c=3, v="최종 이익 비율", a="left"),
                     dict(o=17, c=3, v="주주 돈으로 번 이익", a="left"),
                     dict(o=18, c=3, v="회사 자산으로 번 이익", a="left"),
                     dict(o=19, c=3, v="재고가 1년에 몇 번 도는지", a="left"),
                     dict(o=20, c=3, v="외상매출금이 1년에 몇 번 회수되는지", a="left"),
                 ],
                 notes=["· 비율은 업종 평균과 비교해야 의미가 있습니다. 같은 업종 거래처·협회 자료를 참고하세요.",
                        "· 재고자산회전율이 떨어지면 재고가 쌓이고 있다는 신호입니다.",
                        "· 회전율은 매출액을 평균 잔액으로 나눈 값이라, 기초·기말 평균을 쓰는 것이 더 정확합니다."]),
        ],
    ))

    add(dict(
        slug="closing-checklist", name="월말 결산 체크리스트", subcat=SUB, kind="xlsx",
        title="월 말 결 산 체 크 리 스 트", accounts=False,
        note="매달 마감 때 빠뜨리기 쉬운 열여덟 가지를 순서대로 점검하는 표입니다. 담당과 상태를 "
             "적으면 마감 회의에서 그대로 진행 상황을 보고할 수 있습니다.",
        kw=["결산", "월말", "마감", "체크리스트", "결산절차", "마감일"],
        sheets=[
            dict(name="결산체크", title="월 말 결 산 체 크 리 스 트", subtitle="MONTH-END CLOSING CHECKLIST",
                 orient="landscape",
                 info=["귀속월", "마감 목표일", "작성자", "확인자"],
                 cols=[
                     dict(h="순번", w=6, fmt="0"), dict(h="마감 항목", w=28, a="left"),
                     dict(h="확인할 내용", w=46, a="left"), dict(h="담당", w=10),
                     dict(h="마감일", w=12, fmt=DATE), dict(h="상태", w=9),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=18, rowh=24,
                 fixed=[[str(i)] for i in range(1, 19)],
                 dv=[dict(col=5, list="완료,진행,미착수")],
                 rowf=[
                     dict(o=0, c=1, v="은행 계좌 잔액 대사", a="left"),
                     dict(o=0, c=2, v="모든 통장의 통장잔액과 장부잔액 일치 확인", a="left"),
                     dict(o=1, c=1, v="법인카드 승인·청구 내역 반영", a="left"),
                     dict(o=1, c=2, v="카드사 정산서와 전표 대조, 누락 결제 확인", a="left"),
                     dict(o=2, c=1, v="현금 시재 실사", a="left"),
                     dict(o=2, c=2, v="시재조사표로 장부 잔액과 비교", a="left"),
                     dict(o=3, c=1, v="매출·매입 세금계산서 마감", a="left"),
                     dict(o=3, c=2, v="발행·수취 누락, 수정발급 건 확인", a="left"),
                     dict(o=4, c=1, v="외상매출금·미수금 연령 확인", a="left"),
                     dict(o=4, c=2, v="90일 초과 미수금과 대손 검토 대상 표시", a="left"),
                     dict(o=5, c=1, v="외상매입금 지급 일정 확인", a="left"),
                     dict(o=5, c=2, v="지급기일·어음 만기일 자금 계획 반영", a="left"),
                     dict(o=6, c=1, v="어음 만기·할인 내역", a="left"),
                     dict(o=6, c=2, v="받을어음·지급어음 대장과 실제 결제 대조", a="left"),
                     dict(o=7, c=1, v="가지급금·가수금 정리", a="left"),
                     dict(o=7, c=2, v="오래된 잔액은 정산·상계 처리", a="left"),
                     dict(o=8, c=1, v="재고 실사·재고자산 평가", a="left"),
                     dict(o=8, c=2, v="실사 수량과 장부 수량 차이, 저가법 평가 검토", a="left"),
                     dict(o=9, c=1, v="급여·4대보험·원천세 예수금 정리", a="left"),
                     dict(o=9, c=2, v="공제액과 납부액 일치 확인", a="left"),
                     dict(o=10, c=1, v="부가세·원천세 신고·납부 확인", a="left"),
                     dict(o=10, c=2, v="신고기한·납부증빙 보관", a="left"),
                     dict(o=11, c=1, v="감가상각비 계상", a="left"),
                     dict(o=11, c=2, v="고정자산 대장의 월 상각액 전표 처리", a="left"),
                     dict(o=12, c=1, v="선급비용·미지급비용 정리", a="left"),
                     dict(o=12, c=2, v="이번 기간 비용과 다음 기간 비용 구분", a="left"),
                     dict(o=13, c=1, v="대손충당금 설정 검토", a="left"),
                     dict(o=13, c=2, v="장기 미수금에 대한 충당금·대손상각", a="left"),
                     dict(o=14, c=1, v="시산표 작성(대차 확인)", a="left"),
                     dict(o=14, c=2, v="차변·대변 합계 일치, 총계 차액 확인", a="left"),
                     dict(o=15, c=1, v="손익·재무상태표 초안", a="left"),
                     dict(o=15, c=2, v="전월 대비 이상 변동 항목 점검", a="left"),
                     dict(o=16, c=1, v="전표 결재·파일링", a="left"),
                     dict(o=16, c=2, v="미결 전표 없음 확인, 월별 전표철 정리", a="left"),
                     dict(o=17, c=1, v="증빙 보관(5년)", a="left"),
                     dict(o=17, c=2, v="세금계산서·신고서·계약서 철 정리", a="left"),
                 ],
                 summary=[
                     dict(label="완료", cells=[dict(col=5, f='=COUNTIF(F{f}:F{l},"완료")&"건"', fmt="General")]),
                     dict(label="남은 항목", cells=[dict(col=5, f='=COUNTA(A{f}:A{l})-COUNTIF(F{f}:F{l},"완료")&"건"', fmt="General")]),
                 ],
                 notes=["· 마감은 보통 다음 달 5영업일 안에 끝냅니다. 마감일을 미리 정해 두면 밀리지 않습니다.",
                        "· 은행·카드·어음은 '돈이 실제로 움직인 날' 기준으로 정리해야 잔액이 맞습니다.",
                        "· 마감 후에는 시산표와 손익표를 대표에게 보고하고, 이상 변동은 이유를 적어 둡니다."]),
        ],
    ))

    # ================================================== 급여/퇴직금
    add(dict(
        slug="payroll-detail", name="월별 급여 산출표", subcat=SUB2, kind="xlsx",
        title="월 별 급 여 산 출 표", accounts=True,
        note="직원별 지급액·공제액·실지급액을 한 장에 계산하는 표입니다. 4대보험·소득세를 넣으면 "
             "공제 계와 실지급액이 자동으로 나오고, 이체 명세표로 그대로 넘어갑니다.",
        kw=["급여", "급여산출", "급여계산", "급여대장", "4대보험", "실지급액", "원천징수"],
        sheets=[
            dict(name="급여산출", title="월 별 급 여 산 출 표", subtitle="MONTHLY PAYROLL WORKSHEET",
                 orient="landscape",
                 info=["귀속월", "지급일", "작성자", "확인자"],
                 cols=[
                     dict(h="사번", w=7), dict(h="성명", w=9), dict(h="부서", w=10),
                     dict(h="기본급", w=11, fmt=MONEY), dict(h="식대", w=9, fmt=MONEY),
                     dict(h="연장수당", w=10, fmt=MONEY), dict(h="상여", w=10, fmt=MONEY),
                     dict(h="지급 계", w=12, fmt=MONEY, f='=IF(COUNT(D{r}:G{r})=0,"",SUM(D{r}:G{r}))'),
                     dict(h="국민연금", w=10, fmt=MONEY), dict(h="건강보험", w=10, fmt=MONEY),
                     dict(h="장기요양", w=9, fmt=MONEY), dict(h="고용보험", w=9, fmt=MONEY),
                     dict(h="소득세", w=10, fmt=MONEY), dict(h="지방소득세", w=9, fmt=MONEY),
                     dict(h="공제 계", w=11, fmt=MONEY, f='=IF(COUNT(I{r}:N{r})=0,"",SUM(I{r}:N{r}))'),
                     dict(h="실지급액", w=12, fmt=MONEY, f='=IF(H{r}="","",H{r}-N(O{r}))'),
                     dict(h="비고", w=10, a="left"),
                 ],
                 rows=20, rowh=21,
                 summary=[
                     dict(label="지급 계", cells=[dict(col=7, f="=SUM(H{f}:H{l})")]),
                     dict(label="공제 계", cells=[dict(col=14, f="=SUM(O{f}:O{l})")]),
                     dict(label="실지급액 계", cells=[dict(col=15, f="=SUM(P{f}:P{l})")]),
                     dict(label="인원", cells=[dict(col=1, f="=COUNTA(B{f}:B{l})", fmt="0")]),
                 ],
                 notes=["· 4대보험료는 공단 고시 요율과 보수월액 상한을 확인해 넣으세요(요율은 매년 바뀝니다).",
                        "· 소득세는 국세청 간이세액표(홈택스)로 계산한 값을 적고, 지방소득세는 소득세의 10%입니다.",
                        "· 지급 계에서 공제 계를 뺀 금액이 실제 이체액과 같아야 합니다.",
                        "· 급여명세서는 근로기준법 제48조 제2항에 따라 서면(전자 포함)으로 교부해야 합니다."]),
        ],
    ))

    add(dict(
        slug="bonus-ledger", name="상여금 관리대장", subcat=SUB2, kind="xlsx",
        title="상 여 금 관 리 대 장", accounts=True,
        note="정기·성과 상여를 직원별로 계산해 두는 대장입니다. 기준금액과 지급률만 넣으면 "
             "지급액·소득세·실지급액이 자동으로 나옵니다.",
        kw=["상여", "상여금", "성과급", "보너스", "지급률", "특별상여"],
        sheets=[
            dict(name="상여금", title="상 여 금 관 리 대 장", subtitle="BONUS LEDGER", orient="landscape",
                 info=["지급 구분", "지급일", "작성자", "확인자"],
                 cols=[
                     dict(h="지급일", w=12, fmt=DATE), dict(h="구분", w=11),
                     dict(h="대상(성명·부서)", w=18, a="left"),
                     dict(h="기준금액(월급)", w=14, fmt=MONEY), dict(h="지급률", w=10, fmt=PCT),
                     dict(h="지급액", w=13, fmt=MONEY, f='=IF(D{r}="","",ROUND(D{r}*E{r},0))'),
                     dict(h="소득세", w=12, fmt=MONEY),
                     dict(h="지방소득세", w=11, fmt=MONEY, f='=IF(G{r}="","",ROUND(G{r}*0.1,0))'),
                     dict(h="실지급액", w=13, fmt=MONEY, f='=IF(D{r}="","",F{r}-N(G{r})-N(H{r}))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=16, rowh=22,
                 dv=[dict(col=1, list="정기상여,성과급,특별상여,명절상여")],
                 summary=[
                     dict(label="지급액 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="소득세 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="실지급액 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                 ],
                 notes=["· 상여는 지급한 달의 급여와 합쳐 원천세를 신고합니다(다음 달 10일).",
                        "· 정기상여는 취업규칙·근로계약에 지급 조건이 있으면 반드시 지급해야 합니다.",
                        "· 성과급은 평가 기준과 지급률을 미리 공지해 두어야 분쟁이 없습니다."]),
        ],
    ))

    add(dict(
        slug="severance-estimate", name="퇴직금 추계표", subcat=SUB2, kind="xlsx",
        title="퇴 직 금 추 계 표", accounts=False,
        note="직원별 퇴직금을 미리 계산해 두는 표입니다. 입사일·퇴사예정일과 최근 3개월 급여만 "
             "넣으면 근속일수·평균임금·퇴직금이 자동으로 나옵니다.",
        kw=["퇴직금", "퇴직금계산", "추계", "평균임금", "근속", "퇴직"],
        sheets=[
            dict(name="퇴직금추계", title="퇴 직 금 추 계 표", subtitle="SEVERANCE PAY ESTIMATE",
                 orient="landscape",
                 info=["기준일", "작성자", "확인자"],
                 cols=[
                     dict(h="성명", w=10), dict(h="입사일", w=12, fmt=DATE),
                     dict(h="퇴사(예정)일", w=13, fmt=DATE),
                     dict(h="근속일수", w=10, fmt="0",
                          f='=IF(OR(B{r}="",C{r}=""),"",C{r}-B{r})'),
                     dict(h="최근 3개월 급여총액", w=16, fmt=MONEY),
                     dict(h="1일 평균임금", w=13, fmt=MONEY,
                          f='=IF(E{r}="","",ROUND(E{r}/90,0))'),
                     dict(h="퇴직금", w=15, fmt=MONEY,
                          f='=IF(OR(D{r}="",F{r}=""),"",ROUND(F{r}*30*D{r}/365,0))'),
                     dict(h="비고", w=20, a="left"),
                 ],
                 rows=16, rowh=22,
                 summary=[
                     dict(label="근속일수 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0")]),
                     dict(label="퇴직금 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="인원", cells=[dict(col=1, f="=COUNTA(A{f}:A{l})", fmt="0")]),
                 ],
                 notes=["· 퇴직금 = 1일 평균임금 × 30일 × (근속일수 ÷ 365) 입니다.",
                        "· 평균임금은 퇴직 전 3개월 임금총액을 그 기간의 총일수(89~92일)로 나눕니다. 이 표는 90일로 계산했습니다.",
                        "· 1년 미만 근무자는 퇴직금 지급 대상이 아닙니다(계속 근로 1년 이상).",
                        "· DC·DB 퇴직연금 가입자는 적립금으로 관리하므로 이 표는 참고용으로만 쓰세요."]),
        ],
    ))

    add(dict(
        slug="yearend-checklist", name="연말정산 서류 체크리스트", subcat=SUB2, kind="xlsx",
        title="연 말 정 산 서 류 체 크 리 스 트", accounts=False,
        note="직원에게 받아야 할 연말정산 서류와 회사가 확인할 일을 한 표에 모았습니다. "
             "제출 여부를 표시하면 빠진 서류를 바로 알 수 있습니다.",
        kw=["연말정산", "서류", "소득공제", "세액공제", "체크리스트", "지급명세서"],
        sheets=[
            dict(name="연말정산", title="연 말 정 산 서 류 체 크 리 스 트",
                 subtitle="YEAR-END TAX SETTLEMENT CHECKLIST", orient="landscape",
                 info=["귀속 연도", "담당자", "제출 마감일", "확인자"],
                 cols=[
                     dict(h="순번", w=6, fmt="0"), dict(h="제출 서류·확인 사항", w=34, a="left"),
                     dict(h="대상·내용", w=44, a="left"), dict(h="제출 방법", w=13),
                     dict(h="제출일", w=12, fmt=DATE), dict(h="확인", w=9),
                     dict(h="비고", w=12, a="left"),
                 ],
                 rows=18, rowh=24,
                 fixed=[[str(i)] for i in range(1, 19)],
                 dv=[dict(col=5, list="제출,미제출,해당없음")],
                 rowf=[
                     dict(o=0, c=1, v="근로소득 원천징수영수증(전년도)", a="left"),
                     dict(o=0, c=2, v="전 직장분 포함, 이직자는 필수", a="left"),
                     dict(o=1, c=1, v="소득·세액공제 신고서", a="left"),
                     dict(o=1, c=2, v="근로자 작성·서명", a="left"),
                     dict(o=2, c=1, v="부양가족 인적공제", a="left"),
                     dict(o=2, c=2, v="주민등록등본, 장애인증명서", a="left"),
                     dict(o=3, c=1, v="의료비 영수증", a="left"),
                     dict(o=3, c=2, v="간소화자료에 없는 항목(안경·보청기 등)", a="left"),
                     dict(o=4, c=1, v="교육비 납입증명서", a="left"),
                     dict(o=4, c=2, v="대학·대학원, 학원비(취업 후 상환 학자금)", a="left"),
                     dict(o=5, c=1, v="보험료 납입확인", a="left"),
                     dict(o=5, c=2, v="국민연금·건강보험(간소화자료로 대체 가능)", a="left"),
                     dict(o=6, c=1, v="주택자금 차입금 이자", a="left"),
                     dict(o=6, c=2, v="주택임차차입금·장기주택저당차입금", a="left"),
                     dict(o=7, c=1, v="월세액 세액공제", a="left"),
                     dict(o=7, c=2, v="임대차계약서, 계좌이체 내역", a="left"),
                     dict(o=8, c=1, v="연금저축·IRP 납입증명서", a="left"),
                     dict(o=8, c=2, v="연금계좌 납입액", a="left"),
                     dict(o=9, c=1, v="기부금 영수증", a="left"),
                     dict(o=9, c=2, v="법정·지정기부금 구분", a="left"),
                     dict(o=10, c=1, v="신용카드 등 사용액", a="left"),
                     dict(o=10, c=2, v="간소화자료로 자동 반영(확인만)", a="left"),
                     dict(o=11, c=1, v="중소기업 취업자 소득세 감면", a="left"),
                     dict(o=11, c=2, v="감면 신청서, 재직증명", a="left"),
                     dict(o=12, c=1, v="외국인 근로자 단일세율", a="left"),
                     dict(o=12, c=2, v="19% 단일세율 적용 신청", a="left"),
                     dict(o=13, c=1, v="우리사주·주식매수선택권", a="left"),
                     dict(o=13, c=2, v="비과세·과세 이연 확인", a="left"),
                     dict(o=14, c=1, v="간소화자료 일괄제공 동의", a="left"),
                     dict(o=14, c=2, v="근로자 서면 동의(홈택스)", a="left"),
                     dict(o=15, c=1, v="지급명세서 제출", a="left"),
                     dict(o=15, c=2, v="다음 해 3월 10일까지 홈택스 제출", a="left"),
                     dict(o=16, c=1, v="정산 결과 급여 반영", a="left"),
                     dict(o=16, c=2, v="2월분 급여에서 차액 정산", a="left"),
                     dict(o=17, c=1, v="지방소득세 신고", a="left"),
                     dict(o=17, c=2, v="소득세 감면·환급분 함께 반영", a="left"),
                 ],
                 summary=[
                     dict(label="제출 완료", cells=[dict(col=5, f='=COUNTIF(F{f}:F{l},"제출")&"건"', fmt="General")]),
                     dict(label="미제출", cells=[dict(col=5, f='=COUNTIF(F{f}:F{l},"미제출")&"건"', fmt="General")]),
                 ],
                 notes=["· 회사는 다음 해 3월 10일까지 근로소득 지급명세서를 제출합니다.",
                        "· 간소화자료는 1월 15일 공개되므로 그 전에 근로자 동의를 받아 두면 편합니다.",
                        "· 2월분 급여에서 정산 차액을 더하거나 빼므로, 정산 결과를 급여명세서에 표시해 주세요."]),
        ],
    ))

    add(dict(
        slug="insurance-settle", name="4대보험 보험료 정산표", subcat=SUB2, kind="xlsx",
        title="4 대 보 험 보 험 료 정 산 표", accounts=True,
        note="월별 보수월액으로 국민연금·건강·장기요양·고용·산재 보험료를 계산하는 표입니다. "
             "요율 칸에 그해 고시 요율을 넣으면 근로자·회사 부담이 자동으로 나옵니다.",
        kw=["4대보험", "보험료", "건강보험", "국민연금", "고용보험", "산재보험", "보수월액"],
        sheets=[
            dict(name="보험료정산", title="4 대 보 험 보 험 료 정 산 표",
                 subtitle="SOCIAL INSURANCE WORKSHEET", orient="landscape",
                 info=["귀속 연도", "사업장관리번호", "작성자", "확인자"],
                 cols=[
                     dict(h="월", w=9), dict(h="보수월액", w=14, fmt=MONEY),
                     dict(h="국민연금", w=12, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*요율!$B$5,0))'),
                     dict(h="건강보험", w=12, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*요율!$B$6,0))'),
                     dict(h="장기요양", w=11, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*요율!$B$7,0))'),
                     dict(h="고용보험", w=11, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*요율!$B$8,0))'),
                     dict(h="산재보험(회사)", w=13, fmt=MONEY, f='=IF(B{r}="","",ROUND(B{r}*요율!$B$9,0))'),
                     dict(h="합계", w=13, fmt=MONEY, f='=IF(B{r}="","",SUM(C{r}:G{r}))'),
                     dict(h="정산 차액", w=12, fmt=MONEY),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 summary=[
                     dict(label="보수월액 계", cells=[dict(col=1, f="=SUM(B{f}:B{l})")]),
                     dict(label="국민연금 계", cells=[dict(col=2, f="=SUM(C{f}:C{l})")]),
                     dict(label="건강보험 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="합계", cells=[dict(col=7, f="=SUM(H{f}:H{l})")]),
                     dict(label="정산 차액 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                 ],
                 notes=["· 요율은 매년 바뀝니다. '요율' 시트에 그해 공단 고시 요율을 먼저 넣으세요(예: 2025년 국민연금 4.5%, 건강보험 3.545% — 근로자 부담).",
                        "· 보수월액 상한·하한이 있으므로 고액 임금자는 상한을 적용하세요.",
                        "· 정산 차액 칸에는 공단 고지액과 실제 납부액의 차이를 적어 두면 반기 정산이 쉬워집니다.",
                        "· 산재보험은 전액 회사 부담이라 급여에서 공제하지 않습니다."]),
            dict(name="요율", title="보 험 료 요 율 표", subtitle="CONTRIBUTION RATES", orient="portrait",
                 info=None,
                 cols=[dict(h="구분", w=26, a="left"), dict(h="요율", w=12, fmt=PCT),
                       dict(h="비고", w=34, a="left")],
                 rows=5, rowh=26,
                 fixed=[["국민연금 (근로자 부담)"], ["건강보험 (근로자 부담)"],
                        ["장기요양 (근로자 부담)"], ["고용보험 (근로자 부담)"],
                        ["산재보험 (회사 부담)"]],
                 rowf=[dict(o=0, c=2, v="총 보험료의 절반을 근로자가 부담", a="left"),
                       dict(o=1, c=2, v="직장가입자 보험료율의 절반", a="left"),
                       dict(o=2, c=2, v="건강보험료에 곱하는 요율(근로자 절반)", a="left"),
                       dict(o=3, c=2, v="실업급여 등 사업장 요율", a="left"),
                       dict(o=4, c=2, v="업종별로 다름(근로자 부담 없음)", a="left")],
                 notes=["· 적용 연도와 출처(공단 고시)를 비고에 적어 두면 나중에 근거를 찾기 쉽습니다.",
                        "· 회사(사업장) 부담분은 근로자 요율과 별도로 계산해 급여에서 떼지 않습니다.",
                        "· 요율과 보수월액 상한은 매년 1월에 바뀌므로 적용 연도 요율을 새로 넣어 주세요."]),
        ],
    ))

    add(dict(
        slug="daily-worker-payroll", name="일용직 급여대장", subcat=SUB2, kind="xlsx",
        title="일 용 직 급 여 대 장", accounts=True,
        note="일용근로자 급여와 원천징수를 한 줄씩 계산하는 대장입니다. 일당과 근무일수만 넣으면 "
             "지급액, 소득세(일 15만원 공제·6%·55% 감면), 실지급액이 자동으로 나옵니다.",
        kw=["일용직", "일용근로", "일당", "원천징수", "노무비", "잡급"],
        sheets=[
            dict(name="일용급여", title="일 용 직 급 여 대 장", subtitle="DAILY WORKER PAYROLL",
                 orient="landscape",
                 info=["귀속월", "현장·부서", "작성자", "확인자"],
                 cols=[
                     dict(h="일자", w=12, fmt=DATE), dict(h="성명", w=10),
                     dict(h="주민등록번호(뒷자리)", w=17), dict(h="현장·직종", w=14, a="left"),
                     dict(h="일당", w=11, fmt=MONEY), dict(h="근무일수", w=9, fmt="0.0"),
                     dict(h="지급액", w=12, fmt=MONEY, f='=IF(E{r}="","",ROUND(E{r}*F{r},0))'),
                     dict(h="소득세", w=11, fmt=MONEY,
                          f='=IF(G{r}="","",IF(G{r}<=150000,0,ROUND((G{r}-150000)*0.06*0.45,0)))'),
                     dict(h="지방소득세", w=11, fmt=MONEY, f='=IF(H{r}="","",ROUND(H{r}*0.1,0))'),
                     dict(h="실지급액", w=12, fmt=MONEY, f='=IF(G{r}="","",G{r}-N(H{r})-N(I{r}))'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=20, rowh=21,
                 summary=[
                     dict(label="지급액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="소득세 계", cells=[dict(col=7, f="=SUM(H{f}:H{l})")]),
                     dict(label="실지급액 계", cells=[dict(col=9, f="=SUM(J{f}:J{l})")]),
                     dict(label="연인원", cells=[dict(col=5, f="=SUM(F{f}:F{l})", fmt="0.0")]),
                 ],
                 notes=["· 일용근로자 소득세 = (일급 − 15만원) × 6% × 45% (소득세법 제129조). 지방소득세는 그 10%입니다.",
                        "· 일용근로자를 1개월 이상 쓰면 일반 근로자로 4대보험 신고를 해야 합니다.",
                        "· 고용·산재보험은 일용근로자도 '근로내용 확인신고' 대상입니다(매월 신고).",
                        "· 주민등록번호는 세액 계산에 필요하므로 뒷자리만 적어 보관하세요."]),
        ],
    ))

    add(dict(
        slug="payroll-transfer", name="급여 이체 명세표", subcat=SUB2, kind="xlsx",
        title="급 여 이 체 명 세 표", accounts=False,
        note="은행에 이체를 걸 때 쓰는 명세표입니다. 산출표의 실지급액을 옮겨 적고, 이체 후 은행 "
             "결과와 대조해 실패 건을 바로 처리할 수 있습니다.",
        kw=["급여이체", "이체명세", "계좌이체", "급여지급", "은행", "명세"],
        sheets=[
            dict(name="이체명세", title="급 여 이 체 명 세 표", subtitle="PAYROLL TRANSFER LIST",
                 orient="portrait",
                 info=["지급월", "이체일", "출금 계좌", "작성자"],
                 cols=[
                     dict(h="번호", w=7, fmt="0"), dict(h="성명", w=11),
                     dict(h="은행", w=13), dict(h="계좌번호", w=20, a="left"),
                     dict(h="예금주", w=12), dict(h="이체금액", w=14, fmt=MONEY),
                     dict(h="이체 결과", w=11), dict(h="비고", w=14, a="left"),
                 ],
                 rows=22, rowh=20,
                 dv=[dict(col=6, list="정상,실패,보류")],
                 summary=[
                     dict(label="이체 합계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="건수", cells=[dict(col=1, f="=COUNTA(B{f}:B{l})", fmt="0")]),
                     dict(label="실패 건수", cells=[dict(col=6, f='=COUNTIF(G{f}:G{l},"실패")&"건"', fmt="General")]),
                 ],
                 notes=["· 계좌번호는 본인 명의인지 확인하세요. 타인 명의로 이체하면 급여 압류 분쟁이 생깁니다.",
                        "· 이체 후 은행 이체결과를 받아 실패·반송 건을 그날 다시 보내야 합니다.",
                        "· 퇴직자·휴직자는 이체 전에 별도 표시해 두면 착오 송금을 막을 수 있습니다."]),
        ],
    ))

    add(dict(
        slug="payslip-log", name="급여명세서 교부대장", subcat=SUB2, kind="xlsx",
        title="급 여 명 세 서 교 부 대 장", accounts=False,
        note="급여명세서를 언제 누구에게 어떻게 줬는지 남기는 대장입니다. 근로기준법상 명세서 교부 "
             "의무를 확인받는 자료로 씁니다.",
        kw=["급여명세서", "교부", "명세서", "임금명세서", "수령", "근로기준법"],
        sheets=[
            dict(name="교부대장", title="급 여 명 세 서 교 부 대 장", subtitle="PAYSLIP ISSUANCE LOG",
                 orient="portrait",
                 info=["귀속월", "작성자", "확인자"],
                 cols=[
                     dict(h="사번", w=8), dict(h="성명", w=11), dict(h="부서", w=12),
                     dict(h="지급월", w=11), dict(h="교부일", w=12, fmt=DATE),
                     dict(h="교부 방법", w=12), dict(h="수령 확인", w=11),
                     dict(h="비고", w=18, a="left"),
                 ],
                 rows=22, rowh=21,
                 dv=[dict(col=5, list="서면,이메일,앱,우편"),
                     dict(col=6, list="서명,회신,열람확인")],
                 summary=[
                     dict(label="교부 건수", cells=[dict(col=4, f="=COUNT(E{f}:E{l})&\"건\"", fmt="General")]),
                     dict(label="미교부", cells=[dict(col=4, f='=COUNTA(B{f}:B{l})-COUNT(E{f}:E{l})&"건"', fmt="General")]),
                 ],
                 notes=["· 근로기준법 제48조 제2항에 따라 임금을 지급할 때 근로자에게 명세서를 줘야 합니다.",
                        "· 전자 교부(이메일·앱)는 근로자 동의가 있으면 가능하지만, 열람 확인 기록을 남기세요.",
                        "· 교부하지 못한 직원은 다음 달 급여 때 함께 주고 비고에 사유를 적습니다."]),
        ],
    ))

    add(dict(
        slug="pension-dc", name="퇴직연금(DC) 부담금 관리대장", subcat=SUB2, kind="xlsx",
        title="퇴 직 연 금 ( D C ) 부 담 금 관 리 대 장", accounts=False,
        note="DC형 퇴직연금 부담금(연간 임금총액의 1/12 이상)을 월별로 확인하는 대장입니다. "
             "납입액과 부담금을 비교해 미납·과납을 바로 찾을 수 있습니다.",
        kw=["퇴직연금", "DC", "부담금", "납입", "퇴직연금납입", "적립금"],
        sheets=[
            dict(name="DC부담금", title="퇴 직 연 금 ( D C ) 부 담 금 관 리 대 장",
                 subtitle="DC PENSION CONTRIBUTION LOG", orient="landscape",
                 info=["귀속 연도", "사업장", "작성자", "확인자"],
                 cols=[
                     dict(h="월", w=9), dict(h="대상 인원", w=10, fmt="0"),
                     dict(h="연간 임금총액", w=16, fmt=MONEY),
                     dict(h="월 부담금", w=14, fmt=MONEY, f='=IF(C{r}="","",ROUND(C{r}/12,0))'),
                     dict(h="납입일", w=12, fmt=DATE),
                     dict(h="납입액", w=14, fmt=MONEY),
                     dict(h="차액 (납입−부담금)", w=15, fmt=MONEY,
                          f='=IF(OR(D{r}="",F{r}=""),"",F{r}-D{r})'),
                     dict(h="운용수익", w=13, fmt=MONEY), dict(h="비고", w=14, a="left"),
                 ],
                 rows=12, rowh=23,
                 fixed=[[str(i) + "월"] for i in range(1, 13)],
                 summary=[
                     dict(label="부담금 계", cells=[dict(col=3, f="=SUM(D{f}:D{l})")]),
                     dict(label="납입 계", cells=[dict(col=5, f="=SUM(F{f}:F{l})")]),
                     dict(label="차액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                 ],
                 notes=["· DC형은 연간 임금총액의 1/12 이상을 부담금으로 납입해야 합니다(근로자퇴직급여 보장법 제17조).",
                        "· 납입은 정해진 납입일부터 7일 이내에 해야 하며, 늦으면 지연이자가 붙습니다.",
                        "· 운용수익은 근로자 몫이므로 회사 수익으로 잡으면 안 됩니다.",
                        "· 연간 임금총액은 퇴직연금 사업자에 신고한 금액과 맞춰야 합니다."]),
        ],
    ))

    add(dict(
        slug="wage-increase", name="임금 인상률 관리표", subcat=SUB2, kind="xlsx",
        title="임 금 인 상 률 관 리 표", accounts=False,
        note="직원별 전년 기본급과 인상률을 넣으면 인상액·인상 후 급여·월 증가액이 자동으로 나옵니다. "
             "인상 총액과 평균 인상률을 미리 보며 인건비 예산을 맞출 때 씁니다.",
        kw=["임금인상", "인상률", "연봉인상", "인건비", "급여인상", "최저임금"],
        sheets=[
            dict(name="임금인상", title="임 금 인 상 률 관 리 표", subtitle="WAGE INCREASE TABLE",
                 orient="landscape",
                 info=["적용 연도", "작성자", "확인자"],
                 cols=[
                     dict(h="사번", w=8), dict(h="성명", w=10), dict(h="부서", w=11),
                     dict(h="직급", w=10), dict(h="전년 기본급(월)", w=15, fmt=MONEY),
                     dict(h="인상률", w=10, fmt=PCT),
                     dict(h="인상액(월)", w=13, fmt=MONEY, f='=IF(E{r}="","",ROUND(E{r}*F{r},0))'),
                     dict(h="인상 후(월)", w=14, fmt=MONEY, f='=IF(E{r}="","",E{r}+N(G{r}))'),
                     dict(h="연간 증가액", w=14, fmt=MONEY, f='=IF(G{r}="","",G{r}*12)'),
                     dict(h="비고", w=14, a="left"),
                 ],
                 rows=16, rowh=21,
                 summary=[
                     dict(label="전년 기본급 계", cells=[dict(col=4, f="=SUM(E{f}:E{l})")]),
                     dict(label="인상액 계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")]),
                     dict(label="연간 증가액 계", cells=[dict(col=8, f="=SUM(I{f}:I{l})")]),
                     dict(label="평균 인상률", cells=[dict(col=5, f='=IF(N(E{s0})=0,"",N(G{s1})/E{s0})', fmt=PCT)]),
                 ],
                 notes=["· 인상률은 기본급 기준인지 총액(수당 포함) 기준인지 회사 규정을 먼저 확인하세요.",
                        "· 인상 후 금액이 최저임금 이상인지 매년 확인해야 합니다(최저임금은 매년 고시).",
                        "· 연간 증가액에 4대보험·퇴직급여까지 더하면 실제 인건비 증가액이 됩니다."]),
        ],
    ))

    return S
