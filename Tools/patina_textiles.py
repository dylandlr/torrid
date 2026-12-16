"""Weathered tailoring. Periodic 4096 fabric and forged metal relief in material coordinates."""
from pathlib import Path
import json, hashlib
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
import loom_weft as loom
N=4096
D=loom.OUT.parent/'Patina'
rng=np.random.default_rng(370885)

def field(n,m=None):
    a=rng.standard_normal((n,m or n),dtype='f')
    y,x=np.ogrid[:N,:N]
    out=np.empty((N,N),'f')
    for j in range(0,N,256):
        uv=np.asarray(np.broadcast_arrays(y[j:j+256].astype('f')*(n/N),x.astype('f')*((m or n)/N)))
        out[j:j+256]=map_coordinates(a,uv,order=1,mode='grid-wrap')
    return out

def scratch():
    grooves=np.zeros((N,N),'f')
    for i in range(52000):
        # clusters of tool marks, individual fine circular scuffs and nicks
        t=rng.uniform(-1,1,size=rng.integers(12,120)).astype('f')
        length=len(t)*.28
        a=rng.normal(0,.16) if i%4 else rng.uniform(-3.14,3.14)
        v=t*length
        u=t*t*length*rng.normal(0,.046)
        x,y=rng.integers(0,N,2)
        r=(y+u*np.cos(a)+v*np.sin(a)).astype('i')%N
        c=(x-u*np.sin(a)+v*np.cos(a)).astype('i')%N
        np.maximum.at(grooves,(r,c),(1-t*t)*rng.uniform(.12,1.0))
    return gaussian_filter(grooves,.64,mode='wrap')*1.8

def brass():
    tool=scratch()
    pits=field(1450)
    pock=np.clip((pits-1.2)*1.12,0,1.)
    hammer=field(156)
    buff=field(3500,64)
    age=field(12)*.46+field(39)*.31+field(248)*.31+pits*.11
    oxide=np.clip((age-.27)*1.4,0,1.)**1.6
    grit=rng.standard_normal((N,N),dtype='f')
    h=hammer*.31+.036*buff+.018*grit+.038*age-.22*pock-.19*tool
    dx,dy=[(np.roll(h,1,a)-np.roll(h,-1,a))*.5 for a in (1,0)]
    w=127.5/(1+dx*dx+dy*dy)**.5
    base=241+2.1*buff+1.5*grit-9*age-12*tool-29*pock
    rough=.314+.107*oxide+.047*age+.027*hammer+.034*buff+.075*pock-.078*tool+.016*grit
    report={'tile_mm':120,'dimensions':[N,N],'mask':'AO, perceptual roughness, metal coverage','normal':'DirectX','seed':370885}
    for suffix,channels in [('Base',(base-72*oxide,base-39*oxide,base-20*oxide)),
         ('Normal',(127.5+dx*w,127.5+dy*w,127.5+w)),
         ('Masks',(255-46*pock-32*tool,255*np.clip(rough,.18,.76),255-175*oxide))]:
        p=D/('Alloy'+suffix+'.png')
        Image.fromarray(loom.byte(np.stack(channels,axis=2))).save(p,compress_level=3)
        report[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (D/'Alloy.json').write_text(json.dumps(report,indent=2))
    print('Alloy baked',flush=True)

def cloth():
    # Lock to the established 16cm repeat and crossed yarn geometry. Blend
    # intermittent lifted plies into the cloth and soften the harsh chevron.
    legacy=loom.field
    slubs=loom.random(96,96)
    tips=loom.random(1536,1536)
    stretch=loom.random(15,15)
    tint=loom.random(256,256)
    def spun(x,y):
        warp=loom.value(stretch,x,y)
        u=x+.29*warp+.06*loom.value(slubs,x,y)
        v=y+.27*loom.value(stretch,y,x)
        h,col,r=legacy(u,v)
        drift=loom.value(slubs,u,v)
        wear=loom.value(tint,u,v)
        fly=loom.value(tips,u,v)
        bias=np.sin(np.pi*2*(v*2-u*3+warp*.48+drift*.39))
        hair=np.clip((bias-.74)*4,0,1)*np.clip(.42+wear+drift*.3,0,1)
        dust=np.maximum(0,drift-.45)
        return (h*.86+.021*hair+.0037*fly+.026*dust,
            179+(col-180)*.73+22*hair+6.7*wear+5.1*warp+8*dust+3.2*fly,
            np.clip(r+.042*hair+.049*dust-.031*wear+.026*warp,.48,.88))
    loom.field=spun
    loom.OUT=D
    loom.bake()

if __name__=='__main__':
    D.mkdir(exist_ok=True,parents=True)
    brass()
    cloth()
