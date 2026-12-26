# sh ME/run.sh [M1 M2 ...]: fit report and contact sheets
export NODE_PATH=/opt/node22/lib/node_modules; S="${@:-M0 M1 M2 M3 M4 M5 M6 M7 M8}"
for s in $S; do rm -f /tmp/pl/${s}_*.jpg; (timeout 110 node PL/shot.js $s >/tmp/r_$s 2>&1 &) ; done
sleep 4; while pgrep -f PL/shot.js >/dev/null; do sleep 1; done; for s in $S; do cat /tmp/r_$s; done
python3 PL/sheet.py $S
