"""Original Sedge & Nib mechanical performers. Run Blender 5.3 -b --factory-startup
--python-exit-code 1 -P Tools/reed_keepers.py . The editable scene stages both
performers side by side. Each FBX is centered on its own floor origin in cm.
"""
import bpy, numpy as np, math, sys, json
from math import sin,cos,pi,tau,sqrt,radians
from mathutils import Vector as V, Euler, Matrix, Quaternion
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Art'/'Reeds'
LOG=ROOT/'Saved'/'Keepers'
for folder in [OUT,LOG]:folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system='METRIC'
S.unit_settings.scale_length=.01
S.unit_settings.length_unit='CENTIMETERS'
S.render.fps=60
S.render.fps_base=1.
S.frame_start=1
S.frame_end=361
bpy.context.preferences.filepaths.save_version=0
palette=[
    ('Sand','bd9464',.15,.58),('Ivory','faecca',.08,.27),('Ochre','c5862c',.47,.37),
    ('Teal','14555b',.41,.28),('Oxide','733627',.48,.39),('Soot','19252c',.55,.35),
    ('Brass','eeb059',.81,.27),('Copper','c26b3f',.73,.36),('Steel','59717b',.75,.26),
    ('Walnut','5d3325',.08,.49),('Linen','dbbc87',.04,.69),('BlueGlass','3caec1',.48,.18),
    ('WarmGlass','ffad36',.29,.2),('Glow','fff3aa',.17,.2),('Jade','337b66',.44,.35),
    ('Red','a72c24',.26,.39)]
sand,ivory,ochre,teal,oxide,soot,brass,copper,steel,wood,linen,blue,amber,glow,jade,red=range(16)
mats=[]
for name,h,m,r in palette:
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=tuple((v/255.)**2.2 for v in bytes.fromhex(h))+(1.,)
    mat.metallic=m;mat.roughness=r
    mat.use_nodes=True
    shader=mat.node_tree.nodes['Principled BSDF']
    for k,val in [('Base Color',mat.diffuse_color),('Roughness',r),('Metallic',m)]:shader.inputs[k].default_value=val
    if name in ['BlueGlass','WarmGlass','Glow']:
        shader.inputs['Emission Color'].default_value=mat.diffuse_color
        shader.inputs['Emission Strength'].default_value=2.81 if name=='Glow' else .38
    mats.append(mat)

X=(1,0,0);F=(0,-1,0);Z=(0,0,1);I=(0,0,0)
def start():
    global vertices,tris,paint,weights,bones,charts
    vertices=[];tris=[];paint=[];weights={};bones={};charts=[]
    joint('root',None,I)
def joint(name,parent,p,tip=None):
    assert name not in bones
    bones[name]=(parent,V(p),V(tip) if tip is not None else V(p)+V(Z)*4.3)
    weights[name]=[]
    return name
def surface(b,c,points,faces,soft=True):
    k=len(vertices)
    vertices.extend(points)
    weights[b].extend(range(k,len(vertices)))
    for f in faces:
        for j in range(1,len(f)-1):
            tris.append((k+f[0],k+f[j],k+f[j+1]))
            paint.append((c,soft))
def profile(b,c,p,shape,d=Z,n=24,cap=True,ring=False,transform=None):
    q=V(Z).rotation_difference(V(d).normalized())
    center=V(p)
    points=[]
    faces=[]
    for k,item in enumerate(shape):
        r,z=item[:2]
        y=item[2] if len(item)>2 else r
        for j in range(n):
            t=tau*j/n
            v=V((r*cos(t),y*sin(t),z))
            if transform:v=V(transform(v,t,k))
            points.append(center+q@v)
    for k in range(len(shape) if ring else len(shape)-1):
        a,b2=k*n,(k+1)%len(shape)*n
        for j in range(n):
            v=(j+1)%n
            faces.append((a+j,a+v,b2+v,b2+j))
    if cap and not ring:
        for row in [0,len(shape)-1]:
            start=row*n
            mid=sum(points[start:start+n],V(I))/n
            points.append(mid)
            for j in range(n):
                a=start+j;v=start+(j+1)%n
                faces.append((len(points)-1,a,v) if row else (len(points)-1,v,a))
    surface(b,c,points,faces)
def ball(b,c,p,r,ratio=(1.,1.,1.),d=Z,n=16):
    shape=[]
    rows=max(6,n//2)
    for k in range(rows+1):
        t=-pi*.5+pi*(k+.45)/(rows+.9)
        shape.append((r*cos(t)*ratio[0],r*sin(t)*ratio[2],r*cos(t)*ratio[1]))
    profile(b,c,p,shape,d,n)
def disk(b,c,p,r,h,d=Z,n=20):
    a=min(.14*h,.08*r)
    profile(b,c,p,[(r-a,-h/2),(r,-h/2+a),(r,h/2-a),(r-a,h/2)],d,n)
def rod(b,c,a,v,r,n=10,r2=None):
    a,v=V(a),V(v)
    profile(b,c,a,[(r,0),(r if r2 is None else r2,(v-a).length)],v-a,n)
def circle(b,c,p,r,t,d=Z,n=24,ratio=1.):
    sh=[]
    for i in range(8):
        a=tau*i/8
        sh.append((r+t*cos(a),t*sin(a),ratio*r+t*cos(a)))
    profile(b,c,p,sh,d,n,ring=True)
def arc(b,c,ps,r,n=8):
    pts=[];faces=[]
    vs=list(map(V,ps))
    last=None
    for i,p in enumerate(vs):
        axis=(vs[min(i+1,len(vs)-1)]-vs[max(0,i-1)]).normalized()
        u=(axis.orthogonal() if last is None else last-axis*axis.dot(last)).normalized()
        last=u;v=axis.cross(u)
        radius=r[i] if isinstance(r,list) else r
        for j in range(n):
            t=tau*j/n
            pts.append(p+radius*(cos(t)*u+sin(t)*v))
            k=i*n
            if i:faces.append((k-n+j,k-n+(j+1)%n,k+(j+1)%n,k+j))
    surface(b,c,pts,faces)
def box(b,c,p,dims,angles=I,bevel=.12):
    w,h,z=[x*.5 for x in dims]
    q=Euler(angles).to_quaternion()
    pts=[];faces=[]
    a=min(w*.45,h*.45,z*.45,bevel)
    for zz,pad in [(-z,a),(-z+a,0),(z-a,0),(z,a)]:
        for i in range(4):
            u,v=[(1,1),(-1,1),(-1,-1),(1,-1)][i]
            x,y=w-a,h-a
            for j in range(2):
                t=pi*.5*(i+j)
                pts.append(V(p)+q@V((u*x+(a-pad*.78)*cos(t),v*y+(a-pad*.78)*sin(t),zz)))
    for k in (0,8,16):
        for j in range(8):
            a=k+j;c2=k+(j+1)%8
            faces.append((a,c2,c2+8,a+8))
    faces.append(tuple(range(7,-1,-1)))
    faces.append(tuple(range(24,32)))
    surface(b,c,pts,faces,False)
def riv(b,p,r=.43,c=brass,d=F):
    ball(b,c,p,r,(1,1,.65),d,8)
def gauge(b,p,r,angle):
    x,y,z=p
    for dep,m,k in [(0,brass,1.),(.53,soot,.89),(.82,ivory,.79)]:disk(b,m,(x,y-dep,z),k*r,1.,F,28)
    circle(b,brass,(x,y-1.14,z),.836*r,.188,F,32)
    for j in range(-6,7):
        t=.34*j
        def mark(s):return (x+r*sin(t)*s,y-1.38,z+r*cos(t)*s)
        rod(b,red if j>=4 else soot,mark(.53 if j%2==0 else .622),mark(.74),.086,6)
    rod(b,red,(x,y-1.55,z),(x+r*.63*sin(angle),y-1.55,z+r*.63*cos(angle)),.153)
    riv(b,(x,y-1.64,z),.48,soot)
def tubes(b,a,v,outer,m):
    a,v=V(a),V(v)
    axis=v-a
    rod(b,soot,a,v,outer*.63,16)
    rod(b,m,a+.12*axis,a+.88*axis,outer,20,outer*.75)
    for u in [.14,.205,.815,.864]:
        disk(b,brass if u in [.14,.864] else copper,a+axis*u,(1.09-.25*u)*outer,.71,axis)
    t=axis.normalized()
    side=(V(F)-t*t.dot(V(F))).normalized()
    rod(b,steel,a+axis*.23+side*outer,a+axis*.79+side*outer*.91,.49)
def shoe(b,x,y,z,w):
    profile(b,soot,(x,y-3,0),[(w*.91,0,w*1.62),(w,1.4,w*1.75),(w,3.8,w*1.73),(w*.94,4.3,w*1.6)],n=30)
    profile(b,wood,(x,y-3,0),[(w*.91,4,w*1.6),(w*.9,6,w*1.55),(w*.78,9,w*1.15),(w*.64,z,w*.74)],n=24)
    circle(b,brass,(x,y-3,4.15),w*.947,.35,n=28,ratio=1.734)
    ball(b,brass,(x,y-w*1.3,6.3),w,(.8,.787,.42),n=16)
    for j in [-1,0,1]:
        rod(b,copper,(x+j*w*.322,y-w*1.98,6.5),(x+j*w*.32,y-w*1.27,10.),.19,7)
    disk(b,steel,(x,y,z),w*.69,3.7)
def eye(b,p,r,st,nib=False):
    x,y,z=p
    for k,(m,d,s) in enumerate([(soot,-.35,1.17),(brass,.12,1.092),(teal,.63,.987),(brass,.87,.91),(soot,1.13,.84)]):
        disk(b,m,(x,y-d,z),r*s,1.02,F,28)
    circle(b,brass,(x,y-1.73,z),r*.791,.25,F,28)
    for i in range(9):
        t=i*tau/9.
        riv(b,(x+.96*r*cos(t),y-1.118,z+.96*r*sin(t)),.25)
    iris=joint('iris_'+st,b,(x,y-1.4,z))
    ball(iris,amber if nib else blue,(x,y-1.58,z),r,(.72,.72,.349),F,24)
    ball(iris,soot,(x,y-1.58-r*.257,z),r,(.49,.49,.182),F,20)
    circle(iris,brass,(x,y-1.57-r*.404,z),.367*r,.118,F,20)
    ball(iris,glow,(x-.24*r,y-1.58-r*.41,z+.226*r),.159*r,(1,1,.67),F,12)
    riv(iris,(x+.221*r,y-1.58-r*.429,z-.127*r),r*.067,ivory)
    brow=joint('brow_'+st,b,(x,y,z+r*.882))
    s=1 if st=='L' else -1
    box(brow,soot,(x,y-1.69,z+r*.897),(r*1.805,1.963,1.484),(0,-.145*s,0),.349)
    box(brow,brass,(x,y-2.641,z+r*.89),(r*1.763,.315,.314),(0,-.145*s,0))
def arm(name,parent,pts,r,m,nb=False):
    shoulder,elbow,wrist=pts
    a=joint('upper_'+name,parent,shoulder,elbow)
    f=joint('lower_'+name,a,elbow,wrist)
    h=joint('hand_'+name,f,wrist)
    s=1 if name=='L' else -1
    ball(a,brass,shoulder,r*1.31)
    for v,w,b in [(shoulder,elbow,a),(elbow,wrist,f)]:
        tubes(b,v,w,r*.885,m if b==a else teal if nb else ivory)
    ball(f,soot,elbow,r*.979)
    disk(f,copper,V(elbow)+V(X)*r*.76*s,r*.75,1.29,X)
    disk(f,brass,V(elbow)+V(X)*r*.88*s,r*.425,1.67,X,n=8)
    ball(h,brass,wrist,r*.693)
    # Service epaulette with a row of hanging reed tips.
    x,y,z=shoulder
    disk(a,m,(x,y,z+r*.45),r*1.31,r*.78)
    circle(a,brass,(x,y,z+r*.81),r*1.256,.39)
    for j in range(7):
        t=pi*(j-3.)/7.
        end=(x+s*r*1.294*cos(t),y+r*1.294*sin(t),z)
        rod(a,ochre if j%2 else brass,end,(end[0],end[1],z-r*.78),.365,8,.162)
    return h
def fingers(h,p,span,mirror=1):
    x,y,z=p
    ball(h,soot,p,span,(.928,1.041,.548),n=12)
    box(h,copper,(x,y,z+.29),(span*1.7,span*1.909,span*.74),bevel=.637)
    for j in range(4):
        xx=x+(j-1.5)*span*.461
        ln=span*(1.67-.074*abs(j-1))
        pts=[(xx,y-span*.698,z),(xx,y-span*1.434,z+.11),(xx,y-ln*1.16,z+.713)]
        for i in [0,1]:
            rod(h,brass if i==1 else steel,pts[i],pts[i+1],span*.194,9,span*.158)
            ball(h,soot,pts[i],span*.216,n=8)
        ball(h,ivory,pts[-1],span*.179,n=8)
    rod(h,brass,(x-mirror*span*.695,y,z),(x-mirror*span*1.2,y-span*.965,z+span*.45),span*.25)
    ball(h,brass,(x-mirror*span*1.2,y-span*.965,z+span*.45),span*.261,n=8)

def sedge():
    start()
    hip=joint('pelvis','root',(0,0,87))
    trunk=joint('waist',hip,(0,0,99))
    chest=joint('breast',trunk,(0,0,126))
    neck=joint('reed',chest,(0,-1,154),(0,-6,178))
    head=joint('ibis',neck,(0,-6,178))
    for s,t in [(-1,'R'),(1,'L')]:
        # Stilt knee, dark stocking piston and solid floor contact.
        p=(s*13,0,89);k=(s*15,-4,55);a=(s*17,1,15)
        thigh=joint('thigh_'+t,hip,p,k)
        leg=joint('shin_'+t,thigh,k,a)
        foot=joint('boot_'+t,leg,a)
        tubes(thigh,p,k,7.3,soot)
        ball(leg,brass,k,6.6)
        tubes(leg,k,a,5.14,teal)
        rod(leg,copper,(s*19.1,-6,50),(s*21,-1,19),.91)
        rod(leg,brass,(s*10.7,-6,49),(s*12,-1,20),.57)
        disk(leg,soot,(s*15,-9,55),4.53,1.6,F)
        disk(leg,brass,(s*15,-10,55),3,.74,F,n=8)
        shoe(foot,s*17,1,14,8.36)
        for j in range(3):
            disk(leg,brass if j!=1 else red,(s*16.94,.85,16+j*1.26),6.184,.88)
        # Split tails with real edges and a contrasting lining.
        for i in range(4):
            u=(i-1.5)
            box(hip,oxide if i%2 else teal,(s*(9.1+i*2.3),8.87-u*3.096,77.6),
                (5.5,2.8,40.-i*2.64),(-.184,-.17*s,.29*s),.58)
            box(hip,brass,(s*(12+i*2.2),5.51-u*3.096,59.6+i*1.31),(5.73,2.94,.971),(-.184,-.17*s,.29*s))
    profile(hip,teal,(0,0,0),[(20,81,15),(22.46,84,16.3),(21,89,15.7),(16.91,98,12.6),(16.23,105,12)])
    profile(trunk,soot,I,[(15,97,11),(15,105,11),(17.35,117,12),(19.57,130,14.41)])
    for i in range(10):
        circle(trunk,brass if i%4==0 else copper,(0,0,101+2.56*i),15.42+i*.401,.548,n=28,ratio=.747)
    profile(chest,teal,I,[(19.2,121,14.73),(22,128,15),(24,135,16),(25,143,16.61),(24.1,147,15.57),(15.7,153,11.41),(10,154,9.33)],n=36)
    for zz,rr,yy in [(84,22,16.67),(89,21,15.8),(97,17.55,13.3),(123,20.1,15.1),(125,21.1,15.64),(148,23.8,15.7),(151,19.11,13.322)]:
        circle(chest if zz>120 else hip,brass,(0,0,zz),rr,.58,n=32,ratio=yy/rr)
    # Ivory lapels, gilt piping and cavalry buttons.
    for s in [-1,1]:
        v=[(s*15.3,-10.7,150),(s*10.7,-15.5,145),(s*6,-16.21,136),(0,-15.6,127)]
        arc(chest,ivory,v,[3.12,3.06,2.64,1.13],12)
        arc(chest,brass,[(x+s*1.74,y-1.33,z) for x,y,z in v],.417)
        for j in range(3):
            riv(chest,(s*(12.45-.713*j),-14.36-.387*j,141.76-j*6.212),1.18)
        arc(chest,red,[(s*3,-15.2,150),(s*8,-16.5,148),(s*19,-13,140),(s*26,-7,149)],.899)
    gauge(hip,(.0,-16.13,90.1),6.15,1.1)
    disk(chest,copper,(0,-18,144.63),3.39,1.53,F)
    for x,tilt in [(-1.45,0),(.681,.44),(.681,-.44)]:
        box(chest,ivory,(x,-18.94,144.63),(.462,.71,3.19),(0,tilt,0))
    # Nine separate folded reeds behind the neck.
    for i in range(-4,5):
        x=4.08*i; z=166+2.61*abs(i)
        rod(chest,brass,(i*2.71,6,149),(x,6.24,z),.93,12,.51)
        ball(chest,ivory if i%2 else copper,(x,6.24,z),1.36,(.71,.65,3.54),n=10)
    disk(chest,red,(0,0,153),11.06,4.7)
    circle(chest,brass,(0,0,155.33),10.79,.49)
    arc(neck,soot,[(0,0,154),(0,2,161),(0,1,168),(0,-6,178)],5.46,18)
    for i in range(8):
        f=i/7.
        disk(neck,brass if i%3==0 else steel,(0,1.74*sin(f*pi)-4.63*f*f,156.94+2.81*i),6.48-.73*f,1.844,(0,-.56*f,1))
    for s in [-1,1]:
        arc(neck,copper,[(s*6.13,-1,156),(s*6,1.26,163),(s*5.89,-.88,170),(s*5,-5,177)],.681)
    ball(head,ivory,(0,-6,185),13.81,(1,1.17,.973),n=28)
    # Articulated casque with brass cheek plates and three swept blue plumes.
    profile(head,teal,(0,-5.8,0),[(14.24,188,15.9),(14.72,191,16.47),(14.12,194,15.98),(10.98,198,12.84),(6.4,200.41,8.03),(2.4,201.2,3.7)],n=30)
    circle(head,brass,(0,-5.8,190),14.7,.54,n=32,ratio=1.127)
    for i in [-1,0,1]:
        arc(head,blue if i else jade,[(i*1.3,-6,199),(i*2.41,-.3,205.45),(i*4.76,8.42,209.1-abs(i)*3.44),(i*5.27,16.86,207.-abs(i)*3.18),(i*5.49,21.7,201.3-abs(i)*3.79)],[1.91,2.34,2.15,1.41,.218],14)
        arc(head,brass,[(i*1.3,-7,199),(i*2.41,-1.29,207.1),(i*4.76,8.42,211.13-abs(i)*3.44),(i*5.27,17.,208.24-abs(i)*3.18)],.327)
    for s,t in [(-1,'R'),(1,'L')]:
        eye(head,(s*7.81,-17.38,186.33),5.07,t)
        disk(head,teal,(s*12.8,-6,184),6.59,3.48,X)
        disk(head,brass,(s*14.57,-6,184),4.91,1.22,X)
        disk(head,red,(s*15.3,-6,184),3.39,.61,X)
        for i in range(3):
            arc(head,teal if i%2==0 else brass,[(s*13.97,-6,182-i*2),(s*13.78,3,181-i*2.61),(s*11.34,12,177-i*2.81)],[2.04,1.596,.35])
    # Distinct silhouette from both the front and the side. A narrow dark bill seam.
    jaw=joint('bill',head,(0,-17,181))
    a=[(0,-16,182),(0,-23,181),(0,-31.1,180),(0,-40.73,177),(0,-48.02,171),(0,-51,165)]
    arc(head,brass,a,[5.48,4.56,3.57,2.51,1.641,.413],18)
    arc(jaw,oxide,[(x,y,z-t) for (x,y,z),t in zip(a,[4.5,4.174,3.31,2.56,1.44,.39])],[2.87,2.79,2.29,1.831,.93,.169],14)
    arc(head,ivory,[(0,-22,185.4),(0,-31,183.55),(0,-41,179.44),(0,-48.35,172.51)],.318)
    for s in [-1,1]:ball(head,soot,(s*3.274,-25.311,183.11),.69,(.72,2.21,.75),n=10)
    # White-gloved lift porter, stop paddle on one side and gravity lantern on the other.
    h=arm('L',chest,[(26.5,0,143),(35,-9,115),(43,-36,112)],7.19,teal)
    fingers(h,(44,-40,112),5.08)
    sign=joint('signal',h,(44,-43.31,112))
    rod(sign,wood,(44,-43.31,104),(44,-43.31,131),.83)
    disk(sign,brass,(44,-43.31,134),8.59,2.38,F,32)
    disk(sign,red,(44,-44.58,134),7.71,.67,F,32)
    for s in [-1,1]:
        rod(sign,ivory,(44+s*4.89,-45.13,132),(44,-45.13,137),.89)
        rod(sign,brass,(44+s*4.429,-45.13,129),(44,-45.13,134),.332)
    h=arm('R',chest,[(-26,0,143),(-34,1,113),(-36,-15,89)],7.1,teal)
    fingers(h,(-36,-18,87),4.8,-1)
    lamp=joint('lantern',h,(-36,-23,87))
    circle(lamp,brass,(-36,-23,81),5.67,.53,F)
    profile(lamp,amber,(-36,-23,0),[(4.7,54),(6.2,58),(5.95,69),(4.69,73)],n=16)
    for z,c,r in [(52,brass,6.15),(54,soot,7.82),(56,brass,7.11),(72,brass,6.71),(74,teal,7.78),(76,brass,4.29)]:
        disk(lamp,c,(-36,-23,z),r,1.94)
    for j in range(6):
        t=tau*j/6
        rod(lamp,soot,(-36+6.43*cos(t),-23+6.43*sin(t),55),(-36+6.41*cos(t),-23+6.41*sin(t),73),.38)
    disk(lamp,glow,(-36,-29.1,64),2.41,.41,F)
    return finish('Sedge',361)

def nib():
    start()
    hip=joint('pelvis','root',(0,0,33))
    body=joint('ledger',hip,(0,0,46))
    neck=joint('collar',body,(0,0,83))
    head=joint('clerk',neck,(0,-4,92))
    for s,t in [(-1,'R'),(1,'L')]:
        knee=(s*15,-1,24);foot=(s*15,-2,12)
        leg=joint('shank_'+t,hip,(s*13,0,39),knee)
        boot=joint('shoe_'+t,leg,knee,foot)
        tubes(leg,(s*13,0,41),knee,8.66,teal)
        ball(boot,brass,knee,7.28)
        disk(boot,teal,(s*15,-1,19),8.26,8.13)
        disk(boot,copper,(s*15,-1,16),8.53,1.5)
        shoe(boot,s*15,-2,13,10.74)
    profile(hip,wood,I,[(19,31,14),(24.5,36,19),(27.13,46,21),(27.51,50,21.09)],n=32)
    profile(body,jade,I,[(26.1,43,19.64),(29.1,50,21.31),(31.43,61,22.66),(30.64,69,22.24),(28.1,76,20.1),(22.41,81.3,16.05),(11,87,11)],n=40)
    for z,r in [(43,26.63),(46,27.68),(50,29.73),(76,28.15)]:
        circle(body,brass,(0,0,z),r,.791,n=36,ratio=.733)
    # Parcel drawer with punched brass corners and an inset balance dial.
    box(body,wood,(0,-21.83,60.2),(32.84,8.11,23.8),bevel=1.7)
    box(body,copper,(0,-25.71,60.2),(32.58,1.72,23.39),bevel=.76)
    box(body,teal,(0,-26.69,61),(29.92,.68,20.31),bevel=.33)
    box(body,soot,(0,-27.59,63.51),(25.71,1.51,5.92),bevel=.74)
    for j in range(5):
        xx=(j-2)*4.84
        box(body,ivory,(xx,-28.466,63.5),(4.48,.41,4.76),bevel=.17)
        mask=[0b1111110,0b0110000,0b1111011,0b0110000,0b1111111][j]
        for i,(x,z,u,w) in enumerate([(0,1.49,1.83,.27),(1,.76,.267,1.42),(1,-.76,.267,1.42),
            (0,-1.49,1.83,.27),(-1,-.76,.267,1.42),(-1,.76,.267,1.42),(0,0,1.83,.27)]):
            if (mask>>(6-i))&1:box(body,red if j==4 else soot,(xx+x,-28.81,63.5+z),(u,.22,w),bevel=.071)
    box(body,brass,(0,-27.17,55.87),(22.32,1.46,3.139),bevel=.53)
    box(body,soot,(0,-27.95,55.87),(19.71,.391,1.77))
    for s in [-1,1]:
        for z in (52,68.94):riv(body,(s*13.05,-27.6,z),.761)
        for j in range(4):riv(body,(s*(19.91+j*.56),-17.46,70-j*5.64),.938)
    spool=joint('spool',body,(0,-28.07,55.88))
    arc(spool,linen,[(0,-28.11,55.94),(0,-31.3,55.43),(0,-33.15,52.28),(0,-32.61,48.54)],1.078)
    box(spool,linen,(0,-32.03,52.1),(13.8,.345,7.72),(-.295,0,0))
    for s in [-1,1]:box(spool,red,(5.4*s,-32.29,52.1),(.411,.29,7.74),(-.295,0,0))
    # One sided winding key and tail-mounted roll of tickets.
    rod(body,steel,(0,14,64),(0,33,64),2.)
    circle(body,brass,(0,39,64),6.4,1.89,X)
    rod(body,copper,(-18,24.4,72.19),(18,24.4,72.19),2.9)
    disk(body,linen,(0,24.4,72.19),9.143,24.,X)
    for s in [-1,1]:
        disk(body,brass,(s*12.13,24.4,72.19),9.46,1.28,X)
        rod(body,steel,(s*15,9,60),(s*15,24.4,72.19),1.74)
        disk(body,red,(s*18,24.4,72.19),3.34,1.59,X)
    disk(neck,brass,(0,-2,84.58),15.7,5.2)
    disk(neck,red,(0,-2,87),14.92,3.86)
    for s in [-1,1]:
        ball(neck,red,(s*6.4,-19.4,80),6.82,(1.16,.45,.738),n=16)
    disk(neck,brass,(0,-23.3,80),3.77,3.7,F)
    riv(neck,(0,-25.4,80),1.98,blue)
    # Elliptic glazed porcelain and unequal brass monocles.
    profile(head,ivory,(0,-5,0),[(9.9,89,10.5),(15.72,90.56,13.33),(20.71,96.43,16.13),
        (22.28,105,17.92),(22.65,111,18.13),(20,119,16.87),(13.33,124,11.38)],n=36)
    for s,t in [(-1,'R'),(1,'L')]:
        r=9.49 if s==-1 else 7.59
        eye(head,(s*9.87,-20.5,106.98),r,t,True)
        disk(head,teal,(s*21.16,-6,105.69),8.064,4.151,X)
        disk(head,brass,(s*23.64,-6,105.69),6.85,1.75,X)
        disk(head,soot,(s*24.66,-6,105.69),5.16,1.17,X)
        for j in [-1,0,1]:
            rod(head,copper,(s*25.28,-9.17,105.69+j*1.74),(s*25.28,-2.83,105.69+j*1.74),.56)
    # Pen nib jaw with pierced breathing slit and a short chain to the brow.
    jaw=joint('nib',head,(0,-20.71,99))
    arc(jaw,brass,[(0,-19,99),(0,-23,98),(0,-27.18,96),(0,-30,92)],[4.168,3.96,2.361,.66],16)
    rod(jaw,soot,(0,-26,99.564),(0,-30.41,92.34),.187)
    riv(jaw,(0,-26.23,99),.69,soot)
    for j in range(13):
        f=j/12.
        circle(head,brass,(-17.52-6.11*f,-24.12+13.02*f,99.-8.*sin(f*pi)+3.21*f),.877,.161,(.16 if j%2 else .92,-.99,.14),n=10)
    # Cashier's visor hat with a red braid, wing quill and brass gauge.
    hat=joint('visor',head,(0,-6,119))
    profile(hat,soot,(0,-6,0),[(23.49,118,20),(25.23,119,22.32),(24.72,120.61,21.61),(20.21,121,17.13),
        (20.03,129,16.12),(19.11,134,15.48),(15.41,137,12.61),(10.21,138.45,8.44)],n=36)
    circle(hat,brass,(0,-6,119.81),24.99,.51,n=36,ratio=.88)
    profile(hat,red,(0,-6,0),[(20.42,121.14,17.1),(20.35,126.55,16.87)],n=30,cap=False)
    circle(hat,brass,(0,-6,126.74),20.24,.41,n=32,ratio=.84)
    gauge(hat,(0,-23.7,125.72),5.086,-.42)
    for i in range(14):
        a=(i-6.5)*.088
        riv(hat,(20.52*sin(a),-6.-17.22*cos(a),123.61),.317)
    arc(hat,brass,[(18,-13,121),(23,-11,131),(26,-10,139),(30,-9,148)],.51)
    for i in range(6):
        t=i/6.
        arc(hat,jade if i%2 else teal,[(21+6*t,-11,128+13*t),(27+5*t,-10,131+12*t),(32+2*t,-9,134+12*t)],[1.35,1.71,.179])
    # Hands meet at one physical point in the rest pose. The stamp travels with the right arm.
    h=arm('L',body,[(31,0,73),(39,-16,58),(20,-37,72)],7.041,jade,True)
    fingers(h,(16,-40,72),5.74)
    ticket=joint('fare',h,(13,-44,75))
    box(ticket,linen,(6,-43,75.5),(25.0,13.61,.48),(0,0,0),.18)
    for s in [-1,1]:
        box(ticket,red,(6+s*10.41,-43,75.755),(.573,13.42,.13))
    for j in range(4):box(ticket,oxide,(-.82,-39.4-j*2.,75.754),(4.42,.441,.12))
    disk(ticket,red,(6,-43,75.842),3.12,.13)
    rod(ticket,ivory,(4,-44.6,75.986),(8,-41.4,75.986),.319)
    h=arm('R',body,[(-31,0,73),(-38,-16,73),(-16,-36,85)],7.34,jade,True)
    rod(h,wood,(-16,-36,85),(6,-43,85),2.08)
    fingers(h,(-11,-37,85),5.087,-1)
    stamp=joint('press',h,(6,-43,85))
    for z,r,hh,c in [(76.62,4.07,1.11,oxide),(77.9,4.63,1.47,brass),(80.2,3.73,3.74,wood),
            (84,2.65,5.19,copper),(88.5,4.21,4.86,teal),(91.3,3.32,.82,brass)]:
        disk(stamp,c,(6,-43,z),r,hh)
    return finish('Nib',241)

def animate(rig,name,N):
    def act(b,keys):
        pb=rig.pose.bones[b]
        pb.rotation_mode='QUATERNION'
        R=pb.bone.matrix_local.to_quaternion()
        for k,angles in keys:
            a=[angles,0,0] if isinstance(angles,(int,float)) else angles
            q=Euler(tuple(radians(float(v)) for v in a)).to_quaternion()
            pb.rotation_quaternion=R.inverted()@q@R
            pb.keyframe_insert('rotation_quaternion',frame=1+k,group=b)
    if name=='Sedge':
        act('waist',[(0,(0,0,0)),(45,(3,1,0)),(106,(-3.5,1,-3)),(177,(1.6,-1,4)),(220,(-2,1,1)),(284,(5,-1,0)),(360,0)])
        act('breast',[(0,0),(62,(-1,-1,1)),(133,(-2,1,3)),(195,(2,1,-3)),(300,(-1.3,1,-1)),(360,0)])
        act('reed',[(0,1),(45,6),(82,-7),(106,-3),(143,7),(186,1),(248,-6),(284,6),(360,1)])
        act('ibis',[(0,(0,0,-5)),(47,(3,-3,-20)),(82,(-6,1,-9)),(113,(6,1,24)),(149,(10,-4,30)),(181,(-4,-4,22)),(222,(0,1,15)),(276,(5,5,-13)),(360,(0,0,-5))])
        act('upper_L',[(0,2),(52,5),(84,-11),(131,-24),(211,-20),(250,-3),(274,5),(360,2)])
        act('lower_L',[(0,0),(65,5),(97,-13),(142,-11),(218,-10),(255,3),(360,0)])
        act('signal',[(0,-2),(52,-7),(84,15),(130,35),(175,34),(205,31),(244,11),(277,-7),(360,-2)])
        act('upper_R',[(0,0),(90,-4),(184,1),(275,-7),(360,0)])
        act('lantern',[(0,0),(45,-5),(88,4),(106,13),(152,-3),(181,-7),(247,6),(284,-1),(312,6),(360,0)])
        act('bill',[(0,0),(112,0),(124,4.6),(153,0),(360,0)])
        blinks=[(0,0),(53,0),(62,1),(72,0),(227,0),(235,1),(246,0),(360,0)]
    else:
        act('ledger',[(0,-2),(40,0),(73,-3),(91,5),(103,2),(129,-3),(176,5),(212,2),(240,-2)])
        act('collar',[(0,3),(41,7),(75,-1),(95,8),(115,-2),(163,-5),(188,0),(240,3)])
        act('clerk',[(0,(1,-3,-17)),(34,(6,-1,1)),(76,(9,0,0)),(95,(12,-2,2)),(129,(-5,0,16)),(182,(-5,4,13)),(217,(1,0,-8)),(240,(1,-3,-17))])
        act('visor',[(0,0),(84,0),(96,4),(113,-2),(140,0),(240,0)])
        act('upper_R',[(0,-12),(61,-6),(78,-20),(91,0),(95,0),(102,-2),(124,-18),(160,(-12,-2,-15)),(220,-13),(240,-12)])
        act('lower_R',[(0,0),(66,2),(79,-3),(91,0),(95,0),(140,0),(176,5),(240,0)])
        act('press',[(0,12),(60,5),(78,18),(91,0),(95,0),(105,2),(138,15),(184,9),(240,12)])
        act('upper_L',[(0,1),(49,4),(77,0),(94,0),(121,0),(153,(-9,1,16)),(195,(-6,1,17)),(224,1),(240,1)])
        act('fare',[(0,0),(94,0),(135,0),(155,13),(196,11),(220,0),(240,0)])
        act('nib',[(0,0),(115,0),(127,11),(146,0),(154,7),(168,0),(240,0)])
        act('spool',[(0,0),(92,0),(105,-12),(134,3),(168,0),(240,0)])
        blinks=[(0,0),(48,0),(53,1),(62,0),(103,0),(108,1),(114,0),(240,0)]
    for s,t in [(-1,'R'),(1,'L')]:
        act('iris_'+t,[(0,(1,0,-4)),(N*.19,(6,0,1)),(N*.34,(3,0,8)),(N*.69,(-5,0,6)),(N*.88,(1,0,-5)),(N-1,(1,0,-4))])
        act('brow_'+t,[(k,(0,19*s*v,s*6*v)) for k,v in blinks])
    a=rig.animation_data.action
    a.name='A_'+name
    a.use_frame_range=True
    a.frame_start=1;a.frame_end=N

def handling_marks():
    # Deliberately irregular rubbed arcs at the places a porter would lift
    # the service key, clear a jam or hang the lamp back on its bracket.
    for b,p,r,material in [('breast' if 'breast' in bones else 'ledger',
                            (0,0,125.01) if 'breast' in bones else (0,0,50.01),
                            21.1 if 'breast' in bones else 29.73, copper)]:
        for i,(a,span) in enumerate([(-2.38,.31),(-2.014,.067),(-1.88,.15),(-.805,.091),(-.752,.225)]):
            ts=[a+span*k/5 for k in range(6)]
            ratio=15.64/21.1 if 'breast' in bones else .733
            arc(b,material,[(cos(t)*(r+.52),sin(t)*(r*ratio+.52),p[2]+sin(t*18.)*.13) for t in ts],
                [.07,.14,.141,.125,.114,.053],6)
    if 'breast' in bones:
        for j in range(4):
            disk('signal',red,(44,-43.31,116.+j*.78),1.04,.634)
        for x,y,z in [(38.63,-45.01,134),(39.76,-44.94,130.74),(47.98,-44.98,129.96)]:
            rod('signal',sand,(x-.135,y,z-.31),(x+.23,y,z+.47),.087,6)
    else:
        for i in range(6):
            box('ledger',sand,(-11.73+i*4.69,-27.149,69.6),(.84,.32,.234),(0,.181*i,0),.061)
        for i in range(4):disk('press',copper,(6,-43,80.+i*.784),3.89,.228)

def finish(name,N):
    handling_marks()
    mesh=bpy.data.meshes.new('SK_'+name)
    mesh.from_pydata(vertices,[],tris); mesh.update()
    used=sorted(set(i for i,_ in paint))
    for m in used:mesh.materials.append(mats[m])
    for p,(c,smooth) in zip(mesh.polygons,paint):
        p.material_index=used.index(c)
        p.use_smooth=smooth
    # Each face inherits a true orthonormal projection at 100 centimetres per UV
    # unit. Local chart changes are limited to the major axis transitions.
    idx=np.asarray(tris,dtype=np.int32)
    pos=np.asarray(vertices,dtype=np.float64)
    pt=pos[idx]
    cross=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0])
    mag=np.linalg.norm(cross,axis=1)
    assert mag.min()>1.e-6,(name,'tiny face',mag.min())
    normal=cross/mag[:,None]
    # A rigid planar chart per dominant axis keeps tiling coherent across bevels.
    axis=np.argmax(abs(normal),axis=1)
    a=np.arange(len(tris))
    uv=np.stack([pt[a,:,(axis+j)%3] for j in [1,2]],axis=2)/100.+.5
    # Center-correct partial foreshortening on curved surfaces.
    den=abs(normal[a,axis])
    uv=uv.mean(axis=1,keepdims=True)+(uv-uv.mean(axis=1,keepdims=True))/np.sqrt(den[:,None,None])
    dst=mesh.uv_layers.new(name='UVMap')
    dst.data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').ravel())
    mesh.update()
    ob=bpy.data.objects.new('SK_'+name,mesh)
    S.collection.objects.link(ob)
    data=bpy.data.armatures.new('Rig_'+name)
    rig=bpy.data.objects.new('Rig_'+name,data)
    S.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for label,(parent,head,tail) in bones.items():
        bn=data.edit_bones.new(label)
        bn.head=head;bn.tail=tail
        if parent:bn.parent=data.edit_bones[parent]
        bn.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    for label,indices in weights.items():
        v=ob.vertex_groups.new(name=label)
        if indices:v.add(indices,1.,'REPLACE')
    ob.parent=rig
    mod=ob.modifiers.new('Rigid plates','ARMATURE')
    mod.object=rig
    S.frame_set(1)
    animate(rig,name,N)
    S.frame_set(1)
    assert all(len(v.groups)==1 for v in mesh.vertices)
    print(name,'joints',len(bones),'triangles',len(tris),'vertices',len(vertices),'cm',np.ptp(pos,axis=0),'bounds',pos.min(0),pos.max(0),flush=True)
    return (name,rig,ob,N)

def export(spec):
    name,rig,mesh,N=spec
    old=rig.name
    rig.name='Armature'
    S.frame_start=1;S.frame_end=N;S.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    for geo in [True,False]:
        mesh.select_set(geo)
        path=OUT/(('SK_' if geo else 'A_')+name+'.fbx')
        bpy.context.view_layer.update()
        out=bpy.ops.export_scene.fbx(filepath=str(path),check_existing=False,use_selection=True,
            global_scale=1.,apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
            axis_forward="Y",axis_up="Z",object_types={"ARMATURE","MESH"} if geo else {"ARMATURE"},
            primary_bone_axis="Y",secondary_bone_axis="X",add_leaf_bones=False,
            use_armature_deform_only=True,armature_nodetype="NULL",
            use_mesh_modifiers=False,mesh_smooth_type="FACE",use_triangles=True,
            prioritize_active_color=True,use_tspace=True,colors_type="SRGB",use_custom_props=False,
            embed_textures=False,path_mode="STRIP",bake_anim=not geo,bake_anim_use_all_bones=True,
            bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
            bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
        assert out=={'FINISHED'}
        print('Exported',path.name,path.stat().st_size,flush=True)
    rig.name=old

def photo(specs):
    for i,(_,rig,skin,_) in enumerate(specs):
        rig.location=(-74 if not i else 65,0,0)
        rig.rotation_euler=(0,0,.39 if i==0 else -.12)
        rig.hide_render=False
        rig.data.display_type='STICK'
    S.frame_set(91)
    S.world=bpy.data.worlds.new('Evening smoke');S.world.use_nodes=True
    bg=S.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=(.065,.095,.13,1)
    bg.inputs['Strength'].default_value=.8
    bpy.ops.mesh.primitive_plane_add(size=3200,location=(0,0,-.071))
    bpy.context.object.data.materials.append(mats[soot])
    def light(p,e,w,col):
        data=bpy.data.lights.new('Gallery','AREA');data.energy=e;data.size=w;data.color=col
        o=bpy.data.objects.new('Lamp',data)
        S.collection.objects.link(o);o.location=p
        o.rotation_euler=(V((0,0,105))-V(p)).to_track_quat('-Z','Y').to_euler()
    light((-161,-234,306),1750000,194,(1,.774,.57))
    light((186,-171,186),1240000,160,(.61,.857,1))
    light((0,86,248),1820000,170,(1,.641,.317))
    light((0,-250,114),417000,138,(1,.922,.78))
    bpy.ops.object.camera_add(location=(0,-635,177))
    cam=S.camera=bpy.context.object
    cam.rotation_euler=(V((0,0,102))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=67
    S.render.engine='CYCLES'
    S.cycles.samples=16; S.cycles.use_denoising=True
    try:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX';pref.refresh_devices()
        for dev in pref.devices:dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in pref.devices):
            S.cycles.device='GPU';S.cycles.denoiser='OPTIX'
    except Exception as e:print('CPU fallback',e)
    S.render.resolution_x=1632;S.render.resolution_y=1200;S.render.resolution_percentage=100
    S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=96
    S.render.filepath=str(LOG/'Keepers.jpg')
    S.view_settings.look='AgX - Medium High Contrast'
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type=='VIEW_3D':
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Keepers.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
specs=[sedge(),nib()]
expected_samples={}
for label,rig,_,count in specs:
    expected_samples[label]={}
    for k in (1,41,91,136,201,count):
        S.frame_set(k)
        expected_samples[label][k]={p.name:(rig.matrix_world@p.head).copy() for p in rig.pose.bones}
for spec in specs:export(spec)
S.frame_end=361
photo(specs)


def verify_keepers():
    info={}
    for name,expected,N in [('Sedge',25,361),('Nib',24,241)]:
        result={}
        for geo in [True,False]:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            scene=bpy.context.scene
            scene.unit_settings.system='METRIC'
            scene.unit_settings.scale_length=.01
            scene.render.fps=60
            scene.render.fps_base=1.
            path=OUT/(('SK_' if geo else 'A_')+name+'.fbx')
            assert bpy.ops.import_scene.fbx(filepath=str(path),global_scale=1.,
                  use_image_search=False,use_anim=True,anim_offset=0.)=={'FINISHED'}
            rigs=[o for o in scene.objects if o.type=='ARMATURE']
            skins=[o for o in scene.objects if o.type=='MESH']
            assert len(rigs)==1 and len(skins)==int(geo)
            r=rigs[0]
            bones=r.data.bones
            print('RIG',path.name,len(bones),[b.name for b in bones if not b.parent])
            assert len(bones)==expected and [b.name for b in bones if not b.parent]==['root']
            layout={b.name:b.parent.name if b.parent else None for b in bones}
            rest={b.name:r.matrix_world@b.head_local for b in bones}
            if geo:
                expected_layout=layout
                positions=rest
                skin=skins[0]
                mesh=skin.data
                assert len(mesh.uv_layers)==1
                assert all(len(v.groups)==1 and abs(v.groups[0].weight-1.)<1.e-6 for v in mesh.vertices)
                assert all(m.name in {p[0] for p in palette} for m in mesh.materials)
                low=[min((skin.matrix_world@v.co)[a] for v in mesh.vertices) for a in range(3)]
                high=[max((skin.matrix_world@v.co)[a] for v in mesh.vertices) for a in range(3)]
                print(name,'rest bounds cm',low,high,'slots',[m.name for m in mesh.materials],flush=True)
                assert abs(low[2])<.03 and abs(high[2]-(211.46 if name=='Sedge' else 148.20))<.06
                n=len(mesh.loops)
                assert len(mesh.polygons)*3==n
                ind=np.empty(n,'i')
                mesh.loops.foreach_get('vertex_index',ind)
                pos=np.empty(len(mesh.vertices)*3,'f')
                mesh.vertices.foreach_get('co',pos)
                xyz=pos.reshape(-1,3)[ind].reshape(-1,3,3)
                tex=np.empty(n*2,'f')
                mesh.uv_layers[0].data.foreach_get('uv',tex)
                uv=tex.reshape(-1,3,2).astype(float)
                d=uv[:,1]-uv[:,0];e=uv[:,2]-uv[:,0]
                area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)/2.
                texarea=np.abs(d[:,0]*e[:,1]-d[:,1]*e[:,0])*.5
                density=np.sqrt(texarea/area)*100.
                mesh.calc_tangents(uvmap=mesh.uv_layers[0].name)
                tg=np.empty(n*3,'f')
                mesh.loops.foreach_get('tangent',tg)
                print('UV area min',texarea.min(),'tri cm2 min',area.min(),'density',density.min(),density.max(),'min tangent',np.linalg.norm(tg.reshape(-1,3),axis=1).min(),flush=True)
                assert area.min()>1.e-6 and texarea.min()>1.e-10
                assert np.allclose(density,1.,atol=.025)
                assert np.linalg.norm(tg.reshape(-1,3),axis=1).min()>.995
                assert all(k in path.read_bytes() for k in (b'LayerElementTangent',b'LayerElementBinormal',b'LayerElementNormal'))
                result.update(bones=expected,triangles=len(mesh.polygons),slots=[m.name for m in mesh.materials],
                    rest_min=low,rest_max=high,uv_area_min=float(texarea.min()),tri_area_min=float(area.min()))
            else:
                assert layout==expected_layout
                # An FBX without a skin has no bind-pose cluster. Compare the
                # authored poses and parent offsets at matching times.
                for bn,parent in layout.items():
                    if parent:
                        assert abs((positions[bn]-positions[parent]).length-(rest[bn]-rest[parent]).length)<.01
                action=r.animation_data.action
                print('ACTION',name,tuple(action.frame_range),scene.render.fps,flush=True)
                assert tuple(action.frame_range)==(1.,float(N)) and scene.render.fps==60
                track=[]
                for fr in list(range(1,N+1,5)):
                    scene.frame_set(fr)
                    if fr in expected_samples[name]:
                        err=max((r.matrix_world@pb.head-expected_samples[name][fr][pb.name]).length for pb in r.pose.bones)
                        assert err<.05,(name,fr,err)
                    track.append(np.array([tuple(x for row in b.matrix for x in row) for b in r.pose.bones]))
                a=np.array(track)
                err=np.max(abs(a[0]-a[-1]))
                moving=np.count_nonzero(np.ptp(a,axis=0).max(1)>.001)
                print('Motion',name,'moving',moving,'loop error',err,flush=True)
                assert np.isfinite(a).all() and err<.001 and moving>8
                result.update(frames=N,fps=60,duration=(N-1)/60.,moving=int(moving),loop_error=float(err))
            info[name]=result
    (LOG/'Check.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print('PASS Keeper FBX for both skeletal pairs')
verify_keepers()

