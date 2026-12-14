#!/usr/bin/env python3
"""'민간·회사 서식' 2차 100종 — 인사·급여·영업·생산·총무·교육·매장·생활 양식을 직접 만듭니다.

    python3 tools/build_civil2.py            # 새 100종 생성 + data/civil.json (기존 62 + 100 = 162)
    python3 tools/build_civil2.py --only 근무표
    python3 tools/build_civil2.py --list

tools/build_civil.py 의 그리기 도구(_title·_info·_table·_summary·build_sheet·build_doc)를
그대로 이어받아, 1차 62종과 같은 규격(A4·맑은 고딕·수식·드롭다운·인쇄영역)으로 만듭니다.
법정 서식이 아니라 서식왕이 직접 만든 참고용 양식입니다.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_civil as base  # noqa: E402
from build_civil import (  # noqa: E402
    build_sheet, build_doc, fx, L, INNER, specs as specs_first,
)
from build_forms import FILL_TOTAL, FILL_BAND, font, align  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "forms/civil")

SUBCAT_KW = {
    "인사·근태": ["인사", "근태", "출퇴근", "인력", "직장"],
    "급여·회계·세무": ["급여", "회계", "세무", "정산", "장부", "경리"],
    "영업·거래": ["영업", "거래처", "수주", "판매", "계약"],
    "생산·현장·품질": ["생산", "현장", "품질", "공정", "안전", "공장"],
    "총무·자산": ["총무", "자산", "비품", "시설", "관리"],
    "회의·교육": ["회의", "교육", "보고", "연수"],
    "매장·자영업": ["매장", "자영업", "가게", "창업", "음식점", "카페", "알바"],
    "개인·생활": ["생활", "개인", "가정", "일상"],
}

def _summary(ws, r, s, first, last, n):
    """build_civil._summary 와 같되, 수식(f) 대신 직접 입력하는 칸(v)도 받습니다.

    가지급금·장부 금액처럼 사용자가 채우는 값을 합계 줄에 두면 정산액을 바로 계산할 수 있습니다.
    """
    sum_start = r
    for item in s.get("summary", []):
        cells = item["cells"]
        top = min(c["col"] for c in cells)
        label_end = max(0, top - 1)
        base.put(ws, f"A{r}", item["label"], f=font(9.8, item.get("bold", True)),
                 a=align("right"), border=INNER, fill=item.get("fill", FILL_BAND),
                 merge_to=f"{L(label_end)}{r}")
        for c in cells:
            cell = ws[f"{L(c['col'])}{r}"]
            if c.get("f"):
                refs_sum = "{s" in c["f"]
                f2 = fx(c["f"], first, last)
                for k in range(6):
                    f2 = f2.replace("{s%d}" % k, str(sum_start + k))
                if refs_sum:
                    f2 = "=IFERROR(" + f2[1:] + ',"")'
                mm = re.match(r"^=SUM\(([A-Z]+\d+:[A-Z]+\d+)\)$", f2)
                if mm:
                    f2 = f'=IF(COUNT({mm.group(1)})=0,"",SUM({mm.group(1)}))'
                cell.value = f2
            elif "v" in c:
                cell.value = c["v"]
            cell.font = font(c.get("size", 10.5), item.get("bold", True))
            cell.alignment = align("right")
            cell.border = INNER
            cell.number_format = c.get("fmt", "#,##0")
            if item.get("fill"):
                cell.fill = item["fill"]
        for i in range(top, n):
            if ws.cell(row=r, column=i + 1).value is None:
                ws.cell(row=r, column=i + 1).border = INNER
                if item.get("fill"):
                    ws.cell(row=r, column=i + 1).fill = item["fill"]
        ws.row_dimensions[r].height = item.get("h", 21)
        r += 1
    return r


base._summary = _summary

BASIS = {
    "매장·자영업": "법정 서식 아님 · 매장·자영업 참고 양식",
    "개인·생활": "법정 서식 아님 · 개인·생활 참고 양식",
}


def specs2():
    S = []
    add = S.append

    # ============================================ 인사·근태 (15)
    add(dict(
        slug="worktime-change", name="근로시간 변경 신청서", subcat="인사·근태", kind="xlsx",
        sheet="근로시간변경",
        title="근 로 시 간 변 경 신 청 서", subtitle="CHANGE OF WORKING HOURS",
        note="출퇴근 시간이나 소정근로시간을 바꾸고 싶을 때 냅니다. 요일별 근무시간과 주간 합계가 자동 계산됩니다.",
        info=["소속", "직위", "성명", "사번", "시행일", "변경 사유"],
        cols=[dict(h="요일", w=10), dict(h="시작", w=11, fmt="hh:mm"),
              dict(h="종료", w=11, fmt="hh:mm"), dict(h="휴게(시간)", w=11, fmt="0.0"),
              dict(h="근로시간", w=12, fmt="0.0",
                   f='=IF(OR(B{r}="",C{r}=""),"",ROUND((C{r}-B{r})*24-D{r},1))'),
              dict(h="비고", w=30, a="left")],
        rows=7, rowh=24, fixed=["월", "화", "수", "목", "금", "토", "일"],
        summary=[dict(label="주간 근로시간", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0")])],
        notes=["· 시작·종료는 09:00 처럼 적으면 시간이 자동으로 계산됩니다(휴게 시간은 빼집니다).",
               "· 근로기준법상 1주 소정근로시간은 40시간, 연장근로는 주 12시간을 넘을 수 없습니다.",
               "· 변경 전후 시간을 함께 남기려면 '변경 사유'에 이전 근무시간을 적어 두세요."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="flex-time-request", name="시차출퇴근 신청서", subcat="인사·근태", kind="xlsx",
        sheet="시차출퇴근",
        title="시 차 출 퇴 근 신 청 서", subtitle="FLEXIBLE WORKING HOURS",
        note="출근·퇴근 시간을 앞뒤로 옮기는 시차출퇴근을 신청합니다. 코어타임 준수 여부를 함께 적습니다.",
        info=["소속", "직위", "성명", "신청 기간", "코어타임"],
        cols=[dict(h="요일", w=10), dict(h="출근", w=11, fmt="hh:mm"),
              dict(h="퇴근", w=11, fmt="hh:mm"),
              dict(h="근무시간", w=12, fmt="0.0",
                   f='=IF(OR(B{r}="",C{r}=""),"",ROUND((C{r}-B{r})*24,1))'),
              dict(h="코어타임 준수", w=13),
              dict(h="비고", w=30, a="left")],
        rows=5, rowh=24, fixed=["월", "화", "수", "목", "금"],
        dv=[dict(col=4, list="준수,조정필요")],
        summary=[dict(label="주간 근무시간", cells=[dict(col=3, f="=SUM(D{f}:D{l})", fmt="0.0")])],
        notes=["· 코어타임(예: 10:00~16:00)은 회사 규정에 정한 시간으로 고쳐 쓰세요.",
               "· 시차출퇴근은 취업규칙·근로계약에 정한 범위에서 운영합니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="holiday-work-request", name="휴일근로 신청서", subcat="인사·근태", kind="xlsx",
        sheet="휴일근로",
        title="휴 일 근 로 신 청 서", subtitle="HOLIDAY WORK REQUEST",
        note="주휴일·공휴일에 일해야 할 때 미리 신청합니다. 근로시간과 휴일수당이 자동 계산됩니다.",
        info=["소속", "직위", "성명", "신청일"],
        cols=[dict(h="일자", w=13, fmt="yyyy-mm-dd"), dict(h="휴일 구분", w=12),
              dict(h="시작", w=10, fmt="hh:mm"), dict(h="종료", w=10, fmt="hh:mm"),
              dict(h="시간", w=9, fmt="0.0",
                   f='=IF(OR(C{r}="",D{r}=""),"",ROUND((D{r}-C{r})*24,1))'),
              dict(h="시급", w=11, fmt="#,##0"),
              dict(h="휴일수당", w=12, fmt="#,##0",
                   f='=IF(OR(E{r}="",F{r}=""),"",ROUND(E{r}*F{r}*1.5,0))'),
              dict(h="업무 내용", w=24, a="left")],
        rows=4, rowh=24,
        dv=[dict(col=1, list="주휴일,공휴일,임시휴일")],
        summary=[dict(label="시간 합계", cells=[dict(col=4, f="=SUM(E{f}:E{l})", fmt="0.0")]),
                 dict(label="수당 합계", cells=[dict(col=6, f="=SUM(G{f}:G{l})")])],
        notes=["· 근로기준법 제56조에 따라 휴일근로는 8시간까지 통상임금의 1.5배, 8시간을 넘으면 2배입니다.",
               "· 위 수당은 8시간 이내 기준으로 계산합니다. 회사 취업규칙의 가산율을 확인하세요.",
               "· 휴일근로는 근로자와 서면 합의가 원칙입니다."],
        sign=["신청인                    (서명)          승인자                    (서명)"],
    ))
    add(dict(
        slug="dispatch-request", name="파견근무 신청서", subcat="인사·근태", kind="docx",
        title="파 견 근 무 신 청 서", subtitle="DISPATCH REQUEST",
        note="거래처·계열사에 파견되어 일할 때 냅니다. 파견 기간과 업무, 본인 의견을 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("파견 기간", "", "신청일", "20    .    .    .")],
        fields=[("파견 업체", "", "파견 장소", ""), ("파견 업무", "", "파견 사유", "")],
        sections=[dict(h="파견 업무 내용", hint="맡을 업무와 보고 체계를 적습니다. 근로조건이 바뀌면 함께 적으세요.", lines=3),
                  dict(h="본인 의견", hint="파견에 동의하는지, 어려운 점이 무엇인지 적습니다.", lines=2)],
        paras=["위와 같이 파견근무를 신청합니다."],
        sign="신청인",
        notes=["· 파견근로자 보호 등에 관한 법률상 파견 허용 업무가 정해져 있고, 원칙적으로 2년을 넘길 수 없습니다.",
               "· 파견 중에도 임금·근로조건은 소속 회사가 책임집니다."],
    ))
    add(dict(
        slug="reinstatement-request", name="복직 신청서", subcat="인사·근태", kind="docx",
        title="복 직 신 청 서", subtitle="RETURN TO WORK REQUEST",
        note="휴직 기간이 끝나거나 앞당겨 복직할 때 냅니다. 복직 희망일과 희망 업무를 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("휴직 기간", "", "신청일", "20    .    .    .")],
        fields=[("휴직 구분", "육아 · 병가 · 개인", "복직 희망일", ""),
                ("연락처", "", "휴직 중 주소", "")],
        sections=[dict(h="휴직 중 경과", hint="치료·육아 등 휴직 사유가 어떻게 되었는지 간단히 적습니다.", lines=2),
                  dict(h="복직 후 희망 업무", hint="가능하면 원 부서·원 업무 복귀를 적고, 어려우면 조정 희망 사항을 적습니다.", lines=2)],
        paras=["위와 같이 복직을 신청합니다."],
        sign="신청인",
        notes=["· 육아휴직은 원칙적으로 복직 후 같은 업무로 돌아갈 수 있고, 육아휴직 기간은 근속기간에 포함됩니다.",
               "· 회사가 복직을 늦추거나 거절하면 사유를 서면으로 요구해 두세요."],
    ))
    add(dict(
        slug="resignation-notice", name="퇴사 예고 통지서", subcat="인사·근태", kind="docx",
        title="퇴 사 예 고 통 지 서", subtitle="NOTICE OF RESIGNATION",
        note="퇴사일을 회사에 미리 알리는 통지서입니다. 사직서와 함께 내거나 대신 쓸 수 있습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("입사일", "", "작성일", "20    .    .    .")],
        fields=[("퇴사 예정일", "", "퇴사 사유", ""),
                ("인수인계 담당", "", "잔여 연차", "____일")],
        sections=[dict(h="업무 인수인계 계획", hint="넘길 업무와 담당자, 마무리 일정을 적습니다.", lines=3),
                  dict(h="회사에 요청하는 사항", hint="퇴직증명서·경력증명서 발급, 4대보험 상실 신고 등 필요한 것을 적습니다.", lines=2)],
        paras=["위와 같이 퇴사를 예고합니다."],
        sign="통지인",
        notes=["· 민법 제660조에 따라 기간의 정함이 없는 근로계약은 1개월 전에 해지 통고를 하는 것이 원칙입니다.",
               "· 회사가 요구하는 사직서 양식이 있으면 그 양식을 함께 쓰세요(자유 양식 '사직서' 참고).",
               "· 퇴직금·미사용 연차수당 정산 내역을 받아 두면 좋습니다."],
    ))
    add(dict(
        slug="offer-letter", name="채용 제안서(오퍼레터)", subcat="인사·근태", kind="docx",
        title="채 용 제 안 서", subtitle="OFFER LETTER",
        note="최종 합격자에게 근로조건과 입사 일정을 알리는 제안서입니다. 서명 전 조건을 확인받습니다.",
        meta=[("수신", "", "직위", ""), ("부서", "", "입사 예정일", "")],
        fields=[("연봉", "금                원", "수습 기간", "____개월"),
                ("근무지", "", "근무시간", ""), ("제공 사항", "4대보험 · 식대 · 교통비", "회신 기한", "20    .    .    .")],
        sections=[dict(h="채용 조건", hint="직위·부서·연봉·수습기간·근무시간·근무지를 구체적으로 적습니다.", lines=3),
                  dict(h="입사 전 준비 서류", hint="신분증 사본, 통장 사본, 졸업증명서, 경력증명서, 건강진단서 등.", lines=2)],
        paras=["귀하를 위와 같은 조건으로 채용하고자 합니다.",
               "위 조건에 동의하시면 회신 기한까지 서명하여 보내 주시기 바랍니다."],
        sign="대표이사",
        notes=["· 근로기준법 제17조에 따라 임금·소정근로시간·휴일·연차 등은 서면(전자문서 포함)으로 명시해야 합니다.",
               "· 수습기간 감액은 1년 이상 계약·3개월 이내일 때 최저임금의 90%까지 가능합니다(최저임금법 제5조)."],
    ))
    add(dict(
        slug="probation-evaluation", name="수습기간 종료 평가표", subcat="인사·근태", kind="xlsx",
        sheet="수습평가",
        title="수 습 기 간 종 료 평 가 표", subtitle="PROBATION EVALUATION",
        note="수습기간이 끝날 때 정규 전환 여부를 판단합니다. 항목별 점수와 총점·판정이 자동 계산됩니다.",
        info=["성명", "부서", "입사일", "평가 기간", "평가자"],
        cols=[dict(h="평가 항목", w=24, a="left"), dict(h="배점", w=8, fmt="0"),
              dict(h="점수", w=8, fmt="0.0"), dict(h="평가 의견", w=48, a="left")],
        rows=5, rowh=26,
        fixed=[("업무 수행 능력", 20), ("업무 품질·정확성", 20), ("협업·의사소통", 20),
               ("규정·근태 준수", 20), ("성장 가능성", 20)],
        summary=[dict(label="총점 (100점)", cells=[dict(col=2, f="=SUM(C{f}:C{l})", fmt="0.0")]),
                 dict(label="판정", cells=[dict(col=2,
                                                f='=IF(C{s0}="","",IF(C{s0}>=80,"정규 전환",IF(C{s0}>=60,"기간 연장","채용 종료")))',
                                                fmt="@")], fill=FILL_TOTAL)],
        notes=["· 점수는 배점 범위 안에서 매기고, 낮은 점수에는 근거를 적어 주세요.",
               "· 판정 기준(80점·60점)은 회사 규정에 맞게 고쳐 쓰세요.",
               "· 수습기간이라도 해고에는 정당한 이유가 필요합니다(근로기준법 제23조)."],
        sign=["평가자                    (서명)          인사 담당                    (서명)"],
    ))
    add(dict(
        slug="personnel-order", name="인사발령 통지서", subcat="인사·근태", kind="docx",
        title="인 사 발 령 통 지 서", subtitle="PERSONNEL ORDER",
        note="전보·승진·겸임 등 인사발령 내용을 본인에게 알립니다. 발령일과 새 소속·직위를 적습니다.",
        meta=[("성명", "", "사번", ""), ("현 부서", "", "현 직위", "")],
        fields=[("발령 부서", "", "발령 직위", ""),
                ("발령일", "20    .    .    .", "발령 구분", "전보 · 승진 · 겸임 · 파견")],
        sections=[dict(h="발령 사유", hint="조직 개편·업무 필요 등 사유를 적습니다.", lines=2),
                  dict(h="업무 인수인계", hint="인계 기한과 담당자를 정해 적습니다.", lines=2)],
        paras=["위와 같이 인사발령을 통지합니다."],
        sign="발령권자",
        notes=["· 근로계약의 내용(직무·근무지)을 크게 바꾸는 전보는 취업규칙·근로계약상 근거가 필요합니다.",
               "· 본인이 통지 내용에 이의가 있으면 의견을 서면으로 남길 수 있습니다."],
    ))
    add(dict(
        slug="commendation", name="표창장(사내)", subcat="인사·근태", kind="docx",
        title="표 창 장", subtitle="CERTIFICATE OF COMMENDATION",
        note="회사 안에서 공로가 있는 직원에게 주는 표창장입니다. 수여 사유와 공적을 적습니다.",
        meta=[("성명", "", "부서·직위", ""), ("표창 구분", "우수사원 · 공로상", "수여일", "20    .    .    .")],
        fields=[("공적 기간", "", "추천자", "")],
        sections=[dict(h="공적 내용", hint="어떤 일을 어떻게 해냈고 회사에 어떤 기여를 했는지 구체적으로 적습니다.", lines=4)],
        paras=["귀하는 평소 맡은 바 직무에 성실히 임하고 위와 같은 공적을 세워",
               "회사의 발전에 크게 이바지하였으므로 이 표창장을 수여합니다."],
        sign="대표이사",
        notes=["· 상장·상금이 함께 있으면 별도 지급 내역을 적어 두세요.",
               "· 사내 표창은 근로소득으로 보아 상금은 세금이 붙을 수 있습니다(회계 담당 확인)."],
    ))
    add(dict(
        slug="disciplinary-notice", name="징계 통지서", subcat="인사·근태", kind="docx",
        title="징 계 통 지 서", subtitle="NOTICE OF DISCIPLINARY ACTION",
        note="징계위원회 결과를 본인에게 서면으로 알립니다. 징계 사유·종류·기간을 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "사번", ""), ("통지일", "20    .    .    .", "", "")],
        fields=[("징계 종류", "견책 · 감봉 · 정직 · 해고", "징계 기간", "____개월"),
                ("징계위원회 개최일", "", "의견 진술", "실시 · 미실시")],
        sections=[dict(h="징계 사유", hint="언제·어떤 규정을 위반했는지 사실 위주로 적습니다.", lines=4),
                  dict(h="징계 내용", hint="징계 종류와 기간, 효력 발생일을 적습니다.", lines=2),
                  dict(h="불복 절차", hint="이의 제기 기한과 방법(재심·노동위원회 구제신청)을 적습니다.", lines=2)],
        paras=["위와 같이 징계를 통지합니다."],
        sign="징계위원회 위원장",
        notes=["· 근로기준법 제23조에 따라 징계에는 정당한 이유가 필요하고, 취업규칙에 정한 절차를 지켜야 합니다.",
               "· 감봉은 1회 총액이 월 임금의 10%를, 정직은 1회 30일을 넘을 수 없습니다(근로기준법 제95조).",
               "· 부당한 징계는 노동위원회에 구제신청을 할 수 있습니다."],
    ))
    add(dict(
        slug="warning-letter", name="경고장", subcat="인사·근태", kind="docx",
        title="경 고 장", subtitle="WRITTEN WARNING",
        note="징계 전 단계로 주의를 주는 문서입니다. 위반 사실과 개선 기한을 분명히 적습니다.",
        meta=[("소속", "", "직위", ""), ("성명", "", "작성일", "20    .    .    .")],
        fields=[("발생 일시", "", "발생 장소", ""), ("관련 규정", "", "개선 기한", "")],
        sections=[dict(h="위반 사실", hint="확인된 사실만 시간 순서로 적습니다.", lines=4),
                  dict(h="요구 사항", hint="같은 일이 반복되면 징계 절차가 진행된다는 점을 알리고, 개선할 점을 적습니다.", lines=2)],
        paras=["위 사항을 확인하였기에 경고합니다."],
        sign="부서장",
        notes=["· 경고장은 이후 징계 절차의 근거 자료가 되므로, 사실관계와 본인 확인(서명 또는 수령 기록)을 남기세요.",
               "· 감정적 표현보다 사실과 요구 사항 중심으로 씁니다."],
    ))
    add(dict(
        slug="self-introduction", name="자기소개서 양식", subcat="인사·근태", kind="docx",
        title="자 기 소 개 서", subtitle="COVER LETTER",
        note="채용 지원 때 내는 자기소개서 기본 양식입니다. 항목별로 나누어 쓰면 읽기 쉽습니다.",
        meta=[("성명", "", "지원 직무", ""), ("지원 회사", "", "작성일", "20    .    .    .")],
        fields=[("연락처", "", "이메일", "")],
        sections=[dict(h="성장 과정", hint="지원 직무와 연결되는 경험 위주로 3~4문장.", lines=4),
                  dict(h="성격의 장단점", hint="장점은 사례로, 단점은 보완 노력과 함께 적습니다.", lines=3),
                  dict(h="지원 동기", hint="회사·직무를 고른 이유와 내가 보탤 수 있는 것을 적습니다.", lines=4),
                  dict(h="입사 후 포부", hint="1년·3년 목표처럼 기간을 나눠 구체적으로 적습니다.", lines=3)],
        notes=["· 회사가 요구한 항목·글자 수가 있으면 그 기준을 먼저 따르세요.",
               "· 다른 회사 이름이 남아 있지 않은지 제출 전에 꼭 확인하세요."],
    ))
    add(dict(
        slug="resume-basic", name="이력서(기본형)", subcat="인사·근태", kind="xlsx",
        sheet="이력서",
        title="이 력 서", subtitle="RESUME",
        note="학력·경력·자격을 한 장에 정리하는 기본 이력서입니다. 지원 직무에 맞춰 위에서부터 채우세요.",
        info=["성명", "생년월일", "연락처", "이메일", "주소", "희망 직무"],
        cols=[dict(h="구분", w=10), dict(h="기간", w=18, a="center"),
              dict(h="학교·회사·기관", w=24, a="left"), dict(h="전공·직무", w=18, a="left"),
              dict(h="담당 업무·내용", w=28, a="left"), dict(h="비고", w=14, a="left")],
        rows=12, rowh=24,
        dv=[dict(col=0, list="학력,경력,자격,교육,기타")],
        notes=["· 최근 것부터 위에 적습니다(최신순).",
               "· 경력은 회사명·부서·직무·기간을 정확히 적고, 증명서 발급이 가능한 곳만 적으세요.",
               "· 주민등록번호 전체는 되도록 적지 마세요(채용 목적 외 수집은 제한됩니다)."],
    ))
    add(dict(
        slug="career-description", name="경력기술서", subcat="인사·근태", kind="docx",
        title="경 력 기 술 서", subtitle="CAREER DESCRIPTION",
        note="경력직 지원 때 담당했던 일과 성과를 자세히 적는 문서입니다. 이력서와 함께 냅니다.",
        meta=[("성명", "", "지원 직무", ""), ("총 경력", "____년", "작성일", "20    .    .    .")],
        table=dict(head=["회사", "기간", "직무·직책", "담당 업무", "성과"],
                   widths=[3.4, 3.2, 3.4, 5.0, 4.0], rows=4),
        sections=[dict(h="주요 프로젝트", hint="프로젝트명·기간·역할·결과(숫자)를 적습니다.", lines=4),
                  dict(h="보유 역량", hint="업무에 바로 쓸 수 있는 기술·자격·도구를 적습니다.", lines=3)],
        notes=["· 성과는 '매출 20% 증가', '처리 시간 30% 단축'처럼 숫자로 적으면 설득력이 높습니다.",
               "· 회사의 기밀 정보(거래처 단가 등)는 적지 마세요."],
    ))

    # ==== END OF SPECS ====
    return S


def civil_entry2(s, fname, path):
    name = s["name"]
    kw = [w for w in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(w) >= 2]
    kw += SUBCAT_KW.get(s["subcat"], [])
    kw += s.get("kw", [])
    return {
        "id": "civil-" + s["slug"],
        "name": name,
        "cat": "민간·회사",
        "subcat": s["subcat"],
        "agency": "서식왕 자체 양식",
        "source": "서식왕 (직접 제작)",
        "basis": BASIS.get(s["subcat"], "법정 서식 아님 · 회사·직장 관용 양식"),
        "kw": list(dict.fromkeys(kw))[:8],
        "note": s.get("note"),
        "formats": [{"type": s["kind"], "url": f"forms/civil/{fname}",
                     "size": os.path.getsize(path),
                     "filename": fname,
                     "label": "엑셀" if s["kind"] == "xlsx" else "워드"}],
        "type": "civil",
    }


BUILDERS = {"xlsx": build_sheet, "docx": build_doc}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--rebuild-first", action="store_true", help="1차 62종 파일도 다시 만듭니다")
    args = ap.parse_args()

    first = specs_first()
    second = specs2()
    allspecs = first + second

    if args.list:
        for s in second:
            print(f"{s['slug']:28s} {s['name'][:22]:24s} {s['subcat']:10s} {s['kind']}")
        print(f"2차 {len(second)}종 · 합계 {len(allspecs)}종")
        return 0

    os.makedirs(OUT, exist_ok=True)
    entries = []
    built = 0
    for s in allspecs:
        ext = "xlsx" if s["kind"] == "xlsx" else "docx"
        fname = f"{s['slug']}.{ext}"
        path = os.path.join(OUT, fname)
        is_first = s in first
        need = args.rebuild_first or not is_first or not os.path.isfile(path)
        if args.only and args.only not in (s["slug"], s["name"]):
            continue
        if need:
            BUILDERS[s["kind"]](s, path)
            built += 1
            print(f"{os.path.getsize(path):8,d}  forms/civil/{fname}")
        entries.append(civil_entry2(s, fname, path))

    if not args.only:
        json.dump(entries, open(os.path.join(ROOT, "data/civil.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"민간·회사 {len(entries)}종 색인 저장 · 새로 만든 파일 {built}개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
