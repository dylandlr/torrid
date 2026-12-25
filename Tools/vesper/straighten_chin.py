"""Tie the whole lower mask of a Vesper file to the Head joint, so that it stays straight in every pose. Needs `pip install numpy`.

python3 straighten_chin.py <Vesper file.glb> <fixed file.glb>
In dyl's files the shape itself is straight, but the chin hangs near the chest and was tied up to a third to Spine and Neck,
which pulled its tip about 6 cm aside in the stalk. Only joint weights change; shape, pictures, materials and stalk stay byte for byte.
"""
import json, struct, sys
import numpy as np
src, out = sys.argv[1:3]; raw = bytearray(open(src, 'rb').read()); size = struct.unpack_from('<I', raw, 12)[0]; g = json.loads(raw[20:20+size]); start = 28+size
KIND = {5126: '<f4', 5121: 'u1', 5123: '<u2'}


def view(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; wide = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; kind = np.dtype(KIND[a['componentType']])
    assert v.get('byteStride', 0) in (0, wide*kind.itemsize) and not a.get('normalized') and 'sparse' not in a
    return np.frombuffer(raw, kind, a['count']*wide, start+v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, wide)


names = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]; head = names.index('Head')
parts = [p for m in g['meshes'] for p in m['primitives'] if 'JOINTS_0' in p['attributes']]
# The face's own up, from the eyes: glTF has y up and the face towards +z.
eyes = np.unique(view(next(p for p in parts if 'optics' in g['materials'][p['material']]['name'])['attributes']['POSITION']), axis=0).astype(float)
mid = eyes.mean(0); side = np.linalg.svd(eyes-mid, full_matrices=False)[2][0]; mid = (eyes[(eyes-mid)@side > 0].mean(0)+eyes[(eyes-mid)@side < 0].mean(0))/2
up = np.array([-.06, .3, -.06]); up -= side*(up@side); up /= np.linalg.norm(up)
moved = 0
for p in parts:
    a = p['attributes']; high = (view(a['POSITION'])-mid)@up; J, W = view(a['JOINTS_0']), view(a['WEIGHTS_0']); own = np.where(J == head, W, 0).sum(1)
    # All of it a centimetre below the eyes, none of it five centimetres above them, where the hood bends with the neck.
    t = np.clip((.05-high)/.06, 0, 1); t = t*t*(3-2*t)*(own > .5)*(own < 1)
    for i in np.flatnonzero(t > 0):
        k = np.flatnonzero((J[i] == head) & (W[i] > 0))[0]; W[i] *= 1-t[i]; W[i, k] += t[i]; moved += 1
open(out, 'wb').write(raw); print('VESPER_CHIN', moved, 'points tied to Head in', len(parts), 'parts')
