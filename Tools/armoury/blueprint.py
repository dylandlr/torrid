"""Draw Starling's working drawing from the model, so the sheet cannot disagree with it.

python Tools/armoury/blueprint.py --out DIR
"""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import starling as T, steam as S

W, H = 3900, 2700
PX = 7.2                    # sheet pixels per mm, main views
INK, DIM, BLUE = (226, 238, 244), (238, 190, 104), (16, 50, 78)
FONT = next(p for p in ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/arial.ttf') if os.path.exists(p))
font = lambda s: ImageFont.truetype(FONT, s)


def line_views(out):
    """Flat renders of surface direction and part identity, then an edge filter."""
    parts, _ = T.build()
    pts = [c.co.x * 1000 for o in parts for c in o.data.vertices]; got = {'ends': (min(pts), max(pts))}
    for o in parts:
        o.hide_render = o.data.materials[0].name == 'Glass'      # draw what is behind clear glass
        o.data.materials.clear()
    def flat(name, kind):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
        if kind == 'id':
            q = nt.nodes.new('ShaderNodeObjectInfo'); w = nt.nodes.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'
            nt.links.new(q.outputs['Random'], w.inputs['W']); nt.links.new(w.outputs['Color'], e.inputs[0])
        else:
            q = nt.nodes.new('ShaderNodeNewGeometry'); a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'
            a.inputs[1].default_value = a.inputs[2].default_value = (.5, .5, .5); nt.links.new(q.outputs['Normal'], a.inputs[0]); nt.links.new(a.outputs[0], e.inputs[0])
        return m
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.pixel_filter_type = 'BOX'
    sc.cycles.filter_width = .01; sc.view_settings.view_transform = 'Raw'; w = bpy.data.worlds.new('W'); sc.world = w
    w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); sc.render.image_settings.color_depth = '16'
    views = {'left': ((38, 900, -30), (38, 0, -30), 300, 210), 'top': ((38, 0, 900), (38, 0, 0), 300, 90), 'back': ((-900, 0, -30), (0, 0, -30), 100, 210)}
    for v, (eye, to, w_mm, h_mm) in views.items():
        sc.render.resolution_x, sc.render.resolution_y = int(w_mm * PX * 2), int(h_mm * PX * 2); a = []
        for kind in ('id', 'normal'):
            m = flat(kind, kind); bpy.context.view_layer.material_override = m; f = os.path.join(out, f'_{v}_{kind}.png')
            up = Vector(eye) - Vector(to)
            if v == 'top':
                T.shoot(f, Vector(eye) / 1000, Vector(to) / 1000, ortho=max(w_mm, h_mm) / 1000); c = sc.camera
                c.rotation_euler = (0, 0, np.pi); bpy.ops.render.render(write_still=True)    # muzzle to the left, like the side view
            else: T.shoot(f, Vector(eye) / 1000, Vector(to) / 1000, ortho=max(w_mm, h_mm) / 1000)
            a.append(np.asarray(Image.open(f).convert('RGB'), 'f') / 255); os.remove(f)
        def step(im, t):
            e = np.zeros(im.shape[:2], bool)
            dx = np.abs(np.diff(im, axis=1)).max(2) > t; dy = np.abs(np.diff(im, axis=0)).max(2) > t
            e[:, 1:] |= dx; e[1:] |= dy; return e
        strong, weak = step(a[0], .004), step(a[1], .16)
        solid = a[0].max(2) > 0
        im = np.clip(strong * 1.0 + weak * .55, 0, 1); im = Image.fromarray((im * 255).astype('u1')).filter(ImageFilter.MaxFilter(3))
        size = (int(w_mm * PX), int(h_mm * PX))
        got[v] = (im.resize(size, Image.LANCZOS), Image.fromarray((solid * 255).astype('u1')).resize(size, Image.LANCZOS))
    return got


def sheet(out):
    v = line_views(out); g = T.GUN; shot, rows = S.fire(g, trace=True); kick, _ = S.recoil(g, shot['impulse'])
    im = Image.new('RGB', (W, H), BLUE); d = ImageDraw.Draw(im)
    for i in range(0, W, 36): d.line([(i, 0), (i, H)], fill=(20, 57, 87) if i % 180 else (27, 67, 99))
    for i in range(0, H, 36): d.line([(0, i), (W, i)], fill=(20, 57, 87) if i % 180 else (27, 67, 99))
    d.rectangle([60, 60, W - 60, H - 60], outline=INK, width=5)
    def put(name, x, y):
        l, s = v[name]; im.paste(Image.new('RGB', s.size, (24, 68, 101)), (x, y), s); im.paste(Image.new('RGB', l.size, INK), (x, y), l)
    X0, Y0 = 170, 940; put('left', X0, Y0); put('top', X0, 210); put('back', 2430, Y0)
    side = lambda x, z: (X0 + (150 - (x - 38)) * PX, Y0 + (105 - (z + 30)) * PX)       # model mm to sheet, side view
    plan = lambda x, y: (X0 + (150 - (x - 38)) * PX, 210 + (45 + y) * PX)
    back = lambda y, z: (2430 + (50 - y) * PX, Y0 + (105 - (z + 30)) * PX)
    def text(p, s, size=34, fill=INK, anchor='mm'): d.text(p, s, font=font(size), fill=fill, anchor=anchor)
    def arrow(a, b, label, above=26, size=34):
        d.line([a, b], fill=DIM, width=3); u = np.subtract(b, a).astype(float); u /= np.hypot(*u); n = np.array((-u[1], u[0]))
        for p, s in ((a, 1), (b, -1)):
            p = np.array(p, float); d.polygon([tuple(p), tuple(p + s * u * 22 + n * 7), tuple(p + s * u * 22 - n * 7)], fill=DIM)
        m = (np.array(a) + b) / 2
        if abs(u[1]) > .9: d.text((m[0] + above, m[1]), label, font=font(size), fill=DIM, anchor='lm')
        else: d.text((m[0], m[1] - above), label, font=font(size), fill=DIM, anchor='mm')
    def ext(p, q): d.line([p, q], fill=DIM, width=2)
    lo, hi = v['ends']
    y = side(0, -142)[1] + 26
    ext(side(hi, -14), (side(hi, 0)[0], y + 16)); ext(side(lo, -112), (side(lo, 0)[0], y + 16)); arrow((side(hi, 0)[0], y), (side(lo, 0)[0], y), f'{hi - lo:.0f} mm overall')
    y = side(0, 47)[1]
    ext(side(T.TRAVEL, 14), (side(T.TRAVEL, 0)[0], y - 16)); ext(side(0, 27), (side(0, 0)[0], y - 16)); arrow((side(T.TRAVEL, 0)[0], y), (side(0, 0)[0], y), f'shot travel {T.TRAVEL:.0f} mm, bore {g.bore * 1000:.0f} mm')
    y = plan(0, 24)[1] + 62
    ext(plan(T.TINE[0], 12), (plan(T.TINE[0], 0)[0], y + 16)); ext(plan(0, 14), (plan(0, 0)[0], y + 16))
    arrow((plan(T.TINE[0], 0)[0], y), (plan(0, 0)[0], y), f'tines {T.TINE[0]:.0f} × {T.TINE[1]:.0f} mm, {S.tine(T.TINE[0] / 1000, T.TINE[1] / 1000):.0f} Hz')
    calls = [((167, 20), (176, 58), '1  Beak sight'), ((56, 22), (50, 66), '2  Twin tines'), ((56, -8), (74, -44), '3  Sliding barrel'), ((40, -17), (40, -62), '4  Recoil springs'),
             ((-14, 60), (-4, 72), '5  Wing, five ampoules'), ((-77, 12), (-90, 62), '6  Boiler egg'), ((-90, 12), (-104, 34), '7  Pressure dial'), ((-13, -40), (22, -84), '8  Trigger'), ((-80, -90), (-34, -118), '9  Walnut grip')]
    for a, b, s in calls:
        A, B = side(*a), side(*b); d.line([A, B], fill=INK, width=2); d.ellipse([A[0] - 6, A[1] - 6, A[0] + 6, A[1] + 6], fill=INK)
        w = d.textlength(s, font=font(34)); right = B[0] + w + 20 < 2400 and b[0] < a[0]
        up = b[1] > a[1]
        d.text((B[0], B[1] + (-24 if up else 24)), s, font=font(34), fill=INK, anchor='mm')
    for p, q, s in ((back(-13, 27), (2990, 1090), '10  Relief valve'), (back(-21, 22), (3000, 1190), '11  Striker'), (plan(4, -20), (1660, 200), '12  Valve chest'), (plan(40, -17.5), (1190, 200), '13  Sight glass')):
        d.line([p, q], fill=INK, width=2); d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=INK); text((q[0] + 12, q[1]), s, anchor='lm')
    # --- The shot ----------------------------------------------------------------------
    gx, gy, gw, gh = 2560, 330, 1120, 480
    text((gx, gy - 70), 'One shot, computed', 44, anchor='lm')
    d.line([(gx, gy), (gx, gy + gh), (gx + gw, gy + gh)], fill=INK, width=3); te = rows[-1][0]
    P = lambda t, q: (gx + gw * t / te, gy + gh * (1 - q))
    k = rows[::max(1, len(rows) // 400)]
    d.line([P(r[0], r[3] / 7e6) for r in k], fill=(120, 214, 200), width=7); d.line([P(r[0], r[2] / 200) for r in k], fill=DIM, width=7)
    text(P(te * .30, .90), 'chamber pressure', 32, (120, 214, 200)); text((P(te * .72, .52)[0] + 60, P(0, .52)[1]), 'shot speed', 32, DIM, 'lm')
    text((gx + gw, gy + gh + 34), f'{te * 1000:.1f} ms', 32, anchor='rm'); text((gx, gy + gh + 34), '0', 32)
    text((gx - 14, P(0, 60 / 70)[1]), '60 bar', 30, (120, 214, 200), 'rm')
    rowsb = [('Boiler', f'{g.boiler * 1e6:.0f} ml, 60 bar, {g.heat:.0f} °C'), ('Muzzle', f"{shot['speed']:.0f} m/s, {shot['energy']:.0f} J, {g.shot * 1000:.1f} g ball"),
             ('Recoil', f"barrel slides {kick['travel'] * 1000:.1f} mm of {g.stroke * 1000:.0f}"), ('Water', f"{shot['water'] * 1000:.2f} g a shot"),
             ('Ready again', f"{shot['ready'] * 1000:.0f} ms with the reed ringing"), ('Glass', f"{int(g.ampoule // (shot['refill'] + shot['link']))} shots an ampoule, 10 a wing")]
    for i, (a, b) in enumerate(rowsb): text((3150, 1560 + 62 * i), a, 34, DIM, 'rm'); text((3180, 1560 + 62 * i), b, 34, anchor='lm')
    # --- Title block ------------------------------------------------------------------
    d.rectangle([2960, 2360, W - 60, H - 60], outline=INK, width=4, fill=BLUE)
    text((3010, 2440), 'STARLING', 92, anchor='lm'); text((3012, 2530), 'Steam pistol, with a tuned reed', 40, anchor='lm'); text((3012, 2592), 'Torrid armoury, sheet 1. Millimetres.', 32, (160, 190, 206), 'lm')
    for s, x, yy in (('From above', X0 + 6, 180), ('Left side', X0 + 6, Y0 - 24), ('Shooter’s end', 2440, Y0 - 24)): text((x, yy), s, 34, (160, 190, 206), 'lm')
    im.save(os.path.join(out, 'Starling_Blueprint.png'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); a = p.parse_args(); os.makedirs(a.out, exist_ok=True); sheet(a.out)
