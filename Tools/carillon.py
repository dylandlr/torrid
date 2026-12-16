"""The crossing hoopoe. Rigid pin joints, measured in centimetres at 60 Hz."""
import bpy,sys,json,math
from math import sin,cos,tau,pi,radians as rad
from mathutils import Vector as V, Matrix
from pathlib import Path
from collections import defaultdict
import numpy as np
R=Path(__file__).resolve().parents[1]
D=R/'Art/Carillon';D.mkdir(exist_ok=True)
out=R/'Saved/Studio/frames/Blender';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system='METRIC';S.unit_settings.scale_length=.01
S.render.fps=60;S.frame_start=1;S.frame_end=181
xyz=[];faces=[];colors=[];ids=defaultdict(list);slots=[]
gold=(.96,.62,.234);bronze=(.46,.17,.055);ink=(.015,.024,.041);jade=(.026,.26,.234);light=(.092,.5,.455)
ivory=(.97,.815,.51);red=(.82,.089,.019);blue=(.022,.065,.114)
parts={}
def joint(name,point,parent='Root'):
    parts[name]=(V(point),parent)
def vertex(q,c):
    ids[bone].append(len(xyz));xyz.append(tuple(q));colors.append((*c,1));return len(xyz)-1
def face(idx):
    faces.append(idx);slots.append(slot)
def lathe(a,b,profile,col,n=20,ratio=1.,closed=False,up=(0,0,1)):
    a,b=V(a),V(b);d=b-a;axis=d.normalized()
    u=V(up).cross(axis)
    if u.length<.01:u=V((0,1,0)).cross(axis)
    u.normalize();v=axis.cross(u)
    bands=[]
    for t,r,*bend in profile:
        ctr=a+t*d+(bend[0] if bend else 0)*v
        ring=[vertex(ctr+r*(cos(tau*i/n)*u+ratio*sin(tau*i/n)*v),col) for i in range(n)]
        bands.append(ring)
    for l,h in zip(bands,bands[1:]+(bands[:1] if closed else [])):
        for k in range(n):
            j=(k+1)%n
            face([l[k],l[j],h[j],h[k]])
    if not closed:
        for ring in (bands[0][::-1],bands[-1]):
            ctr=vertex(np.mean([xyz[i] for i in ring],axis=0),col)
            for j in range(n):face([ctr,ring[j],ring[(j+1)%n]])
def tube(a,b,r,c,n=14):
    lathe(a,b,[(0,r*.84),(.07,r),(.93,r),(1,r*.84)],c,n)
def hub(x,y,z,r,h,c,n=22):
    tube((x,y-h/2,z),(x,y+h/2,z),r,c,n)
def rim(x,y,z,r,w,h,c,n=32):
    lathe((x,y-h/2,z),(x,y+h/2,z),[(0,r-w), (0,r-.05),(.2,r),(.8,r),(1,r-.05),(1,r-w)],c,n,closed=True)
def bead(p,r,c,n=12):
    delta=V((0,0,r));lathe(V(p)-delta,V(p)+delta,[((1-cos(i*pi/8))/2,r*sin(i*pi/8)) for i in [.18,1,2,3,4,5,6,7,7.82]],c,n)
def pin(x,y,z,k,r):
    hub(x,y,z,r,.84,bronze)
    hub(x,y+.45*k,z,r*.83,.23,gold)
    hub(x,y+.63*k,z,r*.48,.19,blue,8)
    hub(x,y+.76*k,z,r*.27,.15,ivory,6)
def quill(a,b,r,c,side=0):
    a,b=V(a),V(b)
    up=(0,side,0) if side else (0,0,1)
    lathe(a,b,[(0,.32*r),(.34,.96*r),(.63,r),(.86,.67*r),(.965,.33*r),(1,.035*r)],c,10,.19,up=up)
    perp=(b-a).normalized();normal=V(up)-perp*V(up).dot(perp);normal.normalize()
    tube(a.lerp(b,.16)+normal*(.152*r),a.lerp(b,.86)+normal*(.16*r),.068,gold,6)
    bead(a.lerp(b,.73)+normal*(.19*r),.204,ivory if c!=gold else red,8)
joint('Root',(0,0,0),None)
joint('Axle',(0,0,14))
joint('Gorget',(4,0,19),'Axle')
joint('Head',(8,0,24),'Gorget')
joint('Crown',(8,0,27),'Head')
joint('Tail',(-6,0,15),'Axle')
joint('Hammer',(27,0,21),'Head')
slot=0;bone='Root'
# Fixed, fluted rail. Each ankle has three forward toes and a heel hook.
tube((-5,0,.35),(6,0,.35),.42,bronze)
for k in [-1,1]:
    a='L' if k>0 else 'R'
    joint('Shin'+a,(0,3*k,2));joint('Thigh'+a,(-3,3*k,8),'Shin'+a)
    joint('Wing'+a,(3,5.25*k,18),'Axle')
    joint('Train'+a,(1,7.6*k,17),'Wing'+a)
    joint('Idle'+a,(-4.24,7.6*k,17),'Wing'+a)
    bone='Root';y=3*k
    for j in [-1,0,1]:
        tube((0,y,1.65),(3.65,y+.83*j,.65),.275,gold,8)
        tube((3.65,y+.83*j,.65),(3.98,y+.89*j,-.48),.21,bronze,8)
    tube((0,y,1.65),(-2.44,y,.24),.375,bronze)
    pin(0,y,2,k,1.1)
    bone='Shin'+a
    tube((0,y,2),(-3,y,8),.55,blue)
    tube((-.65,y,3.3),(-1.75,y,5.5),.71,gold)
    tube((.26,y+.58*k,2.2),(-2.75,y+.58*k,8.1),.13,ivory,8)
    pin(-3,y,8,k,1.12)
    bone='Thigh'+a
    tube((-3,y,8),(0,y,14),.82,jade)
    tube((-2.31,y+.84*k,9.1),(-.31,y+.84*k,13.12),.19,gold,8)
    pin(0,y,14,k,1.4)
bone='Axle'
lathe((-10,0,15),(7.7,0,16),[(0,.5),(.1,2.7),(.3,4.8),(.46,5.67),(.62,5.85),(.81,5.28),(.95,3.6),(1,.8)],jade,32,1.11)
for j in range(4):
    t=.62+.052*j; r=5.85-3*(t-.62)
    lathe((-10,0,15),(7.7,0,16),[(t,r+.01),(t+.01,r+.15),(t+.026,r+.09),(t+.035,r-.12)],gold if j%2 else bronze,32,1.11)
bone='Gorget'
lathe((3,0,18),(8,0,24),[(0,4.7),(.25,4.6),(.5,3.64),(.83,3.24),(1,3.36)],blue,26)
for i in range(4):
    q=V((4.7,0,20))+V((.655,0,.75))*i
    tube(q,q+V((.29,0,.36)),4.09-.23*i,ivory if i%2 else gold,26)
bone='Head'
lathe((3.5,0,24),(13.7,0,24),[(0,.32),(.16,3.26),(.39,4.12),(.61,3.89),(.83,2.94),(1,1.28)],light,32,1.08)
lathe((11.9,0,24),(27,0,21),[(0,1.75),(.13,1.38,.5),(.41,.89,1),(.74,.58,.81),(1,.38)],gold,20,.83)
for k in (-1,1):
    tube((13,k*1.31,23.88),(21.6,k*.63,22.98),.088,ink,8)
    hub(9.53,k*3.79,24.9,2.07,.74,blue,32)
    rim(9.53,k*4.23,24.9,1.79,.36,.41,gold)
    slot=1;hub(9.53,k*4.43,24.9,1.38,.28,red,26)
    hub(9.53,k*4.65,24.9,.82,.26,ink,26)
    bead((9.9,k*4.83,25.24),.23,ivory);slot=0
    for j in range(7):
        t=pi*.1+j*.43
        hub(9.53+1.64*cos(t),4.47*k,24.9+1.64*sin(t),.094,.14,ivory,7)
    tube((6.1,k*3.14,26.5),(1.3,k*3.68,27.54),.26,gold)
bone='Hammer';bead((27,0,21),1.06,bronze,20)
bone='Crown'
for j in range(7):
    u=j/6;t=.31+1.31*u
    e=V((8-11*cos(t),.15*j-.45,27+9*sin(t)))
    quill((8,0,27),e,.91,red if j in (1,4,6) else gold,-1)
    bead(e.lerp(V((8,0,27)),.15),.47,blue)
bone='Tail'
for i in range(-3,4):
    quill((-6,i*.63,15),(-25+1.62*abs(i),i*2.16,19-.69*abs(i)),1.41,jade if i%2 else blue)
for k in (-1,1):
    a='L' if k==1 else 'R'
    bone='Wing'+a
    for j in range(7):
        quill((3,k*5.12,18.5),(-15.6+j*1.77,k*(6.54+.06*j),21-j*1.54),1.12,[blue,jade,light,bronze][j%4],k)
    tube((3,5.55*k,18),(-4.9,6.17*k,21),.68,gold)
    for j in range(5):
        quill((3,k*5.81,18.4),(-6.9+1.79*j,k*6.35,22+.73*j),1.05,light if j%2 else jade,k)
    bone='Wing'+a
    for x,r,n,bname in [(1,3.28,20,'Train'),(-4.24,1.96,12,'Idle')]:
        y=k*7.6
        hub(x,k*6.43,17,.56,2.54,bronze)
        bone=bname+a
        rim(x,y,17,r-.13,.4,.48,gold,2*n)
        for j in range(n):
            t=(j+(.5 if n==12 else 0))*tau/n
            def pt(w):return (x+w*cos(t),y,17+w*sin(t))
            tube(pt(r-.25),pt(r+.14),.206,bronze,6)
            if j%4==0:tube(pt(.3),pt(r-.34),.17,gold,8)
        pin(x,y,17,k,.92)
        bone='Wing'+a
# Fixed platform and an adjustable resonating button on the cast bronze loop.
bone='Root'
tube((27.391,0,12.84),(27.391,0,13.86),2.27,gold,30)
tube((27.391,0,13.76),(27.391,0,14.071),2.06,blue,30)
def attach(data):
    o=bpy.data.objects.new(data.name,data);S.collection.objects.link(o);return o
rig=attach(bpy.data.armatures.new('Armature'))
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,(p,parent) in parts.items():
    b=rig.data.edit_bones.new(name);b.head=p;b.tail=p+V((0,1,0))
    if parent:b.parent=rig.data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
m=bpy.data.meshes.new('SK_Carillon');obj=attach(m)
m.from_pydata(xyz,[],faces);m.update()
obj.parent=rig;obj.modifiers.new('Pivots','ARMATURE').object=rig
for name,indices in ids.items():obj.vertex_groups.new(name=name).add(indices,1.,'REPLACE')
m.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',np.float32(colors).ravel())
for name in ('Brass','Pointer'):m.materials.append(bpy.data.materials.new('M_Tessera_'+name))
uv=m.uv_layers.new(name='UVMap')
for poly,surface in zip(m.polygons,slots):
    poly.material_index=surface;poly.use_smooth=len(poly.vertices)==4
    drop=max(range(3),key=lambda j:abs(poly.normal[j]))
    for j in poly.loop_indices:
        p=xyz[m.loops[j].vertex_index]
        uv.data[j].uv=(.5+p[(drop+1)%3]/31,.5+p[(drop+2)%3]/31)
m.update();m.calc_loop_triangles()
# Symmetric double cranks keep both hip pins level. The hammer descends
# onto the button at 1.5 seconds, before the wings fold.
def ease(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def rot(p,deg):return Matrix.Rotation(rad(deg),3,'Y')@V(p)
def act(name,angle=0,shift=None,axis='Y'):
    p=rig.pose.bones[name];p.rotation_mode='QUATERNION'
    p.rotation_quaternion=Matrix.Rotation(rad(angle),3,axis).to_quaternion()
    p.keyframe_insert(data_path='rotation_quaternion')
    if shift is not None:
        p.location=shift;p.keyframe_insert(data_path='location')
samples={}
for f in range(1,182):
    S.frame_set(f);t=(f-1)/60
    prime=ease((t-.16)/.8)*(1-ease((t-1.16)/.34))
    peck=ease((t-1.16)/.34)*(1-ease((t-1.5)/.48))
    fan=ease((t-.15)/.95)*(1-ease((t-1.54)/1.34))
    bend=7*prime-9*peck
    offset=rot((-3,0,6),bend)-V((-3,0,6))+rot((3,0,6),-bend)-V((3,0,6))
    act('Axle',-8*prime+7*peck,offset)
    act('Gorget',-5*prime+2*peck)
    act('Head',-9*prime+2*peck)
    act('Tail',10*prime-12*peck)
    act('Crown',-19*fan)
    for k,a in [(-1,'R'),(1,'L')]:
        act('Shin'+a,bend);act('Thigh'+a,-2*bend)
        act('Wing'+a,-k*44*fan,axis='Z')
        act('Train'+a,-360*t/3);act('Idle'+a,600*t/3)
    bpy.context.view_layer.update()
    pose=rig.pose.bones
    for k,a in [(-1,'R'),(1,'L')]:
        end=pose['Thigh'+a].matrix@V((3,0,6))
        assert (end-pose['Axle'].head-V((0,k*3,0))).length<.0001
    hit=pose['Hammer'].head
    samples[f]=[round(v,5) for v in hit]
print('HAMMER',samples[91],'lowest',min(p[2] for p in samples.values()),flush=True)
print('GEO',len(parts),len(xyz),len(m.loop_triangles),flush=True)
bpy.context.preferences.filepaths.save_version=0
S.frame_set(1)
assert abs(samples[91][2]-1.06-14.071)<.001
assert min(samples.values(),key=lambda x:x[2])==samples[91]
assert samples[1]==samples[181]
if '--export' in sys.argv:
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for anim in (False,True):
        obj.select_set(not anim)
        key='A_Carillon' if anim else 'SK_Carillon'
        rig.data.pose_position='POSE' if anim else 'REST';bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(D/(key+'.fbx')),check_existing=False,use_selection=True,
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
            object_types={'ARMATURE'} if anim else {'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
            add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
            mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,colors_type='SRGB',
            embed_textures=False,path_mode='STRIP',bake_anim=anim,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    (D/'Measure.json').write_text(json.dumps(dict(joints=list(parts),triangles=len(m.loop_triangles),hammer=samples),indent=1))

if '--measure' in sys.argv:
    print('MIN',min(samples.values(),key=lambda p:p[2]))
else:
    exec(compile((R/'Tools/carillon_view.py').read_bytes(),'carillon_view.py','exec'))
