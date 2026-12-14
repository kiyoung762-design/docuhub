#!/bin/sh
# rebase 충돌 시: 색인 파일은 origin 것을 쓰고, 이 부서 항목만 다시 넣습니다.
# usage: sh tools/resolve_index.sh gwalli
set -e
cd "$(dirname "$0")/.."
git checkout origin/main -- forms.js data/entries.json data/civil.json index.html sw.js
python3 - "$1" <<'PY'
import re, sys
part = sys.argv[1]
p = 'sw.js'
s = open(p, encoding='utf-8').read()
m = re.search(r"seosikwang-v(\d+)", s)
ver = int(m.group(1)) + 1
s = re.sub(r"const CACHE = 'seosikwang-v\d+';[^\n]*",
           f"const CACHE = 'seosikwang-v{ver}'; // v{ver}: {part} 서식 추가", s)
open(p, 'w', encoding='utf-8').write(s)
print("sw v", ver)
PY
python3 tools/build_insa.py "$1" | tail -2
