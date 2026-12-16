"""TORRID | Local skin microgeometry for the first-person workshop.
All inputs are deterministic, periodic scalar fields, without photographs or network access.
The square spans 80 mm. The current hand's UV0 is 0.018 per cm. UV repeat = 6.944444.
Both PNGs are linear RGB. NDX is DirectX tangent space (+V is down the raster).
CRM stores cavity occlusion (white open), perceptual roughness, and flush (neutral 0.5).
"""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = Path(__file__).resolve().parents[1] / "Art" / "FirstPerson"
N = 2048
PIXEL_MM = 80.0 / N
SEED = 185433
rng = np.random.default_rng(SEED)


def gauss(src, sigma):
    return gaussian_filter(src, sigma=sigma, mode="wrap", truncate=3.5)


def unit(src):
    return (src - src.mean()) / max(src.std(), 1e-6)


def noise(sigma=0.):
    raw = rng.standard_normal((N, N), dtype=np.float32)
    return unit(gauss(raw, sigma)) if sigma else raw


def broad(count):
    # Grid-wrap interpolation keeps both the function and its first derivative periodic.
    knots = rng.standard_normal((count, count), dtype=np.float32)
    coord = np.arange(N, dtype=np.float32) * (count/N)
    a, b = np.meshgrid(coord, coord, indexing="ij")
    return unit(map_coordinates(knots, (a,b), order=3, mode="grid-wrap"))


def diff(value, axis):
    return .5 * (np.roll(value, -1, axis) - np.roll(value, 1, axis))


def crease(length, width, row, col, edge, ripple):
    # Find bent level crossings rather than stamping line art or repeating a cell.
    field = noise((length, width))
    field = map_coordinates(field, (row, col), mode="grid-wrap", order=1)
    field += ripple
    gradient = np.sqrt(diff(field,0)**2 + diff(field,1)**2 + .0025)
    distance = field / gradient
    confidence = np.minimum(1., gradient * 7.)
    return np.exp(-.5 * (distance / edge)**2) * confidence


def pores(count, sigma, amplitude):
    # Sparse subpixel seeds. Bilinear deposition makes the pits independent of the grid.
    y,x = rng.uniform(0, N, (2,count))
    j,i = y.astype(int),x.astype(int)
    f,g = y-j,x-i
    src = np.zeros((N,N), dtype=np.float32)
    value = rng.uniform(.39,1.,count) * (2*np.pi*sigma*sigma)
    for dj,di,weight in ((0,0,(1-f)*(1-g)),(0,1,(1-f)*g),(1,0,f*(1-g)),(1,1,f*g)):
        np.add.at(src, ((j+dj)%N,(i+di)%N), value*weight)
    pit = gauss(src, (sigma*.9, sigma*1.11))
    rim = gauss(src, sigma*1.72)
    return amplitude * np.clip(1.28*pit - .79*rim, -.26, 1.16)


def make_maps():
    global rng
    rng = np.random.default_rng(SEED)
    # Direct raster coordinates and integer shears wrap identically on the torus.
    y,x = np.mgrid[0:N,0:N].astype(np.float32)
    dry = .7*broad(13) + .27*broad(43) + .11*broad(87)
    warm = unit(.68*broad(7) + .48*broad(16) + .25*broad(39) + .11*broad(109))
    du = 8.9*broad(15) + 1.78*broad(53) + .48*noise(3.2)
    dv = 7.8*broad(19) + 1.54*broad(47) + .44*noise(2.8)
    u,v = x+du,y+dv
    del x,y,du,dv
    # Three families follow different long axes. Subtle broken side folds catch oblique light.
    diagonal = crease(25, 6.1, v, u+v, .93, .039*noise(1.9))
    crossing = crease(31, 7.6, u, v-u, 1.04, .032*noise(2.1))
    broken = crease(14, 3.5, v, u, .79, .051*noise(1.52))
    del u,v
    relief = (.0091 * diagonal * np.clip(.76+.29*broad(41),.09,1.28) +
              .0086 * crossing * np.clip(.61+.33*broad(35),.07,1.18) +
              .0048 * broken * np.clip(.54+.34*broad(78),.04,1.12))
    del diagonal,crossing,broken
    pits = (pores(20480, 1.03, .0093) + pores(7050, 1.63, .0127))
    pits *= np.clip(.81+.18*broad(26), .32, 1.16)
    # Depth in mm, with the coarsest variation reserved for colour and roughness.
    grain = .00079*noise(.74) + .00131*noise(2.05)
    height = .00273 * noise(5.2) + grain - relief - pits
    height = gauss(height, .49)
    slopes = [-diff(height,axis)/PIXEL_MM for axis in (1,0)]
    normal = np.stack((*slopes, np.ones_like(height)), axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    cavity = np.maximum(0., gauss(height, 2.7)-height)
    occlusion = np.clip(.995 - 16.8*cavity - 2.3*np.maximum(pits,0.), .72, 1.)
    rough = np.clip(.489+.022*dry+.01*noise(1.2)+3.18*relief+
                    4.1*pits-2.17*grain-.009*warm, .38, .65)
    flush = np.clip(.5+.098*warm-.021*dry+.014*noise(3.)+.84*relief, .14, .86)
    crm = np.stack((occlusion,rough,flush),axis=2)
    return {"NDX": .5+.5*normal, "CRM":crm}


def check(label, tex):
    assert tex.shape==(N,N,3) and np.isfinite(tex).all()
    assert tex.min()>=0. and tex.max()<=1.
    # Compare neighbours across each seam to all interior neighbour pairs in that axis.
    ratios=[]
    for axis in (0,1):
        delta=np.abs(tex - np.roll(tex,1,axis))
        boundary=np.take(delta,0,axis=axis).mean(axis=0)
        full=delta.mean(axis=(0,1),dtype=np.float64)
        ratio=boundary/np.maximum(full,1e-8)
        assert np.all(ratio<1.72), (label,axis,ratio)
        ratios.append(round(float(ratio.max()),3))
        del delta
    means=tex.mean(axis=(0,1),dtype=np.float64)
    print(label,"RGB means",means.round(4),"max seam ratio per axis",ratios)
    if label=="NDX":
        normal=tex*2.-1.
        assert np.max(np.abs(np.linalg.norm(normal,axis=-1)-1))<.007
        assert np.all(np.abs(means[:2]-.5)<.0007)
        slope=np.linalg.norm(normal[:,:,:2],axis=2)
        angles=np.degrees(np.arcsin(slope))
        print("tilt degrees (50th, 95th, 99th)",np.percentile(angles,[50,95,99]).round(3))
        assert .012<float(slope.mean())<.13 and normal[:,:,2].min()>.84
    else:
        assert .91<means[0]<1 and .46<means[1]<.55 and abs(means[2]-.5)<.02
        assert all(tex[:,:,i].std()>.009 for i in range(3))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="read back only, no regeneration")
    args=parser.parse_args()
    if not args.check:
        for label,values in make_maps().items():
            assert np.isfinite(values).all()
            raster=np.rint(255*values).astype(np.uint8)
            check(label,raster.astype(np.float32)/255.)
            Image.fromarray(raster).save(OUT/f"T_Dermis_{label}.png",compress_level=6)
    for label in ("NDX","CRM"):
        with Image.open(OUT/f"T_Dermis_{label}.png") as texture:
            assert texture.mode=="RGB" and texture.size==(N,N)
            check(label,np.asarray(texture,dtype=np.float32)/255.)
    print("PASS skin detail, 8 cm repeat, 256 texels/cm, UV0 x 6.944444")


if __name__=="__main__":
    main()
