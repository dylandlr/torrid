"""Remove a baked pale streak from a SkinBase in the texels a screen-space mask maps to.

python Tools/skin_streak.py <SkinBase.png> <uv.npy> <labels.npy> <ids,comma> <out.png>
uv.npy is a UV render (u, v, head flag) from the camera the labels were found in (see Saved/AAA/EyeCorner).
Only the labelled components are mapped to texels; inside them the colour comes from nearby valid skin
(normalised convolution, no brow/hair/gap texels) and the original's fine luminance (pores) is kept."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, binary_dilation, binary_closing
def run(base,uvp,labp,ids,out,N=4096):
    lab=np.load(labp);uv=np.load(uvp)
    keep=np.isin(lab,ids)
    tx=np.clip((uv[...,0][keep]*N).astype(int),0,N-1);ty=np.clip(((1-uv[...,1][keep])*N).astype(int),0,N-1)
    splat=np.zeros((N,N),bool);splat[ty,tx]=True
    region=binary_closing(binary_dilation(splat,iterations=5),iterations=5)
    src=np.asarray(Image.open(base).convert('RGB'),np.float32)/255
    lum=src.mean(2);sat=src.max(2)-src.min(2)
    mask=region&(lum-G(lum,30)>.012)
    mask=binary_closing(binary_dilation(mask,iterations=3),iterations=2)
    soft=np.clip(G(mask.astype(np.float32),2.5)*1.5,0,1)
    w=((~binary_dilation(mask,iterations=3))&(lum>.33)&(lum<.85)&(sat>.08)).astype(np.float32)
    den=np.maximum(G(w,22),1e-4)
    fill=np.stack([G(src[...,c]*w,22)/den for c in range(3)],-1)
    fine=lum/np.maximum(G(lum,4),1e-4)                      # pores and wrinkles, ratio about 1
    repl=np.clip(fill*np.clip(fine,.7,1.3)[...,None],0,1)
    res=src*(1-soft[...,None])+repl*soft[...,None]
    Image.fromarray((res*255+.5).astype(np.uint8)).save(out)
    return int(mask.sum())
if __name__=='__main__':
    a=sys.argv[1:];print('STREAK texels',run(a[0],a[1],a[2],[int(x) for x in a[3].split(',')],a[4]))
