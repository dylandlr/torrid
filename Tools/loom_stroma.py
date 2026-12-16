"""Bake the fal limbus and stroma with new subpixel radial fibres at the 4K target."""
from pathlib import Path
import numpy as np
from PIL import Image
import hashlib,json
R=Path(__file__).resolve().parents[1]/'Art/Player'
src=R/'Weave/Iris.png'
D=R/'Loom'
n=4096
base=np.asarray(Image.open(src).convert('RGB').resize((n,n),Image.Resampling.LANCZOS))
result=np.empty_like(base)
rng=np.random.default_rng(317201)
grid=(np.arange(n,dtype='f')+.5-2048)/2048.
def smooth(t):
    u=np.clip(t,0,1)
    return u*u*(3.-2.*u)
x=grid[None,:]
for j in range(0,n,128):
    y=grid[j:j+128,None]
    r=np.hypot(x,y)
    a=np.arctan2(y,x)
    wrap=a+.0024*np.sin(17*r+11*a)+.0019*np.sin(23*a+6*r)+.0014*np.cos(5*a-24*r)
    fold=(np.sin(344*wrap)+np.cos(713*wrap+17*r)+np.sin(1886*wrap-46*r)+np.cos(2515*wrap+r*92))*.25
    ring=np.exp(-((r-.485-.017*np.sin(19*a)-.012*np.cos(31*a))/.041)**2)
    band=smooth((r-.323)*38)*smooth((.99-r)*10)
    fibers=(1.+band*(.125+.29*fold+.061*np.cos(66*a+.49*np.sin(26*r))+.084*ring))
    noise=rng.normal(size=r.shape).astype('f')*1.25*band
    result[j:j+128]=np.clip(base[j:j+128]*fibers[...,None]+noise[...,None],0,255)
out=D/'StromaBase.png'
Image.fromarray(result).save(out,compress_level=2)
(D/'Stroma.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (src,out)},indent=2))
