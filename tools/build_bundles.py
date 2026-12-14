#!/usr/bin/env python3
"""혼자하기 가이드별 '서식 한 번에 받기' ZIP을 빌드 타임에 만듭니다.

    python3 tools/build_bundles.py                 # 모든 가이드
    python3 tools/build_bundles.py corp-move hire  # 일부만

- guides.js 의 각 단계(forms)가 가리키는 색인 서식을 실제 파일로 모읍니다.
- 공공 서식(법령 별지·행정규칙 별지·고용노동부·온라인법인설립시스템)은
  원본 HWP를 그대로 넣고, 공식 PDF가 있으면 그 PDF를, 없으면 rhwp로
  HWP→PDF 변환본을 넣습니다.
- 서식왕이 직접 만든 docx/xlsx 는 원본과 tools/office2pdf.py 렌더 PDF를 넣습니다.
- ZIP 안에 '출처-목록.txt'를 넣어 파일별 출처·근거·형식을 밝힙니다.
- 결과: bundles/<guide-id>.zip, bundles/manifest.js (window.SEO_BUNDLES)
"""
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "tmp/bundle-cache")
OUT = os.path.join(ROOT, "bundles")
FONT = "/usr/share/fonts/pickle-hwp"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

BAD = re.compile(r'[\\/:*?"<>|\n\r\t]')


def fix_name(name):
    """색인에 남아 있는 모자이크(UTF-8을 latin-1로 읽은) 파일명을 되돌립니다."""
    try:
        fixed = name.encode("latin-1").decode("utf-8")
        if fixed:
            name = fixed
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return name


def safe(name):
    name = BAD.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name[:120]


def guides():
    src = open(os.path.join(ROOT, "guides.js"), encoding="utf-8").read()
    start = src.index("var GUIDES = [")
    end = src.index("/* ============================================================\n     2. 유틸")
    body = src[start:end]
    out = []
    for part in re.split(r"\n      id: '", body)[1:]:
        gid = part.split("'")[0]
        title = re.search(r"title: '([^']*)'", part).group(1)
        forms = []
        for step in re.split(r"\n          t: '", part)[1:]:
            m = re.search(r"forms: \[([^\]]*)\]", step)
            if not m:
                continue
            for fid in re.findall(r"'([^']+)'", m.group(1)):
                if fid not in forms:
                    forms.append(fid)
        out.append({"id": gid, "title": title, "forms": forms})
    return out


def download(url, referer=None):
    key = re.sub(r"[^A-Za-z0-9._-]", "_", url.split("//", 1)[1])[:150]
    path = os.path.join(CACHE, key)
    if os.path.exists(path) and os.path.getsize(path) > 512:
        return path
    os.makedirs(CACHE, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer or url})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                data = res.read()
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                raise RuntimeError("내려받기 실패 %s: %s" % (url, exc))
            time.sleep(2)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def hwp_to_pdf(hwp_path, out_path):
    cmd = ["rhwp", "export-pdf", hwp_path, "-o", out_path, "--font-path", FONT, "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0 or not os.path.exists(out_path):
        raise RuntimeError("HWP→PDF 실패 %s: %s" % (hwp_path, (res.stderr or res.stdout)[:300]))
    info = json.loads(res.stdout.strip().splitlines()[-1])
    if not info.get("pageCount"):
        raise RuntimeError("HWP→PDF 페이지 없음: " + hwp_path)
    return info


def office_to_pdf(src, out_path):
    subprocess.run([sys.executable, os.path.join(ROOT, "tools/office2pdf.py"), src, out_path],
                   check=True, capture_output=True, timeout=180)
    return out_path


def build(guide, entries):
    files = []   # (filename, bytes or path)
    rows = []    # 출처 목록 행
    missing = []
    for fid in guide["forms"]:
        e = entries.get(fid)
        if not e:
            missing.append((fid, "색인에 없음"))
            continue
        fmts = {f["type"]: f for f in e.get("formats", []) if f.get("url")}
        base = safe(e["name"])
        got = []
        # 원본: hwp > docx > xlsx > pdf
        primary = None
        for kind in ("hwp", "docx", "xlsx", "pdf"):
            if kind in fmts:
                primary = kind
                break
        if primary is None:
            missing.append((e["name"], "내려받을 파일 없음"))
            continue
        # 같은 이름이 두 번 들어가지 않게
        prefix = base
        try:
            src = fmts[primary]
            if src["url"].startswith("http"):
                path = download(src["url"], e.get("page"))
            else:
                path = os.path.join(ROOT, src["url"])
            with open(path, "rb") as fh:
                data = fh.read()
            name = prefix + "." + primary
            files.append((name, data))
            got.append(primary.upper())
        except Exception as exc:  # noqa: BLE001
            missing.append((e["name"], str(exc)[:120]))
            continue
        # PDF: 공식 PDF가 있으면 그것, 없으면 변환
        try:
            if "pdf" in fmts and primary != "pdf":
                pdf_src = fmts["pdf"]
                path = download(pdf_src["url"], e.get("page")) if pdf_src["url"].startswith("http") \
                    else os.path.join(ROOT, pdf_src["url"])
                with open(path, "rb") as fh:
                    pdf_data = fh.read()
                note = "PDF 공식 배포본"
            else:
                tmp_pdf = os.path.join(CACHE, re.sub(r"[^A-Za-z0-9가-힣._-]", "_", base)[:80] + "-" + primary + ".pdf")
                if primary == "hwp":
                    tmp_hwp = os.path.join(CACHE, re.sub(r"[^A-Za-z0-9가-힣._-]", "_", base)[:80] + ".hwp")
                    with open(tmp_hwp, "wb") as fh:
                        fh.write(data)
                    hwp_to_pdf(tmp_hwp, tmp_pdf)
                    note = "PDF 변환본(원본 HWP 그대로)"
                elif primary == "pdf":
                    pdf_data = data
                    note = "PDF 공식 배포본"
                    tmp_pdf = None
                else:
                    local = path
                    office_to_pdf(local, tmp_pdf)
                    note = "PDF 변환본(서식왕 자체 제작 양식)"
                if tmp_pdf:
                    with open(tmp_pdf, "rb") as fh:
                        pdf_data = fh.read()
            if not (pdf_data[:4] == b"%PDF"):
                raise RuntimeError("PDF 아님")
            if primary != "pdf":
                if len(pdf_data) > 3_000_000:
                    raise RuntimeError("PDF가 %.1fMB라 ZIP에는 HWP만 넣었습니다(인쇄·열람은 한글에서)" % (len(pdf_data) / 1e6))
                files.append((prefix + ".pdf", pdf_data))
                got.append("PDF")
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            note = msg if msg.startswith("PDF가") else "한글파일만 (PDF 변환 실패: %s)" % msg[:80]
        rows.append({
            "name": e["name"],
            "source": e.get("source", ""),
            "basis": e.get("basis", ""),
            "note": note,
            "formats": ", ".join(got),
            "page": e.get("page", ""),
        })
    return files, rows, missing


def source_text(guide, rows, missing):
    lines = [
        "%s — 서식 한 번에 받기" % guide["title"],
        "서식왕 (https://kiyoung762-design.github.io/docuhub/)",
        "",
        "이 ZIP은 서식왕 혼자하기 가이드 「%s」의 단계에서 쓰는 서식을 한 번에 받도록 묶은 것입니다." % guide["title"],
        "각 파일의 출처와 근거는 아래와 같습니다. 제출 전에 기관의 최신 안내를 확인하세요.",
        "",
        "─ 포함된 서식 ─",
    ]
    for i, r in enumerate(rows, 1):
        lines.append("%d. %s [%s]" % (i, r["name"], r["formats"]))
        lines.append("   출처: %s" % (r["source"] or "-"))
        if r["basis"]:
            lines.append("   근거: %s" % r["basis"])
        lines.append("   형식: %s" % r["note"])
        if r["page"]:
            lines.append("   원문: %s" % r["page"])
    if missing:
        lines += ["", "─ 이 ZIP에 넣지 못한 서식 ─"]
        for name, why in missing:
            lines.append("· %s — %s (해당 사이트에서 직접 내려받으세요)" % (name, why))
    lines += [
        "",
        "─ 저작권·이용 ─",
        "· 법령 별지서식·행정규칙 별지서식·고용노동부·온라인법인설립시스템 서식은 공공 저작물로, 저작권법 제7조에 따라 저작권 보호 대상이 아니거나 공공누리 조건에 따라 이용합니다.",
        "· 서식왕이 직접 만든 양식은 이 저장소에서 새로 만든 것으로, 다른 서식 사이트의 파일을 쓰지 않았습니다.",
        "· PDF 변환본은 원본 서식의 내용을 그대로 옮긴 참고용입니다. 법원·기관 제출용으로는 원본 HWP를 여는 것을 권합니다.",
        "· 서식왕은 제출 대행을 하지 않습니다. 이 파일은 2026-12-14 기준입니다.",
        "",
    ]
    return "\n".join(lines)


def main(argv):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    entries = {e["id"]: e for e in json.load(open(os.path.join(ROOT, "data/entries.json"), encoding="utf-8"))}
    gl = guides()
    want = [a for a in argv[1:] if not a.startswith("-")]
    if want:
        gl = [g for g in gl if g["id"] in want]
    os.makedirs(OUT, exist_ok=True)
    manifest = {}
    mpath = os.path.join(OUT, "manifest.js")
    if os.path.exists(mpath):
        txt = open(mpath, encoding="utf-8").read()
        m = re.search(r"window\.SEO_BUNDLES = (\{.*\});", txt, re.S)
        if m:
            manifest = json.loads(m.group(1))
    for guide in gl:
        if not guide["forms"]:
            print("-", guide["id"], "서식 없음, 건너뜀")
            continue
        t0 = time.time()
        files, rows, missing = build(guide, entries)
        folder = safe(guide["title"].replace(" ", "-"))
        zpath = os.path.join(OUT, guide["id"] + ".zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, data in files:
                zi = zipfile.ZipInfo(os.path.join(folder, name), date_time=(2026, 12, 14, 12, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                zf.writestr(zi, data)
            zi = zipfile.ZipInfo(os.path.join(folder, "출처-목록.txt"), date_time=(2026, 12, 14, 12, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, source_text(guide, rows, missing).encode("utf-8"))
        size = os.path.getsize(zpath)
        hwp_n = sum(1 for n, _ in files if n.lower().endswith((".hwp", ".hwpx", ".docx", ".xlsx")))
        pdf_n = sum(1 for n, _ in files if n.lower().endswith(".pdf"))
        manifest[guide["id"]] = {
            "file": "bundles/%s.zip" % guide["id"],
            "title": guide["title"],
            "folder": folder,
            "files": len(files),
            "docs": hwp_n,
            "pdf": pdf_n,
            "bytes": size,
            "names": [os.path.join(folder, n) for n, _ in files],
            "missing": [n for n, _ in missing],
        }
        print("-", guide["id"], "→", len(files), "개 파일", "%.1fMB" % (size / 1e6), "%.0fs" % (time.time() - t0),
              ("누락 %d" % len(missing)) if missing else "")
    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write("/* build_bundles.py 가 만든 가이드별 ZIP 목록 */\nwindow.SEO_BUNDLES = " +
                 json.dumps(manifest, ensure_ascii=False, indent=1) + ";\n")
    print("manifest:", len(manifest), "개")


if __name__ == "__main__":
    main(sys.argv)
