"""Oil-dressed canal leather. Bake 4K hide topography for the garment trim.

Nominal tile 120 mm square. Color is undyed sRGB, normal is tangent-space
DirectX. The mask stores linear AO, roughness and a nonmetallic blue channel.
"""
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from loom_weft import OUT,SIZE,N,byte,value

MM = 120
SEED = 640599
rng = np.random.default_rng(SEED)


def noise(n):
    return rng.standard_normal((n,n),dtype='f')


def sites(nx,ny):
    y,x = np.indices((ny,nx),dtype='f')
    pts = np.stack([x,y],axis=2).reshape(-1,2)
    pts += rng.uniform(-.48,.48,pts.shape)
    pts *= [SIZE/nx,SIZE/ny]
    return cKDTree(pts.astype('d')%SIZE,boxsize=SIZE)


# Largest tension creases, smaller irregular granules and sparse follicles
# follow the same local stretch field. Smaller scales add broken outlines.
grain = sites(141,195)
grooves = sites(10,24)
wobble = [noise(i) for i in (8,8,48,48,213,213,691,691)]
patch,oil,fine,dust,pigment = [noise(i) for i in (11,24,375,1513,105)]
pore = [noise(124) for _ in range(3)]


def marks():
    # A few curved nicks and dragged scratches, mostly in worn groups.
    image = Image.new('L',(SIZE,SIZE))
    draw = ImageDraw.Draw(image)
    for _ in range(110):
        start = rng.uniform(0,SIZE,2)
        a = rng.uniform(-1.2,.73)
        length = 17+rng.exponential(58)
        tangent = np.array([np.cos(a),np.sin(a)])
        across = np.array([-tangent[1],tangent[0]])
        bend = rng.uniform(-.087,.087)
        for k in range(rng.choice([1,1,1,2,3])):
            weight = rng.uniform(.2,.9)/(1+.4*k)
            t = np.linspace(0,rng.uniform(.6,1.0),31)
            p = (start+t[:,None]*tangent*length+
                 (length*t*(1-t)*bend+k*(5+6*t)+rng.standard_normal(len(t))*.45)[:,None]*across)
            for dx in (-SIZE,0,SIZE):
                for dy in (-SIZE,0,SIZE):
                    q = p+[dx,dy]
                    if q[:,0].max()<0 or q[:,1].max()<0 or q[:,0].min()>SIZE or q[:,1].min()>SIZE:
                        continue
                    for i in range(1,len(q)):
                        strength = np.sin(np.pi*i/len(q))**.5 * rng.uniform(.6,1.)
                        draw.line([tuple(q[i-1]),tuple(q[i])],fill=int(255*strength*weight),width=1+int(2*strength))
    return np.asarray(image)


cuts = marks()


def cells(tree,x,y):
    pts = np.stack([x,y],axis=-1).astype('d')%SIZE
    d = tree.query(pts,k=2,workers=2)[0].astype('f')
    return d[...,1]-d[...,0],d[...,0]


def strip(y0,y1):
    pad=14
    cols = np.arange(-pad,SIZE+pad)%SIZE
    rows = np.arange(y0-pad,y1+pad)%SIZE
    x,y = cols[None,:].astype('f')+.5,rows[:,None].astype('f')+.5
    ix = x*(N/SIZE)
    iy = y*(N/SIZE)

    def sample(z):
        return value(z,ix,iy)

    def stretch(u,axis):
        for q,strength in enumerate((32.,4.5,1.65,.49)):
            u = u + strength*sample(wobble[axis+q*2])
        return u

    u,v = stretch(x,0),stretch(y,1)
    valley,center = cells(grain,u,v)
    large,_ = cells(grooves,u,v)
    wet = sample(oil)
    mottled = sample(patch)
    tint = sample(pigment)
    thin = sample(fine)
    micro = sample(dust)
    broad = np.exp(-large/16)*np.clip(.45+.44*tint+.22*wet,0,1)
    seam = np.exp(-valley*valley/14)
    cell = np.tanh(valley*.14) - .019*center
    abrasion = np.clip(.24*wet+.24*mottled+.24*tint+.12*thin+.21*cell,0,.8)
    # Oval follicle pits with a shallow raised edge, independently positioned.
    a,b = (u*124/SIZE)%124,(v*124/SIZE)%124
    ai,bi = a.astype('i'),b.astype('i')
    du = (a-ai.astype('f')-.5)*33 - 10*np.tanh(pore[0][ai,bi])
    dv = (b-bi.astype('f')-.5)*33 - 10*np.tanh(pore[1][ai,bi])
    r2 = (du+.28*dv)**2*.42+dv**2*.82
    hole = np.exp(-r2)*np.clip(.65+.4*pore[2][ai,bi],0,1)
    lip = np.exp(-.29*r2) - 1.33*hole
    line = cuts[np.ix_(rows,cols)].astype('f')/255
    core = gaussian_filter(line,.7)
    edge = gaussian_filter(line,2.8)
    # Relief measured in texel units, ~29 micrometres per texel. Flatten
    # compressed crowns on repeatedly handled areas and lower roughness.
    h = (.77*cell-.43*seam+.125*thin+.065*micro)*(1-.47*abrasion)
    h += -.96*hole+.32*lip - 1.52*broad + .45*tint + 1.06*wet
    h += -1.44*core+.89*edge
    color = (217.5 + 6.8*mottled + 4.3*tint - 3.1*wet + 2.6*thin
             + 2.1*micro + 3.9*cell - 4*seam - 12*hole + 4*lip
             - 8*broad + 8*abrasion + 60*core + 13*edge)
    rough = (.462 -.121*abrasion -.027*wet + .04*seam + .016*thin
             + .012*micro + .03*hole + .17*core + .035*broad)

    def read(dx=0,dy=0):
        return h[pad+dy:pad+dy+y1-y0,pad+dx:pad+dx+SIZE]

    dx,dy = .5*(read(-1,0)-read(1,0)),.5*(read(0,-1)-read(0,1))
    z = 127.5/np.sqrt(1+dx*dx+dy*dy)
    normal = byte(127.5+np.stack([dx*z,dy*z,z],axis=2))
    occlusion = np.zeros_like(dx)
    for i,j in ((1,0),(0,1),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        slope = np.maximum((read(3*i,3*j)-read())/3,(read(8*i,8*j)-read())/8)
        occlusion += np.maximum(0,slope)/np.sqrt(i*i+j*j+slope*slope)
    masks = np.zeros_like(normal)
    masks[:,:,0] = byte(255*(1-occlusion/8))
    masks[:,:,1] = byte(255*rough[pad:-pad,pad:-pad])
    return byte(color[pad:-pad,pad:-pad]),normal,masks


def review(images):
    crop = (1380,2200,2150,2870)
    color,n,m = [np.asarray(im.crop(crop),dtype='f')/255 for im in images]
    n = n*2-1
    panel = Image.new('RGB',(1540,670))
    # Two grazing directions, same leather dye. Inspection only.
    for j,light in enumerate(([-.68,-.46,.57],[.72,-.42,.55])):
        l = np.array(light,'f')
        l /= np.linalg.norm(l)
        half = l+np.array([0,0,1],'f')
        half /= np.linalg.norm(half)
        gloss = np.maximum(n@half,0)**(2/(m[:,:,1]**4)-2)
        lambert = .31+1.9*np.maximum(n@l,0)
        lit = color**2.2*np.array([.088,.033,.019],'f')*lambert[...,None]
        lit += (.11*gloss)[...,None]
        panel.paste(Image.fromarray(byte(255*(lit*m[:,:,:1])**(1/2.2))),(770*j,0))
    panel.save(OUT/'GrainMacro.png')


def bake():
    OUT.mkdir(parents=True,exist_ok=True)
    maps = [Image.new('RGB',(SIZE,SIZE)) for _ in range(3)]
    for y in range(0,SIZE,96):
        parts = strip(y,min(SIZE,y+96))
        for target,a in zip(maps,parts):
            target.paste(Image.fromarray(a),(0,y))
        if y%576==0:print('Grain row',y,flush=True)
    review(maps)
    for target,a in zip(maps,strip(-2,2)):
        check = np.concatenate([np.asarray(target.crop((0,i,SIZE,i+2))) for i in (SIZE-2,0)])
        assert np.array_equal(check,np.asarray(Image.fromarray(a).convert('RGB')))
    report = dict(tile_mm=MM,pixels=SIZE,seed=SEED,
                  normal='DirectX',masks='AO roughness metallic')
    for tag,im in zip(('Base','Normal','Masks'),maps):
        path = OUT/('Grain'+tag+'.png')
        im.save(path,compress_level=3)
        with path.open('rb') as f:
            report[tag] = dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())
        print(tag,report[tag],flush=True)
    (OUT/'Grain.json').write_text(json.dumps(report,indent=2))


if __name__ == '__main__':
    bake()
