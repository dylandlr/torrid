"""Turn dyl's split gun model (#317) into the Capstan's fixed shell, its trigger and its relief valve.

python Tools/armoury/capstan_body.py --src MODEL.glb [--faces 200000]      needs numpy, scipy, opencv, bpy
Writes Docs/Armoury/Source/capstan_shell.npz: points in mm, triangles, the part each belongs to, and how bronze and wooden it is.

#317 is #312 cut into 39 closed parts, 5.5 million triangles. The frame, grip, boiler, converter and pipes are used as they
are. The barrels, gears, wheel and hopper are split across the seams they would have to turn on, so those are rebuilt in
capstan.py to the sizes measured here. This levels the gun on the barrel axis, takes out what is still fused to the shell (the
hopper and the wisp beside it, the safety, the window panes) and closes the holes. Axes: X down the barrels, Y to the
shooter's left, Z up, origin on the spindle where the big gear sits.
"""
import argparse, json, os, struct
import numpy as np, cv2
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'Docs/Armoury/Source/capstan_shell.npz')
SIZE = 310.0                                                   # mm for one unit of the model: the grip then fits a 19 cm hand
PITCH, SPINDLE = -.0883602, (11.535, 139.1372)                 # slope of the barrel axis in the file, and where it passes
PARTS = {1: 'frame', 3: 'grip', 6: 'boiler', 10: 'converter', 0: 'feed', 21: 'strap', 14: 'loop', 22: 'pipes', 33: 'valve', 32: 'trigger', 16: 'relief'}
SHARE = {'trigger': .012, 'relief': .022}                      # of the triangles; the rest share what is left by size


def load(path):
    f = open(path, 'rb'); f.read(12); n, _ = struct.unpack('<II', f.read(8)); j = json.loads(f.read(n)); f.read(8); b = f.read()
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5122: 'i2', 5121: 'u1', 5120: 'i1'}[a['componentType']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); size = np.dtype(t).itemsize * c; step = v.get('byteStride', 0) or size
        x = np.frombuffer(np.lib.stride_tricks.as_strided(np.frombuffer(b, 'u1')[o:], (a['count'], size), (step, 1)).tobytes(), t).reshape(-1, c)
        return x.astype('f4') / np.iinfo(t).max if a.get('normalized') else x
    v = j['bufferViews'][j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['bufferView']]; paint = cv2.imdecode(np.frombuffer(b, 'u1', v['byteLength'], v.get('byteOffset', 0)), 1); out = {}
    for q in j['nodes']:
        k = int(q['name'].rsplit('_', 1)[1]) if q.get('name', '').startswith('tripo_part_') and 'mesh' in q else -1
        if k not in PARTS: continue
        assert not {'matrix', 'rotation', 'scale'} & set(q); p, = j['meshes'][q['mesh']]['primitives']; at = np.array(q.get('translation', (0, 0, 0)))
        out[PARTS[k]] = acc(p['attributes']['POSITION']).astype('f8') + at, acc(p['attributes']['TEXCOORD_0']), acc(p['indices']).reshape(-1, 3).astype('i8')
    return out, paint


def level(P):
    v = np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1) * SIZE - np.array([70, SPINDLE[0], 70 * PITCH + SPINDLE[1]]); t = np.arctan(PITCH)
    return v @ np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]]).T


def moving(name, c):
    """True for each centre that is rebuilt in capstan.py, or belongs to the wisp."""
    x, y, z = c.T
    if name == 'frame': return (np.abs(y) > 18.15) & (x > -155) & (x < -118) & (z > -37) & (z < -17)                                           # safety
    if name == 'feed': return (z > 46.6) | (x > -96.4) | ((x > -152) & (((y < -17.6) & (z > 13)) | ((y < -10.6) & (z > 24))))                  # hopper, wisp
    if name == 'strap': return x < -54.8                                                                                                      # the green tube
    if name == 'converter': return (np.abs(y) > 18.0) & (x > -105.2) & (x < -82.4) & (z > -13.2) & (z < 5.6)                                   # panes
    return np.zeros(len(c), bool)


def close(v, f):
    """Fan every open edge loop to its middle. The new parts hide them."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); n = len(v); k = e[:, 0] * n + e[:, 1]; b = e[~np.isin(k, e[:, 1] * n + e[:, 0])]
    nxt = {}
    for p, q in b: nxt.setdefault(int(q), []).append(int(p))
    pts, tri, loops = [], [], 0
    while nxt:
        s = next(iter(nxt)); loop = [s]; p = s
        while p in nxt:
            q = nxt[p].pop()
            if not nxt[p]: del nxt[p]
            if q == s: break
            loop.append(q); p = q
        if len(loop) < 3: continue
        m = n + len(pts); pts.append(v[loop].mean(0)); loops += 1; tri += [(a, b_, m) for a, b_ in zip(loop, loop[1:] + loop[:1])]
    return (np.concatenate([v, np.array(pts)]), np.concatenate([f, np.array(tri)])) if tri else (v, f)


def materials(name, v, warm):
    """How bronze and how wooden each point is. Only the grip has two materials on one part, and wood is much the warmest paint."""
    x, y, z = v.T; k = lambda q, w: (q / w + .5).clip(0, 1); one = np.ones(len(v))
    if name == 'grip': wood = k(warm - 19.5, 9.0); knob = k(-(z + 134.6) - .42 * (x + 197), 1.0); return (1 - knob), wood * (1 - knob)
    if name == 'frame':
        low = np.interp(x, [-170, -165, -155, -145, -135, -120, -100, -84], [-125, -112, -88, -71, -60, -50.5, -47, -44.5]); guard = (np.abs(y) < 6.8) * k(low - z, .8) * (x < -78); steel = guard        # the trigger guard is steel, and so are the big screws
        for a, b, r in ((-36.6, -34.6, 3.3), (-113.6, -36.8, 3.7)): steel = np.maximum(steel, k(r - np.hypot(x - a, z - b), .5) * (np.abs(y) > 15.5))
        return 1 - steel, 0 * one
    return (one if name == 'strap' else 0 * one), 0 * one


def reduce(v, f, faces):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('b'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype('i4'))
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, 'i4')); me.update(calc_edges=True); me.validate(); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = faces / len(f); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); me = o.data
    a = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', a); b = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', b); return a.reshape(-1, 3), b.reshape(-1, 3)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--src', required=True); p.add_argument('--faces', type=int, default=120000); a = p.parse_args()
    parts, paint = load(a.src); im = cv2.medianBlur(paint, 5); h, w = im.shape[:2]; kept = {}
    for name, (P, uv, f) in parts.items():
        c = im[(uv[:, 1] * h).astype(int).clip(0, h - 1), (uv[:, 0] * w).astype(int).clip(0, w - 1)].astype(float); warm = c[:, 2] - c[:, 0]; v = level(P)
        _, first, m = np.unique(np.round(P * 1e5).astype('i4'), axis=0, return_index=True, return_inverse=True); v, warm = v[first], warm[first]; f = m.ravel()[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; f = f[~moving(name, v[f].mean(1))]
        _, l = connected_components(sp.coo_matrix((np.ones(len(f) * 2, 'i1'), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(v),) * 2), False); f = f[(np.bincount(l[f[:, 0]]) > 1500)[l[f[:, 0]]]]
        used = np.unique(f); m = np.full(len(v), -1); m[used] = np.arange(len(used)); kept[name] = v[used], m[f], warm[used]
    area = {n: np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() * (1.6 if n in ('feed', 'pipes', 'loop', 'valve', 'strap') else 1) for n, (v, f, _) in kept.items() if n not in SHARE}; V, F, B, W, T = [], [], [], [], []; n = 0
    for name, (v, f, warm) in kept.items():
        # Average the paint over 1.5 mm, so that no drawn ink line or highlight decides alone.
        s = np.random.default_rng(1).choice(len(v), min(len(v), 120000), False); t = cKDTree(v[s]); v, f = reduce(*close(v, f), int(a.faces * SHARE.get(name, area.get(name, 0) / sum(area.values()) * (1 - sum(SHARE.values()))))); d, i = t.query(v, 24, workers=-1); k = np.exp(-(d / 1.0) ** 2) + 1e-9
        b, o = materials(name, v, (warm[s][i] * k).sum(1) / k.sum(1)); print(name, len(f), v.min(0).round(1), v.max(0).round(1), flush=True); V.append(v); F.append(f + n); B.append(b); W.append(o); T += [name] * len(v); n += len(v)
    V, F = np.concatenate(V), np.concatenate(F); names = list(kept); np.savez_compressed(OUT, v=np.round(V / 230 * 32767).astype('<i2'), f=F.astype('<i4'), bronze=np.round(np.concatenate(B) * 255).astype('u1'), wood=np.round(np.concatenate(W) * 255).astype('u1'), part=np.array([names.index(q) for q in T], 'u1'), names=np.array(names))
    print(len(F), 'triangles', os.path.getsize(OUT) // 1024, 'KB')
