"""Create a walk-first Blender scene and portable skinned GLB from the verified take."""
from pathlib import Path
import bpy,json,struct,os
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
D=R/'Art/Motion/Editions'/os.getenv('TORRID_TAKE','Gait')
out=R/'Previews'/D.name
out.mkdir(parents=True,exist_ok=True)
takes=json.loads((D/'Verified.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(D/'Sef_Performance.blend'))
s=bpy.context.scene
rig=bpy.data.objects['Armature']
parts=[o for o in s.objects if o.type=='MESH' and o.find_armature()==rig]
assert len(parts)==6
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='DESELECT')
for o in parts+[rig]:o.select_set(True)
bpy.context.view_layer.objects.active=rig
for a in list(bpy.data.actions):
    if not a.name.startswith('EX_Sef'):bpy.data.actions.remove(a)
rig.animation_data.action=bpy.data.actions['EX_Sef_survey']
s.frame_start=1;s.frame_end=takes['Sef_survey']['frames']
s.frame_set(1)
s.render.fps=60
glb=out/'Sef.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
        export_tangents=True,export_image_format='AUTO',export_animations=True,export_animation_mode='ACTIONS',
        export_frame_range=False,export_force_sampling=True,export_yup=True,export_skins=True)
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
print('GLB',len(doc['meshes']),[a['name'] for a in doc['animations']],flush=True)
assert len([node for node in doc['nodes'] if 'skin' in node])==6
assert all(len(skin['joints'])==66 for skin in doc['skins'])
assert set(a['name'] for a in doc['animations'])=={'EX_'+k for k,v in takes.items() if v['actor']=='Sef'}
assert all('WEIGHTS_0' in p['attributes'] and 'JOINTS_0' in p['attributes'] for m in doc['meshes'] for p in m['primitives'])
# Save a separate viewing file so the immutable performance source stays intact.
bpy.ops.object.select_all(action='DESELECT')
rig.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.type='MATERIAL'
        space.shading.studio_light='studio.exr'
        space.shading.studiolight_rotate_z=1.4
        space.clip_start=.3;space.clip_end=3500
        view=space.region_3d
        view.view_location=(0,0,90)
        view.view_distance=326
        view.view_rotation=Vector((-.71,1,-.06)).to_track_quat('-Z','Y')
        view.view_perspective='PERSP'
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
for k,label in takes['Sef_survey']['markers']:s.timeline_markers.new(label,frame=k+1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sef_Fitting.blend'),compress=True)
import runpy
runpy.run_path(str(R/'Tools/check_fitting.py'))
