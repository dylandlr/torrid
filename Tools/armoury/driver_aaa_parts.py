"""What the climb adds to the Driver's shape, and the maps of its edges and corners that every surface layer reads."""
import bpy
import numpy as np
from math import pi, sin, cos, tau, radians, sqrt

from driver_form import *
from driver_care import *
import driver_form as R, driver_care as C


def stadium(a, b, h, n=16):
    """A slot with true half-round ends, from a to b outside to outside."""
    return [(b - h + h * sin(t), -h * cos(t)) for t in np.linspace(0, pi, n)] + [(a + h - h * sin(t), h * cos(t)) for t in np.linspace(0, pi, n)]


def gone(*starts):
    for o in list(bpy.data.objects):
        if any(o.name.rstrip('0123456789') == s for s in starts): bpy.data.objects.remove(o)


def windows():
    """Sight glasses with round ends, a deep bezel, a screw at each end, and a glass tube with a meniscus."""
    gone('Bezel', 'Enamel', 'StripeDry', 'StripeWet', 'Water', 'Lens'); ax, Rr, x0, x1 = R.AX, 21.25, -53.0, -18.0; a, b = x0 + 10.4, x1 - 9.4; was = R.made(); c = V((0, 0, ax)); mid = (a + b) / 2 + 2.2
    for i in range(7):
        t = tau * i / 7; out = V((0, sin(t), cos(t))); side = V((0, cos(t), -sin(t))); at = lambda h: c + out * (Rr + h)
        plate(f'Bezel{i}', stadium(a - .2, b + .2, 3.5), 2.6, 'Brass', at=at(-.1), v=side, bevel=.45, seg=3); cut(bpy.data.objects[f'Bezel{i}'], [plate('Cutter', stadium(a + 2.6, b - 2.6, 2.05), 3, 'Ink', at=at(1.9), v=side)], .22, 2, 40); R.own(f'Bezel{i}')
        plate(f'Enamel{i}', stadium(a + 2.4, b - 2.4, 2.1), .1, 'Backing', at=at(.46), v=side); plate(f'StripeDry{i}', [(mid, -.22), (b - 3.4, -.22), (b - 3.4, .22), (mid, .22)], .06, 'Stripe', at=at(.52), v=side)
        q = [(x, z) for x, z in stadium(a + 2.7, mid + 9, 1.75) if x < mid]; q.sort(key=lambda p: np.arctan2(p[1], p[0] - (a + mid) / 2)); m = [(mid - .45 * cos(k * pi / 2), 1.75 * k) for k in np.linspace(-1, 1, 11)]; low = sorted([p for p in q if p[1] < 0], key=lambda p: p[0]); high = sorted([p for p in q if p[1] >= 0], key=lambda p: -p[0])
        plate(f'Water{i}', low + m + high, .5, 'Water', at=at(.72), v=side)
        s = []
        for x in np.linspace(a + 2.65, b - 2.65, 26): u = min(1, abs(x - (a + b) / 2) / ((b - a) / 2 - 2.65)); L = (b - a) / 2 - 2.65; d = max(0, abs(x - (a + b) / 2) - (L - 2.0)); e = sqrt(max(.01, 1 - (d / 2.02) ** 2)); s.append((c + out * (Rr + .80) + V((x, 0, 0)), side, 2.0 * e, out, .62 * e, 2.0))
        R.B.loft(f'Lens{i}', s, 'Glass', n=32, smooth=80)
        for k, x in enumerate((a + 1.35, b - 1.35)): lathe(f'WinScrew{i}{"ab"[k]}', [(.9, .72), (1.28, .72), (1.42, .55), (1.44, 0)], 'Dusk', at=c + out * Rr + V((x, 0, 0)), axis=out, n=20); plate(f'WinSlot{i}{"ab"[k]}', [(-.66, -.11), (.66, -.11), (.66, .11), (-.66, .11)], .1, 'Ink', at=at(1.42) + V((x, 0, 0)), u=V((1, 0, 0)) * cos(i * 2.1 + k) + side * sin(i * 2.1 + k), v=side * cos(i * 2.1 + k) - V((1, 0, 0)) * sin(i * 2.1 + k))
    of('cylinder', was)


def fittings():
    """The screws and pins a maker needs to put it together, a number, and grip cuts on what the thumb moves."""
    R.flush('FrameScrew', (-96.0, 7.95, -40.0), (0, 1, 0), 2.0, turn=1.1); R.flush('LugScrew', (-5.5, 6.95, -17.5), (0, 1, 0), 1.7, turn=.3)
    C.letters('Serial', '0717', (-20.5, 8.02, -57.2), (-1, 0, 0), (0, 0, 1), 2.3, 'Ink', 'frame', .03, 1.2)


def unwrap():
    """Two sheets: what tips down with the barrel, and what stays in the hand. Even scale throughout, turned to waste little."""
    top = {'top', 'cylinder', 'charges'}; bpy.context.view_layer.update(); O = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in O: o['sheet'] = 0 if o.get('bone', 'frame') in top else 1
    for k in (0, 1):
        [o.select_set(o['sheet'] == k) for o in O]; S_ = [o for o in O if o['sheet'] == k]; bpy.context.view_layer.objects.active = S_[0]
        for o in S_:
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name='Atlas')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=radians(62), island_margin=.0, area_weight=0, correct_aspect=True, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=.0008, margin_method='FRACTION', shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    used = {}
    for k in (0, 1):
        a = u = 0
        for o in O:
            if o['sheet'] != k: continue
            m = o.data; uv = np.empty(len(m.loops) * 2); m.uv_layers[0].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2); m.calc_loop_triangles(); t = np.array([q.loops[:] for q in m.loop_triangles]); p = uv[t]; u += abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])).sum() / 2; a += sum(f.area for f in m.polygons)
        used[k] = (u, a * 1e4, 4096 * sqrt(u / (a * 1e4)))
    print('sheets: share used, cm2 of surface, pixels per cm at 4K', {k: tuple(round(float(x), 2) for x in v) for k, v in used.items()})


def geometry_maps(size=3072, samples=12):
    """Corner depth, outside edges at two widths, and the rounded normal, baked once for each shape."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_clear = False; O = [o for o in bpy.data.objects if o.type == 'MESH']; joined = []
    for k in (0, 1):                                             # one body for each sheet: baking part by part would load the scene 250 times
        copies = []
        for o in O:
            if o['sheet'] == k: q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); copies.append(q)
        [o.select_set(False) for o in bpy.data.objects]; [q.select_set(True) for q in copies]; bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); j = bpy.context.view_layer.objects.active; j.data.materials.clear(); j.data.polygons.foreach_set('material_index', [0] * len(j.data.polygons)); joined.append(j)
    for o in O: o.hide_render = True
    for kind in ('mask', 'normal'):
        for k in (0, 1):
            im = bpy.data.images.new(f'geo_{kind}_{k}', size, size, alpha=False, float_buffer=kind == 'normal'); im.colorspace_settings.name = 'Non-Color'; m = bpy.data.materials.new('Geo'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0]); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t
            def bev(r): v = nt.nodes.new('ShaderNodeBevel'); v.samples = 8; v.inputs['Radius'].default_value = r; return v.outputs[0]
            if kind == 'normal': x = nt.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY_ADD'; nt.links.new(bev(.00035), x.inputs[0]); x.inputs[1].default_value = x.inputs[2].default_value = (.5,) * 3; nt.links.new(x.outputs[0], e.inputs[0])
            else:
                c = nt.nodes.new('ShaderNodeCombineColor'); a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.samples = 4; a.inputs['Distance'].default_value = .0028; nt.links.new(a.outputs['AO'], c.inputs[0]); g_ = nt.nodes.new('ShaderNodeNewGeometry')
                for j, r in enumerate((.0009, .0022)): d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; nt.links.new(bev(r), d.inputs[0]); nt.links.new(g_.outputs['Normal'], d.inputs[1]); nt.links.new(d.outputs['Value'], c.inputs[1 + j])
                nt.links.new(c.outputs[0], e.inputs[0])
            j = joined[k]; j.data.materials.clear(); j.data.materials.append(m); [o.select_set(o == j) for o in bpy.data.objects]; bpy.context.view_layer.objects.active = j; bpy.ops.object.bake(type='EMIT'); im.pack(); im.use_fake_user = True
    for j in joined: bpy.data.objects.remove(j)
    for o in O: o.hide_render = False


def steam_line():
    """The steam's way in, where it can be seen: a hollow bolt through the hinge pin, a swivel ring round it, and a copper pipe to the front of the cylinder. The barrel tips on the same pin, so the pipe never has to bend."""
    gone('HingeScrew1', 'HingeScrew1Sink', 'HingeScrew1Slot'); [bpy.data.objects.remove(bpy.data.objects[n]) for n in ('HingeScrew1', 'HingeScrew1Sink', 'HingeScrew1Slot') if n in bpy.data.objects]
    h = V((-7.3, 0, -33.0)); z = -43.1; q = dict(axis=(0, 1, 0))
    lathe('Banjo', [(9.0, 4.4), (9.3, 4.9), (11.7, 4.9), (12.1, 4.5), (12.1, 0)], 'Brass', at=h, n=56, smooth=35, cap=False, **q)
    lathe('HollowBolt', [(12.0, 3.7), (12.3, 3.7), (12.3, 3.3), (14.0, 3.3), (14.4, 2.9), (14.4, 1.3), (13.2, 1.3), (13.2, 0)], 'Polished', at=h, n=6 * 12, flute=lambda d, t: cos(pi / 6) / cos((t % (pi / 3)) - pi / 6) if d > 12.3 else 1, smooth=25, cap=False, **q)
    a, b = V((-7.0, 10.6, -37.2)), V((-13.0, 9.6, z)); bend = [a, a + V((.1, 0, -1.6))] + [V((-9.9 + 3.1 * cos(t), 10.6 - .9 * (t / (pi / 2)), z + 3.1 - 3.1 * sin(t))) for t in np.linspace(.12, pi / 2, 12)] + [b + V((-1.2, 0, 0))]
    tube('SteamPipe', bend, 1.7, 'Copper', n=24, smooth=60); lathe('PipeNut', [(-2.6, 1.9), (-2.4, 2.5), (-.5, 2.5), (-.2, 2.1)], 'Brass', at=b + V((1.2, 0, 0)), axis=(1, 0, 0), n=6 * 8, flute=lambda d, t: cos(pi / 6) / cos((t % (pi / 3)) - pi / 6) * 1.06, smooth=25)
    lathe('PipeRing', [(-.6, 1.6), (-.4, 2.1), (.4, 2.1), (.6, 1.6)], 'Brass', at=a + V((.05, 0, -.7)), axis=(0, 0, 1), n=32, smooth=60)


def bead():
    """A brass bead let into the back of the foresight: the one bright point the eye should find."""
    o = bpy.data.objects['FrontSight']; bpy.context.view_layer.update(); top = max((o.matrix_world @ v.co).z for v in o.data.vertices) / R.MM - 1.35; i = o.matrix_world.inverted(); ok, p, n, _ = o.ray_cast(i @ (V((0, .02, top)) * R.MM), i.to_3x3() @ V((1, 0, 0)))
    if ok: lathe('Bead', [(-.4, .72), (.12, .72), (.32, .5), (.40, 0)], 'Brass', at=(o.matrix_world @ p) / R.MM, axis=(-1, 0, .25), n=28, smooth=60)


def back():
    """What the player sees most: a curved cover behind the hammer instead of an open slot, and the screw that holds the strap."""
    c = R.W(1072, 236); ring = lambda r, ts: [(c[0] + r * cos(radians(t)), c[1] + r * sin(radians(t))) for t in ts]
    plate('LockCover', ring(11.6, range(192, 262, 5)) + ring(9.7, range(257, 187, -5)), 7.3, 'Steel', bevel=.3)
    for k in range(4): a = radians(203 + 6 * k); u = V((cos(a), 0, sin(a))); p = V((c[0], 0, c[1])) + u * 11.6; bar(f'LockRib{k}', p - V((0, 2.6, 0)), p + V((0, 2.6, 0)), .34, 'Steel')
    o = bpy.data.objects['Frame']; bpy.context.view_layer.update(); i = o.matrix_world.inverted(); ok, p, n, _ = o.ray_cast(i @ (V((-160, 0, -45.0)) * R.MM), i.to_3x3() @ V((1, 0, 0)))
    if ok: n = (o.matrix_world.to_3x3() @ n).normalized(); R.flush('StrapScrew', (o.matrix_world @ p) / R.MM, tuple(n), 2.4, turn=.5)


def cylinder_cover():
    """The front of the steam cylinder as a maker closes one: a steel cover on five hex bolts, a gland where the pipe goes in, and a drain screw below."""
    c = V((-13.6, 8.8, -43.1)); lathe('Cover', [(-.4, 4.8), (-.3, 5.15), (.5, 5.15), (.8, 4.9), (.8, 0)], 'Steel', at=c, axis=(1, 0, 0), n=64, smooth=35, cap=False); hexes = lambda d, t: cos(pi / 6) / cos((t % (pi / 3)) - pi / 6)
    for k in range(6):
        t = tau * (k + .5) / 6; at = c + V((.8, 3.9 * cos(t), 3.9 * sin(t))); lathe(f'CoverBolt{k}', [(-.2, .85), (.55, .85), (.7, .7), (.7, 0)], 'Dusk', at=at, axis=(1, 0, 0), n=24, flute=hexes, smooth=25, cap=False)
    for k, x in enumerate((-27.6, -24.6)): lathe(f'CylBand{k}', [(-.5, 6.3), (-.35, 6.75), (.35, 6.75), (.5, 6.3)], 'Brass', at=(x, 8.8, -43.1), axis=(1, 0, 0), n=64, smooth=60, cap=False)


def crown():
    """The muzzle: a steel crown let into the brass, and two turned grooves behind it."""
    o = bpy.data.objects['Muzzle']; v = np.array([tuple(o.matrix_world @ q.co) for q in o.data.vertices]) / R.MM; x1, r = v[:, 0].max(), np.hypot(v[:, 1], v[:, 2]).max()
    lathe('Crown', [(-.6, 8.6), (.35, 8.6), (.55, 8.3), (.2, 6.6), (-.8, 6.0), (-2.4, 5.9)], 'Steel', at=(x1, 0, 0), axis=(1, 0, 0), n=96, smooth=30, cap=False)
    for k in (0, 1): lathe(f'MuzzleLine{k}', [(-.14, r - .05), (-.14, r + .03), (.14, r + .03), (.14, r - .05)], 'Ink', at=(x1 - 2.6 - 1.1 * k, 0, 0), axis=(1, 0, 0), n=96, cap=False)


def flutes():
    """Deep round-ended flutes between the chambers, as on any revolver: they say at a glance that this is a cylinder with seven chambers."""
    pockets = []                                                 # the sight glasses are let into the copper, so that they clear the engine as the cylinder turns
    for i in range(7): t = tau * i / 7; out = V((0, sin(t), cos(t))); pockets.append(plate('Cutter', stadium(-53.0 + 10.1, -18.0 - 9.1, 3.55), 4, 'Ink', at=V((0, 0, R.AX)) + out * (21.3 + 2), v=V((0, cos(t), -sin(t)))))
    cut(bpy.data.objects['Drum'], pockets); r = 6.0
    for i in range(7):
        t = tau * (i + .5) / 7; at = (0, 24.4 * sin(t), R.AX + 24.4 * cos(t)); q = [(-45.0 + r * (1 - cos(k)), r * sin(k)) for k in np.linspace(0, pi / 2, 10)] + [(-26.4 - r * (1 - cos(k)), r * sin(k)) for k in np.linspace(pi / 2, 0, 10)]
        q[0] = (q[0][0], 0); q[-1] = (q[-1][0], 0); lathe('Cutter', q, 'Ink', at=at, axis=(1, 0, 0), n=40); cut(bpy.data.objects['Drum'], [bpy.context.view_layer.objects.active], .35 if i == 6 else 0, 2, 32)
    d = bpy.data.objects['Drum'].data; m = bpy.data.materials['HotCopper']; d.materials.clear(); d.materials.append(m); d.polygons.foreach_set('material_index', [0] * len(d.polygons))


def barrel_flutes():
    """A long flute in each flat of the barrel's front half. They echo the cylinder's, save weight and shed heat."""
    b = bpy.data.objects['Barrel']; rr = 10.9; w = 2.3; n = 0      # the flats of the octagon stand 10.9 from the bore
    for s in (1, -1):
        for a in (-45, 0, 45):
            t = radians(a); h = rr + 1.1; at = (0, s * h * cos(t), h * sin(t)); q = [(42 + abs(a) * .1 + w * (1 - cos(j)), w * sin(j)) for j in np.linspace(0, pi / 2, 8)] + [(90 - w * (1 - cos(j)), w * sin(j)) for j in np.linspace(pi / 2, 0, 8)]
            q[0] = (q[0][0], 0); q[-1] = (q[-1][0], 0); n += 1; lathe('Cutter', q, 'Ink', at=at, axis=(1, 0, 0), n=28); cut(b, [bpy.context.view_layer.objects.active], .18 if n == 6 else 0, 2, 32)
    b['bone'] = 'top'; m = bpy.data.materials['BarrelSteel']; b.data.materials.clear(); b.data.materials.append(m); b.data.polygons.foreach_set('material_index', [0] * len(b.data.polygons))


def proof():
    """The proof line moves from the rib, where the cross cuts ate it, to the flat of the barrel."""
    bpy.data.objects.remove(bpy.data.objects['Proof']); v = bpy.data.objects['Barrel'].data.vertices; y = max(q.co.y for q in v if q.co.x * 1000 < 20 and abs(q.co.z) < .002) * 1000
    C.letters('Proof', 'PROVED AT VEY  58 BAR', (9.0, y + .02, .1), (-1, 0, 0), (0, 0, 1), 2.7, 'Ink', 'top', .05, 1.12)


def one_family():
    """Every screw the same dark, fire-blued steel."""
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'Screw' in o.name and o.data.materials and o.data.materials[0].name in ('Polished', 'Nitre'): o.data.materials[0] = bpy.data.materials['Dusk']
    bpy.data.objects['RodFlute'].data.materials[0] = bpy.data.materials['Blackened']


def add(): windows(); fittings(); steam_line(); bead(); back(); cylinder_cover(); crown(); flutes(); barrel_flutes(); proof(); one_family()
