"""Export the checked walking mechanism in centimetres with in-place stride."""
from pathlib import Path
import bpy,json,struct
from mathutils import Matrix
D=Path(__file__).resolve().parents[1]/'Art/Listener'
assert json.loads((D/'Reimport.json').read_text())['stance_intervals']==90
bpy.ops.wm.open_mainfile(filepath=str(D/'Tripod.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Listener Drive'];mesh=bpy.data.objects['Listener']
rig.name='Armature'
S.unit_settings.system='METRIC';S.unit_settings.scale_length=.01
# FBX uses centimetres. Scale positions and location curves together.
rig.data.transform(Matrix.Scale(100.,4));mesh.data.transform(Matrix.Scale(100.,4))
action=rig.animation_data.action
for f in action.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves:
    if not f.data_path.endswith('location'):continue
    for p in f.keyframe_points:
        fac=0. if f.data_path=='pose.bones["Chassis"].location' and f.array_index==1 else 100.
        p.co[1]*=fac
        p.handle_left[1]*=fac;p.handle_right[1]*=fac
    f.update()
S.frame_start=1;S.frame_end=31;S.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);bpy.context.view_layer.objects.active=rig
for anim in (False,True):
    mesh.select_set(not anim)
    key='A_Listener' if anim else 'SK_Listener'
    rig.data.pose_position='POSE' if anim else 'REST'
    bpy.context.view_layer.update()
    res=bpy.ops.export_scene.fbx(filepath=str(D/(key+'.fbx')),check_existing=False,use_selection=True,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'ARMATURE'} if anim else {'ARMATURE','MESH'},
        primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',
        bake_anim=anim,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert 'FINISHED' in res
for t in (1,8,16,31):
    S.frame_set(t)
    print('DRIVE',t,rig.pose.bones['Chassis'].head[:],rig.pose.bones['Shoe.Fore.R'].head[:])
    assert abs(rig.pose.bones['Chassis'].head.y)<.002
raw=(D/'Listener.glb').read_bytes()
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n])
for im in g['images']:
    name={'texture_diffuse':'Base','texture_metallic-texture_roughness':'MR','texture_normal':'Normal'}[im['name']]
    view=g['bufferViews'][im['bufferView']]
    off=28+n+view.get('byteOffset',0)
    data=raw[off:off+view['byteLength']]
    assert data.startswith(b'\x89PNG'),(im['name'],im['mimeType'])
    (D/('T_Listener_Shell_'+name+'.png')).write_bytes(data)
