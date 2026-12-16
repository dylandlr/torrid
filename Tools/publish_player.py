"""Create viewable Blender scenes, self-contained animated GLBs and a round-trip report."""
from pathlib import Path
import bpy,json,struct,os
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
out=R/'Previews'/edition;out.mkdir(exist_ok=True,parents=True)
layered='SK_Rigger_Base' in json.loads((D/'Body.json').read_text())['assets']
def publish(camera,variant=None):
    key='RiggerHands' if camera else 'Rigger'
    bpy.ops.wm.open_mainfile(filepath=str(D/(key+'.blend')))
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene
    arm=bpy.data.objects['Armature']
    parts=[o for o in s.objects if o.type=='MESH' and o.name.startswith('SK_Rigger_') and o.find_armature()==arm]
    if layered and not camera:
        def wear(name):
            if variant=='Foundation':return name in ('Base','Gloves')
            return name not in ('Base','Hood' if variant=='Unhood' else 'Face')
        for obj in parts:
            obj.hide_set(not wear(obj.name.removeprefix('SK_Rigger_')))
            obj.hide_render=obj.hide_get()
        parts=[obj for obj in parts if not obj.hide_get()]
        key=variant or key
    assert len(parts)==(2 if camera or variant=='Foundation' else 10),[o.name for o in parts]
    for o in parts:
        for m in o.data.materials:
            if not m.name.startswith('M_FP_') and m.name!='RiggerPalm':continue
            m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value=m.diffuse_color
            bs.inputs['Metallic'].default_value=.84 if m.name=='M_FP_Brass' else 0.
            bs.inputs['Roughness'].default_value=.4 if m.name=='M_FP_Brass' else .57
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts+[arm]:o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    for o in s.objects:
        if o.name.startswith('Prop_'):o.hide_set(True)
    arm.animation_data.action=bpy.data.actions['A_Rigger_examine' if camera else 'A_Rigger_Walk']
    s.frame_start=1;s.frame_end=174 if camera else 56;s.frame_set(45 if camera else 3)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False;space.shading.type='MATERIAL'
            space.shading.studio_light='studio.exr'
            space.clip_start=.1;space.clip_end=3500
            view=space.region_3d
            view.view_location=(0,30,-13) if camera else (0,0,90)
            view.view_distance=73 if camera else 338
            view.view_rotation=Vector((.12,1,-.55) if camera else (-.56,1,-.07)).to_track_quat('-Z','Y')
            view.view_perspective='PERSP'
    body_clips={'A_Rigger_'+k for k in ('Walk','Stand','Sprint')}
    if layered:body_clips.update(('A_Rigger_BodyExamine','A_Rigger_BodyReach'))
    if not camera:
        for a in list(bpy.data.actions):
            if a.name not in body_clips:bpy.data.actions.remove(a)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+'_Studio.blend')),compress=True)
    glb=out/(key+'.glb')
    # Only the new clips go into the portable comparison. All authored actions remain in the .blend.
    for act in list(bpy.data.actions):
        if not act.name.startswith('A_Rigger_'):bpy.data.actions.remove(act)
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
         export_tangents=True,export_image_format='AUTO',export_animations=True,export_animation_mode='ACTIONS',
         export_frame_range=False,export_force_sampling=True,export_yup=True,export_skins=True,export_def_bones=True)
    stream=glb.read_bytes()
    size=struct.unpack_from('<I',stream,12)[0]
    doc=json.loads(stream[20:20+size])
    for root in doc['scenes'][0]['nodes']:
        node=doc['nodes'][root]
        assert 'matrix' not in node
        node['scale']=[v*.01 for v in node.get('scale',[1.,1.,1.])]
    data=json.dumps(doc,separators=(',',':')).encode()
    data+=b' '*(-len(data)%4)
    glb.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(stream)+len(data)-size,len(data),b'JSON')+data+stream[20+size:])
    names=[node['name'] for node in doc['nodes'] if 'skin' in node]
    summary=dict(meshes=names,clips=[a['name'] for a in doc['animations']],bones=len(doc['skins'][0]['joints']))
    print('RIGGER_GLTF',key,summary,flush=True)
    assert len(names)==len(parts)
    assert len(doc['animations'])==(5 if camera or layered else 3)
    assert summary['bones']==(51 if camera else 64)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.fps=60
    bpy.ops.import_scene.gltf(filepath=str(glb))
    rig=s.objects[names[0]].find_armature()
    assert all(s.objects[n].find_armature()==rig for n in names)
    for track in rig.animation_data.nla_tracks:track.mute=True
    rig.animation_data.action=bpy.data.actions['A_Rigger_examine' if camera else 'A_Rigger_Walk']
    b=rig.pose.bones['hand.L' if camera else 'foot_L']
    positions=[]
    for f in range(1,56,3):
        s.frame_set(f);positions.append(rig.matrix_world@b.head)
    summary['excursion_m']=round(max((p-positions[0]).length for p in positions),4)
    assert summary['excursion_m']>.08
    return summary
result={'body':publish(False),'hands':publish(True)}
if layered:
    for variant in ('Foundation','Unhood'):result[variant]=publish(False,variant)
(out/'RoundTrip.json').write_text(json.dumps(result,indent=2))
print('RIGGER_GLTF_OK')
