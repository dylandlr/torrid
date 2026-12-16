"""Original repeatable Torrid shader inputs, built numerically in UV space.
No source photographs, service requests or material graph modifications.
Outputs B sRGB, tangent N DirectX, packed AO/roughness/metal linear.
"""
from pathlib import Path
from hashlib import sha256
from PIL import Image
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
import json

BASE=Path(__file__).resolve().parents[1]/'Art'/'Drought'
TAU=np.float32(np.pi*2)
N=1024
y,x=np.mgrid[0:N,0:N].astype('f')/N
def clip(z): return np.clip(z,0,1)
def soft(z):
    t=clip(z)
    return t*t*(3-2*t)
def tone(a,b,w):
    a=np.array(a,dtype='f')
    return a+(np.array(b,dtype='f')-a)*w[...,None]
def warp(freq,vertical=None,u=x,v=y):
    h=vertical or freq
    field=rng.standard_normal((h,freq),dtype='f')
    return map_coordinates(field,[v*h,u*freq],mode='grid-wrap',order=3)
def grain():return rng.standard_normal(x.shape,dtype='f')
def dist(t):return abs((t+.5)%1-.5)
def blur(t,r):return gaussian_filter(t,r,mode='wrap')
def cells(q,amp):
    p=rng.random((q*q,2))
    m=(x+amp*warp(4)+amp*.2*warp(19)+amp*.042*warp(83))%1
    n=(y+amp*warp(4)+amp*.2*warp(19)+amp*.042*warp(83))%1
    d,idx=cKDTree(p,boxsize=1).query(np.stack((m,n),-1),k=2)
    return (d[...,1]-d[...,0]).astype('f')*q, rng.uniform(0,1,q*q).astype('f')[idx[...,0]]

def enamel():
    edge,chip=cells(8,.016)
    fault=soft(1-edge*76)
    scale=warp(5)+warp(18)*.68+warp(62)*.42+grain()*.19
    nick=soft((scale+.83*fault-1.98)*3.7)
    tarnish=soft((scale+.83*fault-1.61)*4.1)
    stipple=warp(140)
    stroke=warp(74,11)
    sweep=warp(6,42,x,y+.015*stroke)
    base=tone([11,39,43],[51,110,109],clip(.5+.14*warp(4)+.09*stroke+.06*sweep+.045*stipple))
    base=tone(base,[7,27,29],fault*.71)
    base=tone(base,[96,61,40],tarnish)
    base=tone(base,tone([141,88,33],[226,177,97],chip),nick)
    rough=.26+.07*stroke+.067*stipple+.23*tarnish-.16*nick+.032*grain()
    return base,.028*stipple+.053*stroke+.031*sweep-.2*fault-.65*nick-.14*tarnish+.009*grain(),rough,nick*.97
def plume():
    # Staggered cast feathers. Centre vane, chased gold contour and punched tip.
    u=x*8
    v=y*6
    a=dist(u+np.floor(v)*.5)
    b=v%1
    line=b-.48+.62*a**1.55
    a=np.where(line<0,.5-a,a)
    b=np.where(line<0,b+1,b)
    start=b-.48+.62*a**1.55
    stop=1.48-.62*(.5-a)**1.55-b
    gap=np.minimum(start,stop)
    # The preceding row overlaps right up to the next scallop.
    edge=np.minimum(gap,.5-a)
    mid=soft(1-a*50)*soft((b-.48)*12)*soft(stop*13)
    eye=soft((.049-np.sqrt(a*a+(b-.62)**2))/.022)
    gleam=np.exp(-((gap-.055)*55)**2)
    hatch=soft(1-dist((b-.46*a-.08*a*a)*12)*5)*soft((b-.53)*10)*soft(stop*12)
    pits=soft((warp(172)+.41*grain()-1.28)*2)
    patina=soft((.64*warp(9)+.46*warp(35)+pits*.48+.65*soft(1-edge*9)-.34)*1.2)
    high=clip(mid+gleam+eye)
    patina*=1-high
    c=tone([128,71,32],[232,183,91],clip(.55+.2*warp(6,47)+.08*grain()))
    c=tone(c,[38,82,71],patina*.92)
    c=tone(c,[60,34,21],soft(1-edge*46))
    c=tone(c,[245,196,108],high*.9)
    h=1.55*soft(edge*10)+.56*mid+.49*gleam+.54*eye+.19*hatch-.19*pits+.038*grain()
    return c,h,.38+.28*patina+.051*grain()-.14*high,.96-.68*patina
def pear():
    u=x+.011*warp(5,2)+.002*warp(15,4)
    # Rotating the growth direction around two knots bends the same annual rings.
    for px,py,w in ((.38,.34,1),(.81,.85,.64)):
        dx=(x-px+.5)%1-.5
        dy=(y-py+.5)%1-.5
        u+=dx*.76*np.exp(-((dx*17/w)**2+(dy*7/w)**2))
    flow=warp(90,4,u,y)
    annual=(u*36+.21*flow+.11*warp(22,3,u,y))
    grainline=soft(1-dist(annual)*7)
    pores=soft((warp(370,54,u,y)+.28*grain()-1.18)*2)
    fleck=warp(390,24,u,y)
    v=.51+.12*flow+.07*fleck+.12*warp(11,3,u,y)+.06*warp(4,31)
    col=tone([71,28,20],[203,120,64],clip(v-.21*grainline-.32*pores+.036*grain()))
    return col,.083*flow-.17*pores+.053*fleck-.107*grainline+.02*grain(),.5+.07*flow+.18*pores,0
def ticking():
    # Shuttle woven braid. Use whole warp and weft periods per tile.
    warp_x=x*160+.09*warp(5,13)
    weft_y=y*128+.09*warp(14,8)
    weave=.42+.22*np.cos(TAU*warp_x)+.21*np.cos(TAU*weft_y)+.154*np.sin(np.pi*warp_x)*np.sin(np.pi*weft_y)
    selvedge=dist(x*2+.002*warp(4,8))
    stroke=warp(34,6)
    colour=tone([15,36,48],[53,82,86],clip(.5+.20*stroke+.08*warp(8)))
    band=soft((.14-selvedge)*380)
    gold=soft((.009-abs(selvedge-.157))*360)+soft((.005-abs(selvedge-.178))*420)
    tapered=dist(y*14)+2.1*selvedge
    motif=soft((.063-abs(tapered-.267))*80)
    colour=tone(colour,[157,47,30],band)
    colour=tone(colour,[216,161,82],clip(gold+motif))
    colour*=clip(.78+.3*weave+.056*stroke+.052*grain())[...,None]
    return colour,.36*weave+.039*grain()+.17*motif+.092*gold+.06*stroke,.79+.065*grain()-.124*motif,0
def stucco():
    cut,_=cells(3,.046)
    long=warp(9,31,x,y+.029*np.sin(TAU*x))
    sweep=warp(18,94,x,y+.099*np.sin(TAU*x))
    tooth=warp(76)
    grains=grain()
    field=warp(6)+.57*tooth+.51*sweep+.24*grains
    exposed=soft((field-1.19)*1.8)
    crack=soft(1-128*cut)*soft(1+tooth+warp(4))
    t=clip(.54+.13*long+.097*sweep+.055*tooth+.033*grains)
    plaster=tone([153,85,54],[235,202,145],t)
    c=tone(plaster,tone([79,44,34],[191,129,78],t),clip(exposed+crack))
    pores=soft((tooth+grains*.68-1.48)*2)
    return c,.175*long+.1*sweep+.065*grains-.85*exposed-.64*crack-.15*pores,.79+.054*long+.054*grains,0
def salt():
    cut,shade=cells(7,.028)
    c2,_=cells(21,.012)
    scatter=warp(14)*.46+warp(74)*.26+.19*grain()
    lip=np.exp(-np.square((cut-.065)*13))
    low=soft((.044-cut)*38)
    hair=soft((.04-c2)*28)
    fringe=soft((.67-cut+scatter)*1.4)
    crystal=soft((warp(140)+.41*grain()-1.46)*2.8)
    colour=tone([130,58,36],[216,141,77],clip(.61+.18*shade+.23*scatter-.3*hair))
    colour=tone(colour,[234,214,178],clip(fringe*.9+lip*.26+.28*crystal))
    colour=tone(colour,[83,42,28],low)
    h=1.5*shade+1.19*lip-1.42*low+.32*scatter+.29*crystal-.35*hair+.17*grain()
    return colour,h,.88+.051*scatter-.34*crystal,0
SETS=[
  ('Kiln','Kettle enamel',enamel,55,'Worn pressure housings and meter shutters'),
  ('Plume','Chased heron brass',plume,64,'Pressed spandrels and shrine counterweights'),
  ('Scion','Pear heartwood',pear,38,'Drum spacers, case handles and wrist keepsakes'),
  ('Selvedge','Bursar braid',ticking,24,'Loom tapes and public counter cuffs'),
  ('Ash','Ochre limewash',stucco,180,'Sun walls cut through to older earth'),
  ('Pan','Evaporation bed',salt,210,'Salt plates and old condenser outfalls')
]
def output(index,code,title,create,period,use):
    global rng
    rng=np.random.default_rng(index+185406)
    colour,h,rough,metal=create()
    # Raster rows follow V downwards. The tangent basis is DirectX.
    def deriv(axis):return (np.roll(h,1,axis)-np.roll(h,-1,axis))*.5
    normal=np.stack((deriv(1),deriv(0),np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    ao=np.maximum(.48,1-np.maximum(0,blur(h,4)-h)*.31)
    orm=np.stack([ao,np.clip(rough,.12,.99),metal+np.zeros_like(h)],axis=-1)
    rec=dict(code=code,name=title,period_cm=period,use=use,pixels=N,sha256={})
    for suffix,values in [('B',colour),('NDX',127.5*(normal+1)),('ORM',255*orm)]:
        assert values.shape==(N,N,3) and np.isfinite(values).all()
        p=BASE/f'T_{code}_{suffix}.png'
        Image.fromarray(np.clip(np.rint(values),0,255).astype(np.uint8)).save(p)
        rec['sha256'][suffix]=sha256(p.read_bytes()).hexdigest()
    print(code,'baked',flush=True)
    return rec
if __name__=='__main__':
    BASE.mkdir(exist_ok=True)
    maps=[output(i,*row) for i,row in enumerate(SETS)]
    (BASE/'Index.json').write_text(json.dumps(maps,indent=2)+'\n',encoding='utf-8')

