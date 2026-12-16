"""Cistern Listener. Run in Blender with --factory-startup --disable-autoexec."""
import bpy, numpy as np, math, hashlib, json
from pathlib import Path
from mathutils import Matrix, Vector
D=Path(__file__).resolve().parents[1]/'Art/Listener'
src=D/'Listener.glb'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='452c678782b1849e47ac147350c3287c1ab93f03ba55996d31e69b67d3464c62'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
S=bpy.context.scene
obj,=[o for o in S.objects if o.type=='MESH']
obj.name='Listener'
obj.data.transform(obj.matrix_world);obj.matrix_world=Matrix.Identity(4)
assert len(obj.data.polygons)==150000
v=np.array([x.co[:] for x in obj.data.vertices])
a=bpy.data.armatures.new('Cistern Listener')
rig=bpy.data.objects.new('Listener Drive',a)
S.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
def bone(key,start,end,parent=None):
    b=a.edit_bones.new(key);b.head=start;b.tail=end;b.parent=parent
    return b
hub=bone('Chassis',(0,0,0),(0,-.32,0))
legs=[]
for i,y in enumerate((-1,0,1)):
    for j,x in enumerate((-1,1)):
        label=('Fore','Waist','Hind')[i]+('.R' if j else '.L')
        H=Vector((x*(.316 if y else .420),y*.375,-.217))
        K=Vector((x*(.49 if y else .655),y*.553,-.025))
        F=Vector((x*(.617 if y else .827),y*.677,-.447))
        thigh=bone('Femur.'+label,H,K,hub)
        tibia=bone('Shank.'+label,K,F,thigh)
        pad=bone('Shoe.'+label,F,F+(F-H).normalized()*.094,tibia)
        legs.append((H,K,F,[b.name for b in (thigh,tibia,pad)],(i+j)%2))
bpy.ops.object.mode_set(mode='OBJECT')
# Partition at the pin centres. Blend only in the narrow hinge bands.
x,y,z=v.T
W=np.zeros((len(v),19))
def gate(d,width):
    t=np.clip(.5+d/width,0.,1.)
    return t*t*(3.-2*t)
for n,(H,K,F,names,phase) in enumerate(legs):
    sel=(np.sign(x)==np.sign(H.x)) & ((abs(y)<.18) if not H.y else (y*np.sign(H.y)>.18))
    along=np.array(K-H);along[2]=0;along/=np.linalg.norm(along)
    u=(v-H)@along
    hip=gate(u,.065)*sel*gate(.12-z,.08)
    # Project at the knee along the horizontal axle separation. On the shank
    # the two links run back alongside one another near the top bearing.
    shank=gate((v-K)@along-.16*(z-K.z),.056)
    pad=gate(F.z-z,.045)
    W[:,1+3*n]=hip*(1-shank)
    W[:,2+3*n]=hip*shank*(1-pad)
    W[:,3+3*n]=hip*shank*pad
W[:,0]=1.-W.sum(axis=1)
assert W.min()>-1e-7 and (W>.00001).sum(1).max()<=4
for i,key in enumerate(['Chassis']+[s for leg in legs for s in leg[3]]):
    group=obj.vertex_groups.new(name=key)
    rigid=np.flatnonzero(W[:,i]>.99999).tolist()
    assert len(rigid)>100,(key,len(rigid))
    group.add(rigid,1.,'REPLACE')
    for k in np.flatnonzero((W[:,i]>.00001)&(W[:,i]<=.99999)):
        group.add([int(k)],float(W[k,i]),'REPLACE')
obj.parent=rig
mod=obj.modifiers.new('Drive','ARMATURE');mod.object=rig
S.render.fps=30;S.frame_start=1;S.frame_end=30
Y=Vector((0,-1,0));Z=Vector((0,0,1))
stride=.28
def move(bone,delta,t,prev):
    rest=bone.bone.matrix_local
    bone.matrix_basis=rest.inverted()@prev.inverted()@delta@rest
    for k in ('location','rotation_quaternion'):bone.keyframe_insert(data_path=k,frame=t)
def orient(B,C,P,Q):
    return Matrix.Translation(P)@(C-B).rotation_difference(Q-P).to_matrix().to_4x4()@Matrix.Translation(-B)
support={}
for frame in range(31):
    u=frame/30
    shift=Y*(stride*u)+Z*(.009*math.sin(4*math.pi*u))
    body=Matrix.Translation(shift)
    move(rig.pose.bones['Chassis'],body,frame+1,Matrix.Identity(4))
    for H,K,F,names,phase in legs:
        q=u+phase*.5
        side=q%1
        swing=max(0.,side*2-1.)
        ground=stride*(math.floor(q)+.25-.5*phase)
        travel=ground+stride*(swing*swing*(3-2*swing))
        foot=F+Y*travel+Z*(.084*math.sin(math.pi*swing)**2)
        base=H+shift
        ray=(foot-base).normalized();d=(foot-base).length
        a1=(K-H).length;a2=(F-K).length
        assert abs(a2-a1)<d<a1+a2
        k=(a1*a1-a2*a2+d*d)/(2*d)
        pole=K-H;pole=(pole-ray*pole.dot(ray)).normalized()
        knee=base+ray*k+pole*math.sqrt(a1*a1-k*k)
        transforms=[orient(H,K,base,knee),orient(K,F,knee,foot),Matrix.Translation(foot-F)]
        for key,tr,parent in zip(names,transforms,[body]+transforms):move(rig.pose.bones[key],tr,frame+1,parent)
        if not swing:support[frame+1,names[2]]=foot
rig.animation_data.action.name='Listener Tripod'
errors=[]
for t in range(1,32):
    S.frame_set(t)
    feet=[(rig.pose.bones[name].head-pt).length for (f,name),pt in support.items() if t==f]
    assert len(feet)>=3
    errors.extend(feet)
assert max(errors)<.00001,max(errors)
proof=dict(triangles=len(obj.data.polygons),bones=len(a.bones),planted_samples=len(errors),max_error_m=max(errors),stride_m=stride)
print('LISTENER',proof,flush=True)
(D/'Stance.json').write_text(json.dumps(proof,indent=2))
S.frame_set(8)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Tripod.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(D/'Tripod.glb'),export_format='GLB',export_frame_range=False,export_animation_mode='ACTIONS',export_force_sampling=True)
S.render.engine='CYCLES'
S.cycles.samples=6
S.cycles.use_denoising=True
S.render.resolution_x=720;S.render.resolution_y=720;S.render.resolution_percentage=100
S.world=bpy.data.worlds.new('warm');S.world.color=(.55,.53,.5)
def attach(data):
    ob=bpy.data.objects.new(data.name,data);S.collection.objects.link(ob);return ob
cam=attach(bpy.data.cameras.new('Bench'));cam.data.type='ORTHO';cam.data.ortho_scale=2.22;S.camera=cam
cen=Vector((v.min(axis=0)+v.max(axis=0))*.5)
for offset in [(1,-2,3),(-2,2,1)]:
    ob=attach(bpy.data.lights.new('Strip','AREA'));ob.data.energy=105;ob.data.size=2
    ob.location=cen+Vector(offset);ob.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
for t in [1,8,16,23]:
    S.frame_set(t)
    cen.y=-stride*(t-1)/30
    offset=(1.6,-3,1.55);name='Tripod'+str(t)
    cam.location=cen+Vector(offset)
    cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    S.render.filepath=str(D.parents[1]/'Saved/Studio/frames/Blender'/('Listener'+name+'.png'))
    bpy.ops.render.render(write_still=True)
