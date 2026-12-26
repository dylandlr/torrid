"""Let twenty capsules fall into the Capstan's hopper, then take them out one at a time and let the rest settle.

python Tools/armoury/capstan_pile.py       needs bpy (Bullet)
Writes Docs/Armoury/Source/capstan_pile.npz: at and axis [shots gone][capsule] in mm, model axes, and the order they leave in.
Worked at 200 times life size, with gravity to match, because Bullet's margins are too coarse for millimetres.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import cos, sin, pi, tau
from mathutils import Euler, Matrix, Vector
import capstan as C

K = .2                                                         # Blender units for one mm: 200 times life
R, H = C.CAP; COUNT = C.SHOTS


def settle(start, frames):
    """Run Bullet from the given matrices (None: not in the hopper) and return where each capsule comes to rest."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.gravity = (0, 0, -9.81 * 60); bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 24; w.solver_iterations = 40; sc.render.fps = 60; w.point_cache.frame_start = 1; w.point_cache.frame_end = frames + 5
    prof = [(56.0, 0), (56.0, 6.0), (59.4, 7.3), (69.6, 19.0), (73.4, 22.0), (77.5, 23.0), (260, 23.4), (260, 40), (40, 40), (40, 0)]; n = 64; v, f = [], []
    for z, r in prof: v += [(r * cos(tau * i / n) * K, r * sin(tau * i / n) * K, z * K) for i in range(n)]
    for a in range(len(prof) - 1): f += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
    def body(o, kind, shape):
        bpy.context.view_layer.objects.active = o
        for q in bpy.context.selected_objects: q.select_set(False)
        o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.use_margin = True; b.collision_margin = .02; b.friction = .18; b.restitution = .1; return b
    me = bpy.data.meshes.new('Cup'); me.from_pydata(v, [], f); cup = bpy.data.objects.new('Cup', me); sc.collection.objects.link(cup); body(cup, 'PASSIVE', 'MESH'); caps = {}
    for i, m in enumerate(start):
        if m is None: continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=R * K); o = bpy.context.object
        for q in o.data.vertices: q.co.z += H * K * (1 if q.co.z > 1e-6 else -1 if q.co.z < -1e-6 else 0)
        o.matrix_world = m; b = body(o, 'ACTIVE', 'CONVEX_HULL'); b.mass = .1; b.linear_damping = .1; b.angular_damping = .3; caps[i] = o
    for k in range(1, frames + 1): sc.frame_set(k)
    dg = bpy.context.evaluated_depsgraph_get(); return [caps[i].evaluated_get(dg).matrix_world.copy() if i in caps else None for i in range(COUNT)]


def main():
    rng = np.random.default_rng(4); now = []
    for i in range(COUNT): a = rng.uniform(0, tau); now.append(Matrix.Translation((6 * cos(a) * K, 6 * sin(a) * K, (72 + 6.4 * i) * K)) @ Euler(rng.uniform(-pi, pi, 3)).to_matrix().to_4x4())
    at, axis, order = [], [], []; now = settle(now, 400)
    for k in range(COUNT + 1):
        at.append([(m.translation / K)[:] if m else (0, 0, 50) for m in now]); axis.append([(m.to_3x3() @ Vector((0, 0, 1))).normalized()[:] if m else (0, 0, 1) for m in now])
        if k == COUNT: break
        i = min((i for i in range(COUNT) if now[i]), key=lambda i: at[k][i][2] + .35 * np.hypot(*at[k][i][:2])); order.append(i); now[i] = None
        if k < COUNT - 1: now = settle(now, 60)
    at, axis = np.array(at), np.array(axis)
    for k in range(1, COUNT + 1): s = np.sign((axis[k] * axis[k - 1]).sum(1)); axis[k] *= np.where(s == 0, 1, s)[:, None]
    # How far do any two overlap, at worst? Closest approach of the two core lines, less two radii.
    worst = 0
    for k in range(COUNT + 1):
        L = [i for i in range(COUNT) if i not in order[:k]]; t = np.linspace(-H, H, 15)
        for a in range(len(L)):
            for b in range(a):
                g = (at[k, L[a]] + t[:, None] * axis[k, L[a]])[:, None] - (at[k, L[b]] + t[:, None] * axis[k, L[b]])[None]; worst = max(worst, 2 * R - np.linalg.norm(g, axis=2).min())
    at[..., 0] += C.HX; np.savez_compressed(C.PILE, at=at.astype('f4'), axis=axis.astype('f4'), order=np.array(order)); print('order', order, 'deepest overlap', round(worst, 2), 'mm; tops', [round(float(at[k][[i for i in range(COUNT) if i not in order[:k]]][:, 2].max()), 1) for k in range(COUNT)])


main()
