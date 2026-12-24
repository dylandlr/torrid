"""Correct the Dryhand's four-view sheet by hand and draw its measured blueprint. No paid calls.

  python Tools/winder_sheet.py OUT_FOLDER      (needs opencv-python-headless, numpy, pillow)

views_clean.jpg  one chipped cheek, a neat coat opening, the key level in every view
views_mesh.jpg   the same without the key, which is modelled on its own
blueprint.jpg    the views with the joints of Source/Torrid/Citizens.cpp drawn over them
"""
import sys
from math import cos, sin, radians, pi
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'Docs/Winders/Concepts/stage3/d1_views.jpg'
GROUND, CROWN, TALL = 2894, 232, 175.            # pixels, pixels, centimetres
PX = (GROUND-CROWN)/TALL
AXIS = (910, 2150, 3410, 4720)                   # body axis of each view
KEY = (3410, 917)                                # arbor in the back view
rng = np.random.default_rng(7)


def mask(shape, poly, grow=0):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(poly)], 255)
    return cv2.dilate(m, np.ones((grow, grow), np.uint8)) if grow else m


def cheek(a):
    """The figure's right cheek is whole: glaze from the brow goes over the chip."""
    at = lambda pts: [(4480+x/1.5, 200+y/1.5) for x, y in pts]
    chip = at([(383, 408), (408, 424), (428, 442), (470, 440), (480, 462), (495, 505), (484, 548), (440, 552),
               (408, 530), (392, 500), (376, 462)])
    m = mask(a.shape, chip, 13)
    x, y, w, h = cv2.boundingRect(m)
    src = a[200+92//1+0:200+92+80, 4480+232:4480+232+88]
    src = cv2.resize(src, (w+20, h+20), interpolation=cv2.INTER_CUBIC)
    return cv2.seamlessClone(src, a, m[y-10:y+h+10, x-10:x+w+10], (x+w//2, y+h//2), cv2.NORMAL_CLONE)


def front_cheek(a):
    """The same chip as the front view shows it, a sliver at the edge of the face."""
    pts = [(206, 470), (218, 468), (246, 500), (300, 575), (312, 640), (322, 695), (362, 742), (366, 772), (342, 776),
           (318, 742), (292, 752), (262, 712), (240, 712), (232, 660), (214, 590), (200, 520)]
    m = mask(a.shape, [(740+x/4, 380+y/4) for x, y in pts], 5)
    b = cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)
    f = cv2.GaussianBlur(m, (5, 5), 0)[..., None]/255.
    grain = cv2.GaussianBlur(rng.normal(0, 6, a.shape[:2]), (3, 3), 0)[..., None]
    return np.uint8(np.clip(b+grain*f, 0, 255))


def backdrop(a, m):
    """Plain sheet grey with its grain, wherever the mask is set."""
    bg = np.median(a[60:160, 100:5300].reshape(-1, 3), 0)
    f = cv2.GaussianBlur(m, (5, 5), 0)[..., None]/255.
    grain = cv2.GaussianBlur(rng.normal(0, 3, a.shape), (3, 3), 0)
    return np.uint8(np.clip(a*(1-f)+(bg+grain)*f, 0, 255))


def binding(a, keep):
    """A true circle bound in stitched leather in place of the torn edge."""
    cx, cy = KEY
    yy, xx = np.mgrid[cy-330:cy+331, cx-330:cx+331].astype(np.float32)
    dx, dy = xx-cx, yy-cy
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    low = np.exp(-((th-pi/2-.12)/.42)**2)
    edge = 206+34*low-14*np.exp(-((th+2.45)/.25)**2)                              # outside every tear
    q = 2*edge-r                                   # mirror whole cloth inward
    cloth = cv2.remap(a, cx+q*np.cos(th), cy+q*np.sin(th), cv2.INTER_CUBIC)
    f = np.clip((r-160)/3, 0, 1)*np.clip((edge-r)/9, 0, 1)
    out = a[cy-330:cy+331, cx-330:cx+331].astype(np.float32)
    old = out.copy()
    out = out*(1-f[..., None])+cloth*f[..., None]
    t = np.clip((r-151)/17, 0, 1)
    band = np.clip((r-151)/1.5, 0, 1)*np.clip((168-r)/1.5, 0, 1)
    light = (.55+.6*np.sin(pi*t))*(1-.22*np.sin(th))
    skin = np.float32([58, 74, 104])*light[..., None]+cv2.GaussianBlur(rng.normal(0, 16, r.shape), (3, 3), 0)[..., None]
    out = out*(1-band[..., None])+skin*band[..., None]
    shade = 1-.4*np.exp(-np.clip(r-168, 0, None)/7)*(r > 168)
    out *= shade[..., None]
    for k in range(48):
        w = 2*pi*(k+.5)/48
        p = [(330+R*cos(w+d), 330+R*sin(w+d)) for R, d in ((157, -.028), (163, .028))]
        cv2.line(out, *[tuple(int(round(c*8)) for c in q) for q in p], (120, 142, 168), 3, cv2.LINE_AA, 3)
    k = keep[cy-330:cy+331, cx-330:cx+331, None]/255.
    a = a.copy()
    a[cy-330:cy+331, cx-330:cx+331] = np.uint8(np.clip(out*(1-k)+old*k, 0, 255))
    return a


def back_key(shape):
    m = np.zeros(shape[:2], np.uint8)
    for s in (-1, 1):
        cv2.circle(m, (KEY[0]+s*142, KEY[1]+7), 78, 255, -1, cv2.LINE_AA)
        cv2.circle(m, (KEY[0]+s*142, KEY[1]+7), 44, 0, -1, cv2.LINE_AA)
    cv2.rectangle(m, (KEY[0]-95, KEY[1]-34), (KEY[0]+95, KEY[1]+46), 255, -1)
    return m


def side_key(a, s, near):
    """s is +1 where the key stands to the right. Rings are level, so the near one is seen edge on."""
    x0, x1 = (2470, 2640) if s > 0 else (4180, 4365)
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.rectangle(m, (x0, 740), (x1, 1110), 255, -1)
    web = (2430, 2476) if s > 0 else (4345, 4387)
    for ya, yb in ((740, 897), (956, 1110)): cv2.rectangle(m, (web[0], ya), (web[1], yb), 255, -1)
    a = backdrop(a, m)
    yc = 926
    # Stem runs on through the bow to a square stud for the winding brace.
    face = x0+42 if s > 0 else x1-42
    lo, hi = (x0-4, face+52) if s > 0 else (face-52, x1+4)
    def bar(xa, xb, ya, yb, col, across, bev=7):
        yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32)
        u = (xx-xa)/(xb-xa) if across else (yy-ya)/(yb-ya)
        lit = .36+.95*np.exp(-((u-.3)/.17)**2)+.3*np.exp(-((u-.62)/.2)**2)
        if across: lit = .62+.5*np.exp(-((u-(.25 if s < 0 else .75))/.2)**2)-.25*np.abs(u-.5)
        tile = np.float32(col)*lit[..., None]+cv2.GaussianBlur(rng.normal(0, 14, lit.shape), (3, 3), 0)[..., None]
        c = np.zeros(lit.shape, np.uint8)
        h, w = c.shape
        cv2.rectangle(c, (bev, 0), (w-1-bev, h-1), 255, -1); cv2.rectangle(c, (0, bev), (w-1, h-1-bev), 255, -1)
        for p in ((bev, bev), (w-1-bev, bev), (bev, h-1-bev), (w-1-bev, h-1-bev)): cv2.circle(c, p, bev, 255, -1, cv2.LINE_AA)
        f = c[..., None]/255.
        a[ya:yb, xa:xb] = np.uint8(np.clip(a[ya:yb, xa:xb]*(1-f)+tile*f, 0, 255))
    brass, red = (74, 124, 160), (38, 30, 128)
    bar(lo, hi-24 if s > 0 else hi, yc-27, yc+27, brass, False, 2) if s > 0 else bar(lo+24, hi, yc-27, yc+27, brass, False, 2)
    if s > 0: bar(hi-26, hi, yc-15, yc+15, brass, False, 3)
    else: bar(lo, lo+26, yc-15, yc+15, brass, False, 3)
    bar(face-15, face+15, yc-78, yc+78, red if near == 'red' else brass, True, 9)
    if near == 'red':
        for x in (face-15, face+11): bar(x, x+4, yc-70, yc+70, brass, True, 1)
    return a


def mouth(a):
    """A thin brass edge round the closed slot in the front view."""
    crop = a[540:620, 850:970].astype(int).sum(2)
    y = 540+int(np.argmin(crop[:, 40:80].mean(1)))
    cv2.rectangle(a, (865, y-7), (955, y+7), (58, 96, 126), 2, cv2.LINE_AA)
    return a


def clean():
    a = cv2.imread(str(SRC))
    a = mouth(front_cheek(cheek(a)))
    a = binding(a, back_key(a.shape))
    return side_key(side_key(a, 1, 'red'), -1, 'brass')


def bare(a):
    """No key and no plate: rings and stems mesh badly, the game turns the key as a part of its own, and the
    plate is modelled with it. A plain leather disc marks the opening."""
    cx, cy = KEY
    m = cv2.dilate(back_key(a.shape), np.ones((25, 25), np.uint8))
    cv2.circle(m, KEY, 172, 255, -1)
    for s in (-1, 1):                              # cloth from lower down the same back
        n = np.zeros_like(m)
        n[cy-130:cy+140, min(cx, cx+s*260):max(cx, cx+s*260)] = m[cy-130:cy+140, min(cx, cx+s*260):max(cx, cx+s*260)]
        x, y, w, h = cv2.boundingRect(n)
        b = 6
        src = a[y-b+255:y+h+b+255, x-b:x+w+b]
        a = cv2.seamlessClone(src, a, n[y-b:y+h+b, x-b:x+w+b], (x+w//2, y+h//2), cv2.NORMAL_CLONE)
    yy, xx = np.mgrid[cy-180:cy+181, cx-180:cx+181].astype(np.float32)
    r = np.hypot(xx-cx, yy-cy)
    hide = np.float32([50, 64, 92])*(1-.12*(yy-cy)/170)[..., None]*(1-.35*np.exp(-np.clip(158-r, 0, None)/8))[..., None]
    hide += cv2.GaussianBlur(rng.normal(0, 14, r.shape), (3, 3), 0)[..., None]
    t = np.abs(r-162)
    rim = np.clip((8-t)/2, 0, 1)[..., None]
    hide = hide*(1-rim)+(np.float32([64, 84, 118])*(1.15-.05*t)[..., None])*rim
    f = np.clip((171-r)/2, 0, 1)[..., None]
    tile = a[cy-180:cy+181, cx-180:cx+181]
    a[cy-180:cy+181, cx-180:cx+181] = np.uint8(np.clip(tile*(1-f)+hide*f, 0, 255))
    m[:] = 0
    cv2.rectangle(m, (2362, 730), (2660, 1120), 255, -1)
    cv2.rectangle(m, (4170, 730), (4440, 1120), 255, -1)
    return backdrop(a, m)


# Rest joints of the street people, centimetres from the ground and the middle: Citizens.cpp and citizens.py.
HIP, THIGH, SHIN, SHOULDER, UPPER, FORE = 93.09, 43.5, 42.8, 44.52, 29.5, 26.5
WIDE, LEG, NECK, EYE, KEY_UP = 17.15, 8.16, 57., 11.54, 35.


def blueprint(a):
    """Lines and figures come from the game, never from the picture."""
    h0, h1, k = 150, 2990, 3000/a.shape[1]
    im = Image.fromarray(cv2.cvtColor(a[h0:h1], cv2.COLOR_BGR2RGB)).resize((3000, int((h1-h0)*k)), Image.LANCZOS)
    left, top = 330, 250
    page = Image.new('RGB', (3420, top+im.height+330), (24, 44, 74))
    page.paste(im, (left, top))
    d = ImageDraw.Draw(page)
    def f(n, bold=False): return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf", n)
    ink, line = (232, 238, 246), (120, 220, 255)
    X = lambda v, cm: left+(AXIS[v]+cm*PX)*k
    Y = lambda cm: top+(GROUND-cm*PX-h0)*k
    d.text((left, 60), 'DRYHAND', ink, f(74, True))
    d.text((left+470, 88), 'Salt Glaze pattern. Drawn on the joints the street people already walk on.', ink, f(38))
    shoulder, ankle = HIP+SHOULDER, HIP-THIGH-SHIN
    marks = [('Crown', TALL), ('Eyes', HIP+NECK+EYE), ('Neck', HIP+NECK), ('Shoulder', shoulder),
             ('Key', HIP+KEY_UP), ('Hip', HIP), ('Knee', HIP-THIGH), ('Ankle', ankle), ('Ground', 0.)]
    for name, z in marks:
        y = Y(z)
        for x in range(left, left+3000, 26): d.line((x, y, x+11, y), line, 2)
        d.text((30, y-20), name, ink, f(32)); d.text((left-16, y-20), f'{z:.0f}', ink, f(32, True), anchor='ra')
    def dot(p, r=9): d.ellipse((p[0]-r, p[1]-r, p[0]+r, p[1]+r), (255, 214, 90), (24, 44, 74), 2)
    for v in (0, 2):
        for s in (-1, 1):
            t1, t2 = radians(25), radians(22)
            p = [(s*WIDE, shoulder)]
            p.append((p[0][0]+s*UPPER*sin(t1), p[0][1]-UPPER*cos(t1)))
            p.append((p[1][0]+s*FORE*sin(t2), p[1][1]-FORE*cos(t2)))
            q = [(s*LEG, HIP), (s*LEG, HIP-THIGH), (s*LEG, ankle)]
            for chain in (p, q):
                pts = [(X(v, x), Y(z)) for x, z in chain]
                d.line(pts, (255, 214, 90), 4)
                for c in pts: dot(c)
    base = top+im.height+40
    notes = ['All lengths in centimetres.   Upper arm 29.5   forearm 26.5   thigh 43.5   shin 42.8   shoulders 34.3 apart   hips 16.3 apart.',
             'Key: one full turn every sixty steps. Square stud on the stem for the winding brace. Red ring on the figure\'s left, brass on its right.',
             'One chip, on the left cheek. Lids half lowered. Brass edge to the mouth slot. Coat opening bound in stitched leather.',
             'Yellow: the game\'s joints. The shells are built round them, so stance and shoulder width move to the yellow lines.']
    for n, t in enumerate(notes): d.text((left, base+n*62), t, ink, f(36))
    return page


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    a = clean()
    blueprint(a).save(out/'blueprint.jpg', quality=92)
    cv2.imwrite(str(out/'views_clean.jpg'), a, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(str(out/'views_mesh.jpg'), bare(a.copy()), [cv2.IMWRITE_JPEG_QUALITY, 95])
