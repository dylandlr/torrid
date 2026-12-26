"""Mara hauls the thaw cart over the real street of her route, in Blender. The frames come from Tools/thaw_cart/haul.cpp, which runs the
game's own ThawCart.h, HaulGround.h and HaulBody.h: python street.py FRAMES.bin OUTDIR --body SK_EX_Mara.fbx --blend ThawCart.blend
[--street haul_street.npz] [--shots NAME:FROM-TO,...] [--part 0/4]. Her clothes and the paving are in plain colours here."""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'human_motion')]
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import film, haul, model
CART = list(model.BONES); STOCKING = ((-10, 4.6), (0, 5.2), (6, 5.4), (12, 5.6), (18, 5.0), (24, 4.2), (29, 3.7), (34, 3.7)); ROW = 4 + 61 * 7 + 23 * 10 + 2
NAMES = ['root', 'body', 'axle', 'wheel_r', 'wheel_l', 'drum', 'arbor', 'crank', 'displacer', 'piston', 'rod_d', 'rod_p', 'lay', 'needle', 'legs', 'brake', 'lantern', 'tongs', 'flask', 'ice_0', 'ice_1', 'ice_2', 'ice_3']
# eye and aim from the cart's axle place, metres in the cart's frame (she is towards -Y); the eye slides over the shot
SHOTS = {'works': ((-1.05, 1.75, .62), (0, -.02, .43), 44, (0, .1, 0)), 'dogs': ((-1.55, -.95, .50), (0, -.05, .42), 50, (0, .1, 0)), 'wide': ((-3.5, -3.3, 1.5), (0, -.55, .82), 40, (.4, .5, 0)), 'side': ((-4.3, -.75, .95), (0, -.65, .85), 44, (0, 0, 0)), 'wheels': ((-1.75, -1.15, .34), (-.1, -.30, .36), 38, (0, .2, 0)),
         'hands': ((-1.25, -2.65, 1.62), (0, -1.40, 1.02), 46, (.1, .1, 0)), 'feet': ((-1.9, -2.2, .38), (0, -1.2, .38), 38, (0, .1, 0)), 'rear': ((1.6, 2.6, 1.35), (0, -.3, .75), 42, (0, 0, 0)), 'stand': ((-4.2, .6, 1.25), (0, 0, .6), 34, (0, 0, 0))}


def street(path):
    t = np.load(path)['tri']; v = np.stack([-(t[..., 1] - 2.47), -t[..., 0], t[..., 2]], -1)[:, ::-1].reshape(-1, 3)
    me = bpy.data.meshes.new('street'); me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist()); o = bpy.data.objects.new('street', me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(bpy.data.materials['ground']); bpy.data.objects['g'].hide_render = True


def stocking(side):
    """Her model has nothing between boot and skirt; the game hangs the same tube on each shin (CartWorks.inl). Along -Z from the knee, cm."""
    v = [(r * np.cos(q), r * np.sin(q), -z) for z, r in STOCKING for q in np.arange(14) * np.pi / 7]; n = len(STOCKING); f = [(i * 14 + j, i * 14 + (j + 1) % 14, (i + 1) * 14 + (j + 1) % 14, (i + 1) * 14 + j) for i in range(n - 1) for j in range(14)]
    me = bpy.data.meshes.new('stocking' + side); me.from_pydata((np.array(v) / 100).tolist(), [], f); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new(me.name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.030, .026, .026, 1); b.inputs['Roughness'].default_value = .9; me.materials.append(m); me.shade_smooth(); return o


def main():
    a = argparse.ArgumentParser(); a.add_argument('frames'); a.add_argument('out')
    for k, v in dict(body='', blend='', street=os.path.join(HERE, 'haul_street.npz'), shots='wide', part='0/1', size='960x540', samples=12).items():
        a.add_argument('--' + k, default=v, type=type(v))
    a = a.parse_args(); rows = np.fromfile(a.frames).reshape(-1, ROW); names = open(os.path.join(HERE, 'mara_bones.txt')).read().split()
    bpy.ops.wm.read_factory_settings(use_empty=True); s = film.scene([int(k) for k in a.size.split('x')], a.samples); street(a.street)
    with bpy.data.libraries.load(a.blend) as (_, dst):
        dst.objects = ['ThawCart', 'ThawCartRig']
    for o in dst.objects:
        s.collection.objects.link(o)
    mesh, A = dst.objects; rest = {b.name: b.matrix_local for b in A.data.bones}; mara = haul.Mara(a.body, *[None] * 3); mara.names = names
    legs = {q: stocking(q) for q in 'LR'}
    os.makedirs(a.out, exist_ok=True); i, n = map(int, a.part.split('/')); todo = []
    for q in a.shots.split(','):
        name, span = q.split(':'); lo, hi, *step = map(int, span.split('-')); todo += [(name, f, (f - lo) / max(1, hi - lo), (lo + hi) // 2) for f in range(lo, hi + 1, step[0] if step else 1)]
    s.render.use_persistent_data = True; film.look('three'); cam = bpy.data.objects['cam']; steady = np.array([rows[max(0, k - 12):k + 13, 3].mean() for k in range(len(rows))])
    for name, f, t, mid in todo[i::n]:
        r = rows[f]; X, Xf, C, Cf = r[:4]; b = r[4:4 + 427].reshape(61, 7); m = np.tile(np.eye(4), (61, 1, 1))
        for k in range(61):
            x, y, z, w = b[k, 3:]; m[k, :3, :3] = Quaternion((w, x, y, z)).to_matrix(); m[k, :3, 3] = b[k, :3]
        mara.show(m); mara.place(-X)
        for o, *_ in mara.rigs:
            o.location.z = Xf
        for q, o in legs.items():
            knee, foot, hips = (Vector(m[names.index(k)][:3, 3]) / 100 for k in ('shin_' + q, 'foot_' + q, 'pelvis')); o.hide_render = foot.y < hips.y + .06; o.matrix_world = Matrix.Translation(knee + Vector((0, -X, Xf))) @ (knee - foot).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        D = {}
        for k, q in enumerate(r[431:661].reshape(23, 10)):
            at = Matrix.Translation(q[:3]); by = Matrix.Translation(q[6:9]) @ at @ Matrix.Rotation(q[5], 4, 'Z') @ Matrix.Rotation(q[3], 4, 'X') @ Matrix.Rotation(q[4], 4, 'Y') @ Matrix.Scale(q[9], 4) @ at.inverted(); up = model.BONES[NAMES[k]][0]; D[NAMES[k]] = D[up] @ by if up else by
        for b_, (p, _, _) in model.BONES.items():
            G = D[b_] @ rest[b_]; A.pose.bones[b_].matrix_basis = rest[b_].inverted() @ G if not p else (rest[p].inverted() @ rest[b_]).inverted() @ (D[p] @ rest[p]).inverted() @ G
        A.location = (0, -C, Cf); kb = mesh.data.shape_keys.key_blocks; kb['run_a'].value, kb['run_b'].value = r[661:]
        g = mid if name == 'stand' else f; shift = Vector((0, -rows[g, 2], steady[g])); eye, at, lens, slide = SHOTS[name]; eye = Vector(eye) + Vector(slide) * (t - .5) + shift; at = Vector(at) + shift
        cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.dof.focus_distance = (at - eye).length; cam.data.dof.aperture_fstop = 8
        for l in (o for o in bpy.data.objects if o.type == 'LIGHT'):
            l['y'] = l.get('y', l.location.y); l['z'] = l.get('z', l.location.z); l.location.y = l['y'] + shift.y; l.location.z = l['z'] + shift.z
        s.render.filepath = os.path.abspath('%s/%s_%04d.png' % (a.out, name, f)); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
