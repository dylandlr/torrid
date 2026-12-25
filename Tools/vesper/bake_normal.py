"""Paint the original's surface into a normal map for the light Vesper. Needs `pip install bpy`.

python3 bake_normal.py <original.glb> <Vesper_150k.glb> <T_Vesper_N.png> 4096
The old map was made for the 1.78 million triangle mesh. On fewer triangles it dents the brass hoops.
Green is up, as in glTF.
"""
import bpy,bmesh,sys,time,numpy as np
from mathutils import Matrix
src,low,out,res=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); t=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); new=[o for o in bpy.data.objects if o not in old]
    o=max((o for o in new if o.type=='MESH'),key=lambda o:len(o.data.polygons)); 
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.parent=None; o.matrix_world=Matrix.Identity(4); return o
hi,lo=load(src),load(low)
for o in (hi,lo):   # body, eyes and scar share the picture; the claws have none
    keep={i for i,m in enumerate(o.data.materials) if 'Vesper' in m.name}
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in keep],context='FACES'); 
    bm.to_mesh(o.data); bm.free()
uv=lo.data.uv_layers.active.data; a=np.empty(len(uv)*2); uv.foreach_get('uv',a); a=a.reshape(-1,2); print('uv range',a.min(0),a.max(0))
tri=a.reshape(-1,3,2); u,v=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]; ar=abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/2; print("uv area sum",ar.sum())
img=bpy.data.images.new('N',res,res,alpha=False,is_data=True)
for m in lo.data.materials:
    n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; m.node_tree.nodes.active=n
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.use_denoising=False
for o in bpy.data.objects: o.select_set(False)
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active=lo
bpy.ops.object.bake(type='NORMAL',use_selected_to_active=True,cage_extrusion=.004,max_ray_distance=.01,margin=12,normal_space='TANGENT')
img.filepath_raw=out; img.file_format='PNG'; img.save(); print('done',time.time()-t)
