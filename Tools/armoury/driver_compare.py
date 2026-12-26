"""Lays the Driver over a real revolver at the same scale, so that every change to its shape is judged against something that was manufactured.

    python Tools/armoury/driver_compare.py --drawing US688217.pdf --out DIR

The drawing is figure 1 of US patent 688,217 (Whiting for Webley, 1901, public domain): https://patentimages.storage.googleapis.com/pdfs/US688217.pdf
It carries no dimensions. Its scale is set by the cylinder, taken as 43.4 mm across, the width Smith & Wesson gives for its own .45 (1.71 in).
"""
import os, sys, argparse, glob, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import driver as D, driver_finish as F, starling as T, surfaces

PX, WIDE = 5.0, (150, -150)                                     # pixels in a millimetre; the picture runs from x = 150 (muzzle, left) to -150
HIGH, LOW = 70, -170
CYL_PX, BORE_AT, HUB_AT = 263, (505 + 0, 396), 1248            # in the drawing at 200 dpi, upright: cylinder across, a row on the bore, the cylinder's middle


def mask(skip=()):
    """The side view as a solid shape, seen from infinitely far away: every triangle drawn flat."""
    im = Image.new('L', (int((WIDE[0] - WIDE[1]) * PX), int((HIGH - LOW) * PX))); d = ImageDraw.Draw(im)
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.get('bone') in ('charge',) or o.name.startswith(skip or ('?',)): continue
        P = [((WIDE[0] - v.x * 1000) * PX, (HIGH - v.z * 1000) * PX) for v in (o.matrix_world @ q.co for q in o.data.vertices)]
        for f in o.data.polygons: d.polygon([P[i] for i in f.vertices], fill=255)
    return np.array(im) > 0


def webley(pdf):
    """The drawing upright, muzzle left, brought to our scale with its bore on our bore and its cylinder on our wheel."""
    t = tempfile.mkdtemp(); subprocess.run(['pdftoppm', '-r', '200', '-l', '1', '-gray', '-png', pdf, t + '/p'], check=True)
    im = Image.open(glob.glob(t + '/p*.png')[0]).rotate(-90, expand=True); k = 43.4 / CYL_PX * PX
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS); out = Image.new('L', (int((WIDE[0] - WIDE[1]) * PX), int((HIGH - LOW) * PX)), 255)
    out.paste(im, (int((WIDE[0] - D.HUB.x) * PX - HUB_AT * k), int(HIGH * PX - BORE_AT[1] * k))); return np.array(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--drawing', required=True); p.add_argument('--out', required=True); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    was = surfaces.build; surfaces.build = lambda: (setattr(surfaces, 'build', was), F.finishes()); T.build(lambda: (D.model(), D.spare())); D.pose(); bpy.context.view_layer.update()
    m, w = mask(), webley(a.drawing); ys, xs = np.nonzero(m); print(f'Driver, side view: {(xs.max() - xs.min()) / PX:.0f} mm long, {(ys.max() - ys.min()) / PX:.0f} mm high with the lanyard ring')
    a_ = np.where(m[..., None], (196, 206, 214), (255, 255, 255)).astype(np.uint8); a_[w < 128] = (190, 40, 30); b = np.where(m[..., None], (20, 20, 20), (255, 255, 255)).astype(np.uint8)
    Image.fromarray(np.vstack([a_, b])).save(os.path.join(a.out, 'compare.png'))
