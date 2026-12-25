# pdf drops css masks on multiplied pictures, so the fades to plaster are baked here (white = nothing printed)
from PIL import Image,ImageChops
import numpy as np
def ramp(n,a,b,c,d): return np.interp(np.arange(n),[a,b,c,d],[0,1,1,0])
im=np.asarray(Image.open('../art/shad_plate.jpg').convert('RGB'),float)
im=np.clip((im*1.17/255-.5)*1.06+.5,0,1);H,W=im.shape[:2]
m=np.minimum(ramp(W,63,157,1829,1960)[None,:],ramp(H,105,167,1150,1296)[:,None])[...,None]
Image.fromarray(((1-m*(1-im))*255).astype(np.uint8)).save('board/shad_faded.jpg',quality=93)
ev=np.asarray(Image.open('../art/evidence.jpg').convert('RGB'),float)
ev=np.clip((np.clip(ev*1.1/255-.05,0,1))*1.24,0,1)
for k,(x0,y0,x1,y1) in dict(coupon=(195,495,447,850),key=(480,465,855,875),tag=(880,490,1130,855),spoon=(1170,255,1420,1075),jar=(1482,445,1810,890)).items():
    c=ev[y0:y1,x0:x1];h,w=c.shape[:2];f=30
    m=np.minimum(ramp(w,0,f,w-f,w)[None,:],ramp(h,0,f,h-f,h)[:,None])[...,None]
    Image.fromarray(((1-m*(1-c))*255).astype(np.uint8)).save(f'board/ev_{k}.jpg',quality=94)
