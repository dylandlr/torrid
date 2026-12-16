"""TORRID | First-person animation study. Blender 5.3, centimetres, offline.
blender --background --factory-startup --python-exit-code 7 --python Tools/hands_rig.py -- --render
The proxy can be regenerated. Keep painted production edits in a separate .blend.
"""
import bpy
import csv
import json
import math
import sys
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
from math import radians as rad, sin, cos, pi

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Art"
with (ART/"FirstPersonClips.csv").open(encoding="utf-8-sig", newline="") as fp:
    clips = {r["clip_id"]: r for r in csv.DictReader(fp)}
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.unit_settings.system = "METRIC"
S.unit_settings.scale_length = .01
S.unit_settings.length_unit = "CENTIMETERS"
S.render.fps = 60
S.render.fps_base = 1.0
bpy.context.preferences.filepaths.save_version = 0
X,Y,Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
sides = [(-1,".L"), (1,".R")]
names = ("index", "middle", "ring", "pinky")
A = bpy.data.armatures.new("Vey_FP_source")
rig = bpy.data.objects.new("SK_Vey_FP_PROXY", A)
S.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

def bone(name, a, b, parent=None, deform=True, connected=False):
    b0 = A.edit_bones.new(name)
    b0.head, b0.tail = a, b
    if parent:
        b0.parent = A.edit_bones[parent]
        b0.use_connect = connected
    b0.use_deform = deform
    b0.roll = 0.
    return b0

bone("root",(0,-11,-16),(0,-6,-16),deform=False)
digits = {}
W = {}
for s,t in sides:
    w = W[t] = V((18*s,32,-40))
    elbow = w - 27*Y
    shoulder = V((18*s,-8,-15))
    bone("clavicle"+t,(s*4,-8,-15),shoulder,"root")
    bone("upperarm"+t,shoulder,elbow,"clavicle"+t,connected=True)
    bone("lowerarm"+t,elbow,w,"upperarm"+t,connected=True)
    bone("hand"+t,w,w+Y*6,"lowerarm"+t,connected=True)
    for i in (1,2):
        pt = elbow + Y*(i*9)
        bone("twist_0"+str(i)+t,pt,pt+Y*5,"lowerarm"+t)
    for n,pt,size,parent in (
        ("ik_wrist",w,4,"root"),
        ("pole_elbow",elbow+V((s*8,-4,-26)),5,"root"),
        ("sock_palm",w+Y*5.6+Z*1.14,1.3,"hand"+t),
        ("sock_cuff",w-Y*3+Z*3,1.3,"lowerarm"+t),
    ):
        bone(n+t,pt,pt+Y*size,parent,False)
    desc = {}
    for i, name in enumerate(names):
        x = (2.75, .92, -.95, -2.61)[i]*s
        base = w+V((x,(8.72,9.02,8.67,7.92)[i],.02))
        p = w+V((.51*x,2.75,0))
        bone("meta_"+name+t,p,base,"hand"+t)
        joints = [base.copy()]
        for length in ((3.61,2.23,1.82),(4.05,2.52,1.94),(3.81,2.38,1.8),(3.12,1.87,1.57))[i]:
            # Leave clean space between each digit during surface fusion.
            natural = math.hypot((1.4-i)*.024,1.)
            base = base+V(((1.4-i)*.19*s,1.,0)).normalized()*(length*natural)
            joints.append(base.copy())
        desc[name] = joints
    desc["thumb"] = [w+V((s*x,y,z)) for x,y,z in (
        (1.58,1.9,.14),(4.17,4.48,.8),(5.76,6.81,1.04),(6.85,8.86,1.08))]
    for name,joints in desc.items():
        parent = "hand"+t if name=="thumb" else "meta_"+name+t
        for i in range(3):
            n = f"{name}_0{i+1}"+t
            bone(n,joints[i],joints[i+1],parent,connected=(name!="thumb" or i>0))
            parent=n
        bone("tip_"+name+t,joints[-1],joints[-1]+Y*.45,parent,False,True)
    digits[t]=desc
for n in ("seed","bead"):
    # Production prop transforms are driven by the same sockets as the study.
    bone("vis_"+n,W[".L"]+Y*5.6+Z*1.14,W[".L"]+Y*6.9+Z*1.14,"sock_palm.L",False)
bpy.ops.object.mode_set(mode="POSE")
PB=rig.pose.bones
controls=A.collections.new("01  Wrist IK and elbow targets")
fingers=A.collections.new("02  Fingers and metacarpals")
body=A.collections.new("03  Arms and twist")
marks=A.collections.new("04  Socket and contact markers")
for b in A.bones:
    if b.name.startswith(("ik_","pole_","root")):
        controls.assign(b)
        b.color.palette="THEME04"
    elif b.name.startswith(("tip_","sock_","vis_")):
        marks.assign(b)
        b.color.palette="THEME09"
    elif b.name.startswith((*names,"thumb","meta_")):
        fingers.assign(b)
        b.color.palette="THEME03"
    else:
        body.assign(b)
for s,t in sides:
    ik=PB["lowerarm"+t].constraints.new("IK")
    ik.target=rig
    ik.subtarget="ik_wrist"+t
    ik.pole_target=rig
    ik.pole_subtarget="pole_elbow"+t
    ik.chain_count=2
    ik.use_stretch=False
    # Find the bend plane nearest the rest elbow to avoid a left elbow flip.
    best=(1e6,0)
    for a in range(-180,181,5):
        ik.pole_angle=rad(a)
        bpy.context.view_layer.update()
        error=(PB["lowerarm"+t].head-(W[t]-27*Y)).length
        if error<best[0]:
            best=error,a
    ik.pole_angle=rad(best[1])
    copy=PB["hand"+t].constraints.new("COPY_ROTATION")
    copy.target=rig
    copy.subtarget="ik_wrist"+t
    for i in (1,2):
        c=PB[f"twist_0{i}"+t].constraints.new("COPY_ROTATION")
        c.target=rig
        c.subtarget="ik_wrist"+t
        c.owner_space=c.target_space="LOCAL"
        c.use_x=c.use_z=False
        c.use_y=True
        c.influence=.32*i
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()
A.display_type="STICK"
marks.is_visible=False
body.is_visible=False
rig.show_in_front=False
rig["scope"]="Deformation and contact proxy. Replace all proxy geometry and materials before production."
rig["space"]="cm. Artist left is negative X. Camera looks along positive Y. Up is Z."
rig["controls"]="ik_wrist and pole_elbow on each side. Fingers are relative FK. Bone collections 03 and 04 are hidden."
rig["legend"]="60 fps. Action markers indicate visual accents. Gameplay controls every commitment."
rig["clip_plan"]="Art/FirstPersonClips.csv"

def material(name,color,rough=.55,metal=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1.)
    shader.inputs["Roughness"].default_value=rough
    shader.inputs["Metallic"].default_value=metal
    return m

mats=[
    material("01  Clay • palm",(.39,.147,.077)),
    material("02  Clay • fingertip",(.45,.145,.085)),
    material("03  Nail",(.6,.29,.18),.4),
    material("04  Waxed twill",(.012,.059,.062),.72),
    material("05  Cuff binding",(.064,.022,.011),.6),
    material("06  Brass",(.59,.318,.075),.31,.84),
    material("07  Vermilion",(.42,.027,.012),.57),
    material("08  Pearwood",(.25,.079,.018),.68),
    material("09  Glaze",(.52,.8,.82),.17,.25),
    material("10  Pip",(.134,.045,.007),.37),
    material("11  Water",(.022,.35,.43),.135,.42),
]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/"Tools"))
import hands_surface as detail
mats.extend([material("12  Cuticle",(.425,.156,.087),.59),material("13  Free edge",(.67,.392,.245),.49)])
detail.material_study(mats,ART)
glass=mats[10].node_tree.nodes.get("Principled BSDF")
glass.inputs["Emission Color"].default_value=(.01,.28,.44,1)
glass.inputs["Emission Strength"].default_value=.43

class Skin:
    def __init__(self):
        self.v=[]; self.f=[]; self.m=[]; self.weights=[]

    def ring(self,c,dx,dz,w,mat,prev=None,n=24,offset=None):
        at=len(self.v)
        for j in range(n):
            a=j*2*pi/n
            p=c+cos(a)*dx+sin(a)*dz
            self.v.append(p if offset is None else p+offset(a))
            self.weights.append(w)
        if prev is not None:
            for j in range(n):
                k=(j+1)%n
                self.f.append((prev+j,at+j,at+k,prev+k))
                self.m.append(mat)
        else:
            self.f.append(tuple(at+j for j in range(n)))
            self.m.append(mat)
        return at

    def cap(self,last,n=24):
        self.f.append(tuple(last+j for j in reversed(range(n))))
        self.m.append(self.m[-1])

    def oval(self,c,rx,ry,rz,w,m,q=Q(),n=18):
        prev=None
        for i in range(11):
            a=((i+.06)/10.12-.5)*pi
            prev=self.ring(c+q@(Y*(ry*sin(a))),q@(X*(rx*cos(a))),q@(Z*(rz*cos(a))),w,m,prev,n)
        self.cap(prev,n)

    def finish(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for m in mats:
            mesh.materials.append(m)
        for p,m in zip(mesh.polygons,self.m):
            p.material_index=m
            p.use_smooth=len(p.vertices)==4
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        S.collection.objects.link(obj)
        groups={n:obj.vertex_groups.new(name=n) for n in sorted({n for w in self.weights for n in w})}
        for i,w in enumerate(self.weights):
            assert abs(sum(w.values())-1)<.0001 and all(v>=0 for v in w.values())
            for b,v in w.items():
                if v>0:
                    groups[b].add([i],v,"REPLACE")
        obj.parent=rig
        mod=obj.modifiers.new("Weighted deformation","ARMATURE")
        mod.object=rig
        mod.use_deform_preserve_volume=False
        return obj

actors=[]
for s,t in sides:
    w=W[t]
    skin=Skin()
    cloth=Skin()
    nails=Skin()
    hand="hand"+t
    fore="lowerarm"+t
    def blend(a,b,amount):
        return {a:1-amount,b:amount} if a!=b else {a:1.}
    def sleeve_weight(y):
        track=[(-27,fore),(-18,"twist_01"+t),(-9,"twist_02"+t),(1.,hand)]
        for (start,b0),(end,b1) in zip(track,track[1:]):
            if y<=end:
                return blend(b0,b1,max(0.,(y-start)/(end-start)))
        return {hand:1.}
    last=None
    for y,width,thickness,lift in (
        (-27,3.5,3.5,.1),(-21,4.6,3.9,0),(-17,4.3,3.7,0),(-12,3.9,3.2,0),
        (-7,3.32,2.62,0),(-4,3.15,2.24,.02),(-2,2.98,2.05,0),(-1.2,2.92,1.8,.04),
        (-.5,2.86,1.7,0),(0,2.83,1.72,0),(.48,2.85,1.73,0),(1.2,3.,1.78,0),
        (2.3,3.37,1.85,0),(3.4,3.66,1.81,.01),(4.75,3.74,1.57,0),
        (5.85,3.78,1.36,-.06),(6.8,3.79,1.28,-.08),(7.6,3.74,1.23,-.07),
        (8.2,3.65,1.10,-.07),(8.7,3.45,.76,-.075),(9.1,3.04,.35,-.04)):
        # Upper surface = palm. Curve the transverse arch and stagger the knuckles.
        amount=max(0.,min(1.,(y-3.)/4.))
        def arch(a):
            return Z*(.38*amount*cos(a)**2)+Y*(amount*(-.55*cos(a)**2+.31*s*cos(a)))
        last=skin.ring(w+Y*y+Z*lift,width*X,thickness*Z,sleeve_weight(y),0,last,32,arch)
        if y>3.:
            for j in range(32):
                x=s*width*cos(j*2*pi/32)
                d=max(0.,min(3.,1.5-x/1.82))
                first=min(int(d),2)
                b0,b1="meta_"+names[first]+t,"meta_"+names[first+1]+t
                skin.weights[last+j]={hand:1-amount,b0:amount*(1-(d-first)),b1:amount*(d-first)}
    skin.cap(last,32)

    # Individual soft proximal pads, web overlap, tapered lobes and nail plates.
    for i,(digit,joints) in enumerate(digits[t].items()):
        thumb=digit=="thumb"
        pad=(.887,.918,.85,.75,1.11)[i]
        parent=hand if thumb else "meta_"+digit+t
        last=None
        chain=[f"{digit}_0{k+1}"+t for k in range(3)]
        for k,(a,b) in enumerate(zip(joints,joints[1:])):
            d=(b-a).normalized()
            x=d.cross(Z).normalized()
            z=x.cross(d).normalized()
            previous=chain[k-1] if k else parent
            nxt=chain[k+1] if k<2 else chain[k]
            rings=[(-.18,.97,.82),(-.09,1.03,.71),(0,1.05,.5)] if k==0 else []
            rings+=[(.09,1,.27),(.19,.96,.08),(.37,.935,0.),(.6,.897,0.),(.79,.9,-.05),(.91,.95,-.21),(1.,.985,-.50)]
            if k==2:
                rings=rings[:3]+[(.58,.915,0.),(.74,.858,0.),(.84,.765,0.),(.924,.556,0.),(.975,.304,0.),(1.,.08,0.)]
            for u,r,f in rings:
                v=blend(chain[k],previous if f>0 else nxt,abs(f))
                radius=pad*r*(1-.095*k)
                if thumb and k==0:
                    radius*=1.52-.56*max(0.,u)
                last=skin.ring(a.lerp(b,u),x*radius,z*radius*1.03,v,1 if k==2 else 0,last,20)
            if k==2:
                skin.cap(last,20)
                detail.pad(skin,joints,chain[2],pad)
                detail.nail(nails,joints,chain[2],pad)
    # Cuff, turned edges, foil piping and stitched vertical darts.
    last=None
    for y,rx,rz,m in [(-27,5.42,5,3),(-24,5.51,5.11,3),(-21,5.2,4.8,3),(-18,5.36,4.91,3),
                       (-16.3,4.91,4.6,3),(-15.3,5.12,4.79,3),(-13.7,4.53,4.25,3),
                       (-12,4.9,4.52,3),(-10.5,4.5,4.1,3),(-9.8,4.54,4.11,6),(-9.5,4.49,4,6),
                       (-9,4.12,3.61,3),(-8.7,4.36,3.78,4),(-8.35,4.37,3.81,5),(-8,4.2,3.6,4),
                       (-7,4.08,3.49,4),(-5.2,3.91,3.24,4),(-4.3,3.86,3.16,4),(-3.86,3.89,3.14,5),
                       (-3.58,3.71,3.,4),(-3.58,3.13,2.37,3)]:
        def gather(a):
            return (.22*max(0.,min(1.,(-y-8)/5))*(sin(8*a+.15*y)+.42*cos(13*a)))*(X*cos(a)+Z*sin(a))
        last=cloth.ring(w+Y*y,rx*X,rz*Z,sleeve_weight(y),m,last,40,gather)
    cloth.cap(last,40)
    for side in (-1,1):
        for x in (-2.53,0.,2.53):
            cloth.oval(w+Y*(-6.1)+X*x+side*Z*(3.37*(1-(x/4.1)**2)**.5),.265,.265,.23,sleeve_weight(-6.1),5)
    if s<0:
        # Porcelain lip and dark pearwood inset. Trade-specific cuffs can replace this study.
        for mat,rx,ry,z in ((5,2.12,1.85,3.33),(8,1.83,1.51,3.54),(7,1.53,.94,3.73)):
            cloth.oval(w+Y*(-6.1)+Z*z,rx,ry,.335,sleeve_weight(-6.1),mat,n=26)
        for x in (-.68,0.,.68):
            cloth.oval(w+Y*(-6.1)+X*x+Z*(4.047-.06*abs(x)),.063,.42,.076,sleeve_weight(-6.1),5)
    detail.web(skin,w,t,s)
    skin_obj=skin.finish("Skin_PROXY"+t)
    detail.surface(skin_obj,skin,w,t,s,digits[t],rig,mats)
    cuff=cloth.finish("Cuff_PROXY"+t)
    detail.cuff_uv(cuff,w)
    actors.extend([skin_obj,cuff,nails.finish("Nails_PROXY"+t)])
rig.select_set(True)
bpy.context.view_layer.objects.active=rig

# Pear pip is attached to the left palm. Scale gates are study-only control channels.
for name in ("seed","bead"):
    vis="vis_"+name
    shape=Skin()
    center=A.bones[vis].head_local.copy()
    if name=="seed":
        last=None
        for y,r in ((-.81,.05),(-.71,.34),(-.56,.49),(-.21,.565),(.15,.51),(.49,.36),(.76,.16),(.91,.04)):
            last=shape.ring(center+Y*y+Z*.52+X*y*y*.158,X*r,Z*r*.8,{vis:1},9,last)
        shape.cap(last)
        shape.oval(center+Y*.75+Z*.59,.133,.26,.15,{vis:1},7)
    else:
        shape.oval(center+Z*.42,.49,.49,.54,{vis:1},10,n=26)
    actors.append(shape.finish("Prop_PROXY_"+name))
    # Control bones affect these temporary props exclusively.
    A.bones[vis].use_deform=True

def action(name):
    ctl=bpy.data.actions.new(name)
    rig.animation_data_create()
    rig.animation_data.action=ctl
    ctl.use_fake_user=True
    ctl["phase"]="PROXY"
    ctl["duration_ms"]=int(clips[name]["duration_ms"])
    ctl["gameplay"]=clips[name]["condition"]
    ctl["source"]=clips[name]["source"]+" | "+clips[name]["function"]
    marker=ctl.pose_markers.new(clips[name]["accent"])
    marker.frame=1+round(int(clips[name]["accent_ms"])*.06)
    ctl.use_frame_range=True
    ctl.frame_start=1
    ctl.frame_end=1+round(ctl["duration_ms"]*.06)
    for b in PB:
        b.matrix_basis.identity()
    for s,t in sides:
        elbow=PB["pole_elbow"+t]
        elbow.location=V((0,0,0))
        elbow.keyframe_insert(data_path="location",frame=1,group=elbow.name)
    return ctl

def key(b,attr,f):
    b.keyframe_insert(data_path=attr,frame=f,group=b.name)

def rot(name,q,f):
    b=PB[name]
    b.rotation_mode="QUATERNION"
    rest=A.bones[name].matrix_local.to_quaternion()
    q=rest.inverted()@q@rest
    if q.dot(b.rotation_quaternion)<0:
        q.negate()
    b.rotation_quaternion=q
    key(b,"rotation_quaternion",f)

def target(t,f,p,angles):
    b=PB["ik_wrist"+t]
    b.location=V(p)-W[t]
    key(b,"location",f)
    pitch,roll,yaw=angles
    rot(b.name,Q(Z,rad(yaw))@Q(X,rad(pitch))@Q(Y,rad(roll)),f)

def pose_digits(s,t,f,curl,spread,thumb,delay=0,point=False):
    # Curl is a unit interval. Thumb opposition rotates the basal joint before tip flexion.
    for i,digit in enumerate(names):
        v=(.025 if point and i==0 else curl*(.78,.92,1.025,1.12)[i])
        k=f+delay*(3-i)
        rot("meta_"+digit+t,Q(Y,rad(s*curl*(3,1,-3,-7)[i]))@Q(X,rad(v*(1,2,4,7)[i])),k)
        for j,a in enumerate((61,76,40)):
            u=Q(X,rad((4,3,2)[j]+a*v))
            if j==0:
                u=Q(Z,rad(-s*spread*(8,2,-3,-9)[i]))@u
            # Cancel the modelling fan in the rest pose before applying the performance.
            basis=Q(Z,s*(math.atan((1.4-i)*.024)-math.atan((1.4-i)*.19)))
            u=(u if j==0 else basis@u)@basis.inverted()
            rot(f"{digit}_0{j+1}"+t,u,k+j*abs(delay))
    for j,(elev,turn) in enumerate(((27,43),(2,10),(33,14))):
        bend=Q(X,rad((1,0,1)[j]+elev*thumb))
        rot(f"thumb_0{j+1}"+t,Q(Z,rad(s*(turn*thumb)))@bend,f+(j+1)*abs(delay))

def show(f,which=None,height=0.):
    for n in ("seed","bead"):
        b=PB["vis_"+n]
        b.scale=V((1,1,1))*(1 if n==which else .0001)
        b.location=V((0,0,height if n=="bead" else 0))
        key(b,"scale",f)
        key(b,"location",f)

def pose(f,side,data,delay=0,point=False):
    pos,angles,curl,spread,thumb=data
    s,t=sides[side]
    target(t,f,pos,angles)
    pose_digits(s,t,f,curl,spread,thumb,delay,point)

low_l=((-14,31,-22), (8,42,-14), .37,.16,.52)
low_r=((14,31,-22), (8,-42,14), .4,.15,.54)
up_l=((-9.1,34,-7.2), (4,18,-13), .065,.63,.12)
listen_l=((-9.2,34,-7.5), (2,22,-11), .105,.57,.14)
seed_l=((-6.4,32,-9.27), (12,4,-12), .14,.12,.27)
seed_r=((10,34,-5), (-2,-179,63), .525,.12,.63)

def use(ctl):
    rig.animation_data.action=ctl
    rig.animation_data.action_slot=ctl.slots[0]
    S.frame_start=1
    S.frame_end=int(ctl.frame_end)

actions={}
def new(name):
    a=actions[name]=action(name)
    return int(a.frame_end)

f=new("breath")
for i,k in enumerate((1,61,112,186,f)):
    v=(0.,.41,.68,.24,0.)[i]
    for side,data in enumerate((low_l,low_r)):
        p,q,c,sp,th=data
        pose(k,side,(V(p)+V(((side-.5)*v,v*.49,v)),q,c+.081*v,sp,th))

show(1)
f=new("listen_open")
for k,l in ((1,low_l),(6,((-14,31,-20),(4,55,-13),.46,.11,.68)),
            (14,((-11.5,33,-12.5),(2,33,-11),.26,.19,.43)),(20,up_l),(f,listen_l)):
    pose(k,0,l,1 if k in (6,14) else 0)
pose(1,1,low_r)
show(1);show(13);show(16,"bead",.9);show(f,"bead",1.6)

f=new("listen_wait")
for k,l in ((1,listen_l),(54,((-8.88,33.6,-7.22),(4,17,-13),.146,.52,.2)),
            (82,up_l),(121,((-9.19,34.35,-7.8),(2,23,-11),.08,.566,.14)),(f,listen_l)):
    pose(k,0,l)
pose(1,1,low_r)
show(1,"bead",1.6);show(82,"bead",2.47);show(f,"bead",1.6)

f=new("listen_release")
for k,l in ((1,listen_l),(6,((-9.3,33,-7.9),(3,27,-11),.492,.14,.59)),
            (11,((-11.84,32.1,-14),(11,41,-17),.587,.08,.62)),(f,low_l)):
    pose(k,0,l,1 if k==6 else 0)
pose(1,1,low_r)
show(1,"bead",1.6);show(5,"bead",.62);show(8);show(f)

f=new("seed")
seed_low=((-14.,28.,-31.),(4,38,-14),.68,.09,.76)
for k,l in ((1,seed_low),(11,((-11,32,-13),(4,30,-19),.617,.09,.75)),
            (25,((-7,33,-9),(8,11,-16),.19,.14,.28)),(40,seed_l),
            (58,seed_l),(72,((-7,33.4,-9.08),(9,9,-16),.235,.24,.51)),
            (84,((-11.8,31.8,-13.6),(7,32,-19),.627,.07,.77)),(f,seed_low)):
    pose(k,0,l,1 if k in (11,25,72,84) else 0)
for k,r in ((1,low_r),(23,((20.5,33,-14),(1,-87,36),.35,.14,.5)),
            (34,((19.5,33,-6.6),(2,-121,53),.43,.18,.67)), (43,seed_r),(51,seed_r),(57,seed_r),
            (67,((19.5,33,-7.8),(1,-141,57),.47,.22,.65)),(84,((20.5,32,-15),(2,-63,31),.32,.14,.51)),
            (f,low_r)):
    pose(k,1,r,0,34<=k<=67)
show(1,"seed");show(f,"seed")
# The supporting elbow opens as the index crosses the palm.
pole=PB["pole_elbow.R"]
for k,offset in ((1,0),(19,22),(34,54),(51,65),(67,54),(81,22),(f,0)):
    pole.location=V((offset,-.14*offset,.11*offset))
    key(pole,"location",k)
use(actions["seed"])
# Fit the right fingertip to the actual evaluated marker on the pip.
touch_offset=V((.412,-.013,.856))
for k,extra in ((43,V((3.7,-.48,1.52))), (51,V((0,0,0))), (57,V((.17,.06,.12)))):
    S.frame_set(k)
    p=PB["vis_seed"].matrix@touch_offset
    tip=PB["tip_index.R"].head
    ctrl=PB["ik_wrist.R"].head
    target(".R",k,ctrl+p+extra-tip,seed_r[1])
    S.frame_set(k)

# Additional movement cycles use a two-step period and match arm position on the seam.
for n,dist in (("walk",1.),("run",1.5)):
    f=new(n)
    for k in range(9):
        a=2*pi*k/8
        frame=1+round((f-1)*k/8)
        for side,data in enumerate((low_l,low_r)):
            s,t=sides[side]
            swing=-s*cos(a)*dist
            p,q,c,sp,th=data
            pose(frame,side,(V(p)+V((-s*1.4*swing,4*swing,3.*swing+dist*1.35)),
                             (q[0]+6*swing,q[1]-s*13*dist,q[2]-s*4*swing),
                             c+.114*dist+.056*swing,.135,th))
    show(1)
# Short trial gestures. Left-hand actions compose under separate item masks in-game.
f=new("bell_rest")
for k,amount in ((1,0.),(58,.65),(103,1.),(150,.37),(f,0.)):
    for side,data in enumerate((low_l,low_r)):
        p,q,c,sp,th=data
        pose(k,side,(V(p)+V((0,.47*amount,.49*amount)),q,c+.064*amount,sp,th))
show(1)
powers={
    "still":[(6,((-12.,32.,-13.),(8,36,-12),.32,.22,.51)),
             (13,((-9.9,34.,-8.4),(7,15,-13),.09,.79,.19)),
             (21,((-9.9,34.,-8.4),(7,15,-13),.09,.79,.19)),
             (28,((-11.3,32.7,-12.7),(6,29,-11),.44,.13,.52))],
    "toll":[(7,((-12.,30.,-16.),(9,51,-15),.51,.15,.67)),
            (14,((-10.5,39.,-10.4),(14,30,-9),.02,.91,.14)),
            (22,((-11.,38.6,-10.9),(11,34,-10),.09,.71,.22)),
            (28,((-12.5,33.,-15.8),(7,39,-11),.31,.37,.39))],
    "slip":[(6,((-11.4,33.,-14.),(10,63,-10),.17,.14,.36)),
            (14,((-7.8,36.6,-10.8),(9,78,-16),.075,.09,.22)),
            (23,((-14.4,36.,-12.),(6,71,-16),.14,.13,.32)),
            (29,((-15.1,33.,-18.),(6,57,-14),.28,.14,.41))],
}
for n,keys in powers.items():
    f=new(n)
    pose(1,0,low_l)
    pose(1,1,low_r)
    for k,data in keys:
        pose(k,0,data,1 if k<14 else 0)
    pose(f,0,low_l)
    show(1)
    if n=="still":
        show(7);show(12,"bead",1.11);show(21,"bead",1.11);show(27)
# No asset is acknowledged as production-ready merely by passing this deformation study.
report={"version":1,"status":"Blender deformation proxy only","fps":S.render.fps,"centimetres_per_unit":1,
        "bones":len(A.bones),"deform_bones":sum(b.use_deform for b in A.bones),
        "vertices":sum(len(o.data.vertices) for o in actors),
        "triangles":sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in actors),"actions":{}}
assert all(len(v.groups)>0 and abs(sum(g.weight for g in v.groups)-1.)<1.e-4 for o in actors for v in o.data.vertices)
max_error=0.
for name,ctl in actions.items():
    use(ctl)
    err=0.
    for k in range(1,S.frame_end+1):
        S.frame_set(k)
        for _,t in sides:
            err=max(err,(PB["hand"+t].head-PB["ik_wrist"+t].head).length)
            assert all(math.isfinite(v) for v in PB["hand"+t].head)
        if name=="seed" and k==51:
            report["seed_marker_gap_cm"]=round((PB["tip_index.R"].head-(PB["vis_seed"].matrix@touch_offset)).length,5)
    max_error=max(err,max_error)
    report["actions"][name]={"frames":S.frame_end,"accent_frame":ctl.pose_markers[0].frame,"wrist_error_cm":round(err,5)}
    print(name,report["actions"][name])
print("Fingertip gap in cm:",report["seed_marker_gap_cm"])
assert max_error<.12 and report["seed_marker_gap_cm"]<.08
use(actions["seed"])
S.frame_set(51)
camera=bpy.data.cameras.new("Study at 82 degrees")
cam=bpy.data.objects.new("Eye",camera)
S.collection.objects.link(cam)
S.camera=cam
camera.lens_unit="FOV"
camera.sensor_fit="HORIZONTAL"
camera.angle=rad(82)
camera.clip_start=.4
camera.clip_end=300
cam.location=(0,0,0)
cam.rotation_euler=(pi/2,0,0)
# The review view tilts down to show cuff deformations. Eye keeps the gameplay axes.
review=cam.copy()
review.data=cam.data.copy()
S.collection.objects.link(review)
review.name="Review • 17 degrees down"
review.rotation_euler=(rad(73),0,0)
review.data.angle=rad(62)
S.camera=review
world=bpy.data.worlds.new("Workshop")
S.world=world
world.use_nodes=True
bg=world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value=(.012,.026,.035,1)
bg.inputs["Strength"].default_value=.51
def light(name,at,watts,color,size):
    l=bpy.data.lights.new(name,"AREA")
    l.energy=watts; l.color=color; l.shape="DISK"; l.size=size
    o=bpy.data.objects.new(name,l)
    S.collection.objects.link(o)
    o.location=V(at)
    o.rotation_euler=(V((0,36,-8))-o.location).to_track_quat("-Z","Y").to_euler()

light("Brass light",(-25,18,28),29000,(1,.73,.51),22)
light("Cool bounce",(23,9,11),19500,(.48,.77,1),26)
light("Teal edge",(0,56,12),33500,(.21,.78,1),16)
light("Warm lift",(-6,14,-18),5700,(1,.53,.31),10)
S.render.engine="CYCLES"
S.cycles.samples=14
S.cycles.use_denoising=True
S.cycles.max_bounces=3
S.render.resolution_x=1440;S.render.resolution_y=810;S.render.resolution_percentage=100
S.render.image_settings.file_format="JPEG"
S.render.image_settings.quality=94
S.render.filepath="//../Previews/HandsRig.jpg"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.shading.color_type="MATERIAL"
            space.overlay.show_floor=False
            space.overlay.show_relationship_lines=False
            space.overlay.show_extras=False
            space.overlay.show_axis_x=False
            space.overlay.show_axis_y=False
            space.clip_start=.12
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"HandsRig.blend"))
(ART/"HandsRig.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
if "--render" in sys.argv:
    bpy.ops.render.render(write_still=True)
print("PASS",len(actions),"actions",report["vertices"],"weighted vertices",len(A.bones),"bones")
