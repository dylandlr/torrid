"""Blender glTF round trip in metre space. Verify deformation on the evaluated mesh."""
from pathlib import Path
import bpy,sys,json,numpy as np
D=Path(__file__).resolve().parents[1]/'Art/Cast'
def inspect(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=D/n
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(p/(n+'.glb')))
    print('Objects',[(x.name,len(x.data.vertices)) for x in bpy.context.scene.objects if x.type=='MESH'][:10])
    mesh,=[x for x in bpy.context.scene.objects if x.type=='MESH' and x.find_armature() is not None]
    arm,=[x for x in bpy.context.scene.objects if x.type=='ARMATURE']
    assert len(arm.data.bones)==61 and len(mesh.material_slots)==3
    assert not mesh.data.validate(),'GLB required repair'
    assert len(bpy.data.actions)==2 and len(bpy.data.images)>=9
    def evaluate(f):
        bpy.context.scene.frame_set(f)
        obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        a=np.empty(len(obj.data.vertices)*3,'f')
        obj.data.vertices.foreach_get('co',a)
        mat=np.asarray(obj.matrix_world)
        return a.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    a,b=evaluate(1),evaluate(30)
    height=np.ptp(a[:,2])
    motion=np.linalg.norm(b-a,axis=1)
    assert abs(height-json.loads((p/'Bind.json').read_text())['height_cm']/100)<.05,height
    assert np.isfinite(motion).all() and .003<motion.max()<.45,motion.max()
    print('CAST_GLTF',n,'height',round(height,4),'m, moved',int((motion>.001).sum()),'vertices, two actions',flush=True)
for n in sys.argv[sys.argv.index('--')+1:] or json.loads((D/'Roles.json').read_text(encoding='utf-8-sig')):inspect(n)
