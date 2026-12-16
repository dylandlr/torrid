"""Cut two native 4096-pixel PBR tiles for the rigger and the city's instrument makers."""
from pathlib import Path
import numpy as np
from PIL import Image
import json,hashlib
R=Path(__file__).resolve().parents[1]
D=R/'Art/Tessera'
D.mkdir(parents=True,exist_ok=True)
N=4096
pi=np.float32(np.pi)
rng=np.random.default_rng(71631)
def sat(x):return np.clip(x,0,1)
def smooth(x):
    t=sat(x)
    return t*t*(3.-2.*t)
def saw(x):return abs((x+.5)%1-.5)
def tint(base,top,t):
    b=np.array(base,dtype='f')
    return b+(np.array(top,dtype='f')-b)*t[...,None]
def selvedge(x,y):
    # Two opposed ribbons per circumference. A broken gold chain surrounds indigo eyes.
    wander=.0014*np.sin(8*pi*y)+.00065*np.sin(24*pi*y+np.cos(2*pi*x))
    u=(x*2+wander+.5)%1-.5
    a=abs(u)
    j=saw(y*8)
    wool=smooth((.165-a)*820)
    tape=smooth((.132-a)*700)
    rust=smooth((.109-a)*950)
    pick=np.sin(2*pi*(y*352+.089*np.cos(12*pi*x)))
    warp=np.sin(2*pi*(x*448+.056*np.cos(18*pi*y)))
    twill=np.cos(2*pi*(x*112+y*88))
    fibre=(.14*pick+.16*warp+.13*twill)
    streak=.08*np.sin(2*pi*(x*24+np.sin(2*pi*y)))+.075*np.cos(10*pi*y)
    yarn=rng.normal(0,1,x.shape).astype('f')
    line=lambda v,w:smooth((w-abs(v))*800+.4)
    rail=line(a-.157,.0055)+line(a-.137,.0035)+line(a-.113,.004)
    rim=line(j+3.29*a-.413,.019)+line(j+3.29*a-.349,.013)
    eye=smooth((.255-j-a*3.7)*360)
    core=smooth((.153-j-a*3.24)*360)
    tip=smooth((.098-abs(j-.471)-3*a)*380)
    knot=line(a-.084,.005)*smooth((.25-saw(y*112))*18)
    stitch=line(a-.183,.0047)*smooth((.31-saw(y*104))*19)
    gold=sat(rail+rim+tip+core+knot+stitch)
    rgb=tint([15,34,41],[46,84,87],sat(.43+streak+.23*fibre+.042*yarn))
    rgb=tint(rgb,[11,19,27],wool)
    rgb=tint(rgb,[109,40,24],tape)
    rgb=tint(rgb,[145,49,30],rust)
    rgb=tint(rgb,[20,54,53],eye)
    rgb=tint(rgb,[216,171,96],gold)
    floss=np.cos(2*pi*(x*328-y*200))
    rgb*=sat(.887+.21*fibre+.058*yarn+.059*floss*gold+.15*streak)[...,None]
    relief=.082*fibre+.061*gold+.023*floss*gold+.031*tape+.015*wool+.004*yarn
    return rgb,relief,.785-.235*gold+.051*yarn,.17*gold
def instrument(x,y):
    # Champleve enamel, fired ivory scale and three black water marks.
    x=(x-.5)*2;y=(y-.5)*2
    r=np.hypot(x,y)
    turns=np.arctan2(x,-y)/(2*pi)
    s=(turns+.5)%1-.5
    edge=lambda a:smooth(a*850+.5)
    ring=lambda v,w:edge(w-abs(r-v))
    ivory=edge(.787-r)
    ink=edge(.012-abs(r-.50))*edge(.31-abs(s))
    ink+=edge(.004-abs(r-.738))
    for count,w,lo in [(80,.070,.653),(20,.046,.556)]:
        tick=edge(w-saw(s*count))*edge(.719-r)*edge(r-lo)*edge(.303-abs(s))
        ink+=tick
    vermilion=edge(.689-r)*edge(r-.603)*edge(s-.192)*edge(.303-s)
    brass=ring(.82,.011)+ring(.951,.009)+ring(.193,.018)
    brass+=edge(.022-abs(r-.892))*edge(.088-saw(32*turns))
    for i in range(3):
        cy=.297+i*.072
        ink+=edge(.015-abs(y-cy-.012*np.sin(x*44)))*edge(.187-.042*i-abs(x))
    # Tiny pits, strain lines, oxidation at the borders and mottled mineral pigment.
    speck=rng.normal(0,1,x.shape).astype('f')
    wave=.3*np.sin(x*36+y*12)+.22*np.cos(y*82-x*19)+.15*np.sin(x*44-y*63)
    crack=np.cos(53*x+np.sin(70*y)+3*np.sin(12*y))+np.sin(y*47+2*np.sin(x*19))
    fissure=edge(.013-abs(crack))*sat(wave+.09)
    rgb=tint([9,43,47],[35,101,100],sat(.45+.45*wave+.07*speck))
    rgb=tint(rgb,[229,203,151],ivory)
    rgb=tint(rgb,[174,38,20],vermilion)
    rgb=tint(rgb,[26,24,16],sat(ink))
    rgb=tint(rgb,[216,153,73],sat(brass))
    rgb*=sat(.951+.016*speck+.04*wave-.35*fissure-.20*ring(.779,.009))[...,None]
    return rgb,.027*brass-.009*ink-.014*fissure+.0019*speck,.26+.1*ivory+.08*wave+.044*speck,sat(brass)
def bake(name,func,rise):
    record={}
    rgb=np.empty((N,N,3),dtype='uint8')
    masks=np.empty_like(rgb)
    h=np.empty((N,N),dtype='f')
    for y in range(0,N,128):
        sy,sx=np.mgrid[y:y+128,0:N].astype('f')/N
        base,height,rough,metal=func(sx,sy)
        a=slice(y,y+128)
        rgb[a]=np.clip(base,0,255)
        h[a]=height
        masks[a,:,0]=np.clip(244+210*height,175,255)
        masks[a,:,1]=np.clip(rough*255,30,245)
        masks[a,:,2]=sat(metal)*255
    # DirectX tangent convention for Unreal. Invert G once for Blender previews.
    normal=np.stack([(np.roll(h,1,axis)-np.roll(h,-1,axis))*rise for axis in (1,0)]+[np.ones_like(h)],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    for k,a in [('Base',rgb),('Normal',((1+normal)*127.5+.5).astype(np.uint8)),('Masks',masks)]:
        p=D/(name+k+'.png')
        Image.fromarray(a).save(p,compress_level=2)
        record[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
        print(p.name,p.stat().st_size,flush=True)
    return record
if __name__=='__main__':
    records={**bake('Braid',selvedge,3.6),**bake('Cistern',instrument,3.)}
    (D/'Tiles.json').write_text(json.dumps(records,indent=2))
