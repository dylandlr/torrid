"""Sweep both hands over the authored first person clips, reporting all contacts."""
import bpy,os,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
variant=os.environ.get("TORRID_PALM","Ember")
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rill'/variant/'Hands.blend'),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature']
obj=bpy.data.objects['SK_'+variant]
S=bpy.context.scene
faces=[p.vertices[:] for p in obj.data.polygons]
shared=list(map(set,faces))
results={}
step=int(os.environ.get('RILL_STEP','6'))
assert step in (1,6)
mode='Full' if step==1 else 'Sweep'
(root/'Saved/Studio/Rill').mkdir(exist_ok=True,parents=True)
for clip in bpy.data.actions:
    if not clip.name.startswith("A_Rigger_") and clip.name!='seed':continue
    if os.getenv("SEED_ONLY") and clip.name!='seed':continue
    rig.animation_data.action=clip
    lo,hi=map(int,clip.frame_range)
    values={}
    for frame in sorted({*range(lo,hi+1,step),hi}):
        S.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        data=obj.evaluated_get(deps).data
        tree=BVHTree.FromPolygons([v.co.copy() for v in data.vertices],faces,all_triangles=True)
        hits=[(a,b) for a,b in tree.overlap(tree) if a<b and shared[a].isdisjoint(shared[b])]
        values[frame]=len(hits)
        if hits:
            def group(i):
                v=obj.data.vertices[faces[i][0]]
                return obj.vertex_groups[max(v.groups,key=lambda val:val.weight).group].name
            print("CONTACT",clip.name,frame,len(hits),{(group(a),group(b)) for a,b in hits},flush=True)
    print('SWEEP',clip.name,len(values),max(values.values()),flush=True)
    results[clip.name]=values
assert results
if not os.getenv("SEED_ONLY"):(root/'Saved/Studio/Rill'/f'{variant}{mode}.json').write_text(json.dumps(results,indent=1))
if mode=='Full' and not os.getenv("SEED_ONLY"):   # the record travels with the FBX it was made for
    fit=root/'Art/Rill'/variant/'Fit.json';report=json.loads(fit.read_text());report['contacts']=results;fit.write_text(json.dumps(report,indent=1))
print('SWEEP total',sum(len(x) for x in results.values()),sum(bool(y) for x in results.values() for y in x.values()))
