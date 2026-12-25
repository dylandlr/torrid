export NODE_PATH=/opt/node22/lib/node_modules; rm -f /tmp/pl/P*.jpg
(node PL/shot.js P1 P2 P3 >/tmp/r1 2>&1 & node PL/shot.js P4 P5 P6 >/tmp/r2 2>&1 & node PL/shot.js P7 P8 >/tmp/r3 2>&1 & wait); cat /tmp/r1 /tmp/r2 /tmp/r3
python3 PL/sheet.py P1 P2 P3 P4 P5 P6 P7 P8
