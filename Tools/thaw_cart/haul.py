"""Mara hauls the thaw cart, in Blender: python haul.py STATE.csv OUTDIR --body SK_EX_Mara.fbx --pull Mara_pull.npz --wait Mara_wait_pull.npz --hold Mara_wait_carry.npz --blend ThawCart.blend [--shots a:0-120,b:..] [--part 0/4]
STATE.csv comes from state.cpp. She plays her own captured clips; the step follows the distance the wheels roll. Her clothes are in plain colours here."""
import argparse, csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'human_motion')]
import bpy
import numpy as np
from mathutils import Matrix, Vector
import film, looks, rig
from story_rig import free_hands
SKIN = dict(Coat=(.115, .040, .030), Skin=(.42, .24, .17), Wire=(.30, .20, .09), Twill=(.055, .050, .055)); STRIDE = 1.1945


class Mara:
    def __init__(self, body, pull, wait, hold):
        old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=body); new = [o for o in bpy.data.objects if o not in old]; self.rigs = []
        for o in new:
            if o.type == 'MESH':
                free_hands(o)
                for s in o.material_slots:
                    n = s.material.name if s.material else ''; c = next((v for k, v in SKIN.items() if k in n), (.2, .15, .12)); m = bpy.data.materials.new('mara ' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .5 if 'Skin' in n else .82
                    if 'Skin' in n:
                        b.inputs['Subsurface Weight'].default_value = .12
                    s.material = m
        for A in (o for o in new if o.type == 'ARMATURE'):
            if A.animation_data:
                A.animation_data_clear()
            bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT')
            for b in A.data.edit_bones:
                b.use_connect = False
            bpy.ops.object.mode_set(mode='OBJECT'); order = [b.name for b in A.data.bones]
            self.rigs.append((A, order, [order.index(b.parent.name) if b.parent else -1 for b in A.data.bones], np.array([b.matrix_local for b in A.data.bones]), np.linalg.inv(np.array(A.matrix_world))))
        if pull:
            z = np.load(pull); self.names = [str(n) for n in z['names']]; self.pull = z['walk'][:-1]; self.wait = np.load(wait)['walk'][:-1]; self.hold = np.load(hold)['walk'][:-1]
        bpy.ops.mesh.primitive_cube_add(size=1); self.ice = bpy.context.object; self.ice.scale = (.338, .26, .26); bpy.ops.object.transform_apply(scale=True); b = self.ice.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 3; self.ice.data.materials.append(looks.get('ice')); bpy.ops.object.shade_smooth(); self.ice.hide_render = True

    def pose(self, step, t, walking, held=False):
        """walking 1: the pull clip at this share of a stride; 0: the waiting clip. Between them the poses are mixed, as the game fades them"""
        a = self.pull[int(step * len(self.pull)) % len(self.pull)]; b = self.wait[int(t * 60) % len(self.wait)]; m = a * walking + b * (1 - walking) if not held else self.hold[int(t * 60) % len(self.hold)]
        u, _, v = np.linalg.svd(m[:, :3, :3]); m = m.copy(); m[:, :3, :3] = u @ v; self.show(m)

    def show(self, m):
        for A, order, par, rest, wi in self.rigs:
            G = []
            for n in order:
                g = np.array(m[self.names.index(n)]); g[:3] /= 100; g = wi @ g; g[:3, :3] /= np.linalg.norm(g[:3, :3], axis=0); G.append(g)
            for n, b in enumerate(order):
                q = par[n]; A.pose.bones[b].matrix_basis = Matrix(np.linalg.inv(rest[n]) @ G[n] if q < 0 else np.linalg.inv(np.linalg.inv(rest[q]) @ rest[n]) @ np.linalg.inv(G[q]) @ G[n])

    def place(self, y, x=0, held=False):
        for A, *_ in self.rigs:
            A.location.y = y; A.location.x = x
        self.ice.hide_render = not held; self.ice.location = (x, y - .34, 1.09)


# eye and aim relative to the cart; `slide` moves the eye along over the shot, metres
SHOTS = {'wide': ((-3.4, -3.6, 1.55), (0, -.62, .82), 44, (.5, .6, 0)), 'engine': ((-.95, -1.32, 1.40), (.03, -.48, .87), 58, (.12, .1, 0)), 'under': ((1.45, -1.15, .22), (.02, -.02, .47), 45, (-.1, .25, .05)), 'rear': ((.95, 2.15, 1.32), (0, .30, .80), 50, (-.25, -.1, 0)), 'side': ((4.4, -.75, .95), (0, -.55, .82), 48, (0, 0, 0)), 'alone': ((3.3, -4.3, 1.5), (.25, -.9, .75), 42, (0, 1.0, 0)), 'hero': ((-2.7, -3.35, 1.35), (.02, -.52, .84), 46, (0, 0, 0))}


def main():
    a = argparse.ArgumentParser(); a.add_argument('state'); a.add_argument('out')
    for k, v in dict(body='', pull='', wait='', hold='', shots='wide', part='0/1', size='960x540', samples=14, fps=30, blend='').items():
        a.add_argument('--' + k, default=v, type=type(v))
    a = a.parse_args(); bpy.ops.wm.read_factory_settings(use_empty=True); s = film.scene([int(k) for k in a.size.split('x')], a.samples)
    if a.blend:
        with bpy.data.libraries.load(a.blend) as (src, dst):
            dst.objects = ['ThawCart', 'ThawCartRig']
        for o in dst.objects:
            s.collection.objects.link(o)
        mesh, A = dst.objects
    else:
        mesh, A = rig.build()
    mara = Mara(a.body, a.pull, a.wait, a.hold) if a.body else None
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(a.state))]; os.makedirs(a.out, exist_ok=True); i, n = map(int, a.part.split('/'))
    todo = []
    for q in a.shots.split(','):
        name, _, span = q.partition(':'); lo, hi = map(int, span.split('-')) if '-' in span else (int(span or 0),) * 2; todo += [(name, f, (f - lo) / max(1, hi - lo)) for f in range(lo, hi + 1)]
    walk = 0; walks = []
    for r in rows:
        walk += ((r['speed'] > .12) - walk) * (1 - np.exp(-1 / a.fps / .11)); walks.append(walk)
    s.render.use_persistent_data = True; film.look('three'); cam = bpy.data.objects['cam']
    for name, f, t in todo[i::n]:
        r = rows[f]; go = r['way']; rig.pose(mesh, A, r); A.location.y = -go
        if mara and r['alone']:                                     # she has taken her block and stands aside with it; the cart goes by itself
            let = next(q['way'] for q in rows if q['alone']); mara.pose(0, f / a.fps, 0, True); mara.place(-let - 1.0, 1.05, True)
        elif mara:
            mara.pose(go / STRIDE, f / a.fps, walks[f]); mara.place(-go - 1.25)
        eye, at, lens, slide = SHOTS[name]; shift = Vector((0, -go, 0)); eye = Vector(eye) + Vector(slide) * (t - .5) + shift; at = Vector(at) + shift
        cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.dof.focus_distance = (at - eye).length; cam.data.dof.aperture_fstop = 5.6
        for l in (o for o in bpy.data.objects if o.type == 'LIGHT'):
            l['y'] = l.get('y', l.location.y); l.location.y = l['y'] - go
        s.render.filepath = os.path.abspath('%s/%s_%04d.png' % (a.out, name, f)); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
