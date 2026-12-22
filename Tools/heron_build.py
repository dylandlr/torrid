"""Rebuild the golden Quay Heron as a rigged, articulated machine. Game centimetres, -Y forward, +Z up.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_build.py [-- --render]

Source: the fal TRELLIS-2 Heron (Art/Figures/Heron.glb, one 162K-triangle shell with a vertex-shader
flap) and its concept plate (Art/Figures/Heron.png). This replaces it with separate head, beak,
eye shutters, a six-segment neck, a chased body shell with an open clockwork chest, wings with
articulated primaries, secondaries and coverts, a tail fan, folding legs, and a winding train
built on the Foundry tooth profile. One skinned mesh, 35 deform bones, eight 30 fps clips with
root motion for flight. Outputs land in Art/Heron: Heron.blend, SK_Heron.fbx, A_Heron_*.fbx,
Heron.json. Baked 4K maps are produced by heron_maps.py from the UV-packed mesh.
"""
from pathlib import Path
from math import pi,tau,sin,cos,atan2,exp,sqrt,radians
import bpy,bmesh,json,hashlib,sys
import numpy as np
from mathutils import Vector as V,Quaternion as Q,Matrix,Euler
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from works_clock import tooth_profile
OUT=R/'Art/Heron';OUT.mkdir(parents=True,exist_ok=True)
FPS=30
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene
S.unit_settings.system='METRIC';S.unit_settings.scale_length=.01;S.render.fps=FPS
rng=np.random.default_rng(17413)

# ---------------------------------------------------------------- materials
GOLD=(.78,.52,.17);IRON=(.09,.08,.075);COPPER=(.29,.42,.33);SAPPHIRE=(.06,.14,.55);GLOW=(.25,.6,1.)
def material(name,rgb,metal,rough,emit=0.):
    m=bpy.data.materials.new(name);assert m.name==name
    m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1.);bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    col=m.node_tree.nodes.new('ShaderNodeVertexColor');col.layer_name='Base';col.location=(-420,160)
    mix=m.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    mix.location=(-200,200);mix.inputs[1].default_value=(*rgb,1.)
    m.node_tree.links.new(col.outputs[0],mix.inputs[2]);m.node_tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
    if emit:
        bs.inputs['Emission Color'].default_value=(*GLOW,1.);bs.inputs['Emission Strength'].default_value=emit
    return m
MATS={'Gold':material('Gold',GOLD,1.,.32),'Iron':material('Iron',IRON,1.,.48),'Verdigris':material('Verdigris',COPPER,.15,.62),
      'Sapphire':material('Sapphire',SAPPHIRE,0.,.05),'Glow':material('Glow',GLOW,0.,.3,4.)}
SLOTS=list(MATS)

# ---------------------------------------------------------------- armature
A=bpy.data.armatures.new('Heron');rig=bpy.data.objects.new('Armature',A);S.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(k,h,t,p=None):
    b=A.edit_bones.new(k);b.head=V(h);b.tail=V(t)
    if p:b.parent=A.edit_bones[p]
    return b
# Perched pose: body 60 cm above the feet, breast forward, tail back (+Y).
BODY=V((0,0,62))
bone('root',(0,0,0),(0,0,6))
bone('body',BODY,BODY+V((0,-12,6)),'root')
bone('chest',BODY+V((0,-12,6)),BODY+V((0,-24,12)),'body')
NECK=[BODY+V((0,-24,12))]
# The neck rises forward then curls back in a heron's S, head over the breast.
for i,(dy,dz) in enumerate([(-6,9),(-3,10),(1,10),(3,9),(2,8),(-2,7)]):
    NECK.append(NECK[-1]+V((0,dy,dz)))
    bone('neck_%d'%i,NECK[i],NECK[i+1],'chest' if i==0 else 'neck_%d'%(i-1))
HEAD=NECK[-1]
bone('head',HEAD,HEAD+V((0,-9,2)),'neck_5')
BEAK=HEAD+V((0,-8,-1))
bone('beak',BEAK,BEAK+V((0,-16,-3)),'head')
for i,s in ((-1,'_L'),(1,'_R')):
    eye=HEAD+V((i*3.2,-4.5,2.4))
    bone('eye'+s,eye,eye+V((i*1.5,0,0)),'head')
    sh=BODY+V((i*7,-6,11))
    el=sh+V((i*26,2,10));wr=el+V((i*24,-4,-2));tip=wr+V((i*22,-6,-8))
    bone('shoulder'+s,sh,el,'chest');bone('elbow'+s,el,wr,'shoulder'+s);bone('wrist'+s,wr,tip,'elbow'+s)
    bone('coverts'+s,sh+V((i*8,0,2)),sh+V((i*8,10,0)),'shoulder'+s)
    bone('secondaries'+s,el+V((i*4,0,0)),el+V((i*4,14,-4)),'elbow'+s)
    bone('primaries'+s,wr+V((i*6,-1,-1)),wr+V((i*6,14,-8)),'wrist'+s)
    hip=BODY+V((i*5,4,-6))
    kn=hip+V((i*1,3,-20));an=kn+V((0,-2,-22));toe=an+V((0,-9,-14))
    bone('thigh'+s,hip,kn,'body');bone('shin'+s,kn,an,'thigh'+s);bone('foot'+s,an,toe,'shin'+s)
    bone('toes'+s,toe,toe+V((0,-9,0)),'foot'+s)
bone('tail',BODY+V((0,14,2)),BODY+V((0,34,-4)),'body')
bone('drive',BODY+V((0,-16,2)),BODY+V((0,-16,6)),'chest')
bpy.ops.object.mode_set(mode='OBJECT')
BONES=[b.name for b in A.bones];assert len(BONES)==35,len(BONES)
HEADPOS={b.name:b.head_local.copy() for b in A.bones}
TAILPOS={b.name:b.tail_local.copy() for b in A.bones}

# ---------------------------------------------------------------- mesh builder
class Build:
    def __init__(self):
        self.xyz=[];self.faces=[];self.slots=[];self.rgb=[];self.w=[];self.part=[]
        self.part_id=0
    def vert(self,p,w,c=(1,1,1)):
        self.xyz.append(tuple(p));self.w.append(w);self.rgb.append((*c,1.));return len(self.xyz)-1
    def quad(self,ids,slot):self.faces.append(list(ids));self.slots.append(slot);self.part.append(self.part_id)
    def grid(self,fn,n,m,slot,w,c=(1,1,1),closed=False,cap=False,skip=None):
        """fn(u,v)->point. Closed joins u round. cap closes v ends with fans."""
        cols=n if closed else n+1
        ids=[[self.vert(fn(i/n,j/m),w if not callable(w) else w(fn(i/n,j/m)),c if not callable(c) else c(i/n,j/m)) for i in range(cols)] for j in range(m+1)]
        for j in range(m):
            for i in range(n if closed else n):
                a=ids[j][i];b=ids[j][(i+1)%cols];cc=ids[j+1][(i+1)%cols];d=ids[j+1][i]
                if skip and skip((i+.5)/n,(j+.5)/m):continue
                self.quad((a,b,cc,d),slot)
        if cap:
            for j,rev in ((0,True),(m,False)):
                ctr=self.vert(np.mean([self.xyz[k] for k in ids[j]],0),w if not callable(w) else w(fn(.5,j/m)),c if not callable(c) else c(.5,j/m))
                for i in range(cols):
                    a=ids[j][i];b=ids[j][(i+1)%cols]
                    self.quad((ctr,b,a) if rev else (ctr,a,b),slot)
        self.part_id+=1
        return ids
    def tube(self,stations,n,slot,w,c=(1,1,1),cap=True):
        """stations: list of (centre V, radius x, radius z, roll) rings along a path."""
        m=len(stations)-1
        def fn(u,v):
            q=v*m;j=min(m-1,int(q));f=q-j
            (c0,rx0,rz0),(c1,rx1,rz1)=stations[j][:3],stations[j+1][:3]
            ctr=c0*(1-f)+c1*f;rx=rx0*(1-f)+rx1*f;rz=rz0*(1-f)+rz1*f
            d=(c1-c0).normalized() if (c1-c0).length>1e-6 else V((0,-1,0))
            side=V((1,0,0));up=d.cross(side).normalized();side=up.cross(d).normalized()
            a=tau*u
            return ctr+side*(rx*cos(a))+up*(rz*sin(a))
        return self.grid(fn,n,m,slot,w,c,closed=True,cap=cap)
    def make(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.xyz,[],self.faces);mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        for k in SLOTS:mesh.materials.append(MATS[k])
        mesh.polygons.foreach_set('material_index',np.asarray([SLOTS.index(s) for s in self.slots],'i'))
        col=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
        col.data.foreach_set('color',np.asarray(self.rgb,'f').ravel());mesh.color_attributes.active_color=col
        part=mesh.attributes.new(name='Part',type='INT',domain='FACE');part.data.foreach_set('value',np.asarray(self.part,'i'))
        obj=bpy.data.objects.new(name,mesh);S.collection.objects.link(obj)
        obj.parent=rig;obj.modifiers.new('Skin','ARMATURE').object=rig
        groups={}
        for j,wt in enumerate(self.w):
            for k,val in wt.items():
                if val>1e-5:groups.setdefault(k,[]).append((j,val))
        for k,items in groups.items():
            assert k in BONES,k
            g=obj.vertex_groups.new(name=k)
            for j,val in items:g.add([j],val,'REPLACE')
        return obj
B=Build()
def rigid(k):return {k:1.}
def blend(a,b,t):return {a:1-t,b:t} if 0<t<1 else ({a:1.} if t<=0 else {b:1.})
def ease(t):return t*t*(3-2*t)
def g(x,w=1.):return exp(-(x/w)**2)

# Body shell: a chased egg with ridged plates, open at the breast for the clockwork.
def body_shell():
    L=46.;c=BODY+V((0,-2,4))
    def fn(u,v):
        a=tau*u;t=v
        y=-L*.55+L*1.1*t
        r=12.6*sqrt(max(0.,1-((t-.42)/.6)**2))*(1-.18*max(0.,t-.6))+.01
        rz=r*1.04;rx=r*.9
        # Shallow ridges of the fitted plates, strongest on the back.
        rid=.45*cos(14*a)*g(t-.5,.4)*max(0.,sin(a))
        return c+V((rx*cos(a)*(1+rid*.03),y,rz*sin(a)*(1+rid*.03)-1.5*g(t-.9,.2)))
    def col(u,v):
        return (1,1,1) if .25<u<.75 or v>.3 else (1,.92,.86)
    def w(p):
        t=(p.y-(BODY.y-2-25.3))/50.6
        return blend('body','chest',ease(min(1,max(0,(.6-t)/.5))))
    def window(u,v):
        p=fn(u,v)-c
        return p.y<-6 and p.z<7 and abs(p.x)<9.5 and (p.y<-12 or p.z<4)
    B.grid(fn,96,56,'Gold',w,col,closed=True,cap=True,skip=window)
    # Breast opening: a lattice of six iron ribs over the drive.
    for k in range(7):
        a=-.62+k*1.24/6
        p0=c+V((11*sin(a),-21,3+5*cos(a)));p1=c+V((16*sin(a),-9,1+12*cos(a)))
        rod(p0,p1,.55,'Iron',rigid('chest'))
    for k in range(3):
        z=1+k*4.5
        p0=c+V((-9-k*2,-18+k*2,z));p1=c+V((9+k*2,-18+k*2,z))
        rod(p0,p1,.45,'Iron',rigid('chest'))
def rod(p0,p1,r,slot,w,n=8,c=(1,1,1)):
    d=(p1-p0)
    B.tube([(p0,r,r),(p1,r,r)],n,slot,w,c,cap=True)
def gear(centre,axis,teeth,module,thick,slot,w,phase=0.,hub=.35):
    """Toothed wheel from the Foundry profile, extruded along axis (unit vector)."""
    prof=[(a+phase,q*module) for a,q in tooth_profile(teeth)]
    ax=V(axis).normalized();side=V((1,0,0)) if abs(ax.x)<.9 else V((0,0,1));u=ax.cross(side).normalized();v=u.cross(ax)
    start=len(B.xyz)
    rings=[]
    for h in (-thick/2,thick/2):
        rings.append([B.vert(centre+ax*h+u*(q*cos(a))+v*(q*sin(a)),w) for a,q in prof])
        rings.append([B.vert(centre+ax*h+u*(hub*module*teeth*.5*cos(a))+v*(hub*module*teeth*.5*sin(a)),w) for a,q in prof])
    n=len(prof)
    for i in range(n):
        j=(i+1)%n
        B.quad((rings[0][i],rings[0][j],rings[2][j],rings[2][i]),slot)       # rim
        B.quad((rings[2][i],rings[2][j],rings[3][j],rings[3][i]),slot)       # top face
        B.quad((rings[1][i],rings[0][i],rings[0][j],rings[1][j]),slot)       # bottom face
        B.quad((rings[3][i],rings[3][j],rings[1][j],rings[1][i]),slot)       # bore
    # Spokes
    for k in range(5):
        a=tau*k/5+phase
        p0=centre+u*(hub*module*teeth*.5*cos(a))+v*(hub*module*teeth*.5*sin(a))
        p1=centre+u*(module*teeth*.42*cos(a))+v*(module*teeth*.42*sin(a))
        rod(p0,p1,thick*.3,slot,w,6)
    B.part_id+=1
def clockwork():
    c=BODY+V((0,-16,2))
    # Winding arbor, great wheel and two pinions seen through the breast lattice.
    rod(c+V((-7,0,0)),c+V((7,0,0)),.8,'Iron',rigid('drive'))
    gear(c,(1,0,0),36,.33,1.4,'Gold',rigid('drive'))
    gear(c+V((0,2.5,7.4)),(1,0,0),18,.33,1.2,'Gold',rigid('chest'),phase=pi/18)
    gear(c+V((0,3,-6.8)),(1,0,0),14,.33,1.2,'Iron',rigid('chest'),phase=pi/14)
    gear(c+V((4.5,-3,0)),(0,1,0),20,.26,1.,'Iron',rigid('chest'))
    # Mainspring barrel and a rocker bridge.
    B.tube([(c+V((-4,5,-1)),4.2,4.2),(c+V((4,5,-1)),4.2,4.2)],24,'Iron',rigid('chest'))
    rod(c+V((-6,-2,9)),c+V((6,-2,9)),.6,'Gold',rigid('chest'))
def neck():
    pts=[p for p in NECK]+[HEAD+V((0,-3,1))]
    # Overlapping gold scales: a tube with a fluted radius that steps at each segment.
    stations=[]
    for i,p in enumerate(pts):
        r=5.2-.45*i
        stations.append((p,r,r*.95))
    def w(p):
        # Nearest segment by height along the chain with a soft blend at joints.
        best=None
        for i in range(6):
            a,b=NECK[i],NECK[i+1];d=b-a;t=max(0,min(1,(p-a).dot(d)/d.length_squared))
            dist=(a+d*t-p).length
            if best is None or dist<best[0]:best=(dist,i,t)
        i,t=best[1],best[2]
        if t>.8 and i<5:return blend('neck_%d'%i,'neck_%d'%(i+1),(t-.8)/.4)
        if t<.2 and i>0:return blend('neck_%d'%(i-1),'neck_%d'%i,.5+(t)/.4)
        return rigid('neck_%d'%i)
    fine=[]
    for i in range(len(stations)-1):
        for k in range(6):
            f=k/6;(a,ra,za),(b,rb,zb)=stations[i],stations[i+1]
            step=1.+.05*(1-cos(tau*f))  # each segment swells then steps back under the next plate
            fine.append((a*(1-f)+b*f,(ra*(1-f)+rb*f)*step,(za*(1-f)+zb*f)*step))
    fine.append(stations[-1])
    B.tube(fine,40,'Gold',w,cap=False)
    # Verdigris collar plates on the under side of each segment.
    for i in range(6):
        a,b=NECK[i],NECK[i+1];m=(a+b)/2;r=5.0-.45*i
        d=(b-a).normalized()
        B.tube([(m-d*1.6,r*1.09,r*1.04),(m,r*1.14,r*1.08),(m+d*1.6,r*1.09,r*1.04)],24,'Verdigris',rigid('neck_%d'%i),cap=False)
def head():
    c=HEAD+V((0,-3,1.5))
    def fn(u,v):
        a=tau*u;t=v;y=-9*t+2
        r=5.6*sqrt(max(0.,1-((t-.42)/.62)**2))+.01
        return c+V((r*.9*cos(a),y,r*sin(a)*(1-.15*t)))
    B.grid(fn,48,28,'Gold',rigid('head'),closed=True,cap=True)
    # Crest: five sprung wires with pearl ends.
    for k in range(5):
        a=-.9+k*.45
        p0=c+V((2.5*sin(a),2,4));p1=p0+V((7*sin(a),9,6+2*cos(a)))
        rod(p0,p1,.22,'Iron',rigid('head'),6)
        B.tube([(p1,.6,.6),(p1+V((0,.8,.4)),.6,.6)],8,'Gold',rigid('head'))
    # Beak: upper mandible on the head, lower on its own bone.
    for sign,bone_,dz in ((1,'head',0),(-1,'beak',-.2)):
        def fn2(u,v,sign=sign,dz=dz):
            a=pi*u*sign;t=v;L=17
            r=(2.8-2.7*t**1.4)
            return BEAK+V((r*cos(a),-L*t,dz+r*.55*sin(a)*sign-1.5*t))
        B.grid(fn2,10,14,'Gold',rigid(bone_),closed=False,cap=False)
    # Sapphire eyes with an iris shutter: two part-spherical lids riding the eye bone.
    for i,s in ((-1,'_L'),(1,'_R')):
        e=HEADPOS['eye'+s]
        def ball(u,v,i=i,e=e):
            a=tau*u;b=pi*v
            return e+V((i*1.55*cos(b),1.55*sin(b)*cos(a),1.55*sin(b)*sin(a)))
        B.grid(ball,24,14,'Sapphire',rigid('head'),closed=True,cap=False)
        B.grid(lambda u,v,i=i,e=e:e+V((i*.9*cos(pi*v),.9*sin(pi*v)*cos(tau*u),.9*sin(pi*v)*sin(tau*u)))+V((i*1.,0,0)),10,6,'Glow',rigid('head'),closed=True,cap=False)
        for lid in (0,1):
            def shell(u,v,i=i,e=e,lid=lid):
                a=(lid*pi+pi*.1)+pi*.8*u;b=pi*v*.55
                return e+V((i*1.85*cos(b),1.85*sin(b)*cos(a),1.85*sin(b)*sin(a)))
            B.grid(shell,10,6,'Iron',rigid('eye'+s),closed=False,cap=False)
def feather(root,tip,width,bone_,slot,twist=0.,curl=.0,n=6,m=20,tint=(1,1,1)):
    """A tapered vane on a raised rachis. Thin two-sided plate, ~130 quads."""
    d=tip-root;L=d.length;dn=d/L
    side=dn.cross(V((0,0,1)));side=side.normalized() if side.length>1e-3 else V((1,0,0))
    up=side.cross(dn).normalized()
    rot=Matrix.Rotation(twist,3,dn)
    side=rot@side;up=rot@up
    def fn(u,v):
        t=v;x=(u-.5)*2
        w=width*(1-.15*t)*sqrt(max(0.,1-t**4))*(1 if t>.08 else t/.08)
        ridge=.35*g(x,.18)
        return root+dn*(L*t)+side*(w*x)+up*(ridge+curl*L*t*t-.08*abs(x)*w)
    B.grid(fn,n*2,m,slot,rigid(bone_),lambda u,v:(tint if abs(u-.5)>.08 else (.55,.5,.45)),closed=False,cap=False)
    def back(u,v):return fn(1-u,v)-up*.12
    B.grid(back,n*2,m,slot,rigid(bone_),lambda u,v:(.8,.76,.7),closed=False,cap=False)
def wing(i,s):
    sh,el,wr=HEADPOS['shoulder'+s],HEADPOS['elbow'+s],HEADPOS['wrist'+s];tip=TAILPOS['wrist'+s]
    # Arm castings.
    B.tube([(sh,3.4,2.6),(el,2.6,2.),(wr,2.,1.6),(tip,1.,.8)],12,'Gold',lambda p:(blend('shoulder'+s,'elbow'+s,(p-sh).length/(el-sh).length*.9) if (p-sh).length<(el-sh).length else blend('elbow'+s,'wrist'+s,min(1,(p-el).length/(wr-el).length))),cap=True)
    # Hinge pins at the joints.
    for p,bn in ((el,'elbow'+s),(wr,'wrist'+s)):
        rod(p+V((0,-3,0)),p+V((0,3,0)),1.1,'Iron',rigid(bn),10)
    # Primaries: ten long feathers fanning from the hand, outermost pointing out, innermost back.
    hand=(tip-wr).normalized()
    for k in range(10):
        f=k/9
        base=wr+hand*(2+20*f)+V((0,0,-1.2+.9*f))
        length=46-16*f
        d=(V((i*.95,.3,-.12))*(1-f)+V((i*.3,.95,-.12))*f).normalized()
        feather(base,base+d*length,5.2-.6*f,'primaries'+s,'Gold',twist=i*radians(2),curl=-.004,tint=(1,.96,.88) if k%2 else (.86,.9,.84))
    # Secondaries: eight shorter feathers trailing from the forearm.
    arm=(wr-el).normalized()
    for k in range(8):
        f=k/7
        base=el+arm*(3+20*f)+V((0,1,-1.4+.6*f))
        length=32-7*f
        d=(V((i*.18,.97,-.1))*(1-f)+V((i*.32,.94,-.1))*f).normalized()
        feather(base,base+d*length,5.,'secondaries'+s,'Verdigris' if k%3==1 else 'Gold',twist=i*radians(1.5),curl=-.003,tint=(.93,.95,.9))
    # Coverts: eight folded plates over the shoulder, lying on the secondaries' roots.
    upper=(el-sh).normalized()
    for k in range(8):
        f=k/7
        base=sh+upper*(3+21*f)+V((0,2,.6+.4*f))
        d=V((i*.22,.96,-.16)).normalized()
        feather(base,base+d*(18-4*f),4.4,'coverts'+s,'Gold',twist=i*radians(1.5),tint=(1,.94,.84))
def tail():
    t0=HEADPOS['tail'];t1=TAILPOS['tail']
    for k in range(9):
        f=(k-4)/4
        d=((t1-t0).normalized()+V((f*.42,0,-.1*abs(f)))).normalized()
        feather(t0+V((f*2.5,0,0)),t0+d*(22-4*abs(f)),3.2,'tail','Gold' if k%2 else 'Verdigris',twist=radians(8*f),tint=(1,.95,.86))
    B.tube([(t0+V((0,-4,1)),5.,3.),(t0+V((0,4,0)),4.,2.4),(t0+V((0,8,-1)),2.5,1.5)],16,'Gold',rigid('body'))
def legs(i,s):
    hip,kn,an,toe=HEADPOS['thigh'+s],HEADPOS['shin'+s],HEADPOS['foot'+s],HEADPOS['toes'+s]
    B.tube([(hip,2.6,2.6),(kn,1.4,1.4)],10,'Gold',lambda p:blend('thigh'+s,'shin'+s,max(0,(p-hip).length/(kn-hip).length-.85)*6))
    rod(kn,an,1.,'Iron',rigid('shin'+s),10)
    rod(kn+V((0,-1.5,0)),kn+V((0,1.5,0)),1.6,'Gold',rigid('shin'+s),10)
    B.tube([(an,1.4,1.4),(toe,1.1,1.1)],10,'Iron',rigid('foot'+s))
    for a in (-.5,0,.5,pi):
        d=V((sin(a)*.8,-cos(a),-.1)).normalized()*(8 if a!=pi else 5)
        B.tube([(toe,.7,.5),(toe+d*.6,.55,.4),(toe+d,.25,.2)],8,'Iron',rigid('toes'+s))
body_shell();clockwork();neck();head()
for i,s in ((-1,'_L'),(1,'_R')):wing(i,s);legs(i,s)
tail()
mesh_obj=B.make('SK_Heron')
tri=sum(len(f)-2 for f in B.faces)
print('HERON geometry',len(B.xyz),'vertices',tri,'triangles',B.part_id,'parts',flush=True)

# ---------------------------------------------------------------- UVs: one packed atlas for the bake
bpy.ops.object.select_all(action='DESELECT');mesh_obj.select_set(True);bpy.context.view_layer.objects.active=mesh_obj
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=radians(62.),island_margin=.0035,area_weight=0.,correct_aspect=True,scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True,margin=.003)
bpy.ops.object.mode_set(mode='OBJECT')
mesh_obj.data.uv_layers.active.name='Atlas'
bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- clips
bones=rig.pose.bones
for b in bones:b.rotation_mode='QUATERNION'
REST={b.name:b.matrix_local.to_quaternion() for b in A.bones}
def orient(k,q):
    """Set a bone's local rotation from a world-space delta."""
    bones[k].rotation_quaternion=(REST[k].inverted()@q@REST[k]).normalized()
def turn(axis,deg):return Q(V(axis),radians(deg))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def key(k,f):
    bones[k].keyframe_insert('rotation_quaternion',frame=f)
def keyloc(f):
    bones['root'].keyframe_insert('location',frame=f)
def clear():
    for b in bones:b.rotation_quaternion=Q();b.location=V()
def pose(t,kind,stroke=0.,alert=0.,scan=0.,fold=0.,glide=0.,rise=0.,sweep=0.):
    """One pose from blend weights. t in [0,1) is the cycle phase."""
    ph=tau*t
    # Breath and clockwork always run.
    orient('drive',turn(X,-360*t*2))
    orient('body',turn(X,1.5*sin(ph)))
    # Neck: S-curve relaxed; scan sweeps the head; alert stretches the neck up.
    for i in range(6):
        orient('neck_%d'%i,turn(X,-6*alert+2*sin(ph+i*.6)*(1-glide)+(-22+11*i)*fold*.08)@turn(Z,scan*sweep*(1.6 if i>2 else .4)))
    orient('head',turn(X,9*alert-4*scan*abs(sin(ph)))@turn(Z,scan*sweep*2.6))
    orient('beak',turn(X,-10*alert*max(0,sin(ph*2))))
    # Eye shutters close with the lids when sleepy, open fully when alert.
    for s in ('_L','_R'):orient('eye'+s,turn(X,-55*fold+12*alert))
    for i,s in ((-1,'_L'),(1,'_R')):
        # fold=1 wings tucked; stroke drives the flap; glide holds them level.
        flap=stroke*sin(ph)
        orient('shoulder'+s,turn(Z,i*(72*fold-4*alert))@turn(Y,i*(14*fold+38*flap-6*glide)))
        orient('elbow'+s,turn(Z,i*(-150*fold))@turn(Y,i*(-6*fold-14*flap*max(0,-sin(ph-.6)))))
        orient('wrist'+s,turn(Z,i*(120*fold))@turn(Y,i*(4*fold+22*flap)))
        orient('primaries'+s,turn(Z,i*(-30*fold))@turn(Y,i*(7*stroke*sin(ph-.5))))
        orient('secondaries'+s,turn(Z,i*(-12*fold))@turn(Y,i*(4*stroke*sin(ph-.35))))
        orient('coverts'+s,turn(Z,i*(-8*fold))@turn(Y,i*(2*stroke*sin(ph-.2))))
        # Legs tuck under in flight and brace on the perch.
        tuck=1-fold
        orient('thigh'+s,turn(X,-95*tuck+6*alert))
        orient('shin'+s,turn(X,135*tuck))
        orient('foot'+s,turn(X,-70*tuck))
        orient('toes'+s,turn(X,40*tuck))
    orient('tail',turn(X,-12*(1-fold)+6*stroke*sin(ph-1.)+14*alert*0))
    bones['root'].location=V((0,0,rise))
CLIPS={}
def clip(name,N,fn,loop=True):
    a=bpy.data.actions.new('A_Heron_'+name);rig.animation_data_create();rig.animation_data.action=a
    a.use_fake_user=True
    for f in range(N+1):
        clear();fn(f/N if loop else f/N,f)
        for b in bones:key(b.name,f+1)
        keyloc(f+1)
    CLIPS[name]=N
    return a
# Perch: wings folded, slow breathing, small head turn.
clip('Perch',90,lambda t,f:pose(t,'perch',fold=1.,scan=.3,sweep=sin(tau*t)))
# Scan: a head sweep with the shutters opening wide.
clip('Scan',120,lambda t,f:pose(t,'scan',fold=1.,scan=1.,sweep=sin(tau*t),alert=.35*max(0,sin(tau*t))))
# Alert: neck up, wings half raised, eye fills.
clip('Alert',60,lambda t,f:pose(t,'alert',fold=.45,alert=1.,stroke=.25,scan=.4,sweep=.5*sin(tau*t)))
# Takeoff: 45 frames from the perch into the first stroke, root rises 38 cm and moves forward 60 cm.
def takeoff(t,f):
    e=ease(t);pose(t*1.5,'takeoff',fold=1-e,stroke=e,rise=38*e)
    bones['root'].location=V((0,-60*e,38*e))
clip('Takeoff',45,takeoff,loop=False)
# Flap: 36 frame stroke loop with 140 cm of forward root motion.
def flap(t,f):
    pose(t,'flap',stroke=1.,fold=0.);bones['root'].location=V((0,-140*t,4*sin(tau*t)))
clip('Flap',36,flap,loop=False)
# Glide: wings level, 60 frames, 220 cm forward with a slow sink.
def glide(t,f):
    pose(t,'glide',stroke=.08,glide=1.,fold=0.);bones['root'].location=V((0,-220*t,-6*t))
clip('Glide',60,glide,loop=False)
# Land: from a glide to the perch, 50 frames, root drops 38 cm and brakes over 70 cm.
def land(t,f):
    e=ease(t);pose(.5+t*.5,'land',fold=e,stroke=1-e,glide=(1-e)*.5,rise=38*(1-e))
    bones['root'].location=V((0,-70*(1-(1-t)**2),38*(1-e)))
clip('Land',50,land,loop=False)
# Settle: the diverted heron folds, the shutters half close and the neck sinks.
clip('Settle',80,lambda t,f:pose(t,'settle',fold=1.,alert=-.3*ease(t),scan=.1,sweep=sin(tau*t)*.3),loop=True)
rig.animation_data.action=bpy.data.actions['A_Heron_Perch']
S.frame_start=1;S.frame_end=91

# ---------------------------------------------------------------- export
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(name,obj=None):
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    if obj:obj.select_set(True)
    p=OUT/(name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'} if obj else {'ARMATURE'},primary_bone_axis='Y',
        secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=not obj,
        bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return digest(p)
A.pose_position='REST'
for v in mesh_obj.data.vertices:
    assert 1<=len(v.groups)<=4 and abs(sum(gp.weight for gp in v.groups)-1)<.001,v.index
manifest={'bones':BONES,'fps':FPS,'triangles':tri,'vertices':len(B.xyz),'slots':SLOTS,'assets':{}}
manifest['assets']['SK_Heron']=dict(sha=export('SK_Heron',mesh_obj),vertices=len(B.xyz),triangles=tri,slots=SLOTS)
A.pose_position='POSE'
for name,N in CLIPS.items():
    rig.animation_data.action=bpy.data.actions['A_Heron_'+name]
    S.frame_start=1;S.frame_end=N+1
    manifest['assets']['A_Heron_'+name]=dict(sha=export('A_Heron_'+name),frames=N+1,
        root_motion_cm=[round(v,2) for v in bones['root'].location] if True else None)
rig.animation_data.action=bpy.data.actions['A_Heron_Perch'];S.frame_start=1;S.frame_end=91;S.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Heron.blend'),compress=True)
(OUT/'Heron.json').write_text(json.dumps(manifest,indent=2))
print('HERON_OK',len(BONES),tri,list(CLIPS),flush=True)
