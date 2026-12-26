"""Film joint positions on one plain figure, so that only the movement differs between two clips. Needs Blender's Python module.
    python film.py IN.npz OUTDIR [--view side|front|three] [--size 540x720]
IN.npz holds P (frames, joints, xyz; metres, +X left, +Y up, +Z ahead) at 60 frames a second. Writes every second frame."""
import sys,argparse,os
import numpy as np
import bpy
from mathutils import Matrix,Vector
import capture
J=capture.J
a=argparse.ArgumentParser();a.add_argument('src');a.add_argument('out');a.add_argument('--view',default='three');a.add_argument('--size',default='540x720');a.add_argument('--frames',type=int,default=0);a.add_argument('--start',type=int,default=0);a.add_argument('--stop',type=int,default=0);a.add_argument('--engine',default='CYCLES')
a=a.parse_args()
P=np.load(a.src)['P'];P=P[::2];P=np.stack([P[...,0],-P[...,2],P[...,1]],-1)         # to Blender: he walks towards -Y
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def mat(n,c,r=.6):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;m.diffuse_color=(*c,1);return m
SKIN=mat('body',(.52,.50,.46));NEAR=mat('right',(.62,.30,.16));DARK=mat('boots',(.10,.09,.08));JOINT=mat('joints',(.2,.19,.18))
def loft(name,rings,m,seg=20):
    """rings: (distance along Z from 0 to 1, half width, half depth, shift ahead)"""
    v,f=[],[]
    for z,w,d,s in rings:
        for k in range(seg):t=2*np.pi*k/seg;v.append((w*np.cos(t),d*np.sin(t)-s,z))
    for r in range(len(rings)-1):
        for k in range(seg):q=(k+1)%seg;f.append((r*seg+k,r*seg+q,(r+1)*seg+q,(r+1)*seg+k))
    f+=[tuple(range(seg))[::-1],tuple(range((len(rings)-1)*seg,len(rings)*seg))]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
def limb(n,r0,r1,m,bulge=1.12):return loft(n,[(-.03,r0*.55,r0*.55,0),(0,r0*.92,r0*.92,0),(.3,(.7*r0+.3*r1)*bulge,(.7*r0+.3*r1)*bulge,0),(.7,(.3*r0+.7*r1)*1.03,(.3*r0+.7*r1)*1.03,0),(1,r1*.92,r1*.92,0),(1.03,r1*.55,r1*.55,0)],m)
B=[]   # object, from, to, side reference, real length or stretch
def put(o,i,j,ref):B.append((o,i,j,ref))
for s,m in (('L',SKIN),('R',NEAR)):
    put(limb('thigh'+s,.085,.058,m),'hip_'+s,'knee_'+s,'hips');put(limb('shin'+s,.056,.038,m),'knee_'+s,'ankle_'+s,'hips')
    put(limb('upper'+s,.050,.040,m),'shoulder_'+s,'elbow_'+s,'shoulders');put(limb('fore'+s,.040,.027,m),'elbow_'+s,'wrist_'+s,'shoulders')
    put(loft('hand'+s,[(-.05,.02,.02,0),(.3,.022,.045,0),(.9,.018,.042,0),(1.6,.012,.03,0),(1.9,.006,.015,0)],m),'wrist_'+s,'hand_'+s,'shoulders')
    put(loft('foot'+s,[(-.42,.026,.03,0),(-.3,.036,.045,0),(.3,.043,.043,0),(1,.048,.028,0),(1.06,.04,.02,0)],DARK),'ankle_'+s,'ball_'+s,'up')
    put(loft('toe'+s,[(-.1,.047,.028,0),(.4,.046,.025,0),(.9,.034,.02,0),(1.1,.015,.012,0)],DARK),'ball_'+s,'tip_'+s,'up')
put(loft('trunk',[(-.18,.10,.075,0),(0,.15,.10,0),(.25,.135,.092,0),(.6,.155,.11,0),(.85,.165,.10,0),(.98,.10,.07,0),(1.05,.05,.05,0)],SKIN),'pelvis','neck','both')
put(loft('neck',[(-.1,.05,.05,0),(.5,.045,.048,0)],SKIN),'neck','head','shoulders')
put(loft('head',[(.28,.035,.045,.0),(.42,.058,.078,.015),(.62,.072,.092,.01),(.85,.074,.092,0),(1,.055,.07,0),(1.07,.02,.03,0)],SKIN),'neck','head','face')
T=len(P)
def frame(i,j,ref,t):
    p,q=P[t,J[i]],P[t,J[j]];z=q-p;L=np.linalg.norm(z);z/=L
    x={'hips':P[t,J['hip_L']]-P[t,J['hip_R']],'shoulders':P[t,J['shoulder_L']]-P[t,J['shoulder_R']]}.get(ref)
    if ref=='both':x=.5*(P[t,J['hip_L']]-P[t,J['hip_R']])+.5*(P[t,J['shoulder_L']]-P[t,J['shoulder_R']])
    if ref=='up':x=np.cross([0,0,1.],z) if abs(z[2])<.97 else P[t,J['hip_L']]-P[t,J['hip_R']];x=x*(1 if x@(P[t,J['hip_L']]-P[t,J['hip_R']])>0 else -1)
    if ref=='face':x=np.cross(P[t,J['face']]-P[t,J['neck']],z);x=x*np.sign(x@(P[t,J['shoulder_L']]-P[t,J['shoulder_R']])+1e-9)
    x=x-z*(x@z);x/=np.linalg.norm(x);y=np.cross(z,x)
    return Matrix(((x[0],y[0],z[0]*L,p[0]),(x[1],y[1],z[1]*L,p[1]),(x[2],y[2],z[2]*L,p[2]),(0,0,0,1)))
# paving, so that a sliding foot shows
me=bpy.data.meshes.new('ground');v,f,mi=[],[],[];n=0
for i in range(-12,12):
    for k in range(-12,int(abs(P[-1,0,1])/.45)+14):
        x,y=i*.45+(k%2)*.22,-k*.45;v+=[(x,y,0),(x+.44,y,0),(x+.44,y+.44,0),(x,y+.44,0)];f.append((n,n+1,n+2,n+3));mi.append((i*7+k*13)%3);n+=4
v+=[(-60,-60,-.004),(60,-60,-.004),(60,60,-.004),(-60,60,-.004)];f.append((n,n+1,n+2,n+3));mi.append(3)
me.from_pydata(v,[],f)
for m in(mat('p1',(.36,.35,.33),.9),mat('p2',(.31,.30,.29),.9),mat('p3',(.40,.39,.36),.9),mat('gap',(.16,.155,.15),.9)):me.materials.append(m)
for p,m in zip(me.polygons,mi):p.material_index=m
sc.collection.objects.link(bpy.data.objects.new('ground',me))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.68,.75,1);w.node_tree.nodes['Background'].inputs[1].default_value=.7
su=bpy.data.lights.new('sun','SUN');su.energy=3.2;su.angle=.05;so=bpy.data.objects.new('sun',su);so.rotation_euler=(.75,.35,.5);sc.collection.objects.link(so)
cam=bpy.data.cameras.new('c');cam.lens=70;co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
W,H=map(int,a.size.split('x'));sc.render.resolution_x,sc.render.resolution_y=W,H
sc.render.engine=a.engine
if a.engine=='CYCLES':
    sc.cycles.device='CPU';sc.cycles.samples=12;sc.cycles.use_denoising=True;sc.cycles.max_bounces=2;sc.render.use_persistent_data=True
sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=92
os.makedirs(a.out,exist_ok=True)
hip=P[:,0];ts=np.arange(T);line=np.stack([np.polyval(np.polyfit(ts,hip[:,q],1),ts) for q in(0,1)],1)     # the camera moves at one steady speed
off=dict(side=(-5.2,0,.95),front=(0,-5.6,1.05),three=(-3.6,-4.0,1.25))[a.view]
for t in range(a.start,a.stop or (min(T,a.frames) if a.frames else T)):
    for o,i,j,ref in B:o.matrix_world=frame(i,j,ref,t)
    c=Vector((line[t,0]+off[0],line[t,1]+off[1],off[2]));co.location=c;co.rotation_euler=(Vector((line[t,0],line[t,1],.88))-c).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(a.out,f'{t:04d}.jpg');bpy.ops.render.render(write_still=True)
