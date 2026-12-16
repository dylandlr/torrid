"""Run inside Blender against Art/Player/<edition>/Rigger.blend.

Default action is to inspect the actual baked source. Add -- --resimulate
to exercise the solver in memory on a previous edition. Source assets are
never saved. Reports are written under Saved/ClothQA.
"""
import bpy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from player_cloth import simulate

file=Path(bpy.data.filepath)
assert file.name=='Rigger.blend'
source=json.loads((file.parent/'Body.json').read_text(encoding='utf-8-sig'))
refresh='--resimulate' in sys.argv
rig=bpy.data.objects['Armature']
scene=bpy.context.scene
belt=bpy.data.objects['SK_Rigger_Belt']
pants=bpy.data.objects['SK_Rigger_Legs']
assert len(rig.data.bones)==64
groups={belt.vertex_groups['flap'+s].index for s in ('_L','_R')}
indices=[v.index for v in belt.data.vertices if any(g.group in groups and g.weight>=.62 for g in v.groups)]
assert len(indices)>1000

def body_positions():
    return np.array([list(rig.pose.bones[k].head) for k in ('shin_L','shin_R','foot_L','foot_R','pelvis')])

def inspect(name,n):
    key=name[len('A_Rigger_'):]
    rig.animation_data.action=bpy.data.actions[name]
    scene.frame_set(1)
    report={}
    if refresh:
        old=[]
        for i in range(1,n+2):
            scene.frame_set(i)
            old.append(body_positions())
        report['bake']=simulate(rig,key,n,[belt])
    start=last=None
    max_speed=max_overlap=0.
    peak_swing=0.
    bad=total=0
    worst_frame=None
    for i in range(1,n+2):
        scene.frame_set(i)
        if refresh:
            assert np.max(abs(old[i-1]-body_positions()))<1.e-4
        graph=bpy.context.evaluated_depsgraph_get()
        obj=belt.evaluated_get(graph)
        xyz=np.empty(len(obj.data.vertices)*3,dtype='f')
        obj.data.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)[indices]
        assert np.isfinite(xyz).all()
        q=[rig.pose.bones['flap'+s].rotation_quaternion.copy() for s in ('_L','_R')]
        if start is None:
            start=xyz
            bind=q
        else:
            max_speed=max(max_speed,float(np.max(np.linalg.norm(xyz-last,axis=-1))))
            peak_swing=max(peak_swing,*[a.rotation_difference(b).angle for a,b in zip(bind,q)])
        last=xyz
        # query the actual deformed trouser geometry, including all folds and trim
        tree=BVHTree.FromObject(pants,graph)
        for p in xyz:
            point=Vector(p)
            pos,normal,_,distance=tree.find_nearest(point)
            total+=1
            if (point-pos).dot(normal)<-.01:
                bad+=1
                if distance>max_overlap:
                    max_overlap=distance
                    worst_frame=i
    report.update(frames=n+1,vertex_samples=total,vertices_per_frame=len(indices),
        behind_surface=bad,max_overlap_cm=round(max_overlap,6),worst_frame=worst_frame,
        loop_delta_cm=round(float(np.max(abs(start-last))),6),max_step_cm=round(max_speed,5),
        excursion_deg=round(float(np.degrees(peak_swing)),4))
    print('CLOTH_CHECK',name,{k:v for k,v in report.items() if k!='bake'},flush=True)
    return report

result={}
for name,meta in source['assets'].items():
    if name.startswith('A_Rigger_'):
        result[name]=inspect(name,meta['frames'])
assert {'A_Rigger_Stand','A_Rigger_Walk','A_Rigger_Sprint'}<=set(result)
dest=root/'Saved/ClothQA'
dest.mkdir(exist_ok=True,parents=True)
report=dest/(file.parent.name+('_resimulated' if refresh else '')+'.json')
with file.open('rb') as f:
    digest=hashlib.sha256()
    for chunk in iter(lambda:f.read(1048576),b''):digest.update(chunk)
report.write_text(json.dumps(dict(source=str(file.relative_to(root)),blend_sha256=digest.hexdigest(),
    resimulated=refresh,minimum_flap_weight=.62,contact_threshold_cm=.01,clips=result),indent=2))
print('CLOTH_REPORT',report,flush=True)
for name,clip in result.items():
    if name in ('A_Rigger_Walk','A_Rigger_Sprint'):
        assert clip['excursion_deg']>1,(name,clip)
    if name in ('A_Rigger_Walk','A_Rigger_Sprint','A_Rigger_Stand'):
        assert clip['loop_delta_cm']<.001,(name,clip)
    assert not clip['behind_surface'],(name,clip)
print('PLAYER_CLOTH_OK',flush=True)

