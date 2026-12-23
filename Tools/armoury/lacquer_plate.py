"""Letter the generated Black Lacquer blueprint with sizes from the solver.

python Tools/armoury/lacquer_plate.py        needs Pillow and OpenCV
The drawing is Nano Banana 3's. Every word and number on it is ours.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dataclasses import replace
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import steam as S
from roster import GUNS

GUN = replace(GUNS['Starling'], name='Black Lacquer', boiler=40e-6)      # what fits: 11 cm3 in the drum, 29 in the grip
REED = (.073, .00115)                                                    # free length and thickness, m
SCALE = 288 / 1614                                                       # mm per pixel of the 1872 px master
K = 2496 / 2000
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Docs', 'Armoury')
F = '/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'


def main():
    shot = S.fire(GUN); kick = S.recoil(GUN, shot['impulse'])[0]
    hot, cold = (S.string(g, 10, .35)[-1]['speed'] for g in (GUN, S.plain(GUN)))
    a = cv2.imread(os.path.join(D, 'Concepts', 'blueprint_plate.jpg'))
    m = np.zeros(a.shape[:2], 'uint8'); cv2.circle(m, (int(1585 * K), int(918 * K)), int(19 * K), 255, -1)      # a second hole the gun does not have
    a = cv2.inpaint(a, m, 5, cv2.INPAINT_TELEA); im = Image.fromarray(a[..., ::-1]); d = ImageDraw.Draw(im)
    [d.line([((1571 + 7 * i) * K, 930 * K), ((1571 + 7 * i + 12) * K, 908 * K)], fill=(120, 150, 172), width=2) for i in range(4)]
    ink, gold = (232, 238, 240), (232, 200, 130)
    font = lambda s, k='Italic': ImageFont.truetype(F % k, round(s * K))
    def say(x, y, text, anchor='lm', s=20, c=ink, k='Italic'):
        d.multiline_text((x * K, y * K), text, font=font(s, k), fill=c, anchor=anchor if '\n' not in text else anchor[0] + 'a', spacing=5)
    def size(p, q, text, side=(0, -16), ext=()):
        P, Q = [(x * K, y * K) for x, y in (p, q)]; d.line([P, Q], fill=gold, width=3); v = np.subtract(Q, P); v = v / np.linalg.norm(v); n = np.array([-v[1], v[0]])
        for e, s in ((np.array(P), 1), (np.array(Q), -1)): d.polygon([tuple(e), tuple(e + v * s * 17 + n * 5), tuple(e + v * s * 17 - n * 5)], fill=gold)
        for (x, y), (u, w) in ext: d.line([(x * K, y * K), (u * K, w * K)], fill=gold, width=2)
        mid = (np.array(p) + q) / 2 + side; say(*mid, text, 'mm' if side[0] == 0 else 'lm', 21, gold)
    # Side elevation
    say(303, 112, 'Front sight'); say(1189, 112, f'Steam drum, {GUN.pressure / 1e5:.0f} bar, {GUN.heat:.0f} °C'); say(1335, 151, 'Black lacquer body')
    say(1384, 316, 'Gold seam'); say(1136, 573, 'Grip, cork lined', 'rm'); say(855, 555, 'Trigger guard', 'rm'); say(758, 464, 'Open seam, lit by the brine', 'rm')
    size((146, 688), (1448, 688), f'{288} mm', ext=[((146, 292), (146, 698)), ((1448, 596), (1448, 698))]); size((1500, 156), (1500, 678), f'{116} mm', (14, 190), [((1000, 151), (1512, 151)), ((1290, 680), (1512, 680))][1:])
    say(690, 326, f'Six ampoules, {GUN.ampoule / 1000:.1f} kJ each', 'mm', 19)
    # Section
    say(830, 714, 'Air gap, keeps the lacquer cool', 'rm'); say(1157, 725, 'Drum, 11 cm³'); say(1312, 769, f'Striker, opens the\nvalve for {GUN.dwell * 1000:.0f} ms'); say(1373, 953, 'Grip reservoir,\n29 cm³')
    say(357, 1035, 'Lower air gap', 'rm'); say(768, 1054, 'Steam pipe to the grip', 'rm')
    size((152, 1100), (964, 1100), f'shot travel {GUN.barrel * 1000:.0f} mm, bore {GUN.bore * 1000:.0f} mm', (0, 17), [((152, 890), (152, 1112)), ((964, 912), (964, 1112))])
    # Ends
    say(1586, 1286, 'Front', 'mm'); say(1796, 1286, 'Rear', 'mm')
    # Title and performance
    say(1560, 220, 'BLACK LACQUER', s=40, k='Bold'); say(1560, 262, 'Steam pistol, the player\'s sidearm', s=23)
    rows = [('Muzzle speed', f"{shot['speed']:.0f} m/s"), ('Shot', f'{GUN.shot * 1000:.1f} g, {shot["energy"]:.0f} J'), ('Water used', f"{shot['water'] * 1000:.2f} g a shot"), ('Barrel recoil', f"{kick['travel'] * 1000:.1f} mm"),
            ('Reed note', f'{S.tine(*REED):.0f} Hz'), ('Tenth fast shot', f'{hot:.0f} m/s'), ('… reeds damped', f'{cold:.0f} m/s')]
    d.line([(1560 * K, 290 * K), (1925 * K, 290 * K)], fill=gold, width=2)
    for i, (l, v) in enumerate(rows): say(1560, 318 + 33 * i, l, s=22); say(1925, 318 + 33 * i, v, 'rm', 22, gold)
    say(60, 1262, 'Drawing by Nano Banana 3. Sizes and figures from Tools/armoury/steam.py.', s=18)
    im.save(os.path.join(D, 'Lacquer_Blueprint.jpg'), quality=93); print(rows)


if __name__ == '__main__': main()
