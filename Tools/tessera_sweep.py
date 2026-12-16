"""Sweep visible garment/skin contact and the mechanical pivot through six player clips."""
import bpy,json, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];D=R/'Art/Tessera'
bpy.ops.wm.open_mainfile(filepath=str(D/'Tailor.blend'),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature'];S=bpy.context.scene
obj=bpy.data.objects['SK_Tessera'];skin=bpy.data.objects['SK_Nacre']
meta=json.loads((D/'Gauge.json').read_text())
first,last=meta['pointer']
def triangles(o):
    m=o.data;m.calc_loop_triangles()
    return [tuple(t.vertices) for t in m.loop_triangles]
cloth,dermis=triangles(obj),triangles(skin)
def positions(o):
    m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    arr=np.empty(3*len(m.vertices),dtype=np.float32);m.vertices.foreach_get('co',arr)
    return arr.reshape(-1,3).tolist()
def tree(verts,faces):return BVHTree.FromPolygons(verts,faces,all_triangles=True)
needle=[p for p in cloth if all(first<=i<last for i in p)]
# The arbor intentionally passes through the needle. Check clearance at the printed scale.
dial=[tuple(t.vertices) for t in obj.data.loop_triangles if t.material_index==4]
results={}
for action in bpy.data.actions:
    if not action.name.startswith('A_Rigger_') and action.name!='seed':continue
    rig.animation_data.action=action
    lo,hi=map(int,action.frame_range)
    vals=[]
    for frame in range(lo,hi+1):
        j=abs((frame%48)/2-12)
        for i in range(13):
            if i!=6:obj.data.shape_keys.key_blocks['Pace%02d'%i].value=max(0,1-abs(i-j))
        S.frame_set(frame)
        c=positions(obj);a=positions(skin)
        contacts=tree(c,cloth).overlap(tree(a,dermis))
        strikes=tree(c,dial).overlap(tree(c,needle))
        vals.append([len(contacts),len(strikes)])
    print('CLEARANCE',action.name,len(vals),np.max(vals,axis=0),flush=True)
    results[action.name]=vals
(R/'Saved/ImportReview/Clearance.json').write_text(json.dumps(results))
assert sum(map(len,results.values()))==632
print('CONTACT FRAMES',sum(any(v) for seq in results.values() for v in seq))
assert not any(any(v) for seq in results.values() for v in seq)
