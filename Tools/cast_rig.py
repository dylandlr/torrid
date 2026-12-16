"""Build two performance takes per fitted resident, preserving centimetre scale and bind pose."""
import bpy,math,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cast_groom import ornaments
R=Path(__file__).resolve().parents[1]
D=R/'Art/Cast'
cfg=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mat(slot):
    m=bpy.data.materials.new(slot)
    m.use_nodes=True
    g=m.node_tree
    bs=g.nodes.get('Principled BSDF')
    for j,k in enumerate(['Base','MR','Normal']):
        t=g.nodes.new('ShaderNodeTexImage')
        t.location=(-840,310-j*330)
        t.image=bpy.data.images.load(str(out/f'T_{name}_{slot}_{k}.png'))
        if j:t.image.colorspace_settings.name='Non-Color'
        t.image.pack()
        if k=='Base':g.links.new(t.outputs[0],bs.inputs[0])
        elif k=='MR':
            sep=g.nodes.new('ShaderNodeSeparateColor')
            sep.location=(-420,-30)
            g.links.new(t.outputs[0],sep.inputs[0])
            g.links.new(sep.outputs[1],bs.inputs['Roughness'])
            g.links.new(sep.outputs[2],bs.inputs['Metallic'])
        else:
            node=g.nodes.new('ShaderNodeNormalMap')
            node.location=(-420,-330)
            g.links.new(t.outputs[0],node.inputs['Color'])
            g.links.new(node.outputs[0],bs.inputs['Normal'])
    return m
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01;s.render.fps=60
    d=np.load(out/'Fitted.npz')
    a=d['a'];tr=d['tr'];h=float(d['h'])
    first=int(d['first']);original=int(d['original']);piv=d['piv'];digits=d['digits']
    pts,ns,uv,extra=ornaments(name,c,a[:,:3],a[:,3:6],h,first)
    top=len(a)
    verts=np.vstack([a[:,:3],pts])
    norm=np.vstack([a[:,3:6],ns])
    tri=np.vstack([tr,extra+top])
    layer=np.vstack([d['uv'],uv[extra]])
    count=len(verts)
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(),[],tri.tolist());me.update()
    assert not me.validate(), 'Invalid geometry at bind'
    me.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
    me.normals_split_custom_set_from_vertices(norm.tolist())
    layer[:,:,1]=1-layer[:,:,1]
    me.uv_layers.new(name='Atlas').data.foreach_set('uv',np.ascontiguousarray(layer,dtype='f').ravel())
    for slot in ['Coat','Skin','Wire']:me.materials.append(mat(slot))
    me.polygons.foreach_set('material_index',np.r_[d['skin'].astype('i4'),np.full(len(extra),2,'i4')])
    mesh=bpy.data.objects.new(name,me);s.collection.objects.link(mesh)
    arm=bpy.data.armatures.new(name+'_Rig')
    rig=bpy.data.objects.new('Armature',arm);s.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,A,B,parent='',world=False):
        if not world:
            A=anchor(A);B=anchor(B)
        b=arm.edit_bones.new(name);b.head=A;b.tail=B
        if parent:b.parent=arm.edit_bones[parent]
        return name
    scale=h/182.
    def anchor(v):
        if isinstance(v,np.ndarray):return v
        return np.asarray(v)*scale
    bone('root',(0,0,0),(0,0,9))
    bone('pelvis',(0,0,91),(0,0,103),'root')
    bone('spine',(0,0,103),(0,-1,122),'pelvis')
    bone('chest',(0,-1,122),(0,0,148),'spine')
    bone('neck',(0,0,148),(0,-1,157),'chest')
    bone('head',(0,-1,157),(0,-2,180),'neck')
    weights={}
    x,y,z=verts.T/scale
    def ramp(a,b,p):
        t=np.clip((p-a)/(b-a),0,1);return t*t*(3-2*t)
    torso=np.ones(count)
    for j,(side,label) in enumerate([(-1,'L'),(1,'R')]):
        w=piv[j*16];suf='_'+label
        arms=ramp(c['armSplit']-1,c['armSplit']+5.5,x*side)*ramp(152,136,z)*ramp(61,78,z)
        arms[first:original]=(x[first:original]*side>0).astype('f')
        legs=(x*side>=0 if j else x*side>0)*ramp(100,78,z)
        torso-=arms+legs
        shoulder=bone('clavicle'+suf,(side*6.,1,144),(20*side,1,142),'chest')
        bicep=bone('upper'+suf,(20*side,1,142),(26*side,1,114),shoulder)
        lower=bone('lower'+suf,(26*side,1,114),w,bicep)
        hand=bone('hand'+suf,w,w+np.array([0,-2,-10]),lower)
        palm=ramp(w[2]/scale+7,w[2]/scale-1,z);elbow=ramp(122,107,z);clav=ramp(134,145,z)
        weights[shoulder]=arms*clav;weights[bicep]=arms*(1-clav-elbow)
        weights[lower]=arms*(elbow-palm);weights[hand]=arms*palm
        for finger in range(5):
            base=16*j+1+finger*3
            parent=hand
            for k in range(3):
                t=piv[base+k]
                end=piv[base+k+1] if k<2 else t+(t-piv[base+k-1])*.7
                parent=bone('digit%d_%d'%(finger,k)+suf,t,end,parent)
                ids=np.flatnonzero((digits[:,0]==finger)&(np.clip(digits[:,1].astype(int),0,2)==k)&(side*x[first:original]>0))+first
                data=np.zeros(count);data[ids]=1;weights[parent]=data;weights[hand][ids]=0
        upper=bone('thigh'+suf,(11*side,0,91),(13*side,-2,49),'pelvis')
        shin=bone('shin'+suf,(13*side,-2,49),(15*side,0,11),upper)
        foot=bone('foot'+suf,(15*side,0,11),(15*side,-13,5),shin)
        knee=ramp(57,41,z);ankle=ramp(19,8,z)
        weights[upper]=legs*(1-knee);weights[shin]=legs*(knee-ankle);weights[foot]=legs*ankle
    eyes=h-c['eyes']/20
    cx=(c['center']-300)/20
    def driver(k,at):
        bone(k,np.array(at),np.array(at)+[0.,0.,.85],'head',True)
    for sign,side in [(-1,'L'),(1,'R')]:
        for keyname,rise in [('lidHigh',.34),('lidLow',-.31),('brow',1.41),('smile',(c['eyes']-c['mouth'])/20.)]:
            driver(keyname+'_'+side,(cx+sign*c['pitch']/20,-9.,eyes+rise))
    for keyname,row in [('jaw',c['mouth']+17),('lip',c['mouth']-6),('breath',c['nose'])]:
        driver(keyname,(cx,-9.,h-row/20))
    bpy.ops.object.mode_set(mode='OBJECT')
    sp=ramp(95,112,z);ch=ramp(114,134,z);nk=ramp(144,154,z);hd=ramp(152,161,z)
    for key,value in [('pelvis',1-sp),('spine',sp-ch),('chest',ch-nk),('neck',nk-hd),('head',hd)]:
        weights[key]=np.maximum(torso,0)*value
    for key in weights:weights[key][top:]=0.
    weights['head'][top:]=1.
    drivers=[k for k in d.files if k in arm.bones]
    moving=np.stack([d[k] for k in drivers])
    moving/=np.maximum(moving.sum(0),1.)
    for k in weights:weights[k][:top]*=1-moving.sum(0)
    for k,v in zip(drivers,moving):weights[k]=np.pad(v,(0,count-top))
    full=np.maximum(np.array(list(weights.values())),0)
    assert full.sum(0).min()>.9
    full[full<.002]=0.
    # Bound GPU influences and normalize after pruning.
    order=np.argsort(full,axis=0)
    np.put_along_axis(full,order[:-4],0.,axis=0)
    full/=full.sum(0)
    assert np.isfinite(full).all() and np.max(abs(full.sum(0)-1.))<1e-5
    for key,values in zip(weights,full):
        g=mesh.vertex_groups.new(name=key)
        for i in np.where(values>.00001)[0]:g.add([int(i)],float(values[i]),'REPLACE')
    mesh.parent=rig
    mesh.modifiers.new('Deform','ARMATURE').object=rig
    def key(name,frame,axis,angle):
        p=rig.pose.bones[name]
        q=arm.bones[name].matrix_local.to_quaternion()
        local=q.inverted()@Vector(axis)
        p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion(local,math.radians(angle))
        p.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    def move(k,f,delta):
        b=rig.pose.bones[k]
        b.location=arm.bones[k].matrix_local.to_quaternion().inverted()@Vector(delta)
        b.keyframe_insert(data_path='location',frame=f)
    def fbx(geo,prefix):
        mesh.select_set(geo);rig.select_set(True)
        result=bpy.ops.export_scene.fbx(filepath=str(out/(prefix+name+'.fbx')),check_existing=False,use_selection=True,
            global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
            object_types={'ARMATURE','MESH'} if geo else {'ARMATURE'},primary_bone_axis='Y',secondary_bone_axis='X',
            add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
            mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',
            bake_anim=not geo,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
            bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
        assert 'FINISHED' in result
    
    fbx(True,'SK_')
    def performance(reply):
        rig.animation_data_create()
        act=bpy.data.actions.new(('Reply_' if reply else 'AtWork_')+name)
        act.use_fake_user=True
        rig.animation_data.action=act
        s.frame_start=1;s.frame_end=len(d['voice']) if reply else 481
        amp=d['voice']
        for f in range(1,s.frame_end+1,2):
            t=(f-1)/60.
            theta=2*math.pi*(f-1)/(s.frame_end-1)
            beat=math.sin(theta*2)
            nod=.5-.5*math.cos(theta*3)
            work=(1.-math.cos(theta))**2/4.
            speech=float(amp[f-1]) if reply else 0.
            blink=max(math.exp(-((t-t0)/(.048 if t<t0 else .078))**2) for t0 in c['blinks'])
            turn=c['turn']
            key('spine',f,(1,0,0),.28+work*2.4+beat*.43)
            key('chest',f,(0,0,1),(-4*work+1.9*math.sin(theta))*turn)
            key('neck',f,(1,0,0),1.4+7*work-1.8*nod+speech*.9)
            key('head',f,(0,0,1),turn*(-3+13*math.sin(theta)-7*work))
            key('upper_L',f,(1,0,0),-2.5-3*work)
            key('lower_L',f,(1,0,0),-5-c['reach']*work)
            key('lower_R',f,(1,0,0),-3-3*nod)
            key('hand_L',f,(0,1,0),-5*nod)
            for j in range(1,5):
                for seg in range(3):key('digit%d_%d_L'%(j,seg),f,(0,1,0),-3*nod-4*work)
            for sign,side in [(-1,'L'),(1,'R')]:
                move('lidHigh_'+side,f,(0,-.103*blink,-.677*blink))
                move('lidLow_'+side,f,(0,-.053*blink,.511*blink))
                move('brow_'+side,f,(0.,-.024*nod,.17*beat+.08*sign*nod+.12*speech-.046*blink))
                move('smile_'+side,f,(sign*(.092*nod-.074*speech),0,.092*nod-.16*speech))
            move('jaw',f,(.033*speech,.119*speech,-.65*speech-.023*nod))
            move('lip',f,(0.,-.065*speech,.114*speech))
            move('breath',f,(0.,-.033*beat,.029*beat))
        s.frame_set(1)
        fbx(False,'A_Reply_' if reply else 'A_')
        return act
    line=performance(True)
    idle=performance(False)
    mesh.select_set(True)
    rig.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
    # Publish portable animated skins in metres. Both actions are retained in the Blender master.
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,
        export_tangents=True,export_image_format='AUTO',export_animations=True,export_animation_mode='ACTIONS',
        export_frame_range=False,export_force_sampling=True,export_yup=True,export_skins=True)
    # The FBX and source armature are in centimetres. glTF always uses metres.
    import struct
    glb=out/(name+'.glb')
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
    record=dict(name=name,height_cm=h,bones=list(arm.bones.keys()),drivers=drivers,triangles=len(tri),
                skin=int(d['skin'].sum()),fibres=len(extra),influences=int((full>0).sum(0).max()),
                vertices=count,voice_frames=len(d['voice']),voice_peak=float(d['voice'].max()),
                blinks=c['blinks'],maps={f.name:sha(f) for f in out.glob('T_*.png')},
                fbx={f.name:sha(f) for f in out.glob('*.fbx')})
    (out/'Bind.json').write_text(json.dumps(record,indent=2))
    print('CAST',name,len(tri),len(arm.bones),record['influences'],'influences',flush=True)
    
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for name in args or cfg:
    c=cfg[name];out=D/name;build()
