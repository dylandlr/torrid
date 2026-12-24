"""Cut views_mesh.jpg into the eight pictures the two mesh jobs read. Same scale and ground in each set.

  python Tools/winder_plates.py        (writes Docs/Winders/Concepts/stage4)
"""
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).resolve().parents[1]/'Docs/Winders/Concepts'
a = cv2.imread(str(HERE/'stage3/views_mesh.jpg'))
bg = np.median(a[60:160, 100:5300].reshape(-1, 3), 0)
# The ground line would mesh as a rod: grey goes over it wherever no shoe stands.
off = np.abs(a.astype(int)-bg).sum(2)
line = [y for y in range(2880, 2950) if off[y, 1690:1740].mean() > 60]
lo, hi = line[0]-3, line[-1]+4
for x in range(a.shape[1]):
    if off[lo-5:lo, x].max() < 60 and off[hi:hi+5, x].max() < 60: a[lo:hi, x] = bg
out = HERE/'stage4'; out.mkdir(exist_ok=True)
AXIS = dict(front=910, left=2170, back=3410, right=4700)
for name, x in AXIS.items():
    for part, (cy, half, size) in dict(body=(1563, 1400, 2048), head=(440, 280, 1536)).items():
        x0 = x-half
        c = np.empty((2*half, 2*half, 3), np.float32); c[:] = bg
        y0 = cy-half
        ys, xs = max(0, y0), max(0, x0)
        # Stay inside this view: neighbours are at least 200 px away.
        lim = dict(front=(200, 1660), left=(1780, 2700), back=(2720, 4120), right=(4180, 5080))[name]
        xs, xe = max(xs, lim[0]), min(x0+2*half, lim[1])
        ye = min(a.shape[0], y0+2*half)
        c[ys-y0:ye-y0, xs-x0:xe-x0] = a[ys:ye, xs:xe]
        if part == 'head': c[668-y0:] = bg              # head and neck only, cut level in every view
        c = cv2.resize(np.uint8(c), (size, size), interpolation=cv2.INTER_AREA if size < 2*half else cv2.INTER_LANCZOS4)
        cv2.imwrite(str(out/f'{part}_{name}.jpg'), c, [cv2.IMWRITE_JPEG_QUALITY, 95])
