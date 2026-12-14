#!/usr/bin/env python3
"""경리부 서식 94종을 색인(forms.js · data/entries.json)에 넣습니다. (배포 도구)

    python3 tools/add_kyungri.py

여러 번 돌려도 같은 결과가 되도록, 같은 id 가 있으면 지우고 새로 넣습니다.
다른 작업이 forms.js 를 다시 만든 뒤에도 이 스크립트만 다시 돌리면 됩니다.
"""
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    items = json.load(open(os.path.join(ROOT, "data/kyungri.json"), encoding="utf-8"))
    src = open(os.path.join(ROOT, "forms.js"), encoding="utf-8").read()
    m = re.search(r"window\.DOCUHUB_FORMS\s*=\s*(\[.*\]);", src, re.S)
    entries = json.loads(m.group(1))
    ver = re.search(r'window\.DOCUHUB_VERIFIED\s*=\s*"([^"]*)"', src)
    verified = ver.group(1) if ver else "2026-12-14"
    cats = json.loads(re.search(r"window\.DOCUHUB_CATEGORIES\s*=\s*(\[[^\]]*\]);", src).group(1))
    if "회사·경리" not in cats:
        at = cats.index("회사·기획비서") + 1 if "회사·기획비서" in cats else 1
        cats.insert(at, "회사·경리")

    ids = {e["id"] for e in items}
    names = {e["name"] for e in items}
    keep = []
    dropped = 0
    for e in entries:
        if e.get("id") in ids:
            dropped += 1
            continue
        if e.get("name") in names and e.get("cat") == "민간·회사":
            dropped += 1
            continue
        keep.append(e)
    entries = keep + items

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

    civil = sum(1 for e in entries if e.get("cat") == "민간·회사")
    print(f"색인 {len(entries)}종 · 민간·회사 {civil}종 · 경리부 {len(items)}종 (중복 제거 {dropped}건)")


if __name__ == "__main__":
    main()
