#!/bin/bash
# proves overlap.mjs: silent on the good film, and one planted fault of each kind is named. Only for the kit as it comes (its own main.js).
K=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); cp -r "$K/src" "$K/letters.css" "$T"; cp "$K/src/main.js" "$T/good.js"; cd "$T" || exit 1; bad=0
one() { # what to find, old text, new text
  python -X utf8 -c "import sys;t=open('good.js',encoding='utf8').read();assert t.count(sys.argv[1])==1,sys.argv[1];open('src/main.js','w',encoding='utf8').write(t.replace(sys.argv[1],sys.argv[2]))" "$2" "$3" || { bad=1; return; }
  node "$K/build.mjs" >/dev/null; if node "$K/overlap.mjs" 13 21 | grep -v meant | grep -q "$1"; then echo "found   $1"; else echo "MISSED  $1"; bad=1; fi; }
node "$K/build.mjs" >/dev/null; node "$K/overlap.mjs" | tail -1 | grep -q silent && echo "good film: silent" || { echo "FALSE ALARM on the good film"; bad=1; }
one "CUTS THROUGH" "(3 - k) * 128" "(3 - k) * 40"
one "STICKS OUT" "b, g.hit, 235, 46" "b, g.hit, 560, 46"
one "COVERS WORDS" "put(left, 0, -112" "put(left, 0, 40"
one "LEAVES PICTURE" "put(g.txt, 0, -200" "put(g.txt, 0, -540"
cd /; rm -rf "$T"; [ $bad = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
