#!/usr/bin/env python3
"""2026-12-27 공식 기관 서식 수확 — 국민연금공단(NPS) 서식자료실.

    python3 tools/add_nps1227.py --collect   # 목록 수집 → data/nps1227.json
    python3 tools/add_nps1227.py --verify    # GET 200 + 시그니처 확인 → data/nps1227_verify.json
    python3 tools/add_nps1227.py --apply     # 확인 통과분만 색인에 합치기 (add-only)

원천: https://www.nps.or.kr/pnsinfo/databbs/getOHAF0279M0List.do?menuId=MN24000998
상세: https://www.nps.or.kr/pnsinfo/databbs/getOHAF0279M1.do?menuId=MN24000998&tmpltDataSn=…
파일: https://www.nps.or.kr/fileDown.do?atchFileId=…&atchFileSn=…

- 신청서·신고서·청구서 등 실제 서식이 있는 항목만 (zip/doc 등 앱이 못 여는 형식 제외).
- 이미 법령 별지로 색인된 이름과 겹치는 항목, 구서식·2025 장애심사 구비서류 목록은 제외.
- 헤더의 Content-Disposition 파일명 확장자가 목록의 파일명과 다르면 그 형식은 버린다.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_service import merge_index  # noqa: E402
from check_links import probe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST_URL = "https://www.nps.or.kr/pnsinfo/databbs/getOHAF0279M0List.do?menuId=MN24000998&recordCountPerPage=300"
DETAIL_URL = "https://www.nps.or.kr/pnsinfo/databbs/getOHAF0279M1.do?menuId=MN24000998&tmpltDataSn=%s"
FILE_URL = "https://www.nps.or.kr/fileDown.do?atchFileId=%s&atchFileSn=%s"
PAGE_LABEL = "국민연금 서식 안내 열기"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
CAND = os.path.join(ROOT, "data/nps1227.json")
VER = os.path.join(ROOT, "data/nps1227_verify.json")
ENTRIES = os.path.join(ROOT, "data/entries.json")

KEEP_CLS = ["개인", "사업장", "연금청구", "심사청구", "기타", "장애심사", "사회보장협정"]
KEEP_DISABLED_SN = {"5717", "5715", "5716", "5718"}  # 장애인 등록 신청서·소견서·진단서·열람 동의서
# 같은 이름이 두 번 나오는 항목 (사업장용/개인용 구분)
DUP_SUFFIX = {
    "833": "국민연금 경정고지 신청서 (사업장용)",
    "835": "국민연금 경정고지 신청서 (지역가입자용)",
    "167": "국민연금 연금보험료 분기납/선납 신청서 (농어업인·개인용)",
    "529": "국민연금 연금보험료 분기납/선납 신청서 (일반)",
}


def norm(s):
    return re.sub(r"[\s·\.\-_()\[\]{}~,/'\"+¸]", "", s).lower()


def toks(name):
    return [t for t in re.split(r"[^0-9A-Za-z가-힣]+", name) if len(t) >= 2][:10]


def fetch(url, timeout=45):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": LIST_URL})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_list(raw):
    s = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else raw
    rows = re.findall(r"<tr>(.*?)</tr>", s, re.S)
    items = {}
    for r in rows:
        m = re.search(r'getOHAF0279M1\.do\?[^"]*tmpltDataSn=(\d+)[^"]*"[^>]*>(.*?)</a>', r, re.S)
        if not m:
            continue
        sn = m.group(1)
        title = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        cls = re.search(r'<td class="txt-bold">(.*?)</td>', r, re.S)
        cls = re.sub(r"<[^>]+>", "", cls.group(1)).strip() if cls else ""
        mail = re.search(
            r"fncOpenMailModal\(this,\s*'(\d+)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)'\)", r, re.S)
        cur = items.setdefault(sn, dict(sn=sn, title=title, cls=cls, atchFileId="", files=[]))
        if mail:
            names = mail.group(5).split(";")
            sns = mail.group(4).split(";")
            cur["atchFileId"] = mail.group(3)
            cur["files"] = [dict(sn=a.strip(), name=b.replace("¸", ",").strip())
                            for a, b in zip(sns, names) if a.strip() and b.strip()]
        if cls:
            cur["cls"] = cls
        if title:
            cur["title"] = title
    return items


TYPE_BY_EXT = {"hwp": "hwp", "hwpx": "hwp", "pdf": "pdf", "docx": "docx"}


def build(items, old_names):
    out, skipped = [], []
    for it in items.values():
        sn, title, cls = it["sn"], it["title"], it["cls"]
        if cls not in KEEP_CLS:
            skipped.append((sn, title, "분류 제외:" + cls))
            continue
        if title.startswith("(구서식"):
            skipped.append((sn, title, "구서식"))
            continue
        if cls == "장애심사" and sn not in KEEP_DISABLED_SN and "2026" not in title:
            skipped.append((sn, title, "2025 장애심사 구비서류"))
            continue
        name = DUP_SUFFIX.get(sn) or ("국민연금 " + title)
        if norm(name) in old_names or norm(title) in old_names:
            skipped.append((sn, title, "기존 색인과 이름 겹침"))
            continue
        fmts = []
        for f in it["files"]:
            ext = f["name"].rsplit(".", 1)[-1].lower() if "." in f["name"] else ""
            typ = TYPE_BY_EXT.get(ext)
            if not typ:
                continue
            fmts.append(dict(type=typ, url=FILE_URL % (it["atchFileId"], f["sn"]),
                             filename=f["name"], ext=ext))
        if not fmts:
            skipped.append((sn, title, "지원 형식 없음"))
            continue
        # 같은 형식이 두 번 들어오면 첫 번째만
        seen_t = set()
        fmts2 = []
        for f in fmts:
            if f["type"] in seen_t:
                continue
            seen_t.add(f["type"])
            fmts2.append(f)
        kw = list(dict.fromkeys(toks(title) + ["국민연금", cls] + (["사회보장협정", "가입증명"] if cls == "사회보장협정" else [])
                               + (["연금", "청구"] if cls == "연금청구" else [])))
        out.append(dict(
            id="nps-" + sn, name=name, cat="4대보험", agency="국민연금공단",
            source="국민연금공단 서식자료실", basis="국민연금공단 서식자료실 · " + cls,
            kw=kw[:14], note="",
            page=DETAIL_URL % sn, pageLabel=PAGE_LABEL, type="nps",
            formats=[{k: v for k, v in f.items() if k != "ext"} for f in fmts2],
            _cls=cls, _title=title, _exts=[f["ext"] for f in fmts2],
        ))
    return out, skipped


def clean_text(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


def extract_note(page_html):
    s = page_html
    desc = ""
    m = re.search(r'<th[^>]*>\s*서식안내\s*</th>\s*<td[^>]*>(.*?)</td>', s, re.S)
    if m:
        desc = clean_text(m.group(1))
    if not desc or len(desc) < 8:
        m = re.search(r'<th[^>]*>\s*신고대상\s*</th>\s*<td[^>]*>(.*?)</td>', s, re.S)
        if m:
            desc = "신고대상: " + clean_text(m.group(1))
    desc = desc.strip(" .·")
    if len(desc) > 150:
        desc = desc[:148].rstrip() + "…"
    return desc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--notes", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    ent = json.load(open(ENTRIES, encoding="utf-8"))
    old_names = {norm(e["name"]) for e in ent}
    have = {e["id"] for e in ent}

    if args.collect:
        raw = fetch(LIST_URL, timeout=90)
        items = parse_list(raw)
        cand, skipped = build(items, old_names)
        json.dump(cand, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"수집 {len(items)}종 → 후보 {len(cand)}종 · 제외 {len(skipped)}종")
        from collections import Counter
        print(" ", Counter(c["_cls"] for c in cand))
        for s in skipped:
            print("   제외:", s[0], s[1][:46], "—", s[2])
        return 0

    cand = json.load(open(CAND, encoding="utf-8"))
    todo = [c for c in cand if c["id"] not in have]
    print(f"후보 {len(cand)}종 · 신규 {len(todo)}종")

    if args.verify:
        ver = json.load(open(VER, encoding="utf-8")) if os.path.isfile(VER) else {}

        def one(e):
            res = {"formats": [], "pageOk": False, "pageStatus": 0, "note": ""}
            exts = e.get("_exts") or []
            for k, f in enumerate(e["formats"]):
                r = probe(f["url"], f["type"])
                time.sleep(0.05)
                fn = r.get("filename") or ""
                # 헤더 파일명 확장자가 목록과 다르면 버림 (다른 atchFileId 로 받아진 파일 방지)
                okname = True
                if fn and "." in fn:
                    ext = fn.rsplit(".", 1)[-1].lower()
                    want = exts[k] if k < len(exts) else ""
                    if want in ("hwp", "hwpx") and ext not in ("hwp", "hwpx"):
                        okname = False
                    elif want and want not in ("hwp", "hwpx") and ext != want:
                        okname = False
                if r["ok"] and okname:
                    ff = {kk: vv for kk, vv in f.items()}
                    if r.get("size"):
                        ff["size"] = r["size"]
                    res["formats"].append(ff)
                else:
                    res.setdefault("bad", []).append({"type": f["type"], "status": r.get("status"),
                                                      "why": r.get("type", ""), "fn": fn[:60]})
            r = probe(e["page"], "page")
            res["pageOk"] = bool(r["ok"])
            res["pageStatus"] = r.get("status", 0)
            try:
                ph = fetch(e["page"]).decode("utf-8", "ignore")
                res["note"] = extract_note(ph)
            except Exception as ex:  # noqa: BLE001
                res["note"] = ""
                res.setdefault("pageErr", str(ex)[:60])
            return e["id"], res

        need = [e for e in todo if e["id"] not in ver or not ver[e["id"]].get("pageOk")
                or not ver[e["id"]].get("formats")]
        print(f"확인 대상 {len(need)}종")
        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, res in ex.map(one, need):
                ver[eid] = res
                done += 1
                if done % 20 == 0:
                    json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    print(f"   … {done}/{len(need)}", flush=True)
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = [e for e in todo if ver.get(e["id"], {}).get("pageOk") and ver.get(e["id"], {}).get("formats")]
        bad = [e for e in todo if e not in ok]
        print(f"통과 {len(ok)}종 · 실패 {len(bad)}종")
        for e in bad[:30]:
            v = ver.get(e["id"], {})
            print("   실패:", e["id"], e["name"][:40], v.get("pageStatus"), v.get("bad"))
        return 0

    if args.notes:
        ver = json.load(open(VER, encoding="utf-8"))

        def one_note(e):
            try:
                ph = fetch(e["page"]).decode("utf-8", "ignore")
                return e["id"], extract_note(ph)
            except Exception:  # noqa: BLE001
                return e["id"], ""

        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for eid, note in ex.map(one_note, todo):
                if eid in ver and note:
                    ver[eid]["note"] = note
        json.dump(ver, open(VER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("노트 갱신", sum(1 for e in todo if ver.get(e["id"], {}).get("note")), "종")
        return 0

    if args.apply:
        ver = json.load(open(VER, encoding="utf-8"))
        ok, bad = [], []
        for e in todo:
            v = ver.get(e["id"])
            if not v or not v.get("pageOk") or not v.get("formats"):
                bad.append(e)
                continue
            ne = {k: vv for k, vv in e.items() if not k.startswith("_")}
            ne["formats"] = v["formats"]
            if v.get("note"):
                ne["note"] = v["note"]
            ok.append(ne)
        print(f"넣을 항목 {len(ok)}종 · 탈락 {len(bad)}종")
        if bad:
            print("   탈락:", [b["name"] for b in bad][:10])
        if ok:
            total, before = merge_index(ok)
            print(f"색인 반영: {before}종 → {total}종")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
