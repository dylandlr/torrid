"""Export the two shoulder pivots in metres, keeping Rodin's own material.
Run in Blender 5.3 in a new background process. The game poses the three
corresponding native sections directly and varies the wing rates per insect.
"""
from pathlib import Path
import bpy,bmesh,json,struct,math,hashlib
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parents[1]
folder=root/'Art/Flight'
original=root/'Art/Sirocco/Cicada.glb'
docked=json.loads((folder/'Native/Index.json').read_text())
counts={r['code']:r['triangles'] for r in docked}
assert not bpy.data.filepath
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(original),import_pack_images=True)
obj,=[o for o in bpy.context.scene.objects if o.type=='MESH']
me=obj.data
scene=bpy.context.scene
scene.render.fps=60
scene.frame_start=0
scene.frame_end=120
bpy.context.preferences.filepaths.save_version=0
scene.unit_settings.system='METRIC'
world=obj.matrix_world.copy()
pts=[world@v.co for v in me.vertices]
low=Vector([min(p[j] for p in pts) for j in range(3)])
high=Vector([max(p[j] for p in pts) for j in range(3)])
factor=4./(high.x-low.x)
centre=(low+high)*.5
assert abs((high.z-low.z)*factor-1.87986)<.001
assert len(me.polygons)==50000
def empty(name,at,parent=None):
    node=bpy.data.objects.new(name,None)
    node.empty_display_type='PLAIN_AXES'
    node.empty_display_size=.075
    scene.collection.objects.link(node)
    node.parent=parent
    node.location=at
    return node
root_node=empty('Storm cicada',(0.,0.,0.))
for part,side in [('Carapace',0),('WingL',-1),('WingR',1)]:
    piece=me.copy()
    piece.name=part
    piece.transform(Matrix.Scale(factor,4)@Matrix.Translation(-centre)@world)
    bm=bmesh.new()
    bm.from_mesh(piece)
    def keep(face):
        x=face.calc_center_median().x
        return side*x>.42 if side else abs(x)<=.44
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep(f)],context='FACES')
    bm.to_mesh(piece)
    bm.free()
    piece.update()
    assert len(piece.polygons)==counts[part],(part,len(piece.polygons),counts[part])
    body=bpy.data.objects.new(part,piece)
    scene.collection.objects.link(body)
    if side:
        anchor=Vector((side*.43,.02,.94-(high.z-low.z)*factor/2))
        pivot=empty('Hinge '+part,anchor,root_node)
        body.parent=pivot
        body.location=-anchor
        for frame in range(121):
            t=frame/60
            pivot.rotation_euler.z=side*(.12+.55*math.sin(math.tau*3*t+.14*math.sin(math.tau*t)))
            pivot.keyframe_insert(data_path='rotation_euler',index=2,frame=frame,group='Wing beat')
    else:body.parent=root_node
bpy.data.objects.remove(obj,do_unlink=True)
scene.frame_set(0)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'StormCicada.blend'))
glb=folder/'StormCicada.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_animations=True,
    export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True,
    export_apply=False,export_image_format='AUTO',export_yup=True,check_existing=False)
raw=glb.read_bytes()
length=struct.unpack_from('<I',raw,12)[0]
meta=json.loads(raw[20:20+length])
assert len(meta['meshes'])==3
assert len(meta['images'])==3 and len(meta['materials'])==1
# Blender can export the two object tracks as separate clips. A player
# choosing the first clip must animate BOTH hinges on the same timeline.
clip=dict(name='Inspection',channels=[],samplers=[])
for track in meta['animations']:
    offset=len(clip['samplers'])
    for channel in track['channels']:
        clip['channels'].append(dict(channel,sampler=channel['sampler']+offset))
    for sample in track['samplers']:
        ticks=meta['accessors'][sample['input']]
        assert ticks['count']==121 and ticks['min']==[0] and ticks['max']==[2]
        clip['samplers'].append(sample)
meta['animations']=[clip]
body=json.dumps(meta,separators=(',',':')).encode()
body+=b' '*(-len(body)%4)
tail=raw[20+length:]
raw=struct.pack('<4sIII4s',b'glTF',2,20+len(body)+len(tail),len(body),b'JSON')+body+tail
glb.write_bytes(raw)
length=len(body)
assert len(meta['animations'])==1
a=meta['animations'][0]
animated={meta['nodes'][c['target']['node']]['name'] for c in a['channels'] if c['target']['path']=='rotation'}
assert {'Hinge WingL','Hinge WingR'}<=animated,animated
assert sum(meta['accessors'][p['indices']]['count']//3 for mesh in meta['meshes'] for p in mesh['primitives'])==50627
images=[]
for i in meta['images']:
    v=meta['bufferViews'][i['bufferView']]
    base=length+28+v.get('byteOffset',0)
    img=raw[base:base+v['byteLength']]
    assert struct.unpack_from('>II',img,16)==(2048,2048)
    images.append(hashlib.sha256(img).hexdigest())
original_maps=json.loads((root/'Art/Sirocco/Native/Verified.json').read_text())['Cicada']['maps']
assert set(images)==set(original_maps.values())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb),import_pack_images=True)
check=bpy.context.scene
check.render.fps=60
for side in ['L','R']:
    part=bpy.data.objects['Hinge Wing'+side]
    def angle(frame):
        check.frame_set(frame)
        return part.matrix_world.to_quaternion()
    first=angle(0)
    assert first.rotation_difference(angle(2)).angle>.25
    assert first.rotation_difference(angle(48)).angle<.001
print('Both hinges cycle in the reimported clip. Three byte-exact textures.')
print('PASS 50627 faces, two animated hinges, three 2K maps, 2 seconds at 60 Hz',flush=True)
