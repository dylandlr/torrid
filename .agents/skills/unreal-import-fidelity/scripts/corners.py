"""Extract triangle corners from two interchange meshes in Blender's common world space."""
import bpy,numpy as np,sys
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
for source,out in zip(args[::2],args[1::2]):
    p=Path(source).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if p.suffix.lower()=='.fbx':
        bpy.ops.import_scene.fbx(filepath=str(p),use_anim=False,use_image_search=False)
    elif p.suffix.lower() in ('.glb','.gltf'):
        bpy.ops.import_scene.gltf(filepath=str(p),import_pack_images=False)
    else:raise ValueError(p.suffix)
    data=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.name.startswith(('UCX_','UBX_','UCP_','USP_')):continue
        m=ob.data
        if not m.polygons:continue
        m.calc_loop_triangles()
        ids=np.array([t.loops[:] for t in m.loop_triangles]).ravel()
        idx=np.array([x.vertex_index for x in m.loops])[ids]
        tr=np.array(ob.matrix_world)
        xyz=np.array([v.co[:] for v in m.vertices])@tr[:3,:3].T+tr[:3,3]
        uv=np.array([x.uv[:] for x in m.uv_layers[0].data])[ids] if m.uv_layers else np.full((len(idx),2),np.nan)
        normals=np.array([x.vector[:] for x in m.corner_normals])[ids]@np.linalg.inv(tr[:3,:3])
        normals/=np.maximum(1.e-12,np.linalg.norm(normals,axis=1,keepdims=True))
        c=m.color_attributes[0] if m.color_attributes else None
        rgb=np.array([x.color[:] for x in c.data])[ids if c.domain=='CORNER' else idx] if c else np.full((len(idx),4),np.nan)
        print('CORNERS',p.name,ob.name,len(ids)//3,'min',xyz.min(0),'max',xyz.max(0),'rgb',rgb.mean(0),flush=True)
        data.append(np.column_stack([xyz[idx],uv,normals,rgb]))
    if not data:raise ValueError('No mesh in '+p.name)
    np.save(out,np.vstack(data))
