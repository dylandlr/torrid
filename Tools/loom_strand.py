"""4K groom cards for the eight UV columns in player_groom.py.

The existing fal Locks texture determines each lock's silhouette, drift
and local density. Fit individual tapered shafts along the combing direction,
then bake their pigment, roughness and curved cross-sections at native 4K.
"""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'Art/Player/Weave/Locks.png'
OUT = ROOT/'Art/Player/Loom'
SEED = 167740
RNG = np.random.default_rng(SEED)
SIZE = 4096
WIDTH = SIZE//8
CLIP = .18
P = np.arange(SIZE)
T = P.astype('f')/SIZE


def byte(x):
    return np.clip(x*255+.5,0,255).astype('B')


def smooth(x):
    t = np.clip(x,0,1)
    return t*t*(3-2*t)


def lock(src,count):
    guide = gaussian_filter(src,(36.,8.))
    cdf = guide.cumsum(axis=1)
    cdf /= np.maximum(cdf[:,-1:],.0001)
    # Invert each row of the density field once for all guide paths.
    knots = np.linspace(.009,.991,65)
    x = np.arange(WIDTH)
    guides = np.array([np.interp(knots,row,x) for row in cdf],dtype='f')
    guides = gaussian_filter1d(guides,42,axis=0)
    opacity = np.zeros_like(src)
    roughness = np.full_like(src,.485)
    pigment = np.full_like(src,.89)
    nx = np.zeros_like(src)
    ny = np.zeros_like(src)
    # A stable stacking order leaves one continuous surface at a crossover.
    for rank in RNG.permutation(count):
        unit = (rank+RNG.uniform(.06,.94))/count
        stray = RNG.random()<.115
        phase = RNG.uniform(-np.pi,np.pi)
        track = unit + RNG.uniform(-.085,.085)*np.sin(10*T+phase)
        if stray:
            track += .17*np.sin(7*T+phase)
        index = np.clip(track*64,0.,63.999)
        i = index.astype('i')
        center = guides[P,i]+(guides[P,i+1]-guides[P,i])*(index-i)
        center += (19 if stray else 5)*np.sin(T*RNG.uniform(12,29)+phase)
        center += .87*np.sin(T*RNG.uniform(35,78)-phase)
        center = gaussian_filter1d(center,12)
        slope = np.gradient(center)
        start = RNG.uniform(.008,.055)
        end = .57+.414*RNG.beta(2,1.3)
        taper = smooth((T-start)/.022)*smooth((end-T)/RNG.uniform(.061,.235))
        width = RNG.uniform(1.85,3.72)*(.68 if stray else 1.)
        width *= (1+.064*np.sin(60*T+phase))*taper
        value = RNG.uniform(.73,.975)
        rough = RNG.uniform(.391,.553)
        intensity = RNG.uniform(.56,.94)
        rows = P[:,None]
        px = np.clip(np.rint(center).astype('i')[:,None]+np.arange(-5,6),0,WIDTH-1)
        delta = px-center[:,None]
        alpha = smooth(width[:,None]+.5-np.abs(delta))*taper[:,None]
        q = np.clip(delta/np.maximum(.3,width[:,None]),-1,1)
        old = opacity[rows,px]
        opacity[rows,px] = old+(1-old)*alpha*intensity
        for layer,val in ((roughness,rough+.025*q*q+.016*T[:,None]),
                          (pigment,value+.019*np.sin(28*T[:,None]+phase)),
                          (nx,.53*q),(ny,-.53*q*slope[:,None])):
            layer[rows,px] += alpha*(val-layer[rows,px])

    # Keep the source in the lower layers. Match low-frequency coverage so
    # that the hairstyle does not grow or disappear when the engine drops mips.
    opacity = .47*src+.68*opacity
    density = gaussian_filter(src,(28,12))
    actual = gaussian_filter(opacity,(28,12))
    opacity *= np.clip((density+.04)/(actual+.04),.41,1.52)
    opacity *= smooth(np.minimum(x,WIDTH-1-x)/17)[None,:]
    masks = byte(np.stack([opacity,roughness,pigment],axis=2))
    normal = np.stack([nx,ny,np.ones_like(nx)],axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    return masks,byte(.5+.5*normal)


def bake():
    OUT.mkdir(parents=True,exist_ok=True)
    source = Image.open(SRC).getchannel('R')
    assert source.size==(2048,2048)
    source = source.resize((SIZE,SIZE),Image.Resampling.BICUBIC)
    masks = Image.new('RGB',(SIZE,SIZE))
    normal = Image.new('RGB',(SIZE,SIZE))
    counts = [86,79,84,81,89,82,77,85]
    for col,count in enumerate(counts):
        tile = source.crop((col*WIDTH,0,(col+1)*WIDTH,SIZE))
        m,n = lock(np.asarray(tile,'f')/255,count)
        masks.paste(Image.fromarray(m),(col*WIDTH,0))
        normal.paste(Image.fromarray(n),(col*WIDTH,0))
        print('Lock',col,flush=True)
    check = masks.getchannel('R')
    report = dict(seed=SEED,dimensions=SIZE,strands=counts,source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
                  channels=['opacity','roughness','pigment_multiplier'],normal='DirectX',threshold=CLIP,coverage=[])
    for mip in range(8):
        size=SIZE>>mip
        row=[]
        for image in (source,check):
            arr=np.asarray(image.resize((size,size),Image.Resampling.BOX))
            vis=arr[round(.05*size):round(.927*size)]>255*CLIP
            row.append(round(float(vis.mean()),5))
        print('Coverage',size,row,flush=True)
        report['coverage'].append(dict(size=size,source=row[0],new=row[1]))
    # Large plate for inspecting the isolated integrated strands and shadows.
    box=(33,975,1569,1715)
    m = np.asarray(masks.crop(box),dtype='f')/255
    n = np.asarray(normal.crop(box),dtype='f')/127.5-1
    ndl = np.maximum(n@np.array([-.78,-.15,.60],'f'),0)
    strand = (.21+ndl*.41+.39*ndl**(2/(m[:,:,1]**4)))*m[:,:,2]
    mood = strand[...,None]*np.array([.72,.58,.51],'f')
    preview = np.where((m[:,:,0]>CLIP)[...,None],mood,.047)
    Image.fromarray(byte(preview)).save(OUT/'StrandMacro.png')
    for tag,im in [('Masks',masks),('Normal',normal)]:
        path=OUT/('Strand'+tag+'.png')
        im.save(path,compress_level=3)
        with path.open('rb') as stream:
            report[tag] = dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())
    (OUT/'Strand.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':
    bake()
