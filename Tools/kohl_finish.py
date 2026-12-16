"""Export the moveable periocular assembly on each original player rig."""
from pathlib import Path
import sys,bpy,hashlib,json
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import kohl_lashes,kohl_stage
def run(ed):
 d=R/'Art/Player/Kohl'/ed
 bpy.ops.wm.open_mainfile(filepath=str(d/'Fold.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Kohl'];rig=face.parent;mesh=face.data
 lash=kohl_lashes.install(face,rig,ed)
 keys=mesh.shape_keys.key_blocks
 assert len(keys)==39 and mesh.has_custom_normals
 for m in mesh.materials:
    if m.name not in ('Cornea','Sclera','Lash','Meniscus'):kohl_stage.set_surface(m,face,m.name,ed)
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Kohl.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(lash=lash,sha256=hashlib.sha256((d/'SK_Rigger_Kohl.fbx').read_bytes()).hexdigest(),vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
 (d/'Sculpt.json').write_text(json.dumps(report,indent=2))
 print('SCULPT',ed,report,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):run(ed)
