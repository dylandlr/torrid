"""Produce an editable district, individual structures and a snap kit from the same plan."""
import bpy,bmesh,sys,os,json,math,random,hashlib
from math import sin,cos,pi,sqrt
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exchange_plan import *
P=json.loads((ART/'Plans.json').read_text(encoding='utf-8-sig'))
if (ART/'Imported.json').exists() or (ART/'Pending.json').exists():raise ValueError('Use a fresh edition')
out=ART/'Native';out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01
# texture, sRGB albedo tint, roughness, metal, emission, centimetres per texture repeat
surfaces={
'Salt':['Lime','e6c799',.77,0,0,220],'Ochre':['Lime','ca7747',.81,0,0,180],
'Ink':['Oxide','253d42',.45,.52,0,116],'Sea':['Oxide','32736c',.50,.46,0,120],
'Rust':['Oxide','933f29',.63,.45,0,115],'Brass':['Oxide','dc9e4a',.33,.75,0,62],
'Bone':['Travertine','d1b184',.77,0,0,170],'Plinth':['Flags','887161',.79,0,0,190],
'Wood':['Cedar','895236',.60,0,0,135],'Dark':['Cedar','432d28',.59,0,0,100],
'Sail':['Sail','edca90',.85,0,0,120],'Red':['Sail','aa3924',.85,0,0,120],
'Pane':['Oxide','1a363d',.2,.42,.03,165],'Fire':['Sail','ffb451',.29,.15,2.8,64],
'Milk':['Lime','fff0bc',.46,.12,.22,100],'Road':['Setts','a38465',.78,0,0,202]}
def linear(h):return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4]]
materials={}
for k,(src,col,r,m,e,sz) in surfaces.items():
    mat=bpy.data.materials.new(k);mat.use_nodes=True;materials[k]=mat
    b=mat.node_tree.nodes.get('Principled BSDF');rgb=linear(col);mat.diffuse_color=(*rgb,1.)
    for key,v in [('Metallic',m),('Roughness',r),('Emission Color',(*rgb,1.)),('Emission Strength',e)]:b.inputs[key].default_value=v
    g=mat.node_tree;node=g.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(ROOT/f'Art/Sirocco/T_Dust_{src}_B.png'),check_existing=True)
    import numpy as np
    if 'mean' not in node.image:
        a=np.empty(node.image.size[0]*node.image.size[1]*4,'f');node.image.pixels.foreach_get(a)
        node.image['mean']=np.maximum(.015,a.reshape(-1,4)[::37,:3].mean(0)).tolist()
    avg=list(node.image['mean']);surfaces[k].append(avg)
    mul=g.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=[t/x for t,x in zip(rgb,avg)]
    node.location=(-750,200);mul.location=(-425,200)
    g.links.new(node.outputs[0],mul.inputs[0]);g.links.new(mul.outputs[0],b.inputs['Base Color'])
    nm=g.nodes.new('ShaderNodeTexImage');nm.location=(-760,-165);nm.image=bpy.data.images.load(str(ROOT/f'Art/Sirocco/T_Dust_{src}_N.png'),check_existing=True)
    nm.image.colorspace_settings.name='Non-Color'
    flip=g.nodes.new('ShaderNodeVectorMath');flip.operation='MULTIPLY_ADD';flip.inputs[1].default_value=(1,-1,1);flip.inputs[2].default_value=(0,1,0);flip.location=(-410,-180)
    bump=g.nodes.new('ShaderNodeNormalMap');bump.location=(-190,-220);g.links.new(nm.outputs[0],flip.inputs[0]);g.links.new(flip.outputs[0],bump.inputs['Color']);g.links.new(bump.outputs[0],b.inputs['Normal'])
verts=[];polys=[];inks=[];letters=[]
def add(v,f,k):
    a=len(verts);verts.extend(v);polys.extend(tuple(i+a for i in face) for face in f);inks.extend([k]*len(f))
def box(x,y,z,w,d,h,k,tilt=0,yaw=0):
    assert min(w,d,h)>.01,(w,d,h)
    vs=[]
    for l in [-1,1]:
        for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            a,b,c=i*w*.5,j*d*.5,l*h*.5
            if tilt:b,c=b*cos(tilt)-c*sin(tilt),b*sin(tilt)+c*cos(tilt)
            if yaw:a,b=a*cos(yaw)-b*sin(yaw),a*sin(yaw)+b*cos(yaw)
            vs.append((x+a,y+b,z+c))
    add(vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],k)
def tube(a,b,r,k,n=12,r2=None):
    u=Vector(a);v=Vector(b);d=(v-u).normalized();t=d.orthogonal().normalized();q=d.cross(t)
    vv=[p+rad*(t*cos(2*pi*i/n)+q*sin(2*pi*i/n)) for p,rad in [(u,r),(v,r if r2 is None else r2)] for i in range(n)]
    add(vv,[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],k)
def drum(x,y,z,r,h,k,n=16):
    tube((x,y,z-h/2),(x,y,z+h/2),r,k,n)
def dial(x,y,z,r):
    for i,(a,k) in enumerate([(1.13,'Ink'),(1.06,'Brass'),(.95,'Dark'),(.89,'Milk')]):
        tube((x,y-3*i,z),(x,y-3*i-4,z),r*a,k,40)
    for j in range(24):
        t=j*pi/12
        def p(v):return x+sin(t)*r*v,y-14,z+cos(t)*r*v
        tube(p(.59 if j%2==0 else .71),p(.83),r*.018,'Dark',6)
    for theta,l in [(-.92,.49),(.61,.73)]:
        tube((x,y-16,z),(x+r*sin(theta)*l,y-16,z+r*cos(theta)*l),r*.041,'Ink',8)
    tube((x,y-15,z),(x,y-20,z),r*.084,'Rust')
def arch(x,y,z,r,t,k):
    # Radial voussoirs, not a rectangular printed arch.
    for i in range(19):
        a=(i+.012)*pi/19;b=(i+.988)*pi/19
        v=[(x+rr*cos(w),j,z+rr*sin(w)) for j in [y+10,y-10] for rr,w in [(r,a),(r+t,a),(r+t,b),(r,b)]]
        add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],k if i!=9 else 'Brass')
def lamp(x,y,z):
    tube((x,y,z+25),(x,y-37,z+25),2.5,'Ink');drum(x,y-36,z+19,3,16,'Brass')
    drum(x,y-36,z,9,26,'Fire',8)
    for dz in [-14,14]:drum(x,y-36,z+dz,12,4,'Ink',8)
    for i in range(4):drum(x+9*sin(i*pi/2),y-36+9*cos(i*pi/2),z,1,28,'Ink',6)
def balcony(x,y,z,w,k):
    box(x,y-43,z-5,w,103,14,k)
    for X in (x-w/2+9,x+w/2-9):
        tube((X,y,z-77),(X,y-85,z-9),5,'Ink')
        box(X,y-48,z+84,6,91,6,k)
    for a in [15,78,88]:box(x,y-91,z+a,w,6,5,'Ink')
    for j in range(13):
        X=x+(j-6)*(w-18)/12
        drum(X,y-91,z+43,2,83,'Ink',6);drum(X,y-91,z+47,4,7,'Brass',8)
def canopy(x,y,z,w,k):
    for i in range(11):
        X=x+w*((i+.5)/11-.5);m=k if i%3 else 'Sail'
        box(X,y-75,z-22,w/11+.12,154,4,m,.29)
        box(X,y-148,z-56,w/11,4,23,m)
        tube((X,y-150,z-67),(X,y-146,z-67),w/22,m,10)
    for a in (-1,1):
        X=x+a*(w/2-6)
        tube((X,y,z-126),(X,y-149,z-47),2.9,'Brass')
def bay(x,z,kind,k,accent,ground=False):
    # Open shop doors, deep timber sash windows, mineral lintels.
    entry=kind=='door';a=79 if entry else 90 if ground else 71
    wall='Wood' if ground else k
    bottom=0 if entry else 61 if ground else 74
    top=252 if ground else 272
    for j in [-1,1]:
        X=x+j*(BAY/2+a)/2
        box(X,10,z+175,BAY/2-a,20,350,wall)
        box(x+j*(a+6),-5,z+top*.5,12,29,top,accent)
        box(x+j*136,-10,z+170,15,24,340,accent)
        for Z in [21,308]:box(x+j*136,-12,z+Z,24,29,23,'Bone')
        if not ground and kind=='shutters':
            X=x+j*(a+35)
            box(X,-21,z+164,44,7,168,'Wood',0,-j*.2)
            for h in range(12):box(X,-28,z+90+13*h,42,7,7,accent,.36)
    box(x,10,z+(top+350)/2,2*a,20,350-top,wall)
    box(x,-12,z+top+6,2*a+33,27,14,'Bone')
    if not entry:
        box(x,10,z+bottom/2,2*a,20,bottom,wall)
        box(x,-8,z+bottom,2*a+31,38,11,'Bone')
        box(x,15,z+(bottom+top)/2,2*a,5,top-bottom,'Pane')
        for j in range(-1,2):
            box(x+a*j/2,6,z+(top+bottom)/2,5,17,top-bottom,accent)
        for f in [.38,.73]:box(x,4,z+bottom+f*(top-bottom),2*a,14,5,accent)
        if kind in ('arcade','tower'):
            arch(x,-14,z+226,a+2,17,'Bone')
            for j in [-1,1]:drum(x+j*(a+10),-13,z+147,9,164,'Bone')
        if kind=='iron':
            for j in range(11):box(x,-24,z+85+j*15,2*a+7,18,6,'Ink',-.29)
        if kind=='balcony':balcony(x,-6,z+49,224,accent)
    else:
        for j in [-1,1]:
            box(x+j*73,46,z+117,8,92,234,'Dark');lamp(x+j*103,-21,z+188)
            for p in [28,127,208]:box(x+j*73,46,z+p,11,91,7,'Brass')
    box(x,-8,z+339,BAY,42,18,accent)
    box(x,-22,z+328,BAY,16,6,'Brass')
def stairs(x,y,z):
    box(x+118,y+326,z+166,236,114,18,'Wood')
    for j in range(2):
        X=x+59+j*118
        for i in range(10):
            Y=y+13.5+(i if not j else 9-i)*27
            Z=z+17.5*(1+i+j*10)
            box(X,Y,Z-9,117,27.2,18,'Wood')
            box(X,Y,Z-1,118,26,2,'Bone')
            if i in (0,3,6,9):drum(x+118,Y,Z+44,2.5,88,'Ink')
        tube((x+118,y+13.5+270*j,z+104+175*j),(x+118,y+256.5-243*j,z+263+175*j),4,'Brass')
def furnish(p,z):
    k,x,y,w,d=p
    if k=='rack':
        for j in (-1,1):box(x+j*(w/2-6),y,z+110,11,d,220,'Wood')
        for a in range(5):
            box(x,y,z+9+45*a,w,d,7,'Wood')
            for i in range(5):
                r=w/15;X=x+(i-2)*(w-26)/5
                drum(X,y,z+27+45*a,r,27,['Sea','Dark','Salt','Rust','Ochre'][(i+a)%5])
                drum(X,y,z+42+45*a,r*.82,4,'Brass')
        return
    for i in [-1,1]:
        for j in [-1,1]:box(x+i*(w*.5-9),y+j*(d*.5-8),z+(37 if k!='cot' else 13),11,11,74 if k!='cot' else 25,'Dark')
    if k=='cot':
        box(x,y,z+32,w,d,17,'Wood');box(x,y,z+49,w-4,d-2,18,'Sail')
        box(x+w*.12,y,z+61,w*.65,d,7,'Red');box(x-w*.35,y,z+62,32,d*.83,11,'Salt')
        return
    box(x,y,z+74,w,d,11,'Wood');box(x,y-d*.5,z+68,w+4,4,5,'Brass')
    if k=='ice':
        for i in range(3):
            a=x+(i-1)*59
            box(a,y,z+86,54,d-4,14,'Sea')
            for j in range(4):
                b=y+(j-1.5)*17
                tube((a-21,b,z+99),(a+9,b,z+99),2,'Pane',10,8)
                tube((a+9,b,z+99),(a+21,b,z+99),8,'Bone',10,2)
    if k in ('desk','tea'):
        for i in range(4):
            a=x+(i-1.5)*34
            if k=='tea':
                drum(a,y,z+81,14,3,'Salt');drum(a,y,z+90,8,15,'Sea');drum(a,y,z+98,9,2,'Brass')
            else:
                for j in range(i+1):box(a,y,z+82+j*6,26,40,5,['Red','Sail','Sea'][j%3],0,j*.12)
    if k=='loom':
        for a in [-73,73]:box(x+a,y,z+122,9,16,98,'Wood')
        for j in range(3):tube((x-74,y,z+99+j*30),(x+74,y,z+99+j*30),13,['Red','Sail','Sea'][j])
    if k in ('gauge','lathe'):
        box(x,y,z+88,164,50,17,'Ink')
        for i in [-1,1]:drum(x+51*i,y,z+117,21,51,'Sea');drum(x+51*i,y,z+142,22,7,'Brass')
        if k=='gauge':
            drum(x,y,z+127,5,71,'Brass');dial(x,y,z+164,32)
        else:
            tube((x-47,y,z+120),(x+47,y,z+120),9,'Brass')
            for j in range(7):tube((x-24+j*7,y,z+120),(x-21+j*7,y,z+120),18,'Rust')
def roof(w,d,z,kind,k):
    box(w/2,d/2,z,w+52,d+44,25,'Bone')
    for j in [0,d]:box(w/2,j,z+39,w+35,18,56,k)
    for j in [0,w]:box(j,d/2,z+39,18,d,56,k)
    if kind=='saw':
        for i in range(3):
            box(w/2,(i+.5)*d/3,z+92,w+16,d*.35,22,'Sea',.34)
            box(w/2,(i+1)*d/3,z+75,w,17,158,'Pane')
            for j in range(8):box((j+.5)*w/8,(i+1)*d/3,z+83,12,26,153,k)
    elif kind in ('tower','belvedere'):
        a=w/2;h=487 if kind=='tower' else 214;y=215;rad=min(208,w*.2)
        box(a,y,z+h*.5,rad*2,rad*2,h,'Bone')
        for u in [-1,1]:
            for v in [-1,1]:
                box(a+u*rad,y+v*rad,z+h*.5,34,34,h+23,k)
        for i in range(3):box(a,y,z+h+i*17,2*rad+44+i*19,2*rad+44+i*19,18,'Ink' if i!=1 else 'Brass')
        if kind=='tower':
            dial(a,y-rad-5,z+h*.61,145)
            for j in range(13):box(a+(j-6)*25,y-rad-10,z+82,16,22,87,'Ink')
        else:
            for i in range(7):box(a+(i-3)*38,y-rad-3,z+110,23,15,151,'Dark')
        for i in range(7):
            t0=i*pi/14;t1=(i+1)*pi/14
            tube((a,y,z+h+48+rad*sin(t0)),(a,y,z+h+48+rad*sin(t1)),rad*cos(t0),'Sea',24,max(2,rad*cos(t1)))
        drum(a,y,z+h+rad+83,8,125,'Brass')
        for i in range(12):
            t=i*pi/6
            tube((a+rad*cos(t),y+rad*sin(t),z+h+50),(a,y,z+h+rad+48),3,'Brass')
    else:
        x=w*.72;y=d*.43
        for a in [-85,85]:
            for b in [-85,85]:box(x+a,y+b,z+88,21,21,172,'Dark')
        drum(x,y,z+277,134,246,'Sea',32)
        for h in [161,201,307,378,396]:drum(x,y,z+h,139,9,'Brass',32)
        tube((x,y,z+400),(x,y,z+458),148,'Rust',24,25)
    for i in range(2):
        x=92+98*i;y=d-128;h=325-78*i
        drum(x,y,z+h/2,29,h,'Ink')
        for j in [28,37,106]:drum(x,y,z+h-j,34,6,'Brass')
        tube((x,y,z+h),(x,y,z+h+24),49,k,18,13)
def storey(b,f):
    w=b['width'];d=b['depth'];z=f['z'];i=f['level'];k,a,c=COLORS[b['palette']]
    sx,sy,sw,sd=f['stair'];rx,cy,rw,rh=f['room'];px,py=f['portal']
    if not i:box(w/2,d/2,z-10,w,d,20,'Plinth')
    else:
        box(w/2,sy/2,z-10,w,sy,20,'Wood')
        for u,v in [(0,sx),(sx+sw,w)]:box((u+v)/2,(sy+d)/2,z-10,v-u,d-sy,20,'Wood')
        box(sx+118,d-13,z-10,236,26,20,'Wood')
    for X in [9,w-9]:box(X,d/2,z+168,18,d,336,k)
    box(w/2,d-10,z+166,w,20,332,k)
    for X in [31,w-31]:
        for j in range(1,5):box(X,d*j/5,z+164,26,24,328,'Dark')
        box(X,d/2,z+55,25,d-40,9,'Wood')
    for j in range(3):box(w/2,44+j*(sy-78)/2,z+316,w-30,15,20,'Dark')
    box(rx-6 if b['stairLeft'] else rx+rw+6,d-225,z+164,12,416,328,'Bone')
    for u,v in [(rx,px-64),(px+64,rx+rw)]:
        box((u+v)/2,cy,z+164,v-u,13,328,'Bone')
    box(px,cy,z+281,128,14,96,'Bone')
    for X in [px-64,px+64]:box(X,cy,z+117,9,31,234,'Wood')
    box(px,cy,z+235,157,34,17,'Wood')
    lamp(px-94,cy-15,z+186)
    if f['exit']:stairs(sx,sy,z)
    else:
        box(sx+57,sy,z+50,114,12,100,'Wood')
    for p in f['objects']:furnish(p,z)
    for j in range(b['bays']):
        x=(j+.5)*BAY
        style=b['front'] if i else 'door' if j==b['door'] else 'shop'
        bay(x,z,style,k,a,not i)
        if i and (b['front'] in ('arcade','tower') and (j+i)%2==0 or b['front']=='iron' and i==1):balcony(x,-7,z+58,260,a)
        if not i and j!=b['door']:
            t=b['trade']
            if t in ('tea','fish'):
                canopy(x,-5,z+259,262,'Red' if t=='tea' else 'Sea')
                if t=='fish':furnish(['ice',x,-66,202,85],0)
                else:
                    for r in range(3):
                        X=x-63+r*63
                        drum(X,-69,176,15,53,'Fire')
                        for T in (146,204):drum(X,-69,T,16,5,'Dark')
                        drum(X,-69,220,2,31,'Brass')
            if t=='repair':
                box(x,-52,243,268,103,13,'Ink')
                for r in [-1,1]:
                    tube((x+r*119,-17,220),(x+r*119,-102,245),6,'Brass')
                for r in range(4):
                    X=x-85+57*r;h=52+((r*37)%113)
                    drum(X,-58,h/2,21,h,'Sea' if r%2 else 'Rust')
                    for H1 in (12,h-12,h-5):drum(X,-58,H1,24,5,'Brass')
                    dial(X,-78,h*.61,15)
            if t=='cloth':
                for r in range(5):
                    X=x-84+42*r
                    m=['Salt','Red','Sea','Sail','Ochre'][r]
                    drum(X,-39,122,20,171,m)
                    drum(X,-39,214,8,16,'Dark');drum(X,-39,102,21,13,'Brass')
                box(x,-46,30,248,79,56,'Dark')
            if t in ('lodging','water'):
                for a1 in (-1,1):
                    X=x+a1*120
                    drum(X,-68,125,18,250,'Bone' if t=='water' else 'Ink')
                    for h in (14,31,229,247):box(X,-68,h,53,53,14,'Plinth' if h<100 else 'Brass')
                box(x,-56,258,292,122,12,'Bone' if t=='water' else 'Ink')
                if t=='water':dial(x,-38,155,65)
                else:box(x,-51,96,160,51,8,'Wood')
        if not i and j==b['door'] and b['trade']=='lodging':
            box(x,-100,218,221,206,13,'Red')
            for j1 in (-1,1):drum(x+j1*105,-190,109,6,218,'Brass')
        if not i and j==b['door'] and b['trade']=='water':
            arch(x,-54,201,91,30,'Bone')
            for r in (-1,1):drum(x+r*106,-55,102,16,204,'Bone')
    # Bosses, vent shutters, vertical feeds and render repairs wrap both returns.
    for side in (1,-1):
        X=w if side>0 else 0
        for j in range(3):
            Y=d*(.23+j*.27)
            box(X+side*4,Y,z+188,10,112,146,'Dark')
            for r in range(10):box(X+side*11,Y,z+126+r*14,14,106,7,a)
            box(X+side*7,Y,z+107,27,132,13,'Plinth')
        box(X,d/2,z+336,34,d+16,24,'Bone')
        Y=d*.38
        drum(X+side*21,Y,z+175,13,350,'Rust')
        for h in (22,90,290):drum(X+side*21,Y,z+h,17,9,'Brass')
    if not i:
        t=b['trade'];ex=(b['door']+.5)*BAY
        narrow=t in ('cloth','lodging','repair')
        mid=ex if narrow else w*.5
        span=277 if narrow else w-57
        hue={'tea':'Rust','repair':'Ochre','cloth':'Sea','water':'Plinth','lodging':'Dark','fish':'Ink'}[t]
        box(mid,-40,301,span,27,69,hue)
        for h in (269,332):box(mid,-55,h,span+10,9,5,'Brass')
        if not narrow:
            for x in (58,w-58):
                if t=='fish':dial(x,-58,301,21)
                else:tube((x,-58,301),(x,-70,301),17,'Brass',8)
        letters.append((b['sign'] if t in ('lodging','cloth','tea') else b['sign'].upper(),b['font'],mid,-57,300,span-(22 if narrow else 114),39 if narrow else 42))
        if narrow:
            X=w-38 if ex<w/2 else 42
            box(X,-106,556,9,217,11,'Ink')
            tube((X,-15,631),(X,-204,556),3,'Brass')
            for Y in (-100,-165):drum(X,Y,533,2.5,46,'Ink')
            box(X,-132,407,23,104,208,hue)
            for h in (312,495):box(X,-132,h,27,117,8,'Brass')
            for h in range(3):tube((X-16,-132,351+h*52),(X+16,-132,351+h*52),19,'Milk',8)
        if t=='water':
            for j in range(0,b['bays']+1):
                X=j*BAY
                drum(X,-49,643,29,664,'Bone')
                for h in (361,922,956):drum(X,-49,h,41,25,'Brass' if h==922 else 'Plinth')
            box(w/2,-32,995,w+84,146,47,'Bone')
    # Exposed feed pipe and collars continue floor to floor.
    drum(18,-44,z+175,8,350,'Brass')
    for h in [44,66,207,324]:drum(18,-44,z+h,12,8,'Ink')
    if b['front']=='iron':
        for j in range(2):
            drum(w-43-j*24,-35,z+175,10,350,'Rust')
            for h in [85,114,277]:drum(w-43-j*24,-35,z+h,13,8,'Brass')
def label(text,font,x,y,z,w,h):
    curve=bpy.data.curves.new(text,'FONT');curve.body=text;curve.extrude=.028;curve.bevel_depth=.004
    curve.bevel_resolution=0;curve.resolution_u=4
    curve.font=bpy.data.fonts.load('C:/Windows/Fonts/'+font+'.ttf',check_existing=True)
    curve.align_x='CENTER';curve.align_y='CENTER'
    o=bpy.data.objects.new(text,curve);s.collection.objects.link(o);bpy.context.view_layer.update()
    mesh=o.to_mesh();bb=[v.co.copy() for v in mesh.vertices]
    xmin=min(v.x for v in bb);xmax=max(v.x for v in bb);ymin=min(v.y for v in bb);ymax=max(v.y for v in bb)
    sc=h/(ymax-ymin);sx=min(w/(xmax-xmin),sc*1.19)
    add([(x+(v.x-(xmax+xmin)*.5)*sx,y-v.z*sc-3,z+(v.y-(ymax+ymin)*.5)*sc) for v in bb],[tuple(p.vertices) for p in mesh.polygons],'Milk')
    o.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
def assemble(name,collection):
    for a in letters:label(*a)
    letters.clear()
    keys=sorted(set(inks))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],polys);mesh.update()
    for k in keys:mesh.materials.append(materials[k])
    mesh.polygons.foreach_set('material_index',np.array([keys.index(k) for k in inks],'i4'))
    bm=bmesh.new();bm.from_mesh(mesh)
    edges=[e for e in bm.edges if e.is_manifold and e.calc_length()>8 and e.calc_face_angle(0.)>.72 and e.verts[0].co.z>-.1 and keys[e.link_faces[0].material_index]!='Milk']
    if edges:bmesh.ops.bevel(bm,geom=edges,offset=.86,segments=2,affect='EDGES',clamp_overlap=True)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.validate();mesh.update()
    # Box projection by dominant normal. Texel density stays constant when the building gets wider.
    mesh.uv_layers.new(name='Surface')
    pos=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',pos.ravel())
    n=np.empty((len(mesh.polygons),3),'f');mesh.polygons.foreach_get('normal',n.ravel())
    mi=np.empty(len(n),'i4');mesh.polygons.foreach_get('material_index',mi)
    vi=np.empty(len(mesh.loops),'i4');mesh.loops.foreach_get('vertex_index',vi)
    assert len(vi)==3*len(n)
    ax=np.abs(n).argmax(1)
    v=pos[vi];x,y,z=v.T
    tex=np.column_stack((np.where(ax.repeat(3)==0,y,x),np.where(ax.repeat(3)==2,y,z)))
    tex/=np.array([surfaces[k][5] for k in keys])[mi].repeat(3)[:,None]
    mesh.uv_layers[0].data.foreach_set('uv',np.ascontiguousarray(tex,dtype='f').ravel())
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    verts.clear();polys.clear();inks.clear()
    return obj
def group(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
data={}
def export(name,obs,kind,origin):
    for a in bpy.context.selected_objects:a.select_set(False)
    for a in obs:a.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    f=out/('SM_EX_'+name+'.fbx')
    result=bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,global_scale=1.,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'MESH'},
        mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
    assert 'FINISHED' in result
    keys=sorted(set(m.name for obj in obs for m in obj.data.materials))
    data[name]=dict(kind=kind,origin=origin,materials=keys,triangles=sum(len(o.data.polygons) for o in obs),sha=hashlib.sha256(f.read_bytes()).hexdigest())
    for o in obs:o.location=origin
    print('BUILT',name,data[name]['triangles'],flush=True)
for b in P['plots']:
    code=b['id'];c=group(code);obs=[]
    for f in b['floors']:
        storey(b,f)
        obs.append(assemble(code+'_Level'+str(f['level']),c))
    roof(b['width'],b['depth'],b['levels']*H,b['crown'],COLORS[b['palette']][1])
    obs.append(assemble(code+'_Roof',c))
    export(code,obs,'landmark' if b['district']=='landmark' else 'house',[b['x'],b['y'],0])
# Ground treatment has its own pivot, so individual houses have no attached streets.
rng=random.Random(P['seed'])
span=P['span']
box(span/2,0,-55,span+9400,10500,56,'Road')
box(span/2,520,-20,span+1480,1620,35,'Plinth')
for j in range(-4,span//82+4):
    box(j*82,-294,-16,81,36,32,'Bone')
    if j%4==0:box(j*82,-340,-25,76,45,5,'Ink')
for j in range(430):
    x=rng.uniform(-300,span+400);y=rng.choice([-328,-308,-185])+rng.gauss(0,19)
    r=rng.uniform(1,6)
    box(x,y,-25 if y<-310 else -1,r*1.2,r,r*.6,rng.choice(['Bone','Plinth','Ochre']),0,x)
for x in range(-500,span+900,480):
    h=rng.randrange(5,13)*100
    box(x,2280,h/2,464,744,h,'Ochre' if x%3 else 'Plinth')
    for i in range(3):box(x,1901,h-61-i*92,470,37,26,'Ink')
export('Paving',[assemble('ExchangeGround',group('Street'))],'street',[0,0,0])
kit=group('Individual modules')
for j,kind in enumerate(['door','shop','arcade','balcony','iron','shutters','canopy','stairs','clock','lamp','tank','tea','loom','ice','lathe','gauge','rack','cot','desk']):
    if j<6:bay(BAY/2,0,kind,'Salt','Sea',j<2)
    elif kind=='canopy':canopy(146,0,259,260,'Red')
    elif kind=='stairs':stairs(0,0,0)
    elif kind=='clock':dial(154,0,164,126)
    elif kind=='lamp':lamp(0,0,180)
    elif kind=='tank':roof(584,842,0,'terrace','Ink')
    else:furnish([kind,0,0,186,88],0)
    name='Kit_'+kind.title()
    export(name,[assemble(name,kit)],'module',[0,0,0])
kit.hide_render=True;kit.hide_viewport=True
(ART/'Meshes.json').write_text(json.dumps(dict(surfaces=surfaces,assets=data),indent=2))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ART/'SaltExchange.blend'),compress=True)
print('EXCHANGE_OK',len(data),flush=True)
