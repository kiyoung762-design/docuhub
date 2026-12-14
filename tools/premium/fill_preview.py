#!/usr/bin/env python3
"""계산값을 채운 사본을 만들어 PNG 로 그립니다 (빌드 도구, 배포물 아님).

    python3 tools/premium/fill_preview.py forms/premium/x.xlsx tmp/out 0 1 2

openpyxl 은 수식을 계산하지 않으므로 formulas 엔진으로 계산한 값을 임시 사본에
채운 뒤 tools/preview_xlsx.py 로 그립니다. 배포 파일은 건드리지 않습니다.
"""
import os
import re
import subprocess
import sys

import formulas
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def solved_values(path):
    xl = formulas.ExcelModel().loads(path).finish()
    out = {}
    for key, val in xl.calculate().items():
        s = str(key)
        if "!" not in s:
            continue
        book, rest = s.split("]", 1) if "]" in s else ("", s)
        sheet, cell = rest.rsplit("!", 1)
        cell = cell.strip("'")
        if ":" in cell:
            continue
        sheet = sheet.strip("'")
        v = getattr(val, "value", val)
        try:
            v = v[0][0]
        except Exception:  # noqa: BLE001
            pass
        out[(sheet, cell)] = v
    return out


def fill(src, dst):
    vals = solved_values(src)
    wb = openpyxl.load_workbook(src)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    v = vals.get((ws.title, c.coordinate))
                    if v is not None:
                        if isinstance(v, float) and v.is_integer():
                            v = int(v)
                        c.value = v
    wb.save(dst)
    return vals


def main():
    src = sys.argv[1]
    outdir = sys.argv[2]
    sheets = [int(x) for x in sys.argv[3:]] or [0]
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(src))[0]
    filled = os.path.join(outdir, base + "-값.xlsx")
    fill(src, filled)
    for i in sheets:
        png = os.path.join(outdir, f"{base}-s{i}.png")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/preview_xlsx.py"),
                            filled, png, "--sheet", str(i), "--width", "1500"],
                           capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())


if __name__ == "__main__":
    main()
