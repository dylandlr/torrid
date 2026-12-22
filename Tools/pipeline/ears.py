"""Ear pipeline: one configurable cartilage model for every Vey head.

Two entry points share a single anatomical field (helix, antihelix with its superior crus,
scapha, tragus, antitragus, lobule, concha and triangular fossa), described in a JSON config
per character under Art/Pipeline/Ears/<Name>.json:

  relief(points, cfg, side)   displacement field for an existing head mesh (scanned or
                              retopologised). Brine.json and Marl.json carry the Sienna/Ochre
                              auricle numbers, so running the pipeline on those heads reproduces
                              the shipped ears exactly (see Tools/test_pipelines.py).
  build(form, cfg, weight, colour, base)
                              a complete pinna for a mannequin head (player_anatomy.Form): one
                              grid whose root row lies on the head surface, so the topology is
                              continuous with the skull, raised by the same field.
  sockets(cfg, side)          jewellery anchor points (lobe hoop, helix sleeve) in head space.
  audit(points, cfg, side)    height, width and protrusion of the ear region for reports.

Coordinates are rest-space centimetres, +Z up, -Y forward, as every head in the project.
Pure numpy; Blender is only needed by callers.
"""
from pathlib import Path
from math import pi,sin,cos,tau
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
CONFIGS=ROOT/'Art/Pipeline/Ears'

def gate(v,lo,hi):
    t=np.clip((v-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)
def bell(v,c,w):
    return np.exp(-((v-c)/w)**2)

FEATURES=('helix','inner','branch','scapha','tragus','antitragus','lobe','hollow','fossa')
DEFAULT={
 'centre':[7.27,.36,162.8],          # auricular root x (absolute), y, z of the ear plane origin
 'incline':[.714,.7],                # cosine/sine of the pinna's lean in the x-y plane
 'scale':1.,
 'ridges':{
   'helix':{'nodes':[[-.58,1.57],[-.29,2.2],[.28,2.72],[.88,2.96],[1.5,2.88],[1.92,2.48],[2.075,1.84],[2.,1.22],[1.74,.48],[1.29,-.26],[.87,-1.03],[.42,-1.59]],'r':.225},
   'inner':{'nodes':[[-.36,-1.16],[.11,-.83],[.42,-.34],[.57,.26],[.46,.9],[.18,1.39],[-.09,1.57]],'r':.245},
   'branch':{'nodes':[[.49,.63],[.92,.96],[1.18,1.41],[1.26,1.83]],'r':.199},
   'scapha':{'nodes':[[1.41,2.16],[1.58,1.68],[1.39,.99],[1.11,.26],[.74,-.54]],'r':.292}},
 'regions':{'tragus':[-1.07,-.14,.325,.438],'lobe':[-.57,-2.16,.66,.55],'antitragus':[-.59,-1.16,.378,.271],
            'hollow':[-.45,.018,.51,.554],'fossa':[.56,1.84,.48,.56]},
 'weights':{'helix':.168,'inner':.178,'branch':.217,'scapha':-.113,'tragus':.244,'antitragus':.104,'lobe':.144,'hollow':-.099,'fossa':-.128},
 'strength':1.,
 'body':{'a':[6.22,6.92],'v_low':[-3.76,-2.81],'v_high':[3.95,3.04],'y_front':[-2.43,-1.26],'y_back':[2.82,1.83],'d_in':[-1.13,-.47]},
 'face':{'d_out':[1.42,.65],'d_back':[-.77,-.26]},
 'tilt':{'top_gate':[-1.81,.84],'dx_top':.102,'dx_low':.053,'dx_rim':-.107,'rim_gate':[1.42,2.24],
         'dy_top':.285,'dy_gate':[-1.01,1.17],'dy_base':.062,'dz_low':.184,'dz_low_gate':[-1.14,-2.63],'dz_high':-.103,'dz_high_gate':[1.62,2.91]},
 'sockets':{'lobe':{'uv':[-.6,-2.3],'radius':.42},'helix':{'uv':[1.95,1.6],'radius':.28}},
 'mannequin':{'height':5.9,'width':3.1,'protrusion':1.45,'root_span':4.6}
}

def load(name):
    cfg=json.loads(json.dumps(DEFAULT))
    path=CONFIGS/(name+'.json')
    if path.exists():
        def merge(a,b):
            for k,v in b.items():
                if isinstance(v,dict) and isinstance(a.get(k),dict):merge(a[k],v)
                else:a[k]=v
        merge(cfg,json.loads(path.read_text(encoding='utf-8-sig')))
    cfg['name']=name
    return cfg

def frame(points,cfg):
    """Ear-plane coordinates: u along the pinna, v up, d out of the plane, a = |x|."""
    x,y,z=np.asarray(points,'f').T
    a=np.abs(x)
    x0,y0,z0=cfg['centre'];ci,si=cfg['incline']
    u=ci*(a-x0)+si*(y-y0)
    d=si*(a-x0)-ci*(y-y0)
    v=z-z0
    return a,u,v,d,x,y,z

def ridge(u,v,nodes,r):
    dist=np.full(len(u),100.,dtype='f')
    for (ax,ay),(bx,by) in zip(nodes,nodes[1:]):
        dx,dy=bx-ax,by-ay
        w=np.clip(((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy),0.,1.)
        dist=np.minimum(dist,(u-ax-w*dx)**2+(v-ay-w*dy)**2)
    return np.exp(-dist/(r*r))

def field(u,v,cfg):
    """Signed cartilage relief in the ear plane, before gating. Positive rises toward the viewer."""
    s=cfg['scale']
    parts={}
    for k,spec in cfg['ridges'].items():
        parts[k]=ridge(u/s,v/s,spec['nodes'],spec['r'])
    for k,(i,j,ru,rv) in cfg['regions'].items():
        parts[k]=bell(u/s,i,ru)*bell(v/s,j,rv)
    w=cfg['weights']
    return sum(w[k]*parts[k] for k in FEATURES if k in parts),parts

def relief(points,cfg,side=None):
    """Displacement (n,3) for head points. Mirrors through the sagittal plane by the sign of x."""
    a,u,v,d,x,y,z=frame(points,cfg)
    total,parts=field(u,v,cfg)
    b=cfg['body'];f=cfg['face'];t=cfg['tilt']
    body=gate(a,*b['a'])*gate(v,*b['v_low'])*gate(v,*b['v_high'])
    body*=gate(y,*b['y_front'])*gate(y,*b['y_back'])*gate(d,*b['d_in'])
    face=body*gate(d,*f['d_out'])*gate(d,*f['d_back'])
    rel=total*face*cfg['strength']
    top=gate(v,*t['top_gate'])
    dx=(.26*rel+body*(t['dx_top']*top+t['dx_low']*(1-top)+t['dx_rim']*gate(u,*t['rim_gate'])))
    dy=-.976*rel-body*(t['dy_top']*top*gate(u,*t['dy_gate'])+t['dy_base'])
    dz=body*(t['dz_low']*gate(v,*t['dz_low_gate'])+t['dz_high']*gate(v,*t['dz_high_gate']))
    if side is not None:
        keep=np.sign(x)==side
        dx=dx*keep;dy=dy*keep;dz=dz*keep;face=face*keep
    return np.column_stack((dx*np.sign(x),dy,dz)).astype('f'),face

def sockets(cfg,side):
    """World anchors for jewellery: position and outward normal per named socket."""
    x0,y0,z0=cfg['centre'];ci,si=cfg['incline']
    out={}
    for name,spec in cfg['sockets'].items():
        u,v=spec['uv']
        a=x0+ci*u;y=y0+si*u
        p=np.array([side*a,y,z0+v],'f')
        n=np.array([side*si,-ci,0.],'f')
        out[name]=dict(position=p.tolist(),normal=n.tolist(),radius=spec['radius'])
    return out

def audit(points,cfg,side):
    """Extent of the displaced ear region for reports: height, width, protrusion in cm."""
    delta,face=relief(points,cfg,side)
    p=np.asarray(points,'f')+delta
    m=face>.5
    if not m.any():return dict(vertices=0)
    q=p[m]
    return dict(vertices=int(m.sum()),height_cm=round(float(np.ptp(q[:,2])),3),depth_cm=round(float(np.ptp(q[:,1])),3),
                protrusion_cm=round(float(np.max(np.abs(q[:,0]))-np.min(np.abs(q[:,0]))),3),max_shift_cm=round(float(np.abs(delta).max()),4))

def build(form,cfg,side,weight,colour,base,n=22,m=30):
    """A fused mannequin pinna. `base(x,z)` returns the head surface y at a point on the side
    (used for the root row), colour is (r,g,b) or callable(x,y,z,u,v). The grid runs u from the
    root (on the head) to the rim and v from lobe to crown; relief from the shared field."""
    mq=cfg['mannequin'];x0,y0,z0=cfg['centre'];ci,si=cfg['incline']
    H=mq['height'];W=mq['width'];P=mq['protrusion'];span=mq['root_span']
    def point(u,v):
        # Outline: a rounded pinna, flatter at the root, wider at the top.
        ang=pi*(v-.5)
        rim=W*(1-.12*cos(2*ang))*cos(ang)**.55 if abs(ang)<pi/2 else 0.
        vv=(v-.5)*H
        root=np.array([side*(x0-.3),y0+.35*vv/H,z0+vv*span/H])
        z=root[2]+(vv-vv*span/H)*u*0+vv*(1-span/H)*u
        # Ear-plane axes: along u the ear leans out and back.
        along=np.array([side*ci,si,0.])*(rim*u)
        outp=np.array([side*si,-ci,0.])*(P*np.sin(pi*u)**.8*(1-.3*abs(v-.5)))
        p=root+along+outp;p[2]=z
        if u<1e-6:p[1]=base(p[0],p[2])
        uu=u*rim;r,_=field(np.array([uu]),np.array([vv]),cfg)
        blend=u*u*(3-2*u)  # relief fades to nothing at the root row, which stays on the head
        return p+np.array([side*si,-ci,0.])*(float(r[0])*1.2*blend)
    def fn(u,v):
        p=point(u,v);return (float(p[0]),float(p[1]),float(p[2]))
    form.add(n,m,fn,weight,col=colour,reverse=side<0,loop=False)
    return dict(side=side,quads=n*m,height_cm=H,width_cm=W,protrusion_cm=P)

if __name__=='__main__':
    import sys
    name=sys.argv[1] if len(sys.argv)>1 else 'Brine'
    cfg=load(name)
    rng=np.random.default_rng(1)
    pts=np.column_stack([rng.uniform(5.5,9,20000)*np.where(rng.random(20000)<.5,-1,1),rng.uniform(-3,3,20000),rng.uniform(158,168,20000)])
    print(name,audit(pts,cfg,1),sockets(cfg,1))
