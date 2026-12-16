"""Ash Stairs storm-cape cloth. Bake an original periodic 2/2 broken twill at 4K.

All lengths are in yarn pitches until final shading. Livery UV0 spans about
16 cm per repeat. Output is neutral sRGB color, DirectX tangent-space normal
and linear AO / perceptual roughness / metallic (zero for cloth).
"""
from math import tau
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1]/'Art/Player/Loom'
N, PITCH, PX = 256, .625, 16
SIZE = N*PX
SEED = 478053
RNG = np.random.default_rng(SEED)


def random(*shape):
    return RNG.standard_normal(shape, dtype='f')


def smoother(f):
    return f*f*(3-2*f)


def mix(a,b,t):
    return a + t*(b-a)


def split(x, period):
    q = np.floor(x)
    ix = q.astype('i')%period
    return ix, (ix+1)%period, smoother(x-q)


def value(a,x,y):
    i,j,s = split(x*(a.shape[1]/N),a.shape[1])
    k,l,t = split(y*(a.shape[0]/N),a.shape[0])
    return mix(mix(a[k,i],a[k,j],s),mix(a[l,i],a[l,j],s),t)


def along(table,i,v):
    j,k,t = split(v*(table.shape[1]/N),table.shape[1])
    return mix(table[i,j],table[i,k],t)


def shaft(i,j):
    # Four harnesses. Reverse the diagonal every sixteen warp ends, skipping
    # a shaft at the break so no long float forms on the return.
    pick = np.where(i%32<16,i,1-i)
    return np.where((j-pick)%4<2,np.float32(1.),np.float32(-1.))


def yarn_tables():
    return [random(N,k) for k in (1,1,1,17,58,35,37,65,21,24)]


warp,weft = yarn_tables(), yarn_tables()
bow,skew,patina,wear = [random(n,n) for n in (8,8,12,48)]


def thread(u,v,table,vertical):
    phase,dye,sheath,waver,size,twist,slub,fleck,burr,nap = table
    nearest = np.floor(u+.5)
    i = nearest.astype('i')%N
    # Flattened yarn sections and small, independently varying spin tension.
    offset = u-nearest - .020*along(waver,i,v)
    radius = .528 + .015*along(size,i,v)
    t = np.clip(offset/radius,-1,1)
    centre = np.sqrt(1-t*t)
    j,k,f = split(v,N)
    if vertical:
        crimp = mix(shaft(i,j),shaft(i,k),f)
    else:
        crimp = -mix(shaft(j,i),shaft(k,i),f)

    # Follow helical fibre paths around each yarn. Smoothly fade the projected
    # subpixel paths on its flanks. Turns are integral over one tile.
    theta = np.arcsin(t)
    turns = (23 if vertical else -19)
    angle = theta + (tau*turns/N)*v + phase[i,0] + .17*along(twist,i,v)
    strands = (.66*np.sin(18*angle + .8*np.sin(4*angle))
               +.34*np.sin(11*angle - .65*np.cos(3*angle))) * centre**2
    ply = np.cos(3*angle + sheath[i,0])
    fibre = .78*strands+.22*ply
    halo = np.maximum(0,along(burr,i,v)-.7)
    fuzz = np.exp(-((t-.29*np.sin(angle + along(nap,i,v)))*18)**2) * halo
    knot = along(slub,i,v)
    lint = np.maximum(knot-1,0)
    # Surface elevation is in yarn pitches. Crimp lifts whichever thread
    # passes over the other at the crossing. Both surfaces share a common Z.
    h = .119*crimp + (.134+.009*lint)*centre + .014*fibre + .010*fuzz
    color = (180 + (17 if vertical else -17) + 4.7*dye[i,0] + 3.5*knot
             + 2.4*along(fleck,i,v) + 15*fibre + 14*fuzz + 6*lint)
    rough = .699 + .026*ply + .026*fibre + .023*knot + .019*lint
    return h,color,rough


def field(x,y):
    # The two yarn systems must bend together in order to preserve their
    # crossing order under local cloth distortion.
    u = x + .39*value(bow,x,y) + .09*value(wear,x,y)
    v = y + .42*value(skew,x,y) + .07*value(wear,y,x)
    a = thread(u,v,warp,True)
    b = thread(v,u,weft,False)
    k = smoother(np.clip(.5+(a[0]-b[0])*13,0,1))
    age = value(patina,x,y)
    w = value(wear,x,y)
    h = np.maximum(a[0],b[0]) + .038*w + .13*age
    color = mix(b[1],a[1],k) + 4.0*age + 3.8*w
    rough = mix(b[2],a[2],k) + .017*age
    return h,color,rough


def byte(a):
    return np.clip(a+.5,0,255).astype('B')


def strip(y0,y1):
    # Periodic overlap yields identical gradients across tile and strip edges.
    pad=8
    x = ((np.arange(-pad,SIZE+pad,dtype='f')+.5)%SIZE)[None,:]/PX
    y = ((np.arange(y0-pad,y1+pad,dtype='f')+.5)%SIZE)[:,None]/PX
    h,c,r = field(x,y)

    def read(dx=0,dy=0):
        return h[pad+dy:pad+dy+y1-y0,pad+dx:pad+dx+SIZE]

    # DX green axis points down the image. A slope toward +V pushes the
    # tangent-space normal in -V. Preserve mip filtering by normalizing first.
    dx = (read(-1,0)-read(1,0))*(PX*.5)
    dy = (read(0,-1)-read(0,1))*(PX*.5)
    z = 127.5 / np.sqrt(1+dx*dx+dy*dy)
    normal = byte(127.5+np.stack([dx*z,dy*z,z],axis=2))
    # Horizon occlusion estimated along eight radial directions at two radii.
    horizon = np.zeros_like(dx)
    for i,j in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        near = (read(3*i,3*j)-read())*(PX/3)
        far = (read(8*i,8*j)-read())*(PX/8)
        slope = np.maximum(np.maximum(near,far),0)
        horizon += slope/np.sqrt(i*i+j*j+slope*slope)
    ao = 1.-horizon*(1./8.)
    masks = np.zeros_like(normal)
    masks[:,:,0] = byte(255*ao)
    masks[:,:,1] = byte(255*r[pad:-pad,pad:-pad])
    return byte(c[pad:-pad,pad:-pad]), normal, masks


def review(images):
    # Macro inspection only. No synthetic lighting enters the albedo.
    crop = (1380,2200,2020,2840)
    base,norm,mask = [np.asarray(im.crop(crop),dtype='f')/255 for im in images]
    n = 2*norm-1
    light = np.array([-.63,-.49,.60],dtype='f')
    lambert = np.clip(n@light,0,1)
    lit = base**2.2 * ((.28+.95*lambert)*mask[:,:,0])[...,None]
    diag = Image.new('RGB',(1280,640))
    for i,dye in enumerate(([.91,.523,.217],[.109,.482,.653])):
        diag.paste(Image.fromarray(byte(255*(lit*np.array(dye,'f'))**(1/2.2))),(i*640,0))
    diag.save(OUT/'WeftMacro.png')


def bake():
    OUT.mkdir(parents=True,exist_ok=True)
    maps = [Image.new('RGB',(SIZE,SIZE)) for _ in range(3)]
    for y in range(0,SIZE,64):
        parts = strip(y,y+64)
        for target,a in zip(maps,parts):
            target.paste(Image.fromarray(a),(0,y))
        if y%512==0:
            print('Weft rows',y+64,flush=True)
    review(maps)
    # Re-evaluate a strip wrapping both image boundaries.
    for target,a in zip(maps,strip(-2,2)):
        check = np.concatenate([np.asarray(target.crop((0,i,SIZE,i+2))) for i in (SIZE-2,0)])
        assert np.array_equal(check,np.asarray(Image.fromarray(a).convert('RGB')))
    report = dict(tile_mm=PITCH*N,yarn_pitch_mm=PITCH,pixels=SIZE,seed=SEED,
                  harness='2/2 broken twill',normal='DirectX',masks='AO roughness metallic')
    for tag,im in zip(('Base','Normal','Masks'),maps):
        path = OUT/('Weft'+tag+'.png')
        im.save(path,compress_level=3)
        with path.open('rb') as f:
            report[tag] = dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())
        print(tag,report[tag],flush=True)
    (OUT/'Weft.json').write_text(json.dumps(report,indent=2))


if __name__ == '__main__':
    bake()
