"""Fit the hand-worked fastenings to the exact Livery animation armature."""
from pathlib import Path
import sys,json,bpy,hashlib
from mathutils import Matrix
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def produce(ed):
    import patina_metal,sienna_chain
    patina_metal.Forge.chain=sienna_chain.chain
    bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Iris'/ed/'Livery.blend'),load_ui=False)
    scene=bpy.context.scene
    rig=scene.objects['SK_Rigger_Livery'].parent
    assert rig.name=='Armature' and len(rig.data.bones)==64 and abs(scene.unit_settings.scale_length-.01)<1e-6
    rig.data.pose_position='REST'
    src=R/'Art/Player/Loom'/ed/'SK_Rigger_LoomCoat.fbx'
    bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,colors_type='SRGB')
    obj=scene.objects['SK_Rigger_LoomCoat']
    imported=obj.parent
    assert max(abs(v) for row in obj.matrix_world-Matrix.Identity(4) for v in row)<.001
    for mat in obj.data.materials:
        target=mat.name.split('.')[0]
        other=bpy.data.materials.get(target)
        if other and other!=mat:other.name='Legacy'+target
        mat.name=target
    obj.parent=rig
    for mod in obj.modifiers:
        if mod.type=='ARMATURE':mod.object=rig
    bpy.data.objects.remove(imported,do_unlink=True)
    stats=patina_metal.install(obj,ed)
    m=obj.data
    if ed=='Marl':sienna_chain.check(m,stats)
    assert all(len(p.vertices)==3 for p in m.polygons)
    assert set(x.name for x in m.materials)=={'Brass','Thread','Twill','Leather'}
    assert all(v.groups and abs(sum(w.weight for w in v.groups)-1)<.002 for v in m.vertices)
    assert m.uv_layers.active and m.color_attributes['Base']
    m.color_attributes.active_color=m.color_attributes['Base']
    obj.name=m.name='SK_Rigger_SiennaCoat'
    out=R/'Art/Player/Sienna'/ed
    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj,rig):o.hide_set(False);o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    dst=out/'SK_Rigger_SiennaCoat.fbx'
    bpy.ops.export_scene.fbx(filepath=str(dst),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    meta=dict(vertices=len(m.vertices),triangles=len(m.polygons),slots=[x.name for x in m.materials],bones=len(rig.data.bones),
              sha256=sha(dst),loom_sha256=sha(src),metal=stats)
    (out/'Coat.json').write_text(json.dumps(meta,indent=2))
    print('Coat PASS',ed,meta['triangles'],flush=True)
for ed in ('Brine','Marl'):produce(ed)
