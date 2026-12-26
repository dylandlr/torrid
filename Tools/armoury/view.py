"""The first-person view of a held gun: arms solved to the grip, recoil, aim and the hand side of the reload.

This is the reference for Source/Torrid/SteamPistol.cpp, which does the same sums in Unreal axes. All transforms are
4x4 moves of the hands rig away from its bind, in eye space and centimetres: +Y ahead, +X right, +Z up.

    python Tools/armoury/view.py table --dir OUT/grip                writes Source/Torrid/SteamGrip.inl and Docs/Armoury/Source/lacquer_grip.json
    python Tools/armoury/view.py stills --dir OUT/grip --gun OUT/BlackLacquer_Baked.blend --hands Art/Rill/Ember/Hands.blend
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from grip import Hand, POP, SIZE, opened, turn
import grip

HOLD = dict(at=(8.2, 30.5, -8.6), pitch=1.0, yaw=2.2, roll=5.0)           # chamber place and attitude in the eye's frame. dyl marked this angle as correct on 23 Dec 2026: do not turn it
LEAN = dict(at=(4.0, 35.0, -3.0), pitch=20.0, yaw=38.0, roll=14.0)         # brought to the middle and turned to show the clip
ROTARY = dict(at=(10.0, 46.5, -7.2), pitch=2.5, yaw=8.0, roll=3.0), dict(at=(9.0, 47.0, -7.0), pitch=5.0, yaw=20.0, roll=6.0)      # the Capstan's, from the big gear


# How the left hand comes to the Capstan's hopper: up from below, then in from the left with the fingers open. SteamGun::Rotary has the same.
FROM, SIDE, OPENINGS = np.array((-14.0, 1, -20)), np.array((-8.0, 6, 1)), 3


def ease(t, a, b): k = min(1, max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k)


def mat(r=np.eye(3), t=(0, 0, 0)): m = np.eye(4); m[:3, :3] = r; m[:3, 3] = t; return m
def place(h): return mat(turn((0, 0, 1), h['yaw']) @ turn((1, 0, 0), h['pitch']) @ turn((0, 1, 0), h['roll']), h['at'])


def frame(along, up):
    a = along / np.linalg.norm(along); n = np.cross(a, up); n /= np.linalg.norm(n); return np.c_[a, n, np.cross(n, a)]


# The player's shoulders and arms, from Source/Torrid/ViewTorso.h: joints beside, behind and below the eye, and what a wrist can do.
BESIDE, BEHIND, BELOW, FOLD, SIDEWAYS = 19.0, 9.4, 23.0, 40.0, 25.0
ELBOW_LEFT, SPARE, SHRUG = -45.0, .50, 7.0                      # degrees, share, cm: as in SteamGun
ELBOWS = dict(lacquer=(145.0, 80.0), capstan=(105.0, 100.0))   # degrees the right elbow is lifted while aiming and while reloading. SteamGun::FGun has the same


def strain(fore, along, palm):
    """What the bend between forearm and hand asks of the wrist, as a share of what it can do."""
    p, q = fore @ palm, fore @ np.cross(along, palm); s = np.hypot(p, q)
    return 0. if s < 1e-9 else float(np.degrees(np.arctan2(s, fore @ along)) / s * np.hypot(p / FOLD, q / SIDEWAYS))


def arm(rest, hand, side, elbow, spare=True):
    """Two bones reach the wrist from the shoulder joint on the player's torso, with the elbow lifted out to the side by a
    set angle. Where that bends the wrist by more than SPARE of what it can do, the forearm swings towards the hand and the shoulder gives, by SHRUG at the most."""
    p = lambda b: rest[b + side][:3, 3]; S, E, W = p('upperarm'), p('lowerarm'), p('hand'); out = 1 if side == '.R' else -1; unit = lambda v: v / np.linalg.norm(v)
    w = (hand @ np.r_[W, 1])[:3]; a, b = np.linalg.norm(E - S), np.linalg.norm(W - E)
    s = np.array((BESIDE * out, -BEHIND + 3 * np.tanh(.12 * (w[1] - 27) / 3), -BELOW + 1.25 + 1.25 * np.tanh((w[2] + 4) / 9))); d = w - s; r = np.linalg.norm(d)
    if r > (a + b) * .985: s = s + d / r * (r - (a + b) * .985); d = w - s; r = np.linalg.norm(d)
    r = max(r, abs(a - b) + .5); d = unit(d); c = (a * a + r * r - b * b) / (2 * a * r); down = unit(np.array((0, 0, -1.)) + d * d[2]); t = np.radians(elbow)
    e = s + d * a * c + (down * np.cos(t) + np.cross(down, d) * np.sin(t)) * a * max(0, 1 - c * c) ** .5
    bone0 = unit(W - E); R = hand[:3, :3]; along, palm, free, pulled = R @ bone0, R @ unit(np.array((0, 0, 1.)) - bone0 * bone0[2]), unit(w - e), s
    if spare and strain(free, along, palm) > SPARE:
        low, high = 0., 1.
        for _ in range(24):
            k = (low + high) / 2; f = unit(free * (1 - k) + along * k); at = w - f * b
            if np.linalg.norm(at + unit(pulled - at) * a - pulled) > SHRUG or strain(f, along, palm) < SPARE: high = k
            else: low = k
        e = w - unit(free * (1 - low) + along * low) * b; s = e + unit(pulled - e) * a
    hinge0 = np.cross(E - S, W - E); hinge0 /= np.linalg.norm(hinge0); hinge = np.cross(e - s, w - e); hinge /= np.linalg.norm(hinge)
    def bone(p0, p1, q0, q1): R = frame(q1 - q0, hinge) @ frame(p1 - p0, hinge0).T; return mat(R, q0 - R @ p0)
    upper, fore = bone(S, E, s, e), bone(E, W, e, w); axis = (w - e) / np.linalg.norm(w - e); D = hand[:3, :3] @ fore[:3, :3].T
    # Twist of the wrist about the forearm, shared out along it.
    v = np.array((D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1])); twist = 2 * np.degrees(np.arctan2(v @ axis, 2 * (1 + np.trace(D)) ** .5 * (1 + np.trace(D)) ** .5 / 2 + 1e-9))
    own = np.clip(.3 * twist, -45, 45)                          # the forearm's own part of the roll, then .32 and .64 of the rest
    def rolled(k): R = turn(axis, own + (twist - own) * k); return mat(R, e - R @ e) @ fore
    return {'clavicle': mat(t=s - S), 'upperarm': upper, 'lowerarm': rolled(.0), 'twist_01': rolled(.32), 'twist_02': rolled(.64), 'hand': hand}


class Pose:
    def __init__(self, folder, item='lacquer'):
        self.item = item; d = np.load(os.path.join(folder, 'hand.npz')); self.rest = {str(n): m for n, m in zip(d['bones'], d['rest'])}; self.hands = {}
        for key, side, name in (('grip', '.R', 'fit'), ('press', '.R', 'press'), ('pinch', '.L', 'pinch')):
            h = Hand(d, side, 40); x = np.load(os.path.join(folder, name + '.npz'))['x']; R = h.wrist(x); self.hands[key] = (mat(R, x[3:6] - R @ h.pivot), h.deltas(x[6:]))
        self.open = [h.deltas(opened(x, k / OPENINGS)[6:]) for k in range(OPENINGS + 1)]                       # the loop ends on the left hand
    def side(self, key, gun, side, elbow):
        wrist, fingers = self.hands[key]; hand = gun @ wrist; out = {k + side: v for k, v in arm(self.rest, hand, side, elbow).items()}; out.update({n: hand @ m for n, m in fingers.items()}); return out
    def reaching(self, gun, on):
        """The Capstan's left hand part way: 0 away, 1 on the hopper."""
        wrist = self.hands['pinch'][0]; hand = gun @ wrist; hand[:3, 3] += FROM * (1 - ease(on, 0, .7)) + SIDE * (1 - ease(on, .3, 1)); f = (1 - ease(on, .5, 1)) * OPENINGS; i = min(OPENINGS - 1, int(f)); f -= i
        out = {k + '.L': v for k, v in arm(self.rest, hand, '.L', ELBOW_LEFT).items()}
        # Each bone turns about its own joint. Blending the whole moves instead pulls the fingers apart.
        A, B, up, done = self.open[i], self.open[i + 1], np.eye(4), None
        for n in A:
            if n.startswith('hand'): continue
            if n.startswith('meta') or n.startswith('thumb_01'): up, done = np.eye(4), None
            local = lambda D: D[n][:3, :3] if done is None else D[done][:3, :3].T @ D[n][:3, :3]
            qa, qb = quat(local(A)), quat(local(B)); R = rotation(qa * (1 - f) + qb * f * (1 if qa @ qb >= 0 else -1)); p = self.rest[n][:3, 3]; up = up @ mat(R, p - R @ p); done = n; out[n] = hand @ up
        return out
    def bones(self, gun, trigger=0, clip=None, on=1):
        a = self.side('press' if trigger > .5 else 'grip', gun, '.R', ELBOWS[self.item][clip is not None])
        if clip is not None:
            if self.item == 'lacquer' and clip[0, 3] > POP[0]: clip = mat(t=POP)                         # the latch draws the clip home out of the fingers
            a.update(self.side('pinch', gun @ clip, '.L', ELBOW_LEFT) if on >= 1 else self.reaching(gun, on))
        return a


def quat(R):
    from scipy.spatial.transform import Rotation; q = Rotation.from_matrix(R).as_quat(); return q * (1 if q[3] >= 0 else -1)


def rotation(q):
    from scipy.spatial.transform import Rotation; return Rotation.from_quat(q).as_matrix()


def table(folder, item='lacquer'):
    """The grips as numbers for the game. Same axes and units as above; SteamPistol.h converts."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); pose = Pose(folder, item); row = lambda m: '{{%s},{%s}}' % (','.join(f'{v:.6g}' for v in quat(m[:3, :3])), ','.join(f'{v:.5g}' for v in m[:3, 3]))
    fits = {n: [round(float(v), 5) for v in np.load(os.path.join(folder, n + '.npz'))['x']] for n in ('fit', 'press', 'pinch')}
    json.dump(dict(note='grip.py: wrist turn in degrees (3), wrist place in the gun frame in cm (3), joint angles in degrees', **fits), open(os.path.join(root, f'Docs/Armoury/Source/{item}_grip.json'), 'w'), indent=1)
    out = ['// Written by Tools/armoury/view.py table. Do not edit: refit with grip.py and write it again.', '// {turn x,y,z,w},{move x,y,z} in cm. X right, Y ahead, Z up. Hand: bind to gun frame. Fingers: away from bind, in the hand.']
    for side in ('_R', '_L'): out.append('static const V Bind%s[]={%s}; // shoulder, elbow, wrist' % (side, ','.join('{%s}' % ','.join(f'{v:.5g}' for v in pose.rest[b + side.replace('_', '.')][:3, 3]) for b in ('upperarm', 'lowerarm', 'hand'))))
    names = [n for n in pose.hands['grip'][1] if not n.startswith('hand')]; out.append('static const char* const Fingers[]={%s};' % ','.join('"%s"' % n[:-2] for n in names))
    for key, tag in (('grip', 'Grip'), ('press', 'Press'), ('pinch', 'Pinch')):
        wrist, D = pose.hands[key]; side = '.L' if key == 'pinch' else '.R'; out.append(f'static const M {tag}Hand={row(wrist)};'); out.append(f'static const M {tag}Fingers[]={{'); out += ['    %s,' % row(D[n[:-2] + side]) for n in names]; out.append('};')
    if item == 'capstan':
        out.append(f'static const M OpenFingers[{OPENINGS}][{len(names)}]={{ // the left hand let go by thirds')
        for D in pose.open[1:]: out.append('    {'); out += ['    %s,' % row(D[n[:-2] + '.L']) for n in names]; out.append('    },')
        out.append('};')
        out.append('static const V Joints_L[]={%s}; // where each finger bone turns, at bind' % ','.join('{%s}' % ','.join(f'{v:.5g}' for v in pose.rest[n[:-2] + '.L'][:3, 3]) for n in names))
    open(os.path.join(root, 'Source/Torrid', 'SteamGrip.inl' if item == 'lacquer' else 'CapstanGrip.inl'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def stills(folder, gunfile, handfile, out, samples, names, item='lacquer'):
    import bpy
    from mathutils import Matrix, Vector
    pose = Pose(folder, item); bpy.ops.wm.open_mainfile(filepath=handfile, use_scripts=False, load_ui=False); sc = bpy.context.scene; rig = bpy.data.objects['Armature']; rig.animation_data_clear()
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o.name.startswith('Prop') or o.name == 'SK_Rigger_Hands' or o.name == 'SK_Rigger_Cuffs' and 'SK_Tessera' in bpy.data.objects: bpy.data.objects.remove(o)
    with bpy.data.libraries.load(gunfile) as (src, dst): dst.objects = [n for n in src.objects if n.endswith(('BlackLacquer', 'Capstan'))]; dst.actions = list(src.actions)
    gun = bpy.data.objects.new('gun', None); sc.collection.objects.link(gun); body = None
    for o in dst.objects:
        sc.collection.objects.link(o)
        if o.type == 'ARMATURE': body = o; o.parent = gun
    turned = np.array(((0, -100, 0, 0), (100, 0, 0, 0), (0, 0, 100, 0), (0, 0, 0, 1.0))); turned[:3] *= SIZE[item]
    for o in bpy.data.objects:
        o.hide_render = False
        for c in o.constraints: c.mute = True
    for b in rig.pose.bones:
        for c in b.constraints: c.mute = True
    cloth = bpy.data.materials.new('Cloth'); b = cloth.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.030, .036, .042, 1); b.inputs['Roughness'].default_value = .85      # stand-in: the game dresses the cuffs
    for s in bpy.data.objects['SK_Rigger_Cuffs' if 'SK_Rigger_Cuffs' in bpy.data.objects else 'SK_Tessera'].material_slots: s.link = 'OBJECT'; s.material = cloth
    c = bpy.data.cameras.new('v'); c.sensor_width = 36; c.lens = 18 / np.tan(np.radians(76 / 2)); c.clip_start = 1; c.clip_end = 5000; cam = bpy.data.objects.new('v', c); cam.rotation_euler = (np.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
    w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .19, .23, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    for at, power, size, rgb in (((-90, 30, 110), 6.0e5, 90, (1, .86, .66)), ((120, 90, 40), 2.4e5, 60, (.45, .75, 1)), ((10, -60, 60), 1.2e5, 80, (1, .95, .9))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.size = size; l.color = rgb; o = bpy.data.objects.new('l', l); o.location = at; o.rotation_euler = (Vector((8, 40, -10)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    sc.render.use_compositing = sc.render.use_sequencer = False; sc.render.image_settings.file_format = 'PNG'; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX'
    inv = np.linalg.inv(turned); act = {a.name: a for a in bpy.data.actions}; body.animation_data_create()
    def moved(name, when):
        """Play the gun's own clip and read where it carries the ampoule rail."""
        a = act[name]; body.animation_data.action = a
        if a.slots: body.animation_data.action_slot = a.slots[0]
        sc.frame_set(round(when * 60)); b = body.pose.bones['clip' if item == 'lacquer' else 'hopper']; return turned @ np.array(b.matrix @ b.bone.matrix_local.inverted()) @ inv
    shots = {'hold': (HOLD, 0, 'Idle', 0), 'kick': (dict(HOLD, at=(8.2, 28.4, -7.8), pitch=16.0), 1, 'Fire_2', .09), 'take': (LEAN, 0, 'Reload_6', .14), 'out': (LEAN, 0, 'Reload_6', .5), 'swap': (LEAN, 0, 'Reload_6', .95), 'back': (LEAN, 0, 'Reload_6', 1.3)}
    if item == 'capstan': H, L = ROTARY; shots = {'hold': (H, 0, 'Idle', 0), 'kick': (dict(H, at=(10.0, 46.0, -6.5), pitch=5.7), 1, 'Fire_2', .05), 'take': (L, 0, 'Reload_20', .10), 'out': (L, 0, 'Reload_20', .55), 'swap': (L, 0, 'Reload_20', 1.3), 'back': (L, 0, 'Reload_20', 1.75)}
    for name in names.split(','):
        h, trig, play, when = shots[name]; clip = moved(play, when); clip = clip if play.startswith('Reload') else None; G = place(h); gun.matrix_world = Matrix(G @ turned); bones = pose.bones(G, trig, clip)
        for b in rig.data.bones:
            side = b.name[-2:]
            if b.name in bones: m = bones[b.name]
            elif side == '.L' and clip is None: m = mat(t=(0, -300, -300))
            else: continue
            rig.pose.bones[b.name].matrix = Matrix(m @ pose.rest[b.name]); bpy.context.view_layer.update()
        flex = bpy.data.objects.get('SK_ThenarFlex')
        for side in ('.R', '.L') if flex else ():                      # the rebuilt hand's joint and fist shapes
            if 'hand' + side not in bones: continue
            hand = Hand(np.load(os.path.join(folder, 'hand.npz')), side, 50); D = {n: np.linalg.inv(bones['hand' + side]) @ bones[n] for n in hand.names}
            for k, v in hand.shares(D).items():
                if (key := flex.data.shape_keys.key_blocks.get(k + side.replace('.', '_'))): key.value = min(v, key.slider_max)
        sc.render.filepath = os.path.join(out, f'view_{name}.png'); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('what', choices=('stills', 'table')); p.add_argument('--dir', required=True); p.add_argument('--gun'); p.add_argument('--hands'); p.add_argument('--samples', type=int, default=20); p.add_argument('--only', default='hold,kick,take,out,swap,back'); p.add_argument('--item', default='lacquer', choices=tuple(grip.GUNS)); a = p.parse_args()
    table(a.dir, a.item) if a.what == 'table' else stills(a.dir, a.gun, a.hands, a.dir, a.samples, a.only, a.item)
