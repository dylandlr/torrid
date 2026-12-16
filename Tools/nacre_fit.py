"""Transfer the source nail geometry to the paired rig without re-binding it."""
from pathlib import Path
import bpy,numpy as np,json,hashlib
R=Path(__file__).resolve().parents[1]
variant='Nacre'
out=R/'Art/Rill'/variant
base=R/'Art/References/HandR'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(base/'Hand-R.glb')==json.loads((base/'Reference.json').read_text())['files']['Hand-R.glb']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(base/'Hand-R.glb'),bone_heuristic='BLENDER',import_pack_images=True)
D,=[o.data for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.polygons)==56416]
xyz,inverse=np.unique(np.array([v.co[:] for v in D.vertices])*[-100.,100.,-100.],axis=0,return_inverse=True)
faces=inverse.reshape(-1)[np.array([p.vertices[:] for p in D.polygons])]
uv=np.array([loop.uv[:] for loop in D.uv_layers[0].data])
v=len(xyz)
src=R/'Art/Rill/Ember/Hands.blend'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Armature']
rig.data.pose_position='REST'
S.frame_set(1)
obj=bpy.data.objects['SK_Ember']
mesh=obj.data
assert v==28210 and len(mesh.vertices)==2*v and len(obj.vertex_groups)==42
assert np.array_equal(faces,np.array([p.vertices[:] for p in mesh.polygons])[:len(faces)])
assert np.array_equal(uv,np.array([p.uv[:] for p in mesh.uv_layers[0].data])[:len(uv)])
idx=faces.ravel()
px=uv*[4096,-4096]+[0,4096]
fit=np.array([a.co[:] for a in mesh.vertices])[:v]
before=fit.copy()
plate=np.zeros(v)
# A local similarity preserves profile at each nail. Taper before the last joint.
for center in [(831,2525),(924,3296),(1451,3941),(2368,3902),(2961,3053)]:
    dist=np.full(v,np.inf)
    np.minimum.at(dist,idx,np.linalg.norm(px-center,axis=1))
    zone=dist<57
    sc=xyz[zone].mean(0);dc=fit[zone].mean(0)
    a=xyz[zone]-sc;b=fit[zone]-dc
    u,s,vt=np.linalg.svd(a.T@b)
    rotation=u@np.diag([1.,1.,np.linalg.det(u@vt)])@vt
    target=(xyz-sc)@rotation*(np.linalg.norm(b)/np.linalg.norm(a))+dc
    t=np.clip((108-dist)/62,0,1)
    influence=t*t*(3-2*t)
    fit+=(target-fit)*influence[:,None]
    plate=np.maximum(plate,influence)
delta=np.linalg.norm(fit-before,axis=1)
print('FIT',np.count_nonzero(delta),delta.max(),flush=True)
assert delta.max()<.36
obj.name=mesh.name='SK_'+variant
mesh.vertices.foreach_set('co',np.vstack([fit,fit*[-1,1,1]]).astype(np.float32).ravel())
layer=mesh.color_attributes['Dust']
colors=np.array([c.color[:] for c in layer.data])
colors[:,:3]=1-(1-colors[:,:3])*(.22-.19*np.tile(plate,2))[:,None]
layer.data.foreach_set('color',colors.astype(np.float32).ravel())
mesh.update()
tree=mesh.materials[0].node_tree
bs=tree.nodes['Principled BSDF']
bs.inputs['Subsurface Weight'].default_value=.145
bs.inputs['Subsurface Scale'].default_value=.15
bs.inputs['Specular IOR Level'].default_value=.375
tree.nodes['Normal Map'].inputs['Strength'].default_value=1.04
out.mkdir(exist_ok=False,parents=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=rig
rig.select_set(True);obj.select_set(True)
f=out/(mesh.name+'.fbx')
bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,
    colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
rig.data.pose_position='POSE'
rig.animation_data.action=bpy.data.actions['A_Rigger_examine'];S.frame_set(44)
(out/'Fit.json').write_text(json.dumps(dict(source=sha(src),fbx=sha(f),vertices=2*v,triangles=len(mesh.polygons),
    adjusted_per_hand=int(np.count_nonzero(delta)),max_shift_mm=float(delta.max()*10)),indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hands.blend'),compress=True)
