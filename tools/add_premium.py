#!/usr/bin/env python3
"""프리미엄 6종을 색인(forms.js · data/entries.json)에 넣습니다. (배포 도구)

    python3 tools/add_premium.py

여러 번 돌려도 같은 결과가 되도록, 같은 id 가 있으면 지우고 새로 넣습니다.
다른 작업이 forms.js 를 다시 만든 뒤에도 이 스크립트만 다시 돌리면 됩니다.
"""
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = "프리미엄·연말 필수"
BASE = "forms/premium/"


def size_of(name):
    return os.path.getsize(os.path.join(ROOT, BASE + name))


def fmt(name, label, kind=None):
    kind = kind or name.rsplit(".", 1)[1]
    return {"type": kind, "url": BASE + name, "size": size_of(name),
            "filename": name, "label": label}


ITEMS = [
    {
        "id": "premium-payroll-2027",
        "name": "2027 급여관리 프로그램",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작 · 자동계산)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["급여관리", "급여대장", "급여명세", "4대보험", "주휴수당", "인건비", "연봉",
               "급여계산", "2027급여", "payroll"],
        "note": "직원명부만 채우면 주휴수당·4대보험·실지급액이 자동. 월별·연간 대시보드와 요율 입력칸까지.",
        "formats": [fmt("2027-급여관리-프로그램.xlsx", "엑셀 프로그램")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
    {
        "id": "premium-overtime-2027",
        "name": "2027 시간외근무수당 관리대장",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작 · 자동계산)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["시간외수당", "연장수당", "야간수당", "휴일수당", "초과근무", "가산수당",
               "근무기록", "시간외근무", "overtime"],
        "note": "연장·야간·휴일 가산을 근로기준법 제56조 배율로 자동 계산. 자정 넘는 근무도 계산됩니다.",
        "formats": [fmt("2027-시간외근무수당-관리대장.xlsx", "엑셀 프로그램")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
    {
        "id": "premium-leave-2027",
        "name": "2027 연차·휴가 관리대장",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작 · 자동계산)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["연차관리", "연차대장", "휴가관리", "연차계산", "반차", "잔여연차",
               "연차발생", "휴가대장", "vacation"],
        "note": "입사일 기준 연차 발생·사용·잔여를 자동 계산. 반차·반반차와 3년 이상 가산까지.",
        "formats": [fmt("2027-연차휴가-관리대장.xlsx", "엑셀 프로그램")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
    {
        "id": "premium-review-2027",
        "name": "2027 인사평가 관리 프로그램",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작 · 자동계산)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["인사평가", "성과평가", "평가표", "평가등급", "가중치", "근무평정",
               "KPI", "역량평가", "appraisal"],
        "note": "항목 가중치와 자기·상사 비중으로 종합점수·등급·석차를 자동 산출. 등급 분포 대시보드 포함.",
        "formats": [fmt("2027-인사평가-관리프로그램.xlsx", "엑셀 프로그램")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
    {
        "id": "premium-planner-2027",
        "name": "2027 월간 플래너·업무일지",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["월간플래너", "업무일지", "달력", "일정표", "2027달력", "스케줄",
               "플래너", "업무계획", "planner"],
        "note": "12개월 달력에 2027년 공휴일이 자동 표시. 핵심 일정·업무일지와 연간 개요까지 한 파일에.",
        "formats": [fmt("2027-월간플래너-업무일지.xlsx", "엑셀")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
    {
        "id": "premium-bizplan-2027",
        "name": "2027 신년도 사업계획서",
        "cat": CAT,
        "agency": "서식왕 프리미엄",
        "source": "서식왕 (직접 제작)",
        "basis": "법정 서식 아님 · 서식왕 직접 제작",
        "kw": ["사업계획서", "사업계획서2027", "신년도사업계획", "경영계획", "예산계획",
               "사업계획", "연간계획", "businessplan"],
        "note": "표지·목차·요약·7개 장·체크리스트까지. 예시 숫자와 ○○만 우리 회사 것으로 바꾸면 됩니다.",
        "formats": [fmt("2027-신년도-사업계획서.docx", "워드(DOCX)")],
        "type": "premium", "xlsxTier": None, "premium": True,
    },
]


def main():
    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    entries = json.loads(m.group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-14"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^\]]*\]);", src).group(1))
    if CAT not in cats:
        cats.insert(1, CAT)

    ids = {e["id"] for e in ITEMS}
    entries = [e for e in entries if e.get("id") not in ids]
    entries.extend(ITEMS)

    head = ("// 서식왕 서식 색인 (자유 양식은 tools/build_forms.py 가 만든 forms/ 파일을 가리킵니다)\n"
            f"// 마지막 링크 확인: {verified} KST\n"
            f'window.DOCUHUB_VERIFIED = "{verified}";\n'
            "window.DOCUHUB_CATEGORIES = " + json.dumps(cats, ensure_ascii=False) + ";\n"
            "window.DOCUHUB_FORMS = [\n")
    body = ",\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in entries)
    open(os.path.join(ROOT, "forms.js"), "w", encoding="utf-8").write(head + body + "\n];\n")
    json.dump(entries, open(os.path.join(ROOT, "data/entries.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # index.html 의 forms.js 캐시 버전 갱신
    idx = os.path.join(ROOT, "index.html")
    html = open(idx, encoding="utf-8").read()
    stamp = time.strftime("%Y%m%d%H%M")
    new = re.sub(r"forms\.js\?v=[0-9A-Za-z]+", "forms.js?v=" + stamp, html)
    if new != html:
        open(idx, "w", encoding="utf-8").write(new)

    print(f"색인 {len(entries)}종 · 카테고리 {len(cats)}개 · 프리미엄 {len(ITEMS)}종")


if __name__ == "__main__":
    main()
