"""Sef at the pressure counter. Keep the fitted cast surface, garment and face UVs."""
from pathlib import Path
import bpy,math,struct
import numpy as np
from mathutils import Vector,Quaternion
root=Path(__file__).resolve().parents[1]
bank=root/'Content/Models'
out=root/'Art/Reeds'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01;s.render.fps=60
s.frame_start=1;s.frame_end=481
with (bank/'Sef.tide').open('rb') as f:
    magic,count,ni,height=struct.unpack('<4siif',f.read(16))
    a=np.fromfile(f,'<f4',8*count).reshape(-1,8)
    tri=np.fromfile(f,'<i4',ni).reshape(-1,3)
assert magic==b'FIG1'
face=np.fromfile(bank/'Sef.face','<f4').reshape(count,3)
with (bank/'Sef.rig').open('rb') as f:
    magic,total,first,npiv=struct.unpack('<4siii',f.read(16))
    piv=np.fromfile(f,'<f4',3*npiv).reshape(-1,3)[:,[1,0,2]]
    digits=np.fromfile(f,'<f4').reshape(-1,3)
assert magic==b'RIG1' and total==count and npiv==32
verts=a[:,[1,0,2]].copy();norm=a[:,[4,3,5]].copy()
me=bpy.data.meshes.new('Linn')
me.from_pydata(verts.tolist(),[],tri.tolist());me.update()
me.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
me.normals_split_custom_set_from_vertices(norm.tolist())
for name,coords in [('Atlas',a[:,6:8]),('Portrait',face[:,:2]),('Mask',np.column_stack([face[:,2],np.zeros(count)]))]:
    uv=me.uv_layers.new(name=name);arr=coords[tri.ravel()].copy();arr[:,1]=1-arr[:,1]
    uv.data.foreach_set('uv',np.ascontiguousarray(arr,dtype='f').ravel())
me.uv_layers.active_index=0;me.uv_layers[0].active_render=True
material=bpy.data.materials.new('Sef');material.use_nodes=True
nodes=material.node_tree.nodes
tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/'Art/Figures/SefColor.png'));tex.image.pack()
material.node_tree.links.new(tex.outputs[0],nodes.get('Principled BSDF').inputs[0])
me.materials.append(material)
mesh=bpy.data.objects.new('Linn',me);s.collection.objects.link(mesh)
arm=bpy.data.armatures.new('Sef_Rig')
rig=bpy.data.objects.new('Armature',arm);s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,A,B,parent=''):
    b=arm.edit_bones.new(name);b.head=A;b.tail=B
    if parent:b.parent=arm.edit_bones[parent]
    return name
bone('root',(0,0,0),(0,0,9))
bone('pelvis',(0,0,91),(0,0,103),'root')
bone('spine',(0,0,103),(0,-1,122),'pelvis')
bone('chest',(0,-1,122),(0,0,148),'spine')
bone('neck',(0,0,148),(0,-1,157),'chest')
bone('head',(0,-1,157),(0,-2,180),'neck')
weights={}
x,y,z=verts.T
def ramp(a,b,p):
    t=np.clip((p-a)/(b-a),0,1);return t*t*(3-2*t)
torso=np.ones(count)
for j,(side,label) in enumerate([(-1,'L'),(1,'R')]):
    w=piv[j*16];suf='_'+label
    arms=ramp(16.7,22.9,x*side)*ramp(152,136,z)*ramp(61,78,z)
    arms[first:]=(x[first:]*side>0).astype('f')
    legs=(x*side>=0 if j else x*side>0)*ramp(100,78,z)
    torso-=arms+legs
    shoulder=bone('clavicle'+suf,(side*6.,1,144),(20*side,1,142),'chest')
    bicep=bone('upper'+suf,(20*side,1,142),(26*side,1,114),shoulder)
    lower=bone('lower'+suf,(26*side,1,114),w,bicep)
    hand=bone('hand'+suf,w,w+np.array([0,-2,-10]),lower)
    palm=ramp(101,92,z);elbow=ramp(122,107,z);clav=ramp(134,145,z)
    weights[shoulder]=arms*clav;weights[bicep]=arms*(1-clav-elbow)
    weights[lower]=arms*(elbow-palm);weights[hand]=arms*palm
    for finger in range(5):
        base=16*j+1+finger*3
        parent=hand
        for k in range(3):
            t=piv[base+k]
            end=piv[base+k+1] if k<2 else t+(t-piv[base+k-1])*.7
            parent=bone('digit%d_%d'%(finger,k)+suf,t,end,parent)
            ids=np.flatnonzero((digits[:,0]==finger)&(np.clip(digits[:,1].astype(int),0,2)==k)&(side*x[first:]>0))+first
            data=np.zeros(count);data[ids]=1;weights[parent]=data;weights[hand][ids]=0
    upper=bone('thigh'+suf,(11*side,0,91),(13*side,-2,49),'pelvis')
    shin=bone('shin'+suf,(13*side,-2,49),(15*side,0,11),upper)
    foot=bone('foot'+suf,(15*side,0,11),(15*side,-13,5),shin)
    knee=ramp(57,41,z);ankle=ramp(19,8,z)
    weights[upper]=legs*(1-knee);weights[shin]=legs*(knee-ankle);weights[foot]=legs*ankle
bpy.ops.object.mode_set(mode='OBJECT')
sp=ramp(95,112,z);ch=ramp(114,134,z);nk=ramp(144,154,z);hd=ramp(152,161,z)
for key,value in [('pelvis',1-sp),('spine',sp-ch),('chest',ch-nk),('neck',nk-hd),('head',hd)]:
    weights[key]=np.maximum(torso,0)*value
full=np.maximum(np.array(list(weights.values())),0)
assert full.sum(0).min()>.9
full/=full.sum(0)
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
for f in range(1,482,5):
    t=(f-1)/60;theta=t*math.pi/4
    work=(1-math.cos(theta))**2/4
    nod=.5-.5*math.cos(2*theta)
    breath=math.sin(theta*2)
    key('spine',f,(1,0,0),1.5+work*4+breath*.51)
    key('chest',f,(0,0,1),-5*work+2*math.sin(theta))
    key('neck',f,(1,0,0),5+8*work-3*nod)
    key('head',f,(0,0,1),-8+18*math.sin(theta)-12*work)
    key('upper_L',f,(1,0,0),-2.5-3*work)
    key('lower_L',f,(1,0,0),-6-16*work)
    key('lower_R',f,(1,0,0),-4-4*nod)
    key('hand_L',f,(0,1,0),-5*nod)
    for j in range(1,5):
        for k in range(3):key('digit%d_%d_L'%(j,k),f,(0,1,0),-3*nod-4*work)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Rigger.blend'))
for geo,prefix in [(True,'SK_'),(False,'A_')]:
    mesh.select_set(geo);rig.select_set(True)
    result=bpy.ops.export_scene.fbx(filepath=str(out/(prefix+'Sef.fbx')),check_existing=False,use_selection=True,
        global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'} if geo else {'ARMATURE'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
        mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',
        bake_anim=not geo,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert 'FINISHED' in result
print('Sef',len(arm.bones),len(tri),full.shape,full.max(0).min(),flush=True)

