"""Original adult foundation meshes for Vey. Blender coordinates in cm. No generation calls.
Show Base together with the articulated hands (SK_Rigger_Gloves includes both forearms).
An unbroken thermal suit covers the torso and upper legs even when gear is removed.
"""
from math import pi, sin, cos, exp, sqrt, atan2
import bpy
import numpy as np
from loom import ease, limb, trunk

TAU=2*pi
SKIN=(.395,.147,.076)
def mul(c,s):return tuple(v*s for v in c)
def mix(c,d,t):return tuple(x+t*(y-x) for x,y in zip(c,d))
def g(x,w=1):return exp(-(x/w)**2)
def sq(x,n=.82):return (-1 if x<0 else 1)*abs(x)**n

def profile(rows,at):
    # Cubic Hermite loft with monotone slopes. Unequally spaced loops keep eyelids and lips crisp.
    n=len(rows)-1
    j=min(n-1,max(0,next((k for k in range(n) if rows[k+1][0]>=at),n-1)))
    a,b,c,d=rows[max(j-1,0)],rows[j],rows[j+1],rows[min(j+2,n)]
    t=max(0.,min(1.,(at-b[0])/(c[0]-b[0])))
    blend=t*t*(3-2*t)
    def tangent(a,b,c):
        p=b-a;q=c-b
        return (2*p*q/(p+q)) if p*q>0 else 0.
    return tuple(y+(z-y)*blend+t*(1-t)*((1-t)*tangent(x,y,z)-t*tangent(y,z,r))
                 for x,y,z,r in list(zip(a,b,c,d))[1:])

def face_slot():
    m=bpy.data.materials.get('VeyFace') or bpy.data.materials.new('VeyFace')
    m.use_nodes=True
    m.diffuse_color=(*SKIN,1.)
    tree=m.node_tree;tree.nodes.clear()
    bs=tree.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value=.54
    col=tree.nodes.new('ShaderNodeVertexColor');col.layer_name='Base';col.location=(-320,100)
    output=tree.nodes.new('ShaderNodeOutputMaterial');output.location=(350,0)
    tree.links.new(col.outputs[0],bs.inputs['Base Color']);tree.links.new(bs.outputs[0],output.inputs[0])
    return m

class Form:
    def __init__(self):
        self.xyz=[];self.weights=[];self.polys=[];self.uv=[];self.rgb=[];self.slots=[]
    def add(self,n,m,fn,w,band=None,col=None,reverse=False,loop=True):
        """Closed lateral seams. UV coordinates stay split per face corner."""
        off=len(self.xyz);cols=n if loop else n+1
        for j in range(m+1):
            v=j/m
            for i in range(cols):
                u=i/n
                x,y,z=fn(u,v)
                self.xyz.append((x,y,z))
                rgb=col(x,y,z,u,v) if callable(col) else col
                self.rgb.append((*((1.,1.,1.) if rgb is None else rgb),1.))
                self.weights.append(w(x,y,z) if callable(w) else w)
        for j in range(m):
            for i in range(n):
                k=off+cols*j
                a,b=k+i,k+(i+1)%cols
                poly=[a,b,b+cols,a+cols]
                y0,y1=(1-(band+.05+.9*t/m)/8 if band is not None else t/m for t in (j,j+1))
                coords=[(.006+.988*s/n,y) for s,y in ((i,y0),(i+1,y0),(i+1,y1),(i,y1))]
                self.polys.append(poly[::-1] if reverse else poly)
                self.uv.extend(coords[::-1] if reverse else coords)
                self.slots.append(int(band is None))
    def oval(self,center,r,w,col,n=24,m=14,warp=None):
        def cut(u,v):
            a=TAU*u;b=pi*(.003+.994*v)
            p=(center[0]+r[0]*sin(a)*sin(b),center[1]-r[1]*cos(a)*sin(b),center[2]-r[2]*cos(b))
            return warp(*p) if warp else p
        self.add(n,m,cut,w,col=col)
    def finish(self,rig,parts,twill):
        key='SK_Rigger_Base'
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(self.xyz,[],self.polys)
        mesh.materials.append(twill);mesh.materials.append(face_slot())
        mesh.polygons.foreach_set('material_index',np.asarray(self.slots,'i'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.polys),bool))
        mesh.uv_layers.new(name='Atlas').data.foreach_set('uv',np.asarray(self.uv,'f').ravel())
        color=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
        color.data.foreach_set('color',np.asarray(self.rgb,'f').ravel());mesh.color_attributes.active_color=color
        mesh.update()
        obj=bpy.data.objects.new(key,mesh);bpy.context.scene.collection.objects.link(obj)
        obj.parent=rig;obj.modifiers.new('Skin','ARMATURE').object=rig
        groups={name:obj.vertex_groups.new(name=name) for name in sorted(set().union(*self.weights))}
        assert set(groups)<=set(rig.data.bones.keys())
        for i,d in enumerate(self.weights):
            assert len(d)<=4 and abs(sum(d.values())-1.)<1e-5
            for k,a in d.items():
                if a>1.e-6:groups[k].add([i],a,'REPLACE')
        parts.append(obj)
        return obj

def foundation(form,f):
    # Pelvic flare, abdominal taper, rib cage, pectoral girdle and trapezius.
    rows=[
        (81,7,3,.1),(83,12,7,.3),(87,15.5+f*.9,9.85,.45),(93,16.15+f*.6,10.55,.6),
        (98,15.45+f*.6,10.5,.55),(104,14.48-f*.5,10.3,.1),(111,14.5-1.75*f,10.25-f*.7,-.42),
        (119,15.3-1.6*f,10.8-f*.7,-.15),(125,16.7-1.7*f,11.4-.85*f,.25),
        (130,17.45-1.35*f,11.43-.51*f,.4),(136,18.35-f*1.65,10.89,.31),
        (141,18.85-f*1.46,9.38,.56),(144,18.94-f*1.28,8.69,.72),
        (146,16.67-f*.85,7.83,.51),(148,10.27,6.84,.34),(149.5,6.91,6.41,0.)]
    def core(a,z):
        r,d,y=profile(rows,z)
        x=r*sq(sin(a),.92);side=abs(x)
        # Subtle structure under the woven base layer, with compression around the waistband.
        pectoral=(1.36+f*.51)*g(side-7.38,5.8)*g(z-(133.-3.1*f),5.9)
        scapula=1.10*g(side-8.4,4.8)*g(z-134,8.25)
        rib=.42*g(side-9.8,3)*g(z-121,6)
        midline=-.32*g(x,1.35)*g(z-118,14)
        cloth=.14*sin(4*a+.63*z+sin(3*a+1.2*z))*g(z-107,7)
        dep=d+cloth+(pectoral+rib+midline if cos(a)>0 else scapula)
        return x,y-dep*cos(a),z
    body=lambda x,y,z:trunk(z)
    form.add(76,16,lambda u,v:core(TAU*u,81+16*v),body,1)
    form.add(76,73,lambda u,v:core(TAU*u,97+52.5*v),body,2)
    def ribbon(fn,x0,w,band,weight,extent=.024,reverse=False):
        form.add(4,62,lambda u,v:fn(x0+(u-.5)*extent,v,w+.055*sin(u*pi)),weight,band,reverse=reverse,loop=False)
    def sidepanel(a,v,e):
        x,y,z=core(a,97.1+46.4*v)
        return x*(1+e*.069),y*(1+e*.09),z
    for i in [-1,1]:
        ribbon(lambda a,v,e:sidepanel(a+i*(1.18+.25*sin(pi*v)),v,e),0,.075,7,body,.36)
        ribbon(lambda a,v,e:sidepanel(a+i*(.99+.25*sin(pi*v)),v,e),0,.165,3,body,.035)
    # Chest closure with narrow piped edge and warm metal studs.
    for x0,width,band in [(0,.124,0),(.061,.015,3),(-.061,.015,3)]:
        ribbon(lambda a,v,e:sidepanel(a,.52+.48*v,e),x0,.148,band,body,width)
    for z in (124,130,136,142):
        x,y,z=core(0,z)
        form.oval((x,y-.34,z),(.29,.17,.29),body,(.58,.332,.133),12,8)
    for z0,height,band,protrude in [(97.,3.8,0,.19),(95.5,.31,3,.31),(98.53,.31,3,.31),(148.,2.61,0,.25),(148.9,.25,3,.38)]:
        def seam(u,v):
            x,y,z=core(TAU*u,z0+height*(v-.5))
            e=protrude+.06*sin(v*pi)
            return x+e*sin(TAU*u),y-e*cos(TAU*u),z
        form.add(80,5,seam,body,band)

    # Roll the collar inward until it meets the neck on either body.
    def collar(u,v):
        a=TAU*u
        sx,sy,sz=core(a,149.36)
        r=(1-v)*.43
        return ((sx+r*sin(a))*(1-v)+v*3.88*sin(a),
                (sy-r*cos(a))*(1-v)-v*3.96*cos(a),149.36+.18*sin(pi*v)-.22*v)
    form.add(78,6,collar,body,0)
    for i,s in [(-1,'_L'),(1,'_R')]:
        def arm(x,y,z):return limb(s,z,True)
        def leg(x,y,z):return limb(s,z)
        armrows=[(104.5,25.8,-1.,4.54,4.91),(108,25.36,-.98,4.79,5.36),
            (112,24.64,-.9,4.99,5.71),(116,24.03,-.91,4.98,5.72),(120,23.5,-.28,4.97,5.53),
            (126,22.4,.45,5.43-.61*f,6.33-.69*f),(132,21.4,1.,5.62-.42*f,6.46-.62*f),
            (138,20.3-1.08*f,.93,6.-.56*f,7.26-.52*f),(141,19.-f,1.02,6.13-.55*f,7.3-.42*f),
            (144,17.3-f,1.,5.35,6.67),(146.35,15.6-.63*f,.5,3.54,4.26),(147.1,14.68,.44,1.,1.)]
        def sleeve(a,z,rad=0):
            x,y,r,d=profile(armrows,z)
            fold=.13*g(z-115,5.2)*sin(3*a+.96*z+sin(3*a+.25*z))
            return i*x+(r+fold+rad)*sin(a),y-(d+fold+rad)*cos(a),z
        form.add(44,48,lambda u,v:sleeve(TAU*u,104.5+42.6*v),arm,2)
        for low,high,band,e in [(104.4,108,0,.17),(105,105.38,7,.26),(107.1,107.41,3,.28)]:
            form.add(44,4,lambda u,v:sleeve(TAU*u,low+(high-low)*v,e+.035*sin(pi*v)),arm,band)
        legrows=[(7,11,.34,3.17,3.68),(10.,11,.15,3.36,3.61),(13.,11,.1,3.11,3.65),
            (19,11,.02,3.45,3.97),(26,11,.15,4.54,5.04),(33,11,.02,5.6,6.22),
            (37,11,-.42,5.71,6.54),(42,11,-1.,5.42,5.98),(46,11,-1.67,5.37,5.68),
            (50,11,-2,5.92,6.59),(54,11,-1.6,5.95,6.93),(59,11,-.99,6.51,7.72),
            (66,10.6,-.52,7.62,8.54),(73,10.06,-.14,8.46,9.31),
            (81,9.11,.29,8.82+.31*f,9.76),(86,8.57,.42,8.74+.51*f,10.05),
            (91,8.2,.52,7.61+.45*f,9.18),(96,7.7,.53,6.33,8.37)]
        def tights(a,z,rad=0):
            x,y,r,d=profile(legrows,z)
            front=cos(a)
            vastus=.27*g(z-61,6.1)*g(i*sin(a)+.55,.29)
            shin=.15*g(z-32,10.)*g(a-pi,.33)
            knee=.72*g(z-49.8,2.52)*max(0,front)**5
            fold=(.08+.12*g(z-49,5))*sin(z*1.6+2*sin(a*4+.17*z))*g(z-47,22)
            return i*x+(r+rad+fold+vastus)*sin(a),y-(d+rad+knee+shin+fold)*front,z
        def shinweight(x,y,z):
            wt=leg(x,y,z);heel=ease(z,15,7)*.78
            return {**{k:a*(1-heel) for k,a in wt.items()},'foot'+s:heel}
        form.add(48,88,lambda u,v:tights(TAU*u,7+89*v),shinweight,1)
        for height,band,depth in [(12,0,3.25),(13.2,3,.36),(43,0,1.5),(55.2,0,1.)]:
            form.add(48,5,lambda u,v:tights(TAU*u,height+depth*(v-.5),.12+.09*sin(pi*v)),shinweight,band)
        ribbon(lambda a,v,e:tights(i*(1.29+.2*v)+a,15+77*v,e),0,.14,2,leg,.16)
        foot(form,i,s)

def foot(form,i,s):
    # Footwear liner. Metatarsal fan, asymmetrical arch, heel, five individual toe pockets.
    rows=[(-5.5,.1,6.6,.07,.11),(-4.74,0,6.8,2.52,3.92),(-2.17,0,7.,3.37,4.76),
      (1.8,0,7.2,3.43,4.98),(5,-.35,6.36,3.61,4.16),(10.3,-.5,4.78,4.31,2.8),
      (13.7,-.41,4.21,4.69,2.41),(15,-.61,4.,4.23,2.04),(16.,-.64,4.,3.78,1.22),(17.1,-.77,3.82,2.45,.32)]
    def sole(u,v):
        q=-5.5+22.6*v
        x,z,w,h=profile(rows,q)
        side=sin(TAU*u);arch=.95*g(q-5.75,2.9)*max(0,-side*i)
        return (11+x)*i+w*side,-q,z-h*sq(cos(TAU*u),.78)+arch-1.52
    def weight(x,y,z):
        t=ease(-y,10,15)
        return {'foot'+s:1-t,'toe'+s:t}
    form.add(40,36,sole,weight,0)
    for j,(dx,r,length) in enumerate([(-3.63,1.28,6.1),(-1.6,.91,5.81),(.17,.87,5.19),(1.82,.78,4.61),(3.3,.71,3.56)]):
        def toe(u,v):
            a=pi*(.002+.996*v)
            return (11+dx)*i+r*sin(TAU*u)*sin(a),-13.45-length*(1-cos(a))*.5,1.95+.29*(j==0)-1.23*r*cos(TAU*u)*sin(a)
        form.add(18,12,toe,weight,1)

def portrait(form,f):
    head={'head':1.}
    def throat(x,y,z):
        t=ease(z,147,154);h=ease(z,151,158)
        return {'chest':1-t,'neck':t*(1-h),'head':t*h}
    nx=5.39-f*.71
    def neck(u,v):
        a=TAU*u;z=146.5+14*v
        cord=.46*g(abs(sin(a))-.44-.34*v,.099)
        return (nx-.69*sin(pi*v)+cord)*sin(a),.45-(5.37+cord+.51*cos(TAU*v))*cos(a),z
    form.add(52,21,neck,throat,col=lambda x,y,z,u,v:mul(SKIN,.78+.08*cos(TAU*u)-.23*g(z-155,1.48)))
    # Jaw angle, chin, cheekbone, temporal hollow, forehead and vault.
    hrows=[
      (153.6,1.71-f*.35,-7.06,1.27),(154.24,3.08-f*.35,-6.1,2.91),(155,4.56-f*.8,-4.61,4.76),
      (156.7,5.8-.98*f,-2.3,7.18),(159,6.66-.87*f,-1.36,8.21),(161.5,7.12-.41*f,-.75,8.61),
      (163.3,7.29-.37*f,-.56,8.61),(166.3,7.11-.31*f,-.46,8.7),(168.8,7.42-.31*f,-.21,9.01),
      (171.6,7.33-.38*f,.09,8.91),(174,6.57-.41*f,.44,8.02),(176,5.16-.43*f,.74,6.25),
      (177.5,3.12-.46*f,.75,3.85),(178.2,1.2,.76,1.35),(178.32,.16,.76,.21)]
    def disp(x,z):
        a=abs(x)
        brow=.86*g(a-3.,2.27)*g(z-167.31+.085*(a-3)**2,.7)
        orbital=-.55*g(a-3.08,2.18)*g(z-165.5,1.21)
        nose=(1.39*g(z-163.,2.84)+1.75*g(z-161.14,.94))*g(x,.973-.08*f)
        nostril=(.94-.16*f)*g(a-1.08,.69)*g(z-160.65,.64)
        chin=.49*g(x,2.21)*g(z-155.35,.91)-.19*g(x,1.73)*g(z-156.36,.35)
        cheeks=.92*g(a-4.05,1.81)*g(z-163.09,1.52)-.54*g(a-4.73,1.62)*g(z-160.24,1.84)
        mouth=.59*g(x,2.46)*g(z-158.9,1.47)-.18*g(x,.25)*g(z-159.63,.63)
        return brow+orbital+nose+nostril+chin+cheeks+mouth
    def base(x,z):
        r,y,d=profile(hrows,z)
        c=sqrt(max(0.,1.-(x/r)**2))
        return y-d*c**.65-disp(x,z)*ease(c,0,.39)
    def mask(u,v):
        a=(u-.5)*TAU;z=153.6+24.72*v
        r,y,d=profile(hrows,z)
        x=r*sin(a)
        return x,(base(x,z) if cos(a)>0 else y-d*cos(a)),z
    def color(x,y,z,u,v):
        a=abs(x)
        forward=ease(-y,1,6)
        eye=g(a-3.02,2.62)*g(z-165.5,1.54)
        shadow=.35*eye+.32*g(z-160.21,.46)*g(x,1.92)+.22*g(a-1.6,.41)*g(z-160.97,1.)
        hue=mix(SKIN,(.51,.133,.081),forward*(.58*g(z-162,1.61)*g(a-4.12,2.1)+.54*g(z-161,1.52)*g(x,1.21)))
        beard=(1-f)*ease(160.3+1.82*g(x,1.8)+1.31*g(a-6,1.8)-z,0,2.02)
        hue=mix(hue,(.059,.041,.029),beard*(.65+.12*sin(z*32.41+x*26.87)*sin(61.2*x)))
        return mul(hue,1.02-.17*g(z-171,2.)-forward*shadow+.017*sin(x*31.+y*16.41+z*19.77))
    form.add(144,117,mask,head,col=color)
    hair=(.035,.021,.016) if f else (.056,.039,.027)
    # Ears with tragus, concha and a rolled helix.
    for i in (-1,1):
        earx=i*(7.02-.42*f)
        form.oval((earx,-.99,163.36),(.97,1.28,2.88),head,mul(SKIN,.91))
        form.oval((earx+i*.77,-1.55,163.7),(.19,.75,1.65),head,mul(SKIN,.34))
        def helix(u,v):
            a=v*TAU;b=u*TAU
            return earx+i*(.84+.18*cos(b)), -1.26+sin(a)*(.86+.18*sin(b)),163.53+cos(a)*(2.23+.21*sin(b))
        form.add(10,34,helix,head,col=mul(SKIN,.97),reverse=i<0)
        # Nostrils sit against the tip and alae.
        def nostril(u,v):
            x=i*(.82+.38*cos(TAU*u)*sin(pi*(.02+.96*v)));z=160.36+.12*sin(TAU*u)*sin(pi*(.02+.96*v))+.14*(abs(x)-.8)
            return x,base(x,z)-.059-.058*cos(pi*v),z
        form.add(18,6,nostril,head,col=(.043,.011,.007),reverse=i<0)
        # A convex almond surface, layered limbus, iris, pupil and specular point.
        cx=3.08;cz=165.43;span=1.67
        def lid(t,top):
            return cz+.117*t+(.43 if top else -.39)*max(0,1-t*t)**.78
        def eyeY(x,z):
            t=(i*x-cx)/span
            return base(x,z)-.086-.61*max(0.,1-t*t)*g(z-cz,.983)
        def eye(u,v):
            t=(2*u-1)*.998;x=i*(cx+span*t)
            z=lid(t,0)*(1-v)+v*lid(t,1)
            return x,eyeY(x,z),z
        form.add(38,14,eye,head,col=lambda x,y,z,u,v:mul((.396,.306,.239),.27+.44*sin(v*pi)*sin(u*pi)),loop=False,reverse=i<0)
        def iris(u,v):
            a=TAU*u;r=.645*(.008+.992*v)
            x=i*(cx-.074+r*sin(a))
            z=cz+.017+r*cos(a)*(.64+.03*sin(a))
            return x,eyeY(x,z)-.045,z
        def tint(x,y,z,u,v):
            base_eye=(.115,.052,.025) if f else (.03,.058,.036)
            return mul(mix((.006,.005,.004),base_eye,ease(v,.4,.58)*ease(v,1,.83)),.85+.13*sin(157*u)+.17*sin(104*u))
        form.add(38,15,iris,head,col=tint,reverse=i<0)
        x=i*(cx-.074)-.17;z=cz+.19
        form.oval((x,eyeY(x,z)-.095,z),(.062,.041,.063),head,(1.5,1.23,1.1),10,6)
        for top in (False,True):
            def eyelid(u,v):
                t=(2*u-1)*.998;x=i*(cx+span*t)
                z0=lid(t,top)
                z=z0+(.55 if top else -.41)*v*(1-.95*t*t)
                return x,(1-v)*eyeY(x,z0)+v*base(x,z)-.144*sin(v*pi)-.031,z
            form.add(38,6,eyelid,head,col=lambda x,y,z,u,v:mix(mul(hair,.43),mul(SKIN,.68),ease(v,.045,.52 if top else .31)),reverse=(i>0)!=top,loop=False)
        def brow(u,v):
            d=(u-.5)*2
            x=i*(3.24+2.23*d);z=167.16+.32*f-.165*d+.315*cos(d*2.5)+(.422-.14*f)*(.77-.26*d)*(2*v-1)*(.36+.64*sin(pi*u)**.44)
            return x,base(x,z)-.147*(1-.83*d*d),z
        form.add(36,8,brow,head,col=lambda x,y,z,u,v:mul(hair,1.1+.3*sin(117*u+7*v)),reverse=i<0,loop=False)
    for k in (-1,1):
        def lip(u,v):
            x=(u-.5)*(4.94-.19*f)
            p=abs(2*u-1)
            z0=157.99-.157*p+.133*p**5
            depth=(.46+.16*g(abs(x)-.67,.37)) if k>0 else .64
            z=z0+k*(1-.97*p*p)*v*depth
            return x,base(x,z)-(.13+.3*sin(v*pi))*(1-.85*p*p),z
        form.add(46,10,lip,head,col=lambda x,y,z,u,v:mul((.326,.072,.047) if k==1 else (.42,.115,.089),.33+.57*ease(v,0,.32)),reverse=k<0,loop=False)
    # Crown with directional relief and irregular hairline; the fit stays inside the outer hood.
    def scalp(u,v):
        a=(u-.5)*TAU
        margin=163.9+7.0*cos(a)+.49*sin(3*a+.54)+.19*sin(14*a)+1.2*g(abs(a)-1.37,.28)
        z=margin+(178.32-margin)*v
        r,y,d=profile(hrows,z)
        groom=.44+.082*sin(51*a+v*14+2*sin(5*a+2*v))+.067*sin(93*a+v*18)+.21*f*cos(a-1.1)
        layer=(.29+.71*ease(v,0,.14))*groom*(1-.87*v**6)
        return (r+layer)*sin(a),y-(d+layer)*sq(cos(a),.65),z+(.49+.2*f)*v
    form.add(142,44,scalp,head,col=lambda x,y,z,u,v:mul(hair,1.16+.47*sin(244*u+14*v)+.43*sin(156*u-13*v)))
    if f:
        form.oval((0,8.41,161.5),(3.94,2.84,4.48),head,lambda x,y,z,u,v:mul(hair,1.05+.21*sin(92*u+31*v)),44,28)
    else:
        for i in [-1,1]:
            form.oval((i*6.88,-3.21,165.45),(.46,.81,2.21),head,hair)

def build(rig,parts,spec,twill):
    kind=spec.get('anatomy','male')
    if kind not in ('female','male'):raise ValueError('Choose male or female for anatomy')
    gloves=next(o for o in parts if o.name=='SK_Rigger_Gloves')
    assert gloves.find_armature()==rig
    # Compress concealed elbow terminals progressively. Hands, wrists, finger groups
    # and texture coordinates remain identical between the camera and body copies.
    if not gloves.get('fitted_elbow'):
        for p in gloves.data.vertices:
            x,y,z=p.co
            if z<=108.:continue
            c=(1 if x>0 else -1)*(24.+.15*(117.-z))
            k=1.-.49*ease(z,108.,117.)
            p.co=(c+(x-c)*k,-1+(y+1)*k,z)
        gloves.data.update()
        gloves['fitted_elbow']=True
    f=1 if kind=='female' else 0
    form=Form();foundation(form,f);portrait(form,f)
    obj=form.finish(rig,parts,twill)
    obj['anatomy']=kind
    return obj

