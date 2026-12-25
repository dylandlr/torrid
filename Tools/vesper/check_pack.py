"""Read the packed FBX files back and compare them with the original: joints, stalk, bounds, weights. Needs `pip install bpy`.

python3 check_pack.py <original.glb> <pack folder>
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
glb, pack = sys.argv[1], Path(sys.argv[2]); facts = json.loads((pack/'facts.json').read_text())
FRAMES = range(0, 85, 7)
def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
def rig(): return next(o for o in bpy.data.objects if o.type == 'ARMATURE')
def track():
    r, out = rig(), []
    for f in FRAMES:
        bpy.context.scene.frame_set(f); out.append([tuple(r.matrix_world @ r.pose.bones[n].head) for n in facts['bones']])
    return np.array(out)
def box(o):
    v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    return v.min(0), v.max(0)
fresh(); bpy.ops.import_scene.gltf(filepath=glb); want = track()
rest = {b.name: tuple(rig().matrix_world @ b.head_local) for b in rig().data.bones}
wide = box(max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons)))
stride = want[:, facts['bones'].index('Toes.L')]
fresh(); bpy.ops.import_scene.fbx(filepath=str(pack/'A_Vesper_Stalk.fbx'), automatic_bone_orientation=False, anim_offset=0.)
off = np.abs(track()-want).max(); print('stalk: joints are at most', round(off*1000, 3), 'mm off over', len(FRAMES), 'frames'); assert off < .001
gap = np.abs(want[0]-want[-1]).max(); print('loop: first and last frame differ by', round(gap*1000, 3), 'mm'); assert gap < .001
for i in range(3):
    fresh(); bpy.ops.import_scene.fbx(filepath=str(pack/('SK_Vesper.fbx' if not i else f'SK_Vesper_LOD{i}.fbx')))
    r, o = rig(), next(o for o in bpy.data.objects if o.type == 'MESH')
    far = max(np.abs(np.array(r.matrix_world @ r.data.bones[n].head_local)-np.array(rest[n])).max() for n in facts['bones'])
    b = box(o); edge = max(np.abs(b[0]-wide[0]).max(), np.abs(b[1]-wide[1]).max())
    w = [[g.weight for g in v.groups if g.weight > 0] for v in o.data.vertices]; short = max(abs(sum(q)-1) for q in w)
    print(f'LOD{i}:', len(o.data.polygons), 'triangles, joints', round(far*1000, 3), 'mm off, bounds', round(edge*1000, 2), 'mm off, most joints on a point', max(map(len, w)), ', weights sum off by', round(short, 4))
    assert len(o.data.polygons) == facts['lods'][i]['triangles'] and len(r.data.bones) == 39 and far < .001 and edge < .01 and short < .01 and [m.name for m in o.data.materials] == facts['lods'][i]['slots']
print('VESPER_PACK_OK')
