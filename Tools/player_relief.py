"""Derive tangent relief for the fal-painted player surfaces that shipped without a normal map.

python -B Tools/player_relief.py   (reads TORRID_PLAYER, default Rigger)

The boot and hood atlases are painted colour only. Their stitching, rivets, buckles,
welts and grain read as flat plates in a raking light. This writes T_Rigger_<Part>_Normal.png
beside each base map: a DirectX tangent normal from a band-passed height estimate of the
painted luminance, strongest at seam scale and faded in broad shading. It is a stand-in
for a sculpted bake and says so in the sidecar. Existing maps are never overwritten
unless --force is passed.
"""
from pathlib import Path
import json,os,re,sys,hashlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur
R=Path(__file__).resolve().parents[1]
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
assert not any((D/name).exists() for name in ('Pending.json','Verified.json')),'Existing exports are locked'
force='--force' in sys.argv
def relief(part,strength,fine,coarse):
    src=D/('T_Rigger_'+part+'_Base.png');dst=D/('T_Rigger_'+part+'_Normal.png')
    if dst.exists() and not force:
        print('KEEP',dst.name);return
    im=np.asarray(Image.open(src).convert('RGB'),'f')/255.
    lum=im@np.array([.2126,.7152,.0722],'f')
    # Darker paint sits lower: creases, punctures and the shadowed side of welts.
    height=blur(lum,fine)-blur(lum,coarse)
    height=height/(np.abs(height).max()+1e-6)
    h,w=height.shape
    # Wrap the derivatives so a tiling atlas stays seamless.
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*.5*w
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*.5*h
    nx=-dx*strength;ny=dy*strength;nz=np.ones_like(nx)
    n=np.stack([nx,ny,nz],2);n/=np.linalg.norm(n,axis=2,keepdims=True)
    out=np.clip((n*.5+.5)*255+.5,0,255).astype('u1')
    Image.fromarray(out).save(dst,optimize=True)
    meta=dict(source=src.name,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),method='band-passed painted luminance',
              convention='DirectX',strength=strength,fine_px=fine,coarse_px=coarse,size=[w,h],
              note='Stand-in relief until a sculpted bake exists')
    dst.with_suffix('.png.json').write_text(json.dumps(meta,indent=2))
    print('RELIEF',dst.name,w,h,'mean slope',round(float(np.abs(n[...,:2]).mean()),4))
relief('Hood',.0045,1.1,6.)
relief('Boot',.004,1.2,7.)
