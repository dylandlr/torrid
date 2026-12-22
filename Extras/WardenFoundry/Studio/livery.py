"""Paint the unit number and gauge in surface coordinates into the UV atlas."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

root=Path(__file__).resolve().parents[1]
folder=root/'Edition'/'Warden06'
sample=np.load(root/'Review'/'ShoulderSamples.npz')
size=4096
source=Image.open(folder/'T_Warden06_0_Color.png').convert('RGB')
atlas=np.array(source.resize((size,size),Image.Resampling.LANCZOS))
paint=np.zeros((size,size),bool)

def frame(normal):
    z=np.array([0.,0.,1.])
    h=np.cross(z,normal)
    h/=np.linalg.norm(h)
    return h,np.cross(normal,h)

h,v=frame(sample['normal'])
dh,dv=frame(sample['dial_normal'])
font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',180)
mask=Image.new('L',(400,240))
pen=ImageDraw.Draw(mask)
pen.text((20,0),'06',font=font,fill=255)
stencil=np.asarray(mask.crop(mask.getbbox()).resize((320,240),Image.Resampling.LANCZOS))/255

def fade(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)

for pos,uv in zip(sample['pos'],sample['uv']):
    pix=uv.copy()*size
    pix[:,1]=size-pix[:,1]
    a,b,c=pix
    den=np.cross(np.r_[b-a,0],np.r_[c-a,0])[2]
    if abs(den)<1.e-5:continue
    x0,y0=np.maximum(0,np.floor(pix.min(axis=0)).astype(int))
    x1,y1=np.minimum(size,np.ceil(pix.max(axis=0)).astype(int))
    row,col=np.mgrid[y0:y1,x0:x1]
    dx,dy=col+.5-a[0],row+.5-a[1]
    u=(dx*(c[1]-a[1])-dy*(c[0]-a[0]))/den
    w=((b[0]-a[0])*dy-(b[1]-a[1])*dx)/den
    ok=(u>=0)&(w>=0)&(u+w<=1)
    if not ok.any():continue
    py,px=row[ok],col[ok]
    points=pos[0]+u[ok,None]*(pos[1]-pos[0])+w[ok,None]*(pos[2]-pos[0])
    rel=points-sample['mark']
    x,y=rel@h,rel@v
    weight=fade((9.65-abs(x))/1.4)*fade((5.95-abs(y))/.95)*fade((4.5-abs(rel@sample['normal']))/1.0)
    color=atlas[py,px].astype(float)
    # Derive enamel from the neighboring field and retain the original plate relief.
    repaired=np.tile([114.,53.,55.],(len(x),1))
    local_red=(color[:,0]>color[:,1]*1.45)&(color[:,0]>color[:,2]*1.35)
    repaired[local_red]=.88*color[local_red]+.12*repaired[local_red]
    sx=(x/11.8+.5)*320
    sy=(.5-y/7.4)*240
    ink=stencil[np.clip(sy,0,239).astype(int),np.clip(sx,0,319).astype(int)]
    ink*=((sx>=0)&(sx<320)&(sy>=0)&(sy<240))
    repaired=repaired*(1-ink[:,None])+np.array([218.,206.,180.])*ink[:,None]
    color+=(repaired-color)*weight[:,None]
    rel=points-sample['dial']
    x,y=rel@dh,rel@dv
    r=np.hypot(x,y)
    dial=fade((3.15-r)/.13)*fade((.9-abs(rel@sample['dial_normal']))/.22)
    angle=np.arctan2(y,x)
    tick=(r>2.23)&(r<2.79)&(abs(np.sin((angle+.65)*12))<.14)&(y>-.65*r)
    pointer=(abs(y-.76*x)<.135)&(x>-.34)&(x<1.83)
    dark=tick|pointer|(r<.31)
    face=np.where(dark[:,None],[34,32,27],[211,198,162])
    color+=(face-color)*dial[:,None]
    changed=(weight>.001)|(dial>.001)
    atlas[py[changed],px[changed]]=np.clip(color[changed],0,255).astype(np.uint8)
    paint[py[changed],px[changed]]=True
# Pad paint into immediately adjacent texels across split UV borders.
ys,xs=np.where(paint)
assert len(xs)>500
iy=slice(max(0,ys.min()-5),min(size,ys.max()+6))
ix=slice(max(0,xs.min()-5),min(size,xs.max()+6))
d,nearest=distance_transform_edt(~paint[iy,ix],return_indices=True)
pad=(d>0)&(d<=1.5)
view=atlas[iy,ix]
view[pad]=view[nearest[0][pad],nearest[1][pad]]
name='T_Warden06_0_Livery.png'
Image.fromarray(atlas).save(folder/name)
manifest=json.loads((folder/'material.json').read_text())
manifest['materials'][0]['maps']['Color'].update(file=name,size=[size,size])
manifest['albedo_provenance']='Native 2048 plate finish with unit stencil and gauge rasterized directly into a 4096 atlas.'
(folder/'material.json').write_text(json.dumps(manifest,indent=2))
print('Painted',len(xs),'texels')
