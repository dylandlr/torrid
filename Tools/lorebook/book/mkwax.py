# black wax crayon dragged over toothed paper -> board/wax.png (used as the fill of the child's letters)
from PIL import Image,ImageFilter
import numpy as np
r=np.random.default_rng(4);W,H=1400,640
def n(sx,sy=None):
    sy=sy or sx
    k=max(1,int(min(sx,sy)//2));a=r.standard_normal((H//(max(1,int(sy//2)))+8,W//(max(1,int(sx//2)))+8))
    im=Image.fromarray(((a*30)+128).clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)).resize((W,H),Image.BICUBIC)
    b=np.asarray(im,float);return (b-b.mean())/b.std()
tooth=.62*n(3)+.38*n(6)
drag=n(90,5)          # the side of the stick, along the stroke
press=n(160,140)
v=1.15+.75*drag*.6+.35*press+tooth*.72
a=1/(1+np.exp(-v*3.2))
a=np.clip(a*1.06,0,1)*.95
o=np.zeros((H,W,4),np.uint8);o[...,:3]=(24,22,23);o[...,3]=(a*255).astype(np.uint8)
im=Image.fromarray(o).rotate(-14,Image.BICUBIC,expand=False).crop((120,150,1280,490));im.save('board/wax.png',optimize=True);print(im.size)
# violet stamp ink: nearly solid, specks of paper, lighter where the rubber lifted
t2=.7*n(3)+.3*n(8);p2=n(220,170)
g=np.linspace(-.35,.45,W)[None,:]
a2=1/(1+np.exp(-(1.85+.42*p2+g+t2*.72)*3.0));a2=np.clip(a2,0,1)*.94
o=np.zeros((H,W,4),np.uint8);o[...,:3]=(76,40,117);o[...,3]=(a2*255).astype(np.uint8)
Image.fromarray(o).crop((40,60,1360,460)).save('board/ink.png',optimize=True)
