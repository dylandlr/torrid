# sh PL/run.sh [sections]: pictures of the plain chapters plus contact sheets
export NODE_PATH=/opt/node22/lib/node_modules; S="${@:-P9 P10 P11 P12}"
for s in $S; do rm -f /tmp/pl/${s}_*.jpg; (timeout 95 node PL/shot.js $s >/tmp/r_$s 2>&1 &) ; done
sleep 4; while pgrep -f PL/shot.js >/dev/null; do sleep 1; done; for s in $S; do cat /tmp/r_$s; done
python3 PL/sheet.py $S
