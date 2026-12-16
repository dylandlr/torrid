"""Bake UE tile data from the approved square albedo sources. No network calls."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
base=Path(__file__).resolve().parents[1]/'Art/Sirocco'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blur(x,sigma):return gaussian_filter(x,sigma,mode='wrap')
def channel(x):return np.rint(np.clip(x,0,1)*255).astype(np.uint8)
# Feather irregular pigments through a periodic moving boundary. Leave structured
# masonry and brocade intact except for the narrow edge of the tile.
def join(a,n):
    for k in (0,1):
        v=a.swapaxes(k,0)
        before=v[:n].copy()
        after=v[:-n-1:-1].copy()
        t=np.linspace(0,1,n,dtype='f')[:,None,None]
        influence=.5*(1-t)**3
        v[:n]=before+influence*(after-before)
        v[:-n-1:-1]=after+influence*(before-after)
    return a
items=[]
for name,relief,rough,mix in [('Lime',.61,.82,.96),('Travertine',.49,.43,.78),('Oxide',.32,.46,.70),
                              ('Cedar',.47,.54,.65),('Sail',.45,.85,.75),('Damask',.24,.77,.27),('Setts',1.49,.79,.86),('Flags',1.2,.77,.82)]:
    source=base/(name+'.png')
    with Image.open(source) as img:
        assert img.size==(2048,2048)
        rgb=join(np.asarray(img.convert('RGB'),dtype='f')/255,9 if name in ('Setts','Damask','Flags') else 67)
    g=rgb@np.array([.25,.64,.11],dtype='f')
    local=g-blur(g,7)
    field=blur(g,1.05)-blur(g,19)
    # Stone joints sit below the abrasion layer. Differentiate at two
    # radii to keep chisel marks under grazing light without shiny grit.
    h=(field*.91+blur(local,.64)*.36)*relief/max(.035,float(g.std()))
    dy,dx=[(np.roll(h,1,axis)-np.roll(h,-1,axis))*.5 for axis in (0,1)]
    normals=np.stack([dx,dy,np.ones_like(dx)],axis=2)
    normals/=np.linalg.norm(normals,axis=2,keepdims=True)
    pits=np.clip(-field*4,0,1)
    wear=np.clip(rough-local*1.22+pits*.19,.21,.98)
    ao=np.clip(1-pits*.48,.58,1.)
    metal=np.ones_like(g)
    if name=='Oxide':metal-=np.clip((rgb[:,:,1]-rgb[:,:,0]+.065)*5,0,.83)
    linear=np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    mean=linear.mean((0,1),dtype='d').tolist()
    record={'name':name,'mean':mean,'mix':mix,'source':sha(source),'maps':{}}
    for suffix,v in [('B',rgb),('N',normals*.5+.5),('ORM',np.stack((ao,wear,metal),axis=2))]:
        path=base/f'T_Dust_{name}_{suffix}.png'
        Image.fromarray(channel(v)).save(path,compress_level=2)
        record['maps'][suffix]=sha(path)
    assert np.allclose(rgb[0],rgb[-1]) and np.allclose(rgb[:,0],rgb[:,-1])
    print(name,mean,flush=True);items.append(record)
(base/'Tiles.json').write_text(json.dumps(items,indent=2))

