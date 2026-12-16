"""Fit the complete Silk head. Apply repairs before growing any new fibres."""
from pathlib import Path
import sys,bpy,hashlib,json,importlib
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
def run(ed):
 src=R/'Art/Player/Enamel'/ed
 d=R/'Art/Player/Silk'/ed;d.mkdir(parents=True,exist_ok=True)
 prior=json.loads((src/'Sculpt.json').read_text())
 bpy.ops.wm.open_mainfile(filepath=str(src/'Sculpt.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Enamel'];rig=face.parent;mesh=face.data
 import silk_repairs,silk_brows,silk_fit,silk_hair
 results={}
 for helper in (silk_repairs,silk_brows,silk_hair):
    results[helper.__name__]=helper.install(face,rig,ed)
    print('Completed',helper.__name__,ed,flush=True)
 results['ornaments']=silk_fit.decorate(face,rig,ed)
 results['projection']=silk_fit.fit(face,ed)
 print('Finished',ed,flush=True)
 face.name=mesh.name='SK_Rigger_Silk'
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
 keys=mesh.shape_keys.key_blocks
 assert list(keys.keys())[1:]==prior['shapes']
 assert mesh.has_custom_normals
 assert set(m.name for m in mesh.materials)==set(prior['slots'])|{'Silk','Brow','Chased'}|({'Faience'} if ed=='Marl' else set())
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Silk.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(beard=prior['beard'],lash=prior['lash'],oral=prior['oral'],silk=results,sha256=hashlib.sha256((d/'SK_Rigger_Silk.fbx').read_bytes()).hexdigest(),vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
 (d/'Sculpt.json').write_text(json.dumps(report,indent=2,default=str))
 print('SCULPT',ed,report,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):run(ed)
