"""Create garment PBR maps. Preserve the fal scarf textile in its own material."""
from pathlib import Path
from PIL import Image
import numpy as np
import os
root=Path(__file__).resolve().parents[1]/'Art'
out=root/'Motion/Editions'/os.environ['TORRID_TAKE']
assert not any((out/f).exists() for f in ('Pending.json','Verified.json'))
rng=np.random.default_rng(728)
def write(slot,base,height,rough,metal):
    dy,dx=np.gradient(height)
    normal=np.stack([-dx,dy,np.ones_like(dx)],axis=2)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    mr=np.stack([np.ones_like(dx),rough,metal],axis=2)
    for tag,img in [('Base',base),('MR',mr*255),('Normal',normal*127.5+127.5)]:
        Image.fromarray(np.uint8(img.clip(0,255))).save(out/('T_Loom_'+slot+'_'+tag+'.png'))
n=2048
y,x=np.indices((n,n),dtype='f')
silk=np.array(Image.open(root/'Motion/CicadaSilk.png').convert('RGB'),dtype='f')
thread=.045*np.cos(y*2.8)+.03*np.sin(x*2.64)+.024*rng.standard_normal((n,n),dtype='f')
print_mask=np.clip((silk[:,:,0]-60)/110,0,1)
write('Cicada',silk,thread+print_mask*.25,.58+thread*.7-.18*print_mask,.27*print_mask)
# Eight swatches with different yarn, wear, and reflectivity.
palette=np.array([[45,40,36],[57,56,58],[50,59,65],[160,138,105],[94,51,29],[184,123,61],[37,28,25],[43,91,85]],dtype='f')
i=np.arange(n)[:,None]//256+np.zeros((n,n),dtype=int)
metal=i==5
leather=(i==4)|(i==6)
def grain(size):
    field=rng.standard_normal((size,size),dtype='f')
    return np.asarray(Image.fromarray(field).resize((n,n),Image.Resampling.BICUBIC))
worn=grain(22)*.057+grain(103)*.044+grain(351)*.035
weave=.056*np.sin(2.7*(x+y*.47))+.043*np.cos(y*2.96)+.036*grain(n)
h=np.where(metal,.025*grain(n),np.where(leather,.068*grain(754),weave*1.95))+worn
base=palette[i]*(1+worn+h*.58)[:,:,None]
write('Twill',base,h,np.where(metal,.35,np.where(leather,.49,.78))+h*.65,metal.astype('f')*.79)

