"""Layer ocular and oral anatomy onto the signed Bell head without changing the source."""
from pathlib import Path
import sys,bpy,json,hashlib
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import player_retopo,player_chin,player_groom
def create(ed):
 assert ed in ('Brine','Marl')
 d=R/'Art/Player'/ed
 out=R/'Previews/Livery'/ed
 out.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Iris'/ed/'Blend.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Blend']
 mesh=face.data
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 bpy.context.view_layer.objects.active=face
 original=set(mesh.shape_keys.key_blocks.keys())
 topology=player_retopo.install(face,rig,ed)
 chin=player_chin.install(face,rig,ed)
 hair=player_groom.install(face,rig,ed)
 assert mesh.has_custom_normals
 shapes=list(mesh.shape_keys.key_blocks.keys())[1:]
 assert original-{'Basis'}<=set(shapes) and len(shapes)==38,shapes
 for key in mesh.shape_keys.key_blocks:key.value=0
 face.active_shape_key_index=0
 face.show_only_shape_key=False
 face.name=mesh.name='SK_Rigger_Groom'
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'Groom.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Groom.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(transferred_normals=mesh.has_custom_normals,shapes=shapes,topology=topology,chin=chin,hair=hair,vertices=len(mesh.vertices),triangles=sum(len(p.vertices)-2 for p in mesh.polygons),
             materials=[m.name for m in mesh.materials],sha256=hashlib.sha256((d/'SK_Rigger_Groom.fbx').read_bytes()).hexdigest())
 (d/'Groom.json').write_text(json.dumps(report,indent=2,default=int))
 print('PASS',ed,report,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):create(ed)
