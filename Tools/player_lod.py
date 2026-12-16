"""Optional offline LOD for the two unhooded previews.

Run with Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1
-P Tools/player_lod.py [-- Brine Marl]. The source .blend and .glb stay untouched.
Only the reduced GLB and its QA record are published under each edition.
"""
from pathlib import Path
import bpy, re, json, struct, hashlib, sys, time, tempfile
import numpy as np

R=Path(__file__).resolve().parents[1]
P=R/'Previews'
# Keep relief around the face, cuff rims, belt fastening and shoulder edges.
RATIO={'Belt':.32,'Boot':.24,'Coat':.34,'Face':.46,'Gloves':.165,
       'Hide':.52,'Legs':.34,'Mantle':.39,'Sleeves':.73,'Trim':.36}
CLIPS={'A_Rigger_'+k:v for k,v in [('BodyExamine',174),('BodyReach',46),('Stand',216),('Walk',56),('Sprint',38)]}

def unpack(path):
    stream=path.read_bytes()
    magic,version,total,n,tag=struct.unpack_from('<4sIII4s',stream)
    assert (magic,version,total,tag)==(b'glTF',2,len(stream),b'JSON')
    return json.loads(stream[20:20+n]),stream[20+n:]
def to_metres(path):
    doc,binary=unpack(path)
    for j in doc['scenes'][0]['nodes']:
        node=doc['nodes'][j]
        assert 'matrix' not in node
        node['scale']=[v*.01 for v in node.get('scale',[1.,1.,1.])]
    blob=json.dumps(doc,separators=(',',':')).encode()
    blob+=b' '*(-len(blob)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(blob)+len(binary),len(blob),b'JSON')+blob+binary)

def digest(data):
    return hashlib.sha256(data).hexdigest()
def audit(path):
    doc,chunk=unpack(path)
    binary=memoryview(chunk)[8:]
    def view(index):
        buf=doc['bufferViews'][index]
        offset=buf.get('byteOffset',0)
        return binary[offset:offset+buf['byteLength']]
    def read(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and not a.get('normalized')
        dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        out=np.frombuffer(view(a['bufferView']),dtype,count=a['count']*width,offset=a.get('byteOffset',0)).reshape((-1,width))
        assert np.isfinite(out).all()
        return out
    textures=sorted(digest(view(i['bufferView'])) for i in doc.get('images',[]))
    materials={};names=[];parts=[];used=set();bones=None;sections=0;worst=0
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        joints=doc['skins'][node['skin']]['joints']
        keys=[doc['nodes'][i]['name'] for i in joints]
        assert len(set(keys))==64
        if bones is None:bones=keys
        assert keys==bones
        names.append(node['name'])
        for p in doc['meshes'][node['mesh']]['primitives']:
            attr=p['attributes'];sections+=1
            xyz=read(attr['POSITION']);uv=read(attr['TEXCOORD_0']);n=read(attr['NORMAL'])
            w=read(attr['WEIGHTS_0']);idx=read(attr['JOINTS_0'])
            assert len(xyz)==len(uv)==len(n)==len(w)==len(idx) and 'JOINTS_1' not in attr
            worst=max(worst,float(np.abs(w.sum(axis=1)-1).max()))
            assert worst<1.e-4 and w.min()>=0 and w.max()<=1.00001 and idx.max()<len(keys)
            used.update(keys[j] for j in np.unique(idx[w>.0001]))
            indices=read(p['indices'])
            assert indices.max()<len(xyz) and len(indices)%3==0 and p.get('mode',4)==4
            k=doc['materials'][p['material']]['name']
            materials[k]=materials.get(k,0)+len(indices)//3
            parts.append(xyz)
    clips={}
    for clip in doc['animations']:
        k=clip['name'];end=0.
        for sample in clip['samplers']:
            times=read(sample['input'])[:,0]
            assert np.all(np.diff(times)>0) and len(read(sample['output']))==len(times)
            end=max(end,float(times[-1]-times[0]))
        clips[k]=round(end*60)
    assert clips==CLIPS,clips
    box=np.vstack([np.min([p.min(0) for p in parts],0),np.max([p.max(0) for p in parts],0)])
    return dict(meshes=names,triangles=sum(materials.values()),by_material=materials,primitives=sections,
                bytes=path.stat().st_size,frames=clips,bones=bones,influencing_bones=sorted(used),images=textures,
                max_weight_error=worst,box_cm=box.tolist())

def reduce_part(obj,ratio):
    # Collapse the undeformed mesh upstream of skinning. Vertex-group and corner
    # data follow the collapsed edges. No new mesh projection or texture baking.
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False);obj.select_set(True);bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new('Silhouette','DECIMATE')
    mod.decimate_type='COLLAPSE';mod.ratio=ratio;mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert any(m.type=='ARMATURE' for m in obj.modifiers)
    assert obj.data.uv_layers.active
    obj.data.uv_layers.active.name='Atlas'
    # Normalize after removing sub-pixel influences created by interpolation.
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    obj.data.update()

def batch(parts,keys,name):
    # Only combine surfaces sharing the same skeleton and shading set.
    bpy.ops.object.select_all(action='DESELECT')
    selected=[parts.pop(k) for k in keys]
    for p in selected:p.select_set(True)
    active=selected[0];bpy.context.view_layer.objects.active=active
    bpy.ops.object.join()
    active.name='SK_Rigger_'+name
    parts[name]=active

def reimport(path,expected):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.render.fps=60
    bpy.ops.import_scene.gltf(filepath=str(path))
    bodies=[scene.objects[name] for name in expected]
    assert len(bodies)==len([o for o in scene.objects if o.type=='MESH' and o.find_armature()])
    rig=bodies[0].find_armature()
    assert rig and len(rig.data.bones)==64 and all(o.find_armature()==rig for o in bodies)
    assert all(all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.0001 for v in o.data.vertices) for o in bodies)
    for track in rig.animation_data.nla_tracks:track.mute=True
    motion={}
    for k,N in CLIPS.items():
        rig.animation_data.action=bpy.data.actions[k]
        origins=[]
        for f in [1,N//4+1,N//2+1,3*N//4+1,N+1]:
            scene.frame_set(f)
            origins.append([tuple(rig.matrix_world@rig.pose.bones[j].head) for j in ('foot_L','hand_L','hand_R','head')])
        samples=np.asarray(origins)
        span=np.linalg.norm(samples-samples[:1],axis=2).max()
        assert np.isfinite(samples).all() and span>.001 and span<2.,(k,span)
        motion[k]=round(float(span),6)
    return motion

def publish(edition):
    folder=P/edition
    start=time.monotonic()
    before=audit(folder/'Unhood.glb')
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Unhood_Studio.blend'),load_ui=False)
    scene=bpy.context.scene;rig=scene.objects['Armature']
    parts={o.name.removeprefix('SK_Rigger_'):o for o in scene.objects if o.type=='MESH' and o.name in before['meshes']}
    assert set(parts)==set(RATIO),list(parts)
    rig.data.pose_position='REST'
    for k,ratio in RATIO.items():
        reduce_part(parts[k],ratio)
        print('LOD REDUCED',edition,k,len(parts[k].data.polygons),flush=True)
    batch(parts,['Coat','Belt','Trim','Legs'],'Tailoring')
    batch(parts,['Hide','Mantle'],'Leather')
    rig.data.pose_position='POSE'
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [*parts.values(),rig]:obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    with tempfile.TemporaryDirectory(dir=folder,prefix='.lod-') as tmp:
        temp=Path(tmp)/'Unhood_LOD1.glb'
        bpy.ops.export_scene.gltf(filepath=str(temp),export_format='GLB',use_selection=True,
            export_tangents=True,export_image_format='AUTO',export_animations=True,export_animation_mode='ACTIONS',
            export_frame_range=False,export_force_sampling=True,export_yup=True,export_skins=True,export_def_bones=True)
        to_metres(temp)
        after=audit(temp)
        assert before['bones']==after['bones']
        assert before['influencing_bones']==after['influencing_bones'],set(before['influencing_bones'])-set(after['influencing_bones'])
        assert set(before['by_material'])==set(after['by_material'])
        assert before['images']==after['images']
        assert after['triangles']<.56*before['triangles']
        assert after['primitives']<before['primitives']
        drift=float(np.max(np.abs(np.array(after['box_cm'])-np.array(before['box_cm']))))
        assert drift<1.5,drift
        motion=reimport(temp,after['meshes'])
        data=dict(source=before,lod1=after,max_bounds_change_cm=round(drift,5),sampled_joint_motion_m=motion,
                  triangles_saved_pct=round(100*(1-after['triangles']/before['triangles']),2),
                  seconds=round(time.monotonic()-start,1))
        temp.replace(folder/temp.name)
        (folder/'Unhood_LOD1.json').write_text(json.dumps(data,indent=2))
        print('LOD PASS',edition,before['triangles'],after['triangles'],before['primitives'],after['primitives'],data['seconds'],flush=True)

if __name__=='__main__':
    editions=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']
    for edition in editions:
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition):raise ValueError('Invalid edition')
        publish(edition)
