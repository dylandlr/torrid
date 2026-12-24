"""Render the street people from their packed game geometry, in the game's own walk.

  python -B Tools/winder_view.py PACKET OUT.png --who 5 --yaw 200 [--phase .1] [--prefix Win]

The pose is the steady walk from PoseCitizens in Source/Torrid/Citizens.cpp, on a
straight pavement. Vertex colour, roughness, metal and glow come from the packet.
The fine surface grain is Blender's own, so this is a preview of shape and colour,
not a picture of the game.
"""
import argparse, math, struct, sys, zlib
from pathlib import Path
import bpy, numpy as np

SWAP = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1.]])     # Unreal X,Y <-> Blender Y,X
NARROW = (1, 2, 5, 7, 8, 11, 13, 14, 16, 19, 21)
HEAVY = (1, 2, 4, 8, 10, 11, 12, 13, 16, 17)
STEPS_PER_TURN = 60                                     # one tooth of the great wheel a step


def smooth(a, b, x):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


def rot(pitch=0., yaw=0., roll=0.):
    """FRotator as a column matrix in Unreal's axes."""
    p, y, r = (math.radians(v) for v in (pitch, yaw, roll))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    return np.array([[cp*cy, cp*sy, sp],
                     [sr*sp*cy-cr*sy, sr*sp*sy+cr*cy, -sr*cp],
                     [-(cr*sp*cy+sr*sy), cy*sr-cr*sp*sy, cr*cp]]).T


def between(a, b):
    a, b = a/np.linalg.norm(a), b/np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3)+k+k@k/(1+c)


def foot(phase, stride, pace, side):
    u = min(1., max(0., (phase-.59)/.41))
    blend = u*u*u*(10+u*(-15+6*u))
    lift = math.sin(math.pi*u)**2
    at = np.array([(.258-phase)*stride+stride*blend, side*(8.29+1.91*lift),
                   pace*lift*(8.02+1.18*math.sin(2*math.pi*u))])
    heel = 1-smooth(0, .115, phase)+smooth(.59, 1, u)
    push = smooth(.406, .598, phase)*(1-smooth(.04, .604, u))
    pitch = pace*(12.2*heel-29.2*push)
    toe = pace*(12.2*heel-13.5*push*smooth(0, .439, u))
    head = side*5.7
    end = np.array([12. if pitch < 0 else -6.64, 0, -7.7])
    at[2] += 7.71
    shoe = rot(pitch, head)
    return at+rot(0, head)@end-shoe@end, shoe, rot(toe, head)


def pose(i, phase, now=3., turns=0.):
    """Part name to (matrix, offset), in Unreal centimetres."""
    out = {}
    put = lambda k, v, m, s=(1, 1, 1): out.__setitem__(k, (m@np.diag(s), v))
    pace, stride = 1., 112.5+1.46*(i % 4)
    width = .88+.018*(i % 3) if i in NARROW else .96+.019*(i % 5)
    ph = 2*math.pi*phase
    swing, sway = math.cos(ph), math.sin(ph)
    breath = math.sin(now*(1.633+.097*(i % 5))+.17*math.sin(.92*now))
    shift = math.sin(ph-.211)
    lateral = np.array([1.963*swing, 8.16, -1.041*shift])
    root = np.array([.39*breath+.487*sway, 2.656*shift, 93.086-3.751*math.cos(ph-.143)**2])
    feet = {}
    for side in (-1, 1):
        feet[side] = foot(phase if side > 0 else (phase+.5) % 1, stride, pace, side)
        d = feet[side][0]-side*lateral
        reach = 86.11**2-((d-root)[:2]**2).sum()
        over = root[2]-(d[2]+math.sqrt(max(0, reach)))
        root[2] -= .5*(over+math.sqrt(over*over+.18))
    torso = rot(-2.35+.67*breath, 6.34*swing+.93*sway+.83*breath, 2.12*shift)
    put('T', root, torso, (.97, width, 1))
    # The key rides the spine. Its arbor is the torso's own X axis.
    put('Key', root+torso@np.array([0, 0, 35.]), torso@rot(0, 0, 360*turns))
    neck = rot(-1.56+.731*breath, 5.14*math.sin(.81*now)+1.73*breath, -1.06*sway+.74*breath)
    pivot = root+torso@np.array([0, 0, 57+.27*breath])
    put('H', pivot, neck)
    put('E', pivot+neck@np.array([0, 0, 11.54]), neck)
    lip = lambda k, z, h: put(k, pivot+neck@np.array([0, 0, 5.34+z]), neck, (1, 1, h))
    lip('M', 0, .139); lip('U', 0, 1); lip('J', -.24, 1); lip('Teeth', 0, .012)
    down = np.array([0, 0, -1.])
    for side, key in ((1, 'R'), (-1, 'L')):
        ankle, heel, toes = feet[side]
        hip = root+side*lateral
        line = ankle-hip
        n = np.linalg.norm(line); axis = line/n
        proj = (43.5**2-42.8**2+n*n)/(2*n)
        bow = math.sqrt(max(0, 43.5**2-proj**2))
        bend = np.array([1, side*.095, 0]); bend -= axis*(bend@axis); bend /= np.linalg.norm(bend)
        knee = hip+axis*proj+bend*bow
        size = (.995, .965+.035*width, 1)
        put(key+'U', hip, between(down, knee-hip), size)
        put(key+'L', knee, between(down, ankle-knee), size)
        put(key+'A', ankle, heel)
        put(key+'Toe', ankle+heel@np.array([12, 0, -7.7]), toes)
        carry = side > 0
        beat = lambda lag: .057*smooth(-.39, .89, math.sin(1.61*(now-lag)+side*1.91+.43*math.sin(.73*(now-lag))))
        a, b, c = beat(0), beat(.149), beat(.247)
        weight = (1. if i in HEAVY else .39) if carry else 0
        follow, drift = math.cos(ph-.39), math.sin(ph-.52)
        shoulder = root+torso@np.array([.59+a*.83-.53*side*swing, side*width*17.15,
                                        44.52+.43*breath+1.81*a-.91*weight+.513*side*shift])
        pitch = -3.84-(10.41-4.73*weight)*follow if carry else -7.63-16.31*side*follow+1.78*breath+a*20.2
        roll = -11.48-1.83*weight+1.17*drift if carry else -side*(7.36+a*5.72)
        upper = torso@rot(pitch, 0, roll)
        elbow = shoulder+upper@(29.5*down)
        fore = upper@rot(12.2+1.73*drift if carry else 15.12+3.74*side*drift+b*55.63,
                         -4.1 if carry else 10+b*24, side*5.68)
        wrist = elbow+fore@(26.5*down)
        hand = rot(-(4.76-1.14*weight)*follow, 2.18*breath+1.87*drift, -3.7+2.53*drift) if carry else \
            fore@rot(-2.2+2.51*breath+c*8.3, side*(8+c*33), side*(3.21+c*9.4))
        arm = (.939, .912, 1) if i in NARROW else (1, 1, 1)
        for k, v, m in ((key+'B', shoulder, upper), (key+'F', elbow, fore), (key+'W', wrist, hand), (key+'D', wrist, hand)):
            put(k, v, m, arm)
        if carry: put('Job', wrist, hand, arm)
        out[key+'curl'] = 35+.42*breath if carry else min(28, max(3, 17.8+2.82*side*drift+2.91*breath-11.52*c))
    return out


def curl_hand(v, side, cup):
    """PoseHand: three hinges a finger, blended across each joint."""
    rest, p = v.copy(), v.copy()
    hinge = lambda c, s=0.: axis(0, -side*c)@axis(1, -s)
    rig = {}
    for k, (z, n) in enumerate(((8.52, 7.42), (8.74, 8.16), (8.46, 7.53), (7.89, 5.81))):
        kn = (.79+.147*k)*cup
        rig[k] = [(np.array([2.85-1.9*k, 0, -z-n*e]), hinge(kn*f, (1.33-k)*1.53 if j == 0 else 0))
                  for j, (e, f) in enumerate(((0, 1), (.467, 1.26), (.78, .68)))]
    rig[4] = [(np.array([1.84, -1.21*side, -2.92]), axis(2, -side*(9+cup*.75))@hinge(6+cup*.27)),
              (np.array([4.94, -2.38*side, -6.1]), hinge(cup*.46, -10-cup*.32)),
              (np.array([5.83, -2.85*side, -8.42]), hinge(cup*.37, -cup*.54))]
    lane = np.clip(np.rint((2.85-rest[:, 0])/1.9), 0, 3).astype(int)
    lane[(rest[:, 2] > -7) | (rest[:, 0] > 3.81) | (abs(rest[:, 1]) > 1.05)] = 4
    for k, bones in rig.items():
        at = lane == k
        for c, m in reversed(bones):
            t = np.clip((c[2]-rest[at, 2]+.51)/1.12, 0, 1); w = (t*t*(3-2*t))[:, None]
            p[at] += w*((p[at]-c)@m.T+c-p[at])
    return p


def axis(k, deg):
    """Right-hand rotation matrix about axis k, as FQuat(axis, angle) turns it."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    a, b = [(1, 2), (2, 0), (0, 1)][k]
    m = np.eye(3); m[a, a] = m[b, b] = c; m[a, b] = -s; m[b, a] = s
    return m


def read(path, prefix, who):
    want = {f'{prefix}{i}': i for i in who}
    with open(path, 'rb') as f:
        _, parts = struct.unpack('<4si', f.read(8))
        for _ in range(parts):
            name, style, *_, n, packed = struct.unpack('<16si3fii', f.read(40))
            data = f.read(packed)
            name = name.decode().rstrip('\0')
            if not name.startswith(prefix): continue
            k = len(prefix)
            while k < len(name) and name[k].isdigit(): k += 1
            if name[:k] in want:
                yield want[name[:k]], name[k:], style, np.frombuffer(zlib.decompress(data), '<f4').reshape(-1, 18)


def surface(style):
    """One Blender material a game shader family. Grain stands in for the game's texture."""
    mat = bpy.data.materials.new(f'Style{style}'); mat.use_nodes = True
    t = mat.node_tree; n, l = t.nodes, t.links
    shade = n['Principled BSDF']
    col, srf = n.new('ShaderNodeAttribute'), n.new('ShaderNodeAttribute')
    col.attribute_name, srf.attribute_name = 'Tint', 'Surface'
    sep = n.new('ShaderNodeSeparateColor'); l.new(srf.outputs['Color'], sep.inputs[0])
    where = n.new('ShaderNodeAttribute'); where.attribute_name = 'Rest'
    def noise(scale, detail=6.):
        q = n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail
        l.new(where.outputs['Vector'], q.inputs['Vector']); return q.outputs['Fac']
    def remap(x, a, b, c, d):
        q = n.new('ShaderNodeMapRange')
        for k, v in enumerate((a, b, c, d), 1): q.inputs[k].default_value = v
        l.new(x, q.inputs[0]); return q.outputs[0]
    cloth = style in (5, 8)
    grain = noise(3.5 if cloth else .5)
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    l.new(col.outputs['Color'], mix.inputs['A'])
    l.new(remap(grain, .3, .7, .62 if style != 2 else .84, 1.12), mix.inputs['B'])
    l.new(mix.outputs['Result'], shade.inputs['Base Color'])
    add = n.new('ShaderNodeMath'); add.use_clamp = True
    l.new(sep.outputs[0], add.inputs[0]); l.new(remap(noise(.9), .3, .7, -.08, .2), add.inputs[1])
    l.new(add.outputs[0], shade.inputs['Roughness'])
    l.new(sep.outputs[1], shade.inputs['Metallic'])
    l.new(col.outputs['Color'], shade.inputs['Emission Color']); l.new(sep.outputs[2], shade.inputs['Emission Strength'])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .35 if cloth else .1
    bump.inputs['Distance'].default_value = .002
    l.new(noise(6 if cloth else 1.6), bump.inputs['Height']); l.new(bump.outputs['Normal'], shade.inputs['Normal'])
    if style == 2: shade.inputs['Coat Weight'].default_value = .35
    return mat


def stand(packet, prefix, i, at=(0, 0), yaw=0., phase=.1, turns=.07, mats={}, now=3., cache={}):
    """Build one posed resident. Returns the objects."""
    key = (packet, prefix, i)
    if key not in cache: cache[key] = list(read(packet, prefix, [i]))
    p = pose(i, phase, now, turns)
    world = rot(0, yaw)
    made = []
    for _, part, style, v in cache[key]:
        if part not in p: continue
        m, o = p[part]
        pts = v[:, :3].astype(float)
        if part in ('RD', 'LD'): pts = curl_hand(pts, 1 if part[0] == 'R' else -1, p[part[0]+'curl'])
        pts = (pts@m.T+o)@world.T
        nrm = (v[:, 3:6]@np.linalg.inv(m))@world.T
        nrm /= np.maximum(1e-9, np.linalg.norm(nrm, axis=1))[:, None]
        pts, nrm = pts@SWAP*.01+np.array([*at, 0]), nrm@SWAP
        order = np.arange(len(pts)).reshape(-1, 3)
        mesh = bpy.data.meshes.new(f'{i}{part}')
        mesh.from_pydata(pts.tolist(), [], order.tolist())
        for name, rows in (('Tint', v[:, 14:17]), ('Surface', v[:, 11:14])):
            a = mesh.attributes.new(name, 'FLOAT_COLOR', 'POINT')
            a.data.foreach_set('color', np.c_[rows, np.ones(len(rows))].astype('f').ravel())
        a = mesh.attributes.new('Rest', 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', v[:, :3].astype('f').ravel())
        mesh.polygons.foreach_set('use_smooth', np.ones(len(order), bool))
        mesh.normals_split_custom_set_from_vertices(nrm.tolist())
        if style not in mats: mats[style] = surface(style)
        mesh.materials.append(mats[style])
        ob = bpy.data.objects.new(mesh.name, mesh); bpy.context.collection.objects.link(ob)
        made.append(ob)
    return made


def studio(size, samples, look, eye, lens, ground=True):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 5; s.render.threads_mode = 'AUTO'
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('Dusk'); w.use_nodes = True; s.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (.20, .27, .36, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .55
    from mathutils import Vector
    def lamp(at, power, colour, r):
        d = bpy.data.lights.new('Lamp', 'AREA'); d.energy, d.color, d.size = power, colour, r
        o = bpy.data.objects.new('Lamp', d); o.location = Vector(look)+Vector(at)
        o.rotation_euler = (-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)
    f = Vector(eye)-Vector(look); f.z = 0; f.normalize(); r = Vector((-f.y, f.x, 0))
    lamp(f*2.6+r*2.2+Vector((0, 0, 2.2)), 230, (1, .80, .58), 1.2)
    lamp(-f*2.4-r*1.8+Vector((0, 0, 2.4)), 260, (.55, .78, 1), .9)
    lamp(f*3.-r*2.6+Vector((0, 0, .6)), 45, (.85, .9, 1), 2.)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60)
        m = bpy.data.materials.new('Setts'); m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .042, .045, 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5
        bpy.context.object.data.materials.append(m)
    c = bpy.data.objects.new('Eye', bpy.data.cameras.new('Eye')); s.collection.objects.link(c); s.camera = c
    c.data.lens = lens; c.location = eye
    c.rotation_euler = (Vector(look)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('packet'); a.add_argument('out')
    a.add_argument('--prefix', default='Pil'); a.add_argument('--who', default='5')
    a.add_argument('--yaw', default='180', help='0 shows the back, 180 the face; a list repeats each person')
    a.add_argument('--phase', type=float, default=.1); a.add_argument('--gap', type=float, default=1.)
    a.add_argument('--size', default='900x1200'); a.add_argument('--samples', type=int, default=48)
    a.add_argument('--look', type=float, default=.92); a.add_argument('--span', type=float, default=2.05)
    a.add_argument('--rise', type=float, default=.04); a.add_argument('--turns', type=float, default=.07)
    a.add_argument('--film', default='', help='FROM:TO:FPS writes numbered frames, OUT as the folder; the key ticks a tooth a step')
    o = a.parse_args(sys.argv[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    who, yaws = [int(k) for k in o.who.split(',')], [float(k) for k in o.yaw.split(',')]
    n = len(who)*len(yaws)
    def cast(cycles=0., now=3.):
        made = []
        for k in range(n):
            i, y = who[k//len(yaws)], yaws[k % len(yaws)]
            walked = o.phase+.17*(k//len(yaws))+cycles
            steps = 2*cycles
            teeth = int(steps)+smooth(0, .12, steps % 1)
            made += stand(o.packet, o.prefix, i, ((k-(n-1)/2)*o.gap, 0), y, walked % 1, o.turns-teeth/STEPS_PER_TURN, now=now)
        return made
    size = [int(k) for k in o.size.split('x')]
    lens = 70.
    dist = o.span*lens/36*max(size)/size[1]
    studio(size, o.samples, (0, 0, o.look), (0, -dist, o.look+o.rise*dist), lens)
    render = bpy.context.scene.render
    if o.film:
        first, last, fps = (int(k) for k in o.film.split(':'))
        for f in range(first, last):
            made = cast(f/fps*118/113, 3+f/fps)       # a middling citizen: 1.18 m/s on a 1.13 m stride
            render.filepath = str(Path(o.out).resolve()/f'{f:04}.png')
            bpy.ops.render.render(write_still=True)
            for ob in made: bpy.data.meshes.remove(ob.data)
    else:
        cast()
        render.filepath = str(Path(o.out).resolve())
        bpy.ops.render.render(write_still=True)
