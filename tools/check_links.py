#!/usr/bin/env python3
"""forms.js 에 들어 있는 링크를 하나씩 열어 살아 있는지 확인합니다.

    python3 tools/check_links.py            # 전체 확인 (약 1~2분)
    python3 tools/check_links.py --only hwp # 형식별 확인
    python3 tools/check_links.py --json reports/links.json

정부 사이트는 개편되면 주소가 바뀝니다. 배포 후 가끔 돌려 보세요.
"""
import json, os, re, sys, time, urllib.parse, urllib.request, argparse

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_forms(path="forms.js"):
    src = open(path, encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    if not m:
        raise SystemExit("forms.js 에서 DOCUHUB_FORMS 를 찾지 못했습니다")
    return json.loads(m.group(1))


def head(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(4096)
            return r.status, r.headers.get("Content-Type", ""), len(body)
    except Exception as e:  # noqa: BLE001
        return 0, str(e), 0


def local_file(url):
    """앱이 직접 만든 파일(forms/…)은 저장소 안에서 실제로 있는지 본다."""
    path = os.path.join(ROOT, urllib.parse.unquote(url))
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return 200, "local:" + os.path.splitext(path)[1].lstrip("."), os.path.getsize(path)
    return 0, "저장소에 파일 없음", 0


def check(url, kind):
    if url.startswith("http"):
        return head(url)
    return local_file(url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["hwp", "pdf", "xlsx", "docx", "page"], help="이 종류만 확인")
    ap.add_argument("--json", help="결과를 JSON 으로 저장할 경로")
    ap.add_argument("--quiet", action="store_true")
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

    for i, (fid, name, kind, url) in enumerate(targets, 1):
        status, ctype, size = check(url, kind)
        ok = status == 200
        if kind == "pdf":
            ok = ok and ("pdf" in ctype.lower() or "octet-stream" in ctype.lower())
        if kind == "hwp":
            ok = ok and size > 0
        if not ok:
            bad += 1
        rows.append({"id": fid, "name": name, "kind": kind, "url": url,
                     "status": status, "type": ctype[:60], "ok": ok})
        if not args.quiet:
            print(f"{'OK  ' if ok else 'FAIL'} {kind:4s} {name[:36]:36s} {status} {ctype[:24]}")
        time.sleep(0.25)

    print(f"\n확인 {len(rows)}개 · 실패 {bad}개")
    if args.json:
        json.dump({"checked": len(rows), "failed": bad, "items": rows},
                  open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("저장:", args.json)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
