"""On work/Helmet_fit.blend (a copy): hide Codex's helmet (04) and its inner cushions (08) for good in this copy
(drivers removed, hide_render on), then measure head clearance on evaluated meshes and save."""
import bpy,bmesh,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
hid=0
for c in bpy.data.collections:
    if 'Clockwork helmet' in c.name or 'inner cushions' in c.name:
        for o in [x for x in c.all_objects if x is not None]:
            if o.animation_data:
                for f in list(o.animation_data.drivers):
                    if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
            o.hide_render=True;o.hide_viewport=True;hid+=1
s.frame_set(s.frame_start);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
shell=[o for o in bpy.data.collections['Helmet T1'].all_objects if o.type=='MESH' and (o.name.startswith('Helmet_T1') or o.name.startswith('Shell filler') or o.name.startswith('Mouthpiece'))]
bm=bmesh.new()
for o in shell:
    e=o.evaluated_get(dg);me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
t=BVHTree.FromBMesh(bm);V=np.array([v.co[:] for v in bm.verts]);bm.free()
lo,hi=V.min(0),V.max(0);cc=Vector(((lo+hi)/2).tolist());cc.z=lo[2]+(hi[2]-lo[2])*.55
hd=[o for o in bpy.data.objects if 'Seed3D' in o.name][0];e=hd.evaluated_get(dg);me=e.to_mesh();co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);M=np.array(e.matrix_world);e.to_mesh_clear()
co=co@M[:3,:3].T+M[:3,3]
inb=co[(co>lo).all(1)&(co<hi).all(1)][::5];gaps=[]
for q in inb:
    p=Vector(q.tolist());d=p-cc
    if d.length<1e-3:continue
    h=t.ray_cast(cc,d.normalized(),300.)
    if h[0] is None:continue
    gaps.append((h[0]-cc).length-d.length)
g=np.array(gaps);rep=dict(hidden_codex_parts=hid,head_samples=int(len(g)),min_clearance_cm=round(float(g.min()),2),p5_clearance_cm=round(float(np.percentile(g,5)),2),median_clearance_cm=round(float(np.median(g)),2),penetrating=int((g<0).sum()))
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True);print('PATCH',json.dumps(rep))
