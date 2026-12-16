"""Render the Hand R study at 24 fps and check non-adjacent triangle intersections."""
import bpy,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
source=R/'Art/HandStudy/Spring.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
sc=bpy.context.scene
sc.render.resolution_x=520;sc.render.resolution_y=600
sc.cycles.samples=5;sc.render.threads_mode='FIXED';sc.render.threads=3
ob,=[x for x in sc.objects if x.type=='MESH' and len(x.data.polygons)==56416]
out=R/'Saved/Studio/SpringMotion'
out.mkdir(exist_ok=True,parents=True)
# Ignore UV seams and shared edges using the undeformed point identity.
ids={};weld=[ids.setdefault(tuple(v.co),len(ids)) for v in ob.data.vertices]
assert len(ids)==28210
faces=[tuple(p.vertices) for p in ob.data.polygons]
common=[{weld[k] for k in f} for f in faces]
records={}
for i,at in enumerate(sorted(set([1+2.5*k for k in range(58)]+list(range(1,146))))):
    sc.frame_set(int(at),subframe=at%1.)
    d=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    points=[v.co.copy() for v in d.vertices]
    assert len(points)==len(weld) and all(math.isfinite(x) for v in points for x in v)
    tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
    bad=[(j,k) for j,k in tree.overlap(tree) if j<k and common[j].isdisjoint(common[k])]
    records[i]=dict(at=at,overlap_count=len(bad),sample=bad[:2])
    print('POSE',i,len(bad),flush=True)
    if bad:raise ValueError('Mesh intersection at frame '+str(at))
(out/'Motion.json').write_text(json.dumps(records,indent=1))
for i in range(58):
    at=1+2.5*i
    sc.frame_set(int(at),subframe=at%1.)
    sc.render.filepath=str(out/f'Hand{i:03}.png')
    bpy.ops.render.render(write_still=True)
print('MAX OVERLAPS',max(item['overlap_count'] for item in records.values()))

