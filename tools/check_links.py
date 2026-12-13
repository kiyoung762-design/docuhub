#!/usr/bin/env python3
"""forms.js 에 들어 있는 링크를 하나씩 열어 살아 있는지 확인합니다.

    python3 tools/check_links.py            # 전체 확인
    python3 tools/check_links.py --only hwp # 형식별 확인
    python3 tools/check_links.py --json reports/links.json

정부 사이트는 개편되면 주소가 바뀝니다. 배포 후 가끔 돌려 보세요.
파일은 응답 코드만 보지 않고 **실제 파일 시그니처**(HWP·HWPX·PDF·XLSX·DOCX)까지 확인합니다.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SIGNATURES = {
    "pdf": (b"%PDF",),
    "hwp": (b"\xd0\xcf\x11\xe0", b"PK\x03\x04"),   # HWP(구) / HWPX(신)
    "xlsx": (b"PK\x03\x04",),
    "docx": (b"PK\x03\x04",),
}


def load_forms(path="forms.js"):
    src = open(os.path.join(ROOT, path), encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    if not m:
        raise SystemExit("forms.js 에서 DOCUHUB_FORMS 를 찾지 못했습니다")
    return json.loads(m.group(1))


def local_file(url):
    """앱이 직접 만든 파일(forms/…)은 저장소 안에서 실제로 있는지 본다."""
    path = os.path.join(ROOT, urllib.parse.unquote(url))
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            head = f.read(8)
        return 200, "local:" + os.path.splitext(path)[1].lstrip("."), os.path.getsize(path), head, ""
    return 0, "저장소에 파일 없음", 0, b"", ""


def probe(url, kind="page", timeout=25):
    """URL 하나를 실제로 열어 상태·형식·크기·시그니처를 돌려준다."""
    if not url.startswith("http"):
        status, ctype, size, head, cdisp = local_file(url)
        sig_ok = any(head.startswith(s) for s in SIGNATURES.get(kind, ())) if kind in SIGNATURES else status == 200
        return {"status": status, "type": ctype, "size": size, "sig": head[:8].hex(),
                "filename": "", "ok": status == 200 and sig_ok}

    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            head = r.read(8)
            ctype = r.headers.get("Content-Type", "") or ""
            cdisp = r.headers.get("Content-Disposition", "") or ""
            length = r.headers.get("Content-Length") or ""
            status = r.status
    except Exception as e:  # noqa: BLE001
        return {"status": 0, "type": str(e)[:80], "size": 0, "sig": "", "filename": "", "ok": False}

    filename = ""
    m = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)\"?", cdisp)
    if m:
        filename = urllib.parse.unquote(m.group(1))
        # 헤더의 한글 파일명은 latin-1 로 읽히므로 UTF-8 로 되돌린다
        try:
            filename = filename.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

    ok = status == 200
    if ok and kind in SIGNATURES:
        ok = any(head.startswith(s) for s in SIGNATURES[kind])
    if ok and not head:
        ok = False
    size = int(length) if length.isdigit() else 0
    return {"status": status, "type": ctype[:60], "size": size, "sig": head[:8].hex(),
            "filename": filename, "ok": ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["hwp", "pdf", "xlsx", "docx", "page"], help="이 종류만 확인")
    ap.add_argument("--json", help="결과를 JSON 으로 저장할 경로")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.3)
    args = ap.parse_args()

    forms = load_forms()
    rows, bad = [], 0
    targets = []
    for f in forms:
        if args.only in (None, "page") and f.get("page"):
            targets.append((f["id"], f["name"], "page", f["page"]))
        for fmt in f.get("formats", []):
            if args.only in (None, fmt["type"]):
                targets.append((f["id"], f["name"], fmt["type"], fmt["url"]))

    for fid, name, kind, url in targets:
        res = probe(url, kind)
        if not res["ok"]:
            bad += 1
        rows.append({"id": fid, "name": name, "kind": kind, "url": url, **res})
        if not args.quiet:
            print(f"{'OK  ' if res['ok'] else 'FAIL'} {kind:4s} {name[:34]:34s} "
                  f"{res['status']} {res['type'][:22]:22s} {res['size']:>8,d}B {res['sig'][:8]}")
        time.sleep(args.sleep)

    print(f"\n확인 {len(rows)}개 · 실패 {bad}개")
    if args.json:
        path = os.path.join(ROOT, args.json)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump({"checked": len(rows), "failed": bad, "items": rows},
                  open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("저장:", args.json)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
